#!/usr/bin/env python3
"""Change fields of existing register rows, keeping every untouched record byte for byte.

register_add.py appends rows; a correction to a row already in the register has
to be made by hand. Rewriting the file with a CSV writer re-quotes every field
and normalises line endings, so a one-field fix lands in the diff as hundreds of
changed rows and a reviewer cannot see what changed.

This helper parses the register as text, replaces only the named rows and writes
the rest exactly as it found them, BOM and line endings included. For a claim's
rationale it also appends the previous text to claims-history.csv, so the
reasoning behind an earlier status is not overwritten.

The helper does not weigh evidence. It accepts only known values of status and
confidence for claims and relationships; references to other IDs are left to
audit_evidence.py, so run the audit after writing.

Examples:
    python scripts/register_edit.py --case-dir ~/kinship-cases/case --register claim \
        --id C-0012 --set status=single-source --dry-run
    python scripts/register_edit.py --case-dir ~/kinship-cases/case --register claim \
        --id C-0012 --set-file rationale=new.txt --previous-date 2026-11-24
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from audit_evidence import VALID_CLAIM_STATUSES, VALID_CONFIDENCE
from i18n import tr
from register_add import REGISTERS
from research_common import (SourceError, bounded_file_bytes, checked_directory, configure_utf8_stdio, outside_skill,
                             private_bytes, read_register, register_lock)

HISTORY = "claims-history.csv"
HISTORY_FIELDS = ["claim_id", "seq", "date", "moved", "text"]


def records(text: str) -> list[str]:
    """Split on record terminators only, leaving a newline inside a quoted field in place."""
    out, start, quoted = [], 0, False
    for position, char in enumerate(text):
        if char == '"':
            quoted = not quoted
        elif char == "\n" and not quoted:
            out.append(text[start:position + 1])
            start = position + 1
    if start < len(text):
        out.append(text[start:])
    return out


class Register:
    """A register read as bytes: only the rows that change are written anew."""

    def __init__(self, path: Path, id_field: str, raw: bytes | None = None) -> None:
        self.path = path
        if raw is None:
            read_register(path, id_field)  # Refuses links, repeated IDs, damaged rows and headers.
            raw = bounded_file_bytes(path, path.lstat().st_size, label=path.name)
        if not raw:
            raise SourceError(tr("Register {name} must be a regular file in the case.", name=path.name))
        self.bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
        text = raw.decode("utf-8-sig")
        self.records = records(text)
        self.rows = [next(csv.reader(io.StringIO(record, newline=""), strict=True)) for record in self.records]
        # A quote inside an unquoted field or a lone CR puts two rows into one record, and writing
        # that record anew would drop the second. The records must give exactly the rows of the file.
        if self.rows != list(csv.reader(io.StringIO(text, newline=""), strict=True)):
            raise SourceError(tr("Register {name} has a stray quote or line break; change it by hand.",
                                 name=path.name))
        self.fields = self.rows[0] if self.rows else []
        self.index: dict[str, int] = {}
        if path.name != HISTORY:
            # The audit and SQLite reader compare IDs with surrounding whitespace stripped.
            position = self.column(id_field)
            for number, row in enumerate(self.rows[1:], start=1):
                if not row:
                    continue
                if len(row) != len(self.fields):
                    raise SourceError(tr("Invalid CSV field count or NUL byte."))
                key = row[position].strip()
                if not key:
                    raise SourceError(tr("Empty register ID."))
                if key in self.index:
                    raise SourceError(tr("{label}: ID already exists in {name}", label=key, name=path.name))
                self.index[key] = number
        endings = sum(record.endswith("\r\n") for record in self.records)
        self.line_end = "\r\n" if endings * 2 > len(self.records) else "\n"
        self.changed: set[int] = set()

    def content(self) -> bytes:
        return self.bom + "".join(self.records).encode("utf-8")

    def column(self, name: str) -> int:
        if name not in self.fields:
            raise SourceError(tr("Register {name} has no column {field}.", name=self.path.name, field=name))
        return self.fields.index(name)

    def value(self, row_id: str, field: str) -> str:
        row = self.rows[self.index[row_id]]
        position = self.column(field)
        return row[position] if position < len(row) else ""

    def set(self, row_id: str, field: str, value: str) -> None:
        number = self.index[row_id]
        row = self.rows[number]
        row.extend([""] * (len(self.fields) - len(row)))
        row[self.column(field)] = value
        self.changed.add(number)

    def append(self, values: list[str]) -> None:
        if self.records and not self.records[-1].endswith("\n"):
            self.records[-1] += self.line_end
        self.rows.append(values)
        self.records.append("")
        self.changed.add(len(self.rows) - 1)

    def render(self) -> None:
        for number in sorted(self.changed):
            record = self.records[number]
            end = self.line_end if not record else record[len(record.rstrip("\r\n")):]
            out = io.StringIO(newline="")
            # As in save_register: a CRLF terminator makes the writer quote both CR and LF in fields.
            csv.writer(out, lineterminator="\r\n").writerow(self.rows[number])
            self.records[number] = out.getvalue()[:-2] + end

    def save(self) -> int:
        if not self.changed:
            return 0
        with checked_directory(self.path.parent, case_roots=(self.path.parent,)) as (directory, descriptor):
            destination = directory / self.path.name if descriptor is None else self.path.name
            private_bytes(destination, self.content(), dir_fd=descriptor, overwrite=True)
        return len(self.changed)


def read_history(case: Path) -> Register:
    """The history as it stands, or an empty one held in memory until it is saved."""
    path = case / HISTORY
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise SourceError(tr("Register {name} must be a regular file in the case.", name=HISTORY))
    # claim_id repeats here by design, so the register check for unique IDs does not apply.
    raw = bounded_file_bytes(path, path.lstat().st_size, label=HISTORY) if path.exists() else b""
    if raw is None:
        raise SourceError(tr("Register {name} must be a regular file in the case.", name=HISTORY))
    if not raw.decode("utf-8-sig").strip():
        raw = (",".join(HISTORY_FIELDS) + "\n").encode("utf-8")
    history = Register(path, "claim_id", raw)
    if history.fields != HISTORY_FIELDS:
        raise SourceError(tr("Register {name} needs the columns {fields}.",
                             name=HISTORY, fields=", ".join(HISTORY_FIELDS)))
    return history


def add_history(history: Register, claim_id: str, text: str, previous: str, today: str) -> bool:
    """Append the replaced text; False when an interrupted run has already put it there."""
    kept = {}
    for row in history.rows[1:]:
        if not row:
            continue
        if len(row) != len(HISTORY_FIELDS) or any("\0" in cell for cell in row):
            raise SourceError(tr("Invalid CSV field count or NUL byte."))
        if not row[0].strip():
            raise SourceError(tr("Empty register ID."))
        if row[0].strip() == claim_id.strip():
            try:
                seq = int(row[1])  # As the SQLite snapshot reads it.
            except ValueError:
                raise SourceError(tr("{name}: seq of {id} is not a number: {value}",
                                     name=HISTORY, id=claim_id, value=repr(row[1]))) from None
            if seq in kept:
                raise SourceError(tr("{label}: ID already exists in {name}",
                                     label=f"{claim_id}/{seq}", name=HISTORY))
            kept[seq] = row[4]
    last = max(kept, default=-1)
    if kept.get(last) == text:
        return False
    history.append([claim_id, str(last + 1), previous, today, text])
    return True


def iso_date(option: str, value: str) -> str:
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise SourceError(tr("{option}: a date is expected as YYYY-MM-DD.", option=option))


def check_value(kind: str, row_id: str, field: str, value: str) -> None:
    if "\n" in value or "\r" in value:
        raise SourceError(tr("A register field holds one line: {field} has a line break.", field=field))
    if "\0" in value:
        raise SourceError(tr("{label}: value of {field} contains a NUL byte", label=row_id, field=field))
    if len(value) >= csv.field_size_limit():
        raise SourceError(tr("{label}: value of {field} is too long for a CSV reader", label=row_id, field=field))
    if kind in ("claim", "relationship"):
        if field == "status" and value not in VALID_CLAIM_STATUSES:
            raise SourceError(tr("{label}: invalid status {value}", label=row_id, value=repr(value)))
        if field == "confidence" and value not in VALID_CONFIDENCE:
            raise SourceError(tr("{label}: invalid confidence {value}", label=row_id, value=repr(value)))


def updates(args) -> list[tuple[str, str]]:
    pairs = []
    for item in args.set or []:
        field, separator, value = item.partition("=")
        if not separator:
            raise SourceError(tr("Use --set COLUMN=VALUE."))
        pairs.append((field.strip(), value.strip()))
    for item in args.set_file or []:
        field, separator, source = item.partition("=")
        if not separator:
            raise SourceError(tr("Use --set-file COLUMN=PATH."))
        # A supplied file must be a regular local file, never a link or a device.
        raw = bounded_file_bytes(Path(source).expanduser(), 4 * csv.field_size_limit() + 3, label=field)
        if raw is None:
            raise FileNotFoundError(source)
        pairs.append((field.strip(), raw.decode("utf-8-sig").strip()))
    if not pairs:
        raise SourceError(tr("Nothing to change: pass --set or --set-file."))
    names = [field for field, _ in pairs]
    if len(set(names)) != len(names):
        raise SourceError(tr("Name each column once per call."))
    return pairs


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case-dir", required=True)
    parser.add_argument("--register", required=True, choices=sorted(REGISTERS))
    parser.add_argument("--id", required=True, help=tr("ID of the row to change, e.g. C-0012"))
    parser.add_argument("--set", action="append", metavar="COLUMN=VALUE",
                        help=tr("New value of a column; may be repeated"))
    parser.add_argument("--set-file", action="append", metavar="COLUMN=PATH",
                        help=tr("Read the value from a file; surrounding whitespace is dropped"))
    parser.add_argument("--previous-date", default="",
                        help=tr("Date of the replaced rationale, for claims-history.csv"))
    parser.add_argument("--today", default=date.today().isoformat(),
                        help=tr("Date of the change, for claims-history.csv"))
    parser.add_argument("--no-history", action="store_true",
                        help=tr("Do not copy the replaced rationale to claims-history.csv"))
    parser.add_argument("--dry-run", action="store_true", help=tr("List changed fields without writing or printing their values"))
    return parser.parse_args(argv)


def main(argv=None) -> int:
    configure_utf8_stdio()
    args = parse_args(argv)
    try:
        case = outside_skill(args.case_dir)
        name, id_field, _ = REGISTERS[args.register]
        # Check before taking the lock: a mistyped case path must not create a folder.
        if not case.is_dir() or not (case / name).is_file():
            raise SourceError(tr("No register {name} in case {case}.", name=name, case=case))
        pairs = updates(args)
        today = iso_date("--today", args.today)
        previous = iso_date("--previous-date", args.previous_date) if args.previous_date else ""
        with register_lock(case):
            register = Register(case / name, id_field)
            if args.id not in register.index:
                raise SourceError(tr("Register {name} has no row {id}.", name=name, id=args.id))
            history = None
            for field, value in pairs:
                if field == id_field:
                    raise SourceError(tr("An ID is not changed here: other registers refer to it."))
                old = register.value(args.id, field)
                if old == value:
                    print(tr("{id}.{field}: already this value, left as it is.", id=args.id, field=field))
                    continue
                check_value(args.register, args.id, field, value)
                if field == "rationale" and args.register == "claim" and old and not args.no_history:
                    history = read_history(case)
                    if not add_history(history, args.id, old, previous, today):
                        history = None
                        print(tr("{name} already ends with this rationale of {id}.", name=HISTORY, id=args.id))
                register.set(args.id, field, value)
                print(tr("{id}.{field} selected for editing.", id=args.id, field=field))
            for table in filter(None, (history, register)):
                table.render()
                table.content()  # Fails here, before either file is written, if a value cannot be encoded.
            if args.dry_run:
                print(tr("--dry-run: nothing was written."))
                return 0
            if history is not None:
                history.save()  # First: a failure here must not cost the only copy of the old text.
            changed = register.save()
            if history is not None:
                print(tr("The replaced rationale was appended to {name}.", name=HISTORY))
            print(tr("{name}: rows changed: {count}", name=name, count=changed))
    except (SourceError, OSError, ValueError, csv.Error) as exc:
        print(tr("Error: {message}", message=exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
