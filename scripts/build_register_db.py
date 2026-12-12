#!/usr/bin/env python3
"""Build a private SQLite snapshot from one or more cases' CSV registers."""

from __future__ import annotations

import argparse
import csv
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

if __package__:
    from . import research_common as common
    from .audit_evidence import split_ids
    from .i18n import tr
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # Support python -I.
    import research_common as common
    from audit_evidence import split_ids
    from i18n import tr

ASSETS = Path(__file__).resolve().parents[1] / "assets"
APPLICATION_ID = 0x4B524442  # "KRDB", identifies outputs eligible for a rebuild.
PUBLISH_TIMEOUT = 5.0
REGISTERS = {
    "persons": ("person-register.csv", "person_id"),
    "artifacts": ("artifact-register.csv", "artifact_id"),
    "claims": ("claims-register.csv", "claim_id"),
    "relationships": ("relationship-register.csv", "relationship_id"),
    "searches": ("search-log.csv", "search_id"),
}
HISTORY = ("claim_id", "seq", "date", "moved", "text")
# Each bridge records only what the source row declares.
BRIDGES = {
    "claim_artifacts": ("claims", "artifacts", {"artifact_ids": "support", "contradicting_artifact_ids": "contra"}),
    "claim_persons": ("claims", "persons", {"subject_person_ids": "subject"}),
    "artifact_persons": ("artifacts", "persons", {"person_ids": "mention"}),
    "artifact_claims": ("artifacts", "claims", {"related_claim_ids": "related"}),
    "person_artifacts": ("persons", "artifacts", {"source_artifact_ids": "source"}),
    "search_persons": ("searches", "persons", {"target_person_ids": "target"}),
    "search_artifacts": ("searches", "artifacts", {"artifact_ids": "result"}),
    "relationship_persons": ("relationships", "persons", {"person_a_id": "a", "person_b_id": "b"}),
    "relationship_claims": ("relationships", "claims", {"claim_ids": "claim"}),
    "relationship_artifacts": ("relationships", "artifacts", {"supporting_artifact_ids": "support", "contradicting_artifact_ids": "contra"}),
}


def quote(name):
    """Quote a CSV column as one SQL identifier, including embedded quotes."""
    return '"' + name.replace('"', '""') + '"'


def create_registers(db):
    columns = {}
    for table, (filename, key) in REGISTERS.items():
        with (ASSETS / filename).open(encoding="utf-8-sig", newline="") as stream:
            fields = next(csv.reader(stream))
        definitions = ", ".join(quote(field) + " TEXT" for field in fields)
        db.execute(f"CREATE TABLE {table} (case_id TEXT NOT NULL, {definitions}, PRIMARY KEY (case_id, {key}))")
        columns[table] = set(fields)
    db.execute("""CREATE TABLE claim_history (case_id TEXT NOT NULL, claim_id TEXT NOT NULL,
                  seq INTEGER NOT NULL, date TEXT, moved TEXT, text TEXT, PRIMARY KEY (case_id, claim_id, seq))""")
    columns["claim_history"] = set(HISTORY)
    return columns


def prepare_columns(db, table, known, header, required):
    if not header or not required.issubset(header):
        raise ValueError(tr("Missing required CSV columns: {fields}", fields=", ".join(sorted(required - set(header)))))
    normalized = {name.casefold() for name in header}
    if "" in normalized or "case_id" in normalized or len(normalized) != len(header):
        raise ValueError(tr("Empty, reserved or duplicate CSV column name."))
    for name in header:
        if name not in known:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {quote(name)} TEXT")
            known.add(name)


def insert_rows(db, reader, case, table, key, header):
    names = ", ".join(quote(name) for name in header)
    slots = ", ".join(["?"] * (len(header) + 1))
    insert = f"INSERT INTO {table} (case_id, {names}) VALUES ({slots})"
    key_index = header.index(key)
    seq_index = header.index("seq") if table == "claim_history" else None
    for row in reader:
        if not row:
            continue
        if len(row) != len(header) or any("\0" in cell for cell in row):
            raise ValueError(tr("Invalid CSV field count or NUL byte."))
        row[key_index] = row[key_index].strip()
        if not row[key_index]:
            raise ValueError(tr("Empty register ID."))
        if seq_index is not None:
            row[seq_index] = int(row[seq_index])
        db.execute(insert, (case, *row))


def open_register(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if common.is_link_stat(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError(tr("Expected a regular register file: {path}", path=path))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags | getattr(os, "O_BINARY", 0))
    stream = os.fdopen(fd, encoding="utf-8-sig", newline="")
    if not os.path.samestat(info, os.fstat(fd)):
        stream.close()
        raise ValueError(tr("Register changed while opening: {path}", path=path))
    return stream


def import_file(db, path, table, key, known):
    stream = open_register(path)
    if stream is None:
        return False
    with stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, [])
            required = {key, "seq", "text"} if table == "claim_history" else {key}
            prepare_columns(db, table, known, header, required)
            insert_rows(db, reader, path.parent.name, table, key, header)
        except (ValueError, csv.Error, sqlite3.Error, OverflowError) as exc:
            raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
    return True


def create_bridges(db):
    checks = []
    for bridge, (source, target, roles) in BRIDGES.items():
        source_key = REGISTERS[source][1]
        target_key = REGISTERS[target][1]
        db.execute(f"""CREATE TABLE {bridge} (case_id TEXT, src_id TEXT, ref_id TEXT, role TEXT,
                   PRIMARY KEY (case_id, src_id, role, ref_id),
                   FOREIGN KEY (case_id, src_id) REFERENCES {source}(case_id, {source_key})) WITHOUT ROWID""")
        db.execute(f"CREATE INDEX {bridge}_ref ON {bridge}(case_id, ref_id)")
        for field, role in roles.items():
            rows = db.execute(f"SELECT case_id, {source_key}, {field} FROM {source} WHERE {field} IS NOT NULL")
            for case, src, value in rows:
                refs = [value.strip()] if bridge == "relationship_persons" else split_ids(value)
                db.executemany(f"INSERT INTO {bridge} VALUES (?, ?, ?, ?)",
                               ((case, src, ref, role) for ref in dict.fromkeys(refs) if ref))
            checks.append(f"""SELECT b.case_id, '{source}' AS source_table, b.src_id, '{field}' AS source_column,
                              '{target}' AS target_table, b.ref_id FROM {bridge} AS b
                              WHERE b.role = '{role}' AND NOT EXISTS
                              (SELECT 1 FROM {target} AS t WHERE t.case_id = b.case_id AND t.{target_key} = b.ref_id)""")
    checks.append("""SELECT h.case_id, 'claim_history', h.claim_id, 'claim_id', 'claims', h.claim_id
                     FROM claim_history AS h WHERE NOT EXISTS
                     (SELECT 1 FROM claims AS c WHERE c.case_id = h.case_id AND c.claim_id = h.claim_id)
                     GROUP BY h.case_id, h.claim_id""")
    db.execute("CREATE VIEW v_dangling_refs AS " + " UNION ALL ".join(checks))


def fold(text):
    """Case-fold and treat ё as е, so a lowercase pattern also finds Cyrillic text."""
    return text.casefold().replace("ё", "е")


def create_register_text(db):
    # SQLite folds case only for ASCII in LIKE and lower(), which misses most register text.
    db.execute("""CREATE TABLE register_text (case_id TEXT NOT NULL, register TEXT NOT NULL, id TEXT NOT NULL,
                  folded TEXT NOT NULL, PRIMARY KEY (case_id, register, id)) WITHOUT ROWID""")
    for table, (_, key) in REGISTERS.items():
        names = [row[1] for row in db.execute(f"PRAGMA table_info({table})") if row[1] != "case_id"]
        values = ", ".join(quote(name) for name in names)
        for case, row_id, *cells in db.execute(f"SELECT case_id, {quote(key)}, {values} FROM {table}"):
            folded = fold(" | ".join(cell for cell in cells if cell))
            db.execute("INSERT INTO register_text VALUES (?, ?, ?, ?)", (case, table, row_id, folded))


def populate(db, cases):
    db.execute("PRAGMA foreign_keys = ON")
    db.execute(f"PRAGMA application_id = {APPLICATION_ID}")
    columns = create_registers(db)
    for case in cases:
        present = [import_file(db, case / name, table, key, columns[table])
                   for table, (name, key) in REGISTERS.items()]
        if not any(present):
            raise ValueError(tr("No case registers found in {path}.", path=case))
        import_file(db, case / "claims-history.csv", "claim_history", "claim_id", columns["claim_history"])
    create_bridges(db)
    create_register_text(db)
    db.execute("""CREATE VIEW v_claim_evidence AS
                  SELECT b.case_id, b.src_id AS claim_id, b.role, b.ref_id AS artifact_id,
                         a.source_title, a.independence_group, a.provenance_level, a.originality
                  FROM claim_artifacts AS b LEFT JOIN artifacts AS a
                  ON a.case_id = b.case_id AND a.artifact_id = b.ref_id""")
    db.execute("""CREATE VIEW v_person_claims AS
                  SELECT b.case_id, b.ref_id AS person_id, c.claim_id, c.claim_text, c.status, c.confidence
                  FROM claim_persons AS b JOIN claims AS c ON c.case_id = b.case_id AND c.claim_id = b.src_id""")
    db.execute("""CREATE VIEW v_person_artifacts AS
                  SELECT b.case_id, b.ref_id AS person_id, a.artifact_id, a.record_date, a.source_title
                  FROM artifact_persons AS b JOIN artifacts AS a ON a.case_id = b.case_id AND a.artifact_id = b.src_id""")


def check_snapshot(db, output):
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise ValueError(tr("Existing file is not a register snapshot: {path}", path=output))


def sidecars(output):
    return [output.with_name(output.name + suffix) for suffix in ("-wal", "-shm", "-journal")]


def restrict_existing(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if common.is_link_stat(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError(tr("Expected a regular snapshot file: {path}", path=path))
    # Windows inherits the private directory's ACL. chmod there only changes the read-only flag.
    if os.name == "posix" and stat.S_IMODE(info.st_mode) != 0o600:
        if info.st_nlink != 1:
            raise ValueError(tr("Expected a regular snapshot file: {path}", path=path))
        # Change the path in the trusted output directory without opening/closing another
        # descriptor. Closing a descriptor could release a reader's POSIX SQLite locks.
        if os.chmod in os.supports_follow_symlinks:
            os.chmod(path, 0o600, follow_symlinks=False)
        else:
            os.chmod(path, 0o600)


def update_snapshot(snapshot, output):
    # The helper stamps its ID before first publication. An immutable read checks the
    # main file without creating sidecars or recovering an unrelated database's journal.
    with closing(sqlite3.connect(output.as_uri() + "?mode=ro&immutable=1", uri=True)) as probe:
        check_snapshot(probe, output)
    restrict_existing(output)
    for path in sidecars(output):
        restrict_existing(path)
    with closing(sqlite3.connect(output.as_uri() + "?mode=rw", uri=True, timeout=0.1)) as dest:
        check_snapshot(dest, output)
        deadline = time.monotonic() + PUBLISH_TIMEOUT

        def check_lock(status, remaining, total):
            # SQLITE_BUSY and SQLITE_LOCKED. Python 3.8 does not export these constants.
            if status in (5, 6) and time.monotonic() >= deadline:
                raise ValueError(tr("Snapshot is busy; close the writer and retry: {path}", path=output))

        # SQLite publishes all pages in a transaction, including for readers in WAL mode.
        with closing(sqlite3.connect(snapshot)) as source:
            source.backup(dest, progress=check_lock, sleep=0.1)


def create_exclusive(snapshot, output):
    """Publish the first snapshot without replacing a file another process created meanwhile."""
    try:
        os.link(snapshot, output)
        return True
    except FileExistsError:
        return False
    except OSError:
        pass  # The file system has no hard links: copy into an exclusively created file.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(output, flags, 0o600)
    except FileExistsError:
        return False
    try:
        with os.fdopen(fd, "wb") as stream, snapshot.open("rb") as source:
            shutil.copyfileobj(source, stream)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return True


def publish(snapshot, output):
    # Serialize publishers that honour the lock; other writers are handled below.
    with common.state_lock(output.with_suffix(output.suffix + ".lock")):
        common.check_private_output(output, overwrite=True)
        if not output.exists():
            for path in sidecars(output):
                common.check_private_output(path)  # Preserve orphan sidecars and refuse this basename.
        snapshot.chmod(0o600)
        if not create_exclusive(snapshot, output):
            update_snapshot(snapshot, output)


def build(cases, output):
    cases = [Path(case).expanduser().resolve(strict=True) for case in cases]
    if not cases or len({case.name for case in cases}) != len(cases):
        raise ValueError(tr("Case directory names must be distinct."))
    output = Path(output).expanduser().absolute()
    common.outside_skill(output)
    if output.suffix.lower() != ".sqlite":
        raise ValueError(tr("The output must have a .sqlite extension."))
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        snapshot = Path(folder) / "snapshot.sqlite"
        with closing(sqlite3.connect(snapshot)) as db, db:
            populate(db, cases)
        publish(snapshot, output)


def main():
    common.configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=tr("Build a private SQLite snapshot of case registers."))
    parser.add_argument("--case-dir", type=Path, action="append", required=True, help=tr("Case directory (repeatable)."))
    parser.add_argument("--output", type=Path, required=True, help=tr("Private output .sqlite file."))
    args = parser.parse_args()
    try:
        build(args.case_dir, args.output)
    except (OSError, sqlite3.Error, ValueError, common.SourceError) as exc:
        print(tr("Error: {message}", message=exc), file=sys.stderr)
        return 2
    print(tr("Register snapshot saved to {path}.", path=args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
