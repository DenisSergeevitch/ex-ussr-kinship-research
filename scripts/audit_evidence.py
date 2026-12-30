#!/usr/bin/env python3
"""Audit cross-references and corroboration claims without assigning truth."""

from __future__ import annotations

import argparse
import csv
import html
from html.parser import HTMLParser
import json
import os
import re
import stat
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from typing import Iterable

if __package__:
    from .chronology import Limits, chronology
    from .hash_artifact import sha256_file
    from .research_common import bounded_report_text, checked_directory, configure_utf8_stdio, is_link_stat
    from .register_search import is_url_locator
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I omits the script directory.
    from chronology import Limits, chronology
    from hash_artifact import sha256_file
    from research_common import bounded_report_text, checked_directory, configure_utf8_stdio, is_link_stat
    from register_search import is_url_locator

MAX_REPORT_BYTES = 16 * 1024 * 1024

REQUIRED_FILES = {
    "artifact-register.csv": {
        "artifact_id",
        "independence_group",
        "directness",
        "originality",
        "related_claim_ids",
        "status",
    },
    "claims-register.csv": {
        "claim_id",
        "artifact_ids",
        "supporting_independence_groups",
        "contradicting_artifact_ids",
        "status",
        "rationale",
    },
    "relationship-register.csv": {
        "relationship_id",
        "person_a_id",
        "person_b_id",
        "claim_ids",
        "supporting_artifact_ids",
        "contradicting_artifact_ids",
        "independence_groups",
        "status",
        "rationale",
    },
    "person-register.csv": {"person_id"},
}

CORROBORATED = {"corroborated", "strongly-corroborated"}
VALID_CONFIDENCE = {"", "low", "moderate", "high"}
VALID_CLAIM_STATUSES = {
    "",
    "hypothesis",
    "single-source",
    "corroborated",
    "strongly-corroborated",
    "contradicted",
    "unresolved",
}


# Схемы и сверка GEDCOM читают ровно эти типы; об остальных строках они сообщают одной строкой.
DRAWN_RELATIONSHIP_TYPES = {"parent-of", "spouse-of", "spouse"}
# A lowercase name or place can look like a code. Group custom labels without printing them.
PUBLIC_RELATIONSHIP_TYPES = DRAWN_RELATIONSHIP_TYPES | {
    "sibling-of", "associate-of", "same-person-as", "cousin", "nephew-of", "household-with",
    "godparent-of", "witness-of", "grandparent-of", "aunt-of", "uncle-of", "niece-of",
}


def type_label(kind: str, other: str) -> str:
    return kind if kind in PUBLIC_RELATIONSHIP_TYPES or kind in RELATIONSHIP_TYPE_LOOKALIKES else other
# Словарь типов открыт (sibling-of, associate-of), поэтому отмечаются только двойники читаемых типов.
RELATIONSHIP_TYPE_LOOKALIKES = {
    "parent": "parent-of", "father": "parent-of", "mother": "parent-of",
    "father-of": "parent-of", "mother-of": "parent-of", "parents-of": "parent-of",
    "child": "parent-of", "child-of": "parent-of", "son-of": "parent-of", "daughter-of": "parent-of",
    "husband": "spouse-of", "wife": "spouse-of", "husband-of": "spouse-of", "wife-of": "spouse-of",
    "spouses": "spouse-of", "married-to": "spouse-of",
}


def skipped_relationship_types(rows: Iterable[dict[str, str]], other: str) -> str:
    """Счёт строк, которые не читают схемы и сверка GEDCOM: `sibling-of: 2, другое: 1`."""
    counts = Counter(
        type_label(kind, other)
        for kind in (row["relationship_type"] for row in rows) if kind not in DRAWN_RELATIONSHIP_TYPES
    )
    return ", ".join(f"{kind}: {count}" for kind, count in sorted(counts.items()))


def relationship_type_warning(value: str) -> str | None:
    """Пояснение для пустого типа связи или написания, которое не прочитают схемы и сверка GEDCOM."""
    if value in DRAWN_RELATIONSHIP_TYPES:
        return None
    if not value:
        return "не указан relationship_type; связь не попадёт в схемы и сверку GEDCOM"
    normalized = "-".join(value.casefold().replace("_", " ").replace("-", " ").split())
    expected = normalized if normalized in DRAWN_RELATIONSHIP_TYPES else RELATIONSHIP_TYPE_LOOKALIKES.get(normalized)
    if expected is None:
        return None
    hint = "; person_a_id должен быть родителем, person_b_id ребёнком" if expected == "parent-of" else ""
    return (f"relationship_type {value!r} не читают схемы и сверка GEDCOM; "
            f"возможно, нужен {expected}{hint}")


def split_ids(value: str) -> list[str]:
    if not value:
        return []
    normalized = value.replace(",", ";")
    return [part.strip() for part in normalized.split(";") if part.strip()]


def read_csv(path: Path, required: set[str], label: str | None = None) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    name = label or path.name
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(_reject_nul(handle))
            if reader.fieldnames is None:
                return [], [f"{name}: отсутствует строка заголовка"]
            columns = set(reader.fieldnames)
            if len(columns) != len(reader.fieldnames):
                return [], [f"{name}: повторяющиеся названия колонок"]
            missing = sorted(required - columns)
            if missing:
                errors.append(f"{name}: отсутствуют колонки: {', '.join(missing)}")
            rows = []
            for row in reader:
                if None in row:
                    # csv.DictReader складывает лишние поля в ключ None: обычно незакавыченная запятая.
                    errors.append(f"{name}: строка {reader.line_num} содержит больше полей, чем заголовок (незакавыченная запятая?)")
                    row.pop(None)
                if any(value is None for value in row.values()):
                    # Недостающие поля DictReader заполняет None: значения сдвинулись относительно заголовка.
                    present = sum(value is not None for value in row.values())
                    errors.append(
                        f"{name}: строка {reader.line_num} содержит меньше полей, чем заголовок "
                        f"({present} из {len(reader.fieldnames)}): значения могли сдвинуться в чужие колонки"
                    )
                rows.append({k: (v or "").strip() for k, v in row.items()})
            return rows, errors
    except OSError as exc:
        return [], [f"{name}: ошибка чтения: {exc}"]
    except UnicodeError as exc:
        # Без угадывания кодировки: перекодировка cp1251 без ведома исследователя исказила бы записи.
        return [], errors + [f"{name}: не удалось прочитать как UTF-8 ({exc}); сохраните файл в кодировке UTF-8"]
    except csv.Error as exc:
        return [], errors + [f"{name}: ошибка разбора CSV: {exc}"]


def _reject_nul(handle: Iterable[str]) -> Iterable[str]:
    # С Python 3.11 модуль csv принимает NUL; такой байт означает повреждённый файл или UTF-16.
    for line in handle:
        if "\0" in line:
            raise csv.Error("строка содержит NUL-байт (файл повреждён или сохранён в UTF-16?)")
        yield line


def duplicate_ids(rows: Iterable[dict[str, str]], field: str) -> list[str]:
    ids = [row.get(field, "") for row in rows if row.get(field, "")]
    return sorted(key for key, count in Counter(ids).items() if count > 1)


def artifact_groups(artifact_ids: Iterable[str], artifact_by_id: dict[str, dict[str, str]]) -> set[str]:
    return {
        group.casefold()
        for artifact_id in artifact_ids
        if (group := artifact_by_id.get(artifact_id, {}).get("independence_group", "").strip())
        and ";" not in group and "," not in group
    }


def unbacked_declared_groups(
    declared: str, valid: set[str], artifact_ids: Iterable[str],
    malformed_artifact_groups: dict[str, set[str]],
) -> list[str]:
    already_reported = {
        group for artifact_id in artifact_ids for group in malformed_artifact_groups.get(artifact_id, ())
    }
    return sorted(group for group in set(split_ids(declared))
                  if group.casefold() not in valid and group.casefold() not in already_reported)


def has_direct_record(artifact_ids: Iterable[str], artifact_by_id: dict[str, dict[str, str]]) -> bool:
    """Одна и та же запись должна быть прямой и иметь описанное происхождение.

    Непустое описание и локатор — проверка заполнения, не доказательство
    подлинности документа или истинности заключения.
    """
    for artifact_id in artifact_ids:
        row = artifact_by_id.get(artifact_id, {})
        provenance = row.get("provenance_level", "").strip().casefold()
        if (
            row.get("directness", "").casefold() == "direct"
            and row.get("originality", "").casefold()
            in {"original", "image-of-original", "official-extract"}
            and provenance not in {"", "unknown", "неизвестно", "не установлено"}
            and (
                row.get("source_url_or_path", "").strip()
                or row.get("source_url", "").strip()
                or row.get("local_path", "").strip()
                or row.get("archival_reference", "").strip()
            )
        ):
            return True
    return False


def id_prefix(value: str) -> str:
    """Префикс ID без номера: 'A-0001' -> 'A-'."""
    return value.rstrip("0123456789")


# Keep the existing summary keys for older case files and consumers.
REPORT_MARKERS = {
    "неразборчиво": ("[неразборчиво]", "[illegible]"),
    "предположительно": ("[предположительно", "[tentative:"),
}
# Шифры вида «ГАРФ ф. R-7021» и адреса вида «…/cga/R-9713/4/65» совпадают с форматом ID,
# но ссылками на реестры не являются.
URL_START_RE = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)
URL_RE = re.compile(URL_START_RE.pattern + r"[^\s<>`\"']+", re.IGNORECASE)
FOND_BEFORE_RE = re.compile(r"(?<!\w)(?:ф|f|фонд|fond|fonds)\.?\s*(?:№\s*)?$", re.IGNORECASE)
PATH_BEFORE_RE = re.compile(r"[\w.-]/$")  # сегмент пути без схемы: «spbarchives.ru/cga/R-9713»
ID_BEFORE_RE = re.compile(r"(?<![\w-])[A-Za-z][\w-]*-\d+/$")  # включая местные префиксы ID


def mask_url(match: re.Match) -> str:
    """Keep balanced URL parentheses but leave IDs after Markdown delimiters visible."""
    value = match.group()
    parts, cursor = [], 0
    while (url := URL_START_RE.search(value, cursor)) is not None:
        parts.append(value[cursor:url.start()])
        stack, end = [], len(value)
        for i in range(url.start(), len(value)):
            char = value[i]
            if char in "([":
                stack.append(char)
            elif char in ")]":
                if not stack or stack[-1] != {')': '(', ']': '['}[char]:
                    end = i
                    break
                stack.pop()
        parts.append(" ")
        cursor = end
    parts.append(value[cursor:])
    return "".join(parts)


def is_registry_id(text: str, start: int) -> bool:
    """Совпадение формата ID в позиции start — ссылка на реестр, а не шифр фонда или часть пути."""
    before = text[max(0, start - 20):start]
    if FOND_BEFORE_RE.search(before.replace("`", "").replace("*", "")):
        return False
    return not PATH_BEFORE_RE.search(before) or bool(ID_BEFORE_RE.search(before))


HEADING_RE = re.compile(r"^#{2,6}\s")
# Статус и уверенность сразу после ID в тексте: «C-0007 · corroborated, high»,
# «(C-0007, `hypothesis`, moderate)», «R-0003, single-source (low)».
INLINE_STATUS_RE = re.compile(
    r"(?<![\w-])([CR]-\d+)\s*[·,]\s*`?(strongly-corroborated|corroborated|single-source|hypothesis|contradicted|unresolved)"
    r"(?![\w-])(?!`?\s*(?:→|->))`?"  # «hypothesis → corroborated» — описание перехода, не текущий статус
    r"(?:\s*[,(]\s*`?(low|moderate|high)(?![\w-])`?)?",
    re.IGNORECASE,
)
CELL_STATUS_RE = re.compile(
    r"^`?(strongly-corroborated|corroborated|single-source|hypothesis|contradicted|unresolved)`?"
    r"(?:\s*\(\s*(low|moderate|high)\s*\))?$",
    re.IGNORECASE,
)


class ReportHTMLReader(HTMLParser):
    """Read local report text and simple table cells; never evaluate HTML.

    Keep physical source lines, excluding attributes, scripts, styles and comments.
    Character references cannot introduce extra source-line numbers.
    """

    def __init__(self, raw: str):
        super().__init__(convert_charrefs=False)
        self.lines: list[list[str]] = [[] for _ in range(raw.count("\n") + 1)]
        self.rows: list[tuple[int, list[str]]] = []
        self.row_stack: list[dict] = []
        self.table_depth = 0
        self.skip = ""
        self.feed(raw)
        self.close()
        while self.row_stack:
            self.finish_row()

    def emit(self, text: str):
        if self.skip:
            return
        line = self.getpos()[0] - 1
        for offset, part in enumerate(text.split("\n")):
            self.lines[line + offset].append(part)
        if self.row_stack and self.row_stack[-1]["cell"] is not None:
            self.row_stack[-1]["cell"].append(text)

    def finish_cell(self):
        if self.row_stack and self.row_stack[-1]["cell"] is not None:
            row = self.row_stack[-1]
            row["cells"].append(" ".join("".join(row["cell"]).split()))
            row["cell"] = None

    def finish_row(self):
        self.finish_cell()
        row = self.row_stack.pop()
        self.rows.append((row["line"], row["cells"]))

    def handle_starttag(self, tag, attrs):
        if self.skip:
            return
        if tag in {"style", "script"}:
            self.skip = tag
            return
        self.emit(" ")
        if tag == "table":
            self.table_depth += 1
        elif tag == "tr":
            if self.row_stack and self.row_stack[-1]["depth"] == self.table_depth:
                self.finish_row()
            self.row_stack.append({"line": self.getpos()[0], "depth": self.table_depth,
                                   "cells": [], "cell": None})
        elif tag in {"td", "th"} and self.row_stack:
            self.finish_cell()
            self.row_stack[-1]["cell"] = []

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip:
                self.skip = ""
                self.emit(" ")
            return
        self.emit(" ")
        if tag in {"td", "th"}:
            self.finish_cell()
        elif tag == "tr" and self.row_stack:
            self.finish_row()
        elif tag == "table":
            while self.row_stack and self.row_stack[-1]["depth"] >= self.table_depth:
                self.finish_row()
            self.table_depth = max(0, self.table_depth - 1)

    def handle_data(self, data):
        self.emit(data)

    def handle_entityref(self, name):
        self.emit(html.unescape(f"&{name};").replace("\n", " ").replace("\r", " "))

    def handle_charref(self, name):
        try:
            value = html.unescape(f"&#{name};")
        except (ValueError, OverflowError):
            value = f"&#{name};"
        self.emit(value.replace("\n", " ").replace("\r", " "))

    def text(self) -> str:
        return "\n".join("".join(parts) for parts in self.lines)


def status_difference(item_id, status, confidence, statuses, confidences):
    expected = statuses[item_id].casefold()
    if status.casefold() != expected:
        return f"статус {status.casefold()}, в реестре {expected or 'пусто'}"
    expected_confidence = confidences.get(item_id, "").casefold()
    if confidence and expected_confidence and confidence.casefold() != expected_confidence:
        return f"уверенность {confidence.casefold()}, в реестре {expected_confidence}"
    return ""


def audit_inline_statuses(text, statuses, confidences, name):
    """Candidate mismatches only: nearby labels may describe history or a quote."""
    warnings = []
    for number, line in enumerate(text.splitlines(), start=1):
        for match in INLINE_STATUS_RE.finditer(line):
            item_id, status, confidence = match.groups()
            if item_id not in statuses:
                continue
            difference = status_difference(item_id, status, confidence, statuses, confidences)
            if difference:
                warnings.append(f"{name}:{number}: {item_id} — возможное расхождение: {difference}; "
                                "проверьте контекст и актуальность")
    return warnings


def audit_html_tables(rows, statuses, confidences, name="report.html"):
    """Recognize common cells without claiming to understand every table layout."""
    warnings = []
    for number, cells in rows:
        if not cells or cells[0] not in statuses:
            continue
        item_id = cells[0]
        for cell in cells[1:]:
            match = CELL_STATUS_RE.fullmatch(cell)
            if not match:
                continue
            difference = status_difference(item_id, *match.groups(), statuses, confidences)
            if difference:
                warnings.append(f"{name}:{number}: {item_id} — возможное расхождение в таблице: "
                                f"{difference}; проверьте контекст и актуальность")
            break
    return warnings


def audit_report(
    text: str,
    known_ids: dict[str, set[str]],
    statuses: dict[str, str],
    name: str = "final-report.md",
    *, check_markdown: bool = True,
) -> tuple[list[str], dict[str, int]]:
    """Сверить ID и статусы итогового отчёта с реестрами.

    known_ids: префикс -> ID этого префикса из реестров. Стандартные префиксы
    проверяются и при пустых реестрах; плейсхолдеры (`A-....`) не содержат номера.
    statuses: ID утверждения или связи -> статус в реестре.
    name: имя файла отчёта для сообщений.
    check_markdown: отключён для видимого HTML-текста; его таблицы проверяются отдельно.
    """
    errors: list[str] = []
    id_text = URL_RE.sub(mask_url, text)
    for prefix, ids in sorted(known_ids.items()):
        pattern = re.compile(rf"(?<![\w-]){re.escape(prefix)}\d+(?!\w)")
        cited_ids = {
            match.group() for match in pattern.finditer(id_text) if is_registry_id(id_text, match.start())
        }
        for cited in sorted(cited_ids - ids):
            errors.append(f"{name}: ссылка на {cited}, которого нет в реестрах")

    valid = VALID_CLAIM_STATUSES - {""}
    section_id = ""
    section_checked = False
    for number, line in enumerate(text.splitlines(), start=1):
        if not check_markdown:
            break
        stripped = line.strip()
        if HEADING_RE.match(stripped):
            words = re.findall(r"[\w-]+", stripped)
            section_id = next((word for word in words if word in statuses), "")
            section_checked = False
            continue
        if stripped.startswith("|"):
            # Строка таблицы с ID в первой ячейке и статусом в одной из ячеек.
            cells = [cell.strip().strip("`") for cell in stripped.strip("|").split("|")]
            row_id, row_statuses = cells[0], [cell for cell in cells[1:] if cell in valid]
            if row_id in statuses and row_statuses and statuses[row_id] not in row_statuses:
                errors.append(
                    f"{name}:{number}: {row_id} — в отчёте {row_statuses[0]}, в реестре {statuses[row_id] or 'пусто'}"
                )
            continue
        # Первое поле вида **Статус:** value в секции связи/утверждения.
        match = re.match(r"^\*\*[^*]+:\*\*\s*`?([\w-]+)`?", stripped)
        if section_id and not section_checked and match and match.group(1) in valid:
            section_checked = True
            if match.group(1) != statuses[section_id]:
                errors.append(
                    f"{name}:{number}: {section_id} — в отчёте {match.group(1)}, в реестре {statuses[section_id] or 'пусто'}"
                )

    markers = {label: sum(text.count(form) for form in forms) for label, forms in REPORT_MARKERS.items()}
    return errors, markers


def checksum_target(row: dict[str, str]) -> str:
    """Locate the bytes described by sha256, including older register_search snapshots."""
    local = row.get("local_path", "")
    if not local:
        locator = row.get("source_url_or_path", "")
        first, separator, second = locator.partition(" ; ")
        # Some registers keep both locators as "URL ; path" in one column.
        local = second if separator and is_url_locator(first) else locator
    if is_url_locator(local):
        local = ""

    source, has_snapshot, metadata = row.get("access_notes", "").partition("; snapshot=")
    if source.startswith("source_key=") and has_snapshot:
        snapshot, marker, target = metadata.partition("; sha256_of=")
        if not marker:
            if "; local_copy_hash=unavailable" in metadata:
                return local
            # Older register_search always hashed the generated snapshot.
            return snapshot.partition("; ")[0]
        if local and (target == local or target.startswith(local + "; ")):
            return local
        if target.partition("; ")[0] == "snapshot":
            return snapshot.partition("; ")[0]
        # An explicit hash referent must not silently fall back to another copy.
        return target
    return local


def listed_local_files(row: dict[str, str]) -> list[str]:
    """Local entries of a locator column that lists several files separated by ";".

    Only a plain locator column qualifies: an explicit local_path or snapshot
    provenance names the hash referent and must not be widened to other files.
    """
    notes = row.get("access_notes", "")
    if row.get("local_path", "").strip() or "; snapshot=" in notes or "sha256_of=" in notes:
        return []
    locator = row.get("source_url_or_path", "")
    if ";" not in locator:
        return []
    local = []
    # A URI may contain semicolons. Whitespace after a separator makes the
    # following locator unambiguous; an unspaced URI tail remains part of it.
    for group in re.split(r";\s+", locator):
        for value in group.split(";"):
            value = value.strip()
            if is_url_locator(value):
                break
            if value:
                local.append(value)
    return list(dict.fromkeys(local))


def local_sha256(case_dir: Path, target: str) -> str | None:
    try:
        path = case_dir / Path(target).expanduser()
        return sha256_file(path) if path.is_file() else None
    except (OSError, RuntimeError, ValueError):
        return None


def unchecked_case_file(case_dir: Path, locator: str) -> bool:
    """Check only metadata for a literal file below the case, without expanding locators."""
    if not locator or is_url_locator(locator) or locator.startswith("~") or locator.replace("\\", "/").startswith("//"):
        return False
    try:
        path = Path(locator)
        if path.is_absolute():
            path = path.relative_to(case_dir)  # Lexical only. Do not resolve external paths.
        if path.anchor or not path.parts or ".." in path.parts:
            return False
        if os.name == "nt":
            reserved = getattr(os.path, "isreserved", lambda part: Path(part).is_reserved())
            if any(":" in p or p.endswith((" ", ".")) or reserved(p) for p in path.parts):
                return False
        # Starting at the case keeps even the first lookup below an unchecked directory safe.
        with checked_directory(case_dir, case_roots=(case_dir,)) as (parent, fd), ExitStack() as stack:
            for part in path.parts[:-1]:
                if fd is not None:
                    fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                    stack.callback(os.close, fd)
                else:
                    parent = parent / part
                    info = parent.lstat()
                    if is_link_stat(info) or not stat.S_ISDIR(info.st_mode):
                        return False
            info = os.stat(path.name, dir_fd=fd, follow_symlinks=False) if fd is not None else (parent / path.name).lstat()
            return not is_link_stat(info) and stat.S_ISREG(info.st_mode)
    except (OSError, ValueError):
        return False


def verify_local_files(case_dir: Path, artifacts: list[dict[str, str]],
                       errors: list[str], warnings: list[str]) -> dict[str, object]:
    counts = dict(matched=0, mismatched=0, unavailable=0, unattributed=0, skipped=0,
                  without_local_target=0, without_digest=0)
    unresolved = set()
    for row in artifacts:
        expected = row.get("sha256", "")
        target = checksum_target(row)
        listed = listed_local_files(row)
        if not listed and (not target or is_url_locator(target)):
            counts["without_local_target"] += 1
            counts["skipped"] += 1
            continue
        label = f"{row.get('artifact_id') or '<без ID>'} ({target})"
        if not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
            if expected:
                warnings.append(f"{label}: некорректный SHA-256 в реестре")
            counts["without_digest"] += 1
            counts["skipped"] += 1
            if not any(unchecked_case_file(case_dir, name) for name in (target, *listed)):
                unresolved.add(row.get("artifact_id") or "<без ID>")
            continue
        actual = local_sha256(case_dir, target) if target and not is_url_locator(target) else None
        if actual is not None:
            # An existing literal filename, including a semicolon, takes precedence.
            listed = []
        if len(listed) == 1:
            # "path; link" in one column: the single local entry is the hash referent.
            target, listed = listed[0], []
            label = f"{row.get('artifact_id') or '<без ID>'} ({target})"
            actual = local_sha256(case_dir, target)
        if listed:
            # One column may list a file, its crops and a link: accept the file the digest matches.
            digests = {name: local_sha256(case_dir, name) for name in listed}
            found = [name for name, digest in digests.items() if digest is not None]
            if any(digests[name] == expected.lower() for name in found):
                counts["matched"] += 1
            elif found:
                warnings.append(
                    f"{row.get('artifact_id') or '<без ID>'}: ни один из перечисленных локальных файлов "
                    f"({len(found)} из {len(listed)} найдено) не совпал с SHA-256 реестра; "
                    "укажите, к какому файлу относится сумма"
                )
                counts["unattributed"] += 1
            else:
                warnings.append(f"{label}: файл недоступен для проверки SHA-256")
                counts["unavailable"] += 1
            continue
        if actual is None:
            warnings.append(f"{label}: файл недоступен для проверки SHA-256")
            counts["unavailable"] += 1
            continue
        if actual != expected.lower():
            errors.append(f"{label}: SHA-256 файла отличается от записанного в реестре")
            counts["mismatched"] += 1
        else:
            counts["matched"] += 1
    return dict(counts, unresolved_without_digest=sorted(unresolved))


DEFAULT_REPORTS = ("final-report.md", "report.html")
DEFAULT_SEARCH_LOGS = ("search-log.csv",)
REPORT_KINDS = {".md": "markdown", ".markdown": "markdown", ".html": "html", ".htm": "html"}


def case_relative(case_dir: Path, value: str) -> Path:
    """Path inside the case, relative to it; refuse paths that leave the case."""
    path = Path(value).expanduser()
    if path.is_absolute():
        for candidate in (os.path.abspath(path), os.path.realpath(path)):
            try:
                path = Path(candidate).relative_to(case_dir)
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"{value}: путь вне папки дела")
    parts = Path(os.path.normpath(path)).parts
    if not parts or parts[0] in (os.curdir, os.pardir) or os.path.isabs(os.path.normpath(path)):
        raise ValueError(f"{value}: путь вне папки дела")
    return Path(*parts)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Проверяет целостность реестров и минимальные условия кроссподтверждения."
    )
    parser.add_argument("--case-dir", required=True, help="Директория дела")
    parser.add_argument("--json", action="store_true", help="Вывести JSON")
    parser.add_argument("--verify-local-files", action="store_true",
                        help="Сверить сохранённые локальные файлы с SHA-256 реестра")
    parser.add_argument("--report", action="append", metavar="PATH",
                        help="Отчёт (.md или .html): путь от папки дела или абсолютный, в том числе вне дела; "
                             "можно повторять. "
                             "По умолчанию final-report.md и report.html, если они есть; "
                             "указанный явно, но отсутствующий файл — ошибка")
    parser.add_argument("--search-log", action="append", metavar="PATH",
                        help="Часть журнала поиска относительно папки дела; можно повторять. "
                             "По умолчанию search-log.csv, если он есть; ID поисков должны быть "
                             "уникальны во всех выбранных частях")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Возвращать ненулевой код также при предупреждениях",
    )
    group = parser.add_argument_group("Хронология")
    group.add_argument("--check-chronology", action="store_true",
                       help="Сопоставить даты жизни и явно биологические связи parent-of")
    thresholds = {
        "min_parent_age": "Минимальный возраст родителя в полных годах",
        "max_parent_age": "Максимальный возраст родителя в полных годах",
        "max_lifespan": "Верхняя граница продолжительности жизни в полных годах",
        "max_posthumous_days": "Порог проверки числа дней от смерти родителя до рождения ребёнка",
    }
    defaults = Limits()
    for key, label in thresholds.items():
        group.add_argument("--" + key.replace("_", "-"), type=int, metavar="N",
                           help=f"{label} (по умолчанию {getattr(defaults, key)})")
    args = parser.parse_args()
    overrides = {key: getattr(args, key) for key in thresholds if getattr(args, key) is not None}
    if overrides and not args.check_chronology:
        parser.error("для изменения порогов нужен --check-chronology")
    args.limits = Limits(**overrides)
    if any(value < 0 for value in overrides.values()) or args.limits.min_parent_age > args.limits.max_parent_age:
        parser.error("пороги должны быть неотрицательными, минимальный возраст не может превышать максимальный")
    return args


def main() -> int:
    args = parse_args()
    case_dir = Path(args.case_dir).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not case_dir.is_dir():
        print(f"Ошибка: директория дела не найдена: {case_dir}", file=sys.stderr)
        return 2

    data: dict[str, list[dict[str, str]]] = {}
    for filename, required in REQUIRED_FILES.items():
        path = case_dir / filename
        if not path.is_file():
            errors.append(f"Отсутствует обязательный файл: {filename}")
            data[filename] = []
            continue
        rows, file_errors = read_csv(path, required)
        errors.extend(file_errors)
        data[filename] = rows

    artifacts = data["artifact-register.csv"]
    claims = data["claims-register.csv"]
    relationships = data["relationship-register.csv"]
    persons = data["person-register.csv"]

    for rows, field, label in [
        (artifacts, "artifact_id", "артефакта"),
        (claims, "claim_id", "утверждения"),
        (relationships, "relationship_id", "связи"),
        (persons, "person_id", "лица"),
    ]:
        duplicates = duplicate_ids(rows, field)
        if duplicates:
            errors.append(f"Дублирующиеся ID {label}: {', '.join(duplicates)}")
        for index, row in enumerate(rows, start=2):
            if not row.get(field, ""):
                warnings.append(f"{field}: пустой ID в строке {index}")

    artifact_by_id = {row["artifact_id"]: row for row in artifacts if row.get("artifact_id")}
    claim_by_id = {row["claim_id"]: row for row in claims if row.get("claim_id")}
    person_ids = {row["person_id"] for row in persons if row.get("person_id")}

    for row in persons:
        for artifact_id in split_ids(row.get("source_artifact_ids", "")):
            if artifact_id not in artifact_by_id:
                warnings.append(
                    f"{row.get('person_id') or '<без ID>'}: в source_artifact_ids указан {artifact_id}, "
                    "которого нет в реестре артефактов этого дела"
                )

    malformed_artifact_groups: dict[str, set[str]] = {}
    for artifact_id, row in artifact_by_id.items():
        group = row.get("independence_group", "")
        if not group:
            warnings.append(f"{artifact_id}: не указан independence_group")
        elif ";" in group or "," in group:
            malformed_artifact_groups[artifact_id] = {part.casefold() for part in split_ids(group)}
            errors.append(
                f"{artifact_id}: independence_group должен содержать одну группу; "
                "разделите сводку разных исходных записей на артефакты"
            )
        for person_id in split_ids(row.get("person_ids", "")):
            if person_id not in person_ids:
                errors.append(f"{artifact_id}: неизвестный person_id {person_id}")
        for claim_id in split_ids(row.get("related_claim_ids", "")):
            if claim_id not in claim_by_id:
                errors.append(f"{artifact_id}: неизвестный related claim_id {claim_id}")

    # Артефакты, на которые опирается хотя бы одно утверждение или связь, в любой роли.
    evidence_artifact_ids: set[str] = set()

    for claim_id, row in claim_by_id.items():
        status = row.get("status", "")
        if status not in VALID_CLAIM_STATUSES:
            warnings.append(f"{claim_id}: неизвестный статус {status!r}")
        confidence = row.get("confidence", "")
        if confidence not in VALID_CONFIDENCE:
            warnings.append(f"{claim_id}: confidence {confidence!r} вне шкалы low/moderate/high")
        for person_id in split_ids(row.get("subject_person_ids", "")):
            if person_id not in person_ids:
                errors.append(f"{claim_id}: неизвестный subject_person_id {person_id}")
        referenced = split_ids(row.get("artifact_ids", ""))
        contradictory = split_ids(row.get("contradicting_artifact_ids", ""))
        for artifact_id in referenced + contradictory:
            if artifact_id not in artifact_by_id:
                errors.append(f"{claim_id}: неизвестный artifact_id {artifact_id}")
        evidence_artifact_ids.update(referenced + contradictory)

        groups = artifact_groups(referenced, artifact_by_id)
        for group in unbacked_declared_groups(
            row.get("supporting_independence_groups", ""), groups, referenced, malformed_artifact_groups
        ):
            errors.append(
                f"{claim_id}: independence_group {group} заявлен, но ни один из artifact_ids к нему не относится"
            )

        if status in CORROBORATED and len(groups) < 2:
            warnings.append(
                f"{claim_id}: статус {status}, но найдено независимых групп: {len(groups)}"
            )
        if status in CORROBORATED and not row.get("rationale"):
            warnings.append(f"{claim_id}: для {status} отсутствует rationale")
        if status in CORROBORATED and contradictory:
            warnings.append(
                f"{claim_id}: статус {status}, но указаны противоречащие артефакты; "
                "проверьте и объясните, разрешён ли существенный конфликт"
            )
        # Разные группы могут подтверждать разные части утверждения, а не две полные цепочки.
        if status == "single-source" and len(groups) > 1 and not row.get("rationale", "").strip():
            warnings.append(
                f"{claim_id}: несколько групп источников, но не обоснован статус single-source"
            )
        if status == "strongly-corroborated" and not has_direct_record(referenced, artifact_by_id):
            warnings.append(
                f"{claim_id}: strongly-corroborated без единой прямой записи "
                "с указанным происхождением и локатором оригинала, образа или официальной выписки"
            )

    for row in relationships:
        relation_id = row.get("relationship_id", "<без ID>")
        status = row.get("status", "")
        if status not in VALID_CLAIM_STATUSES:
            warnings.append(f"{relation_id}: неизвестный статус {status!r}")
        confidence = row.get("confidence", "")
        if confidence not in VALID_CONFIDENCE:
            warnings.append(f"{relation_id}: confidence {confidence!r} вне шкалы low/moderate/high")
        # В старых реестрах колонки может не быть: тогда сообщать о каждой строке незачем.
        if "relationship_type" in row:
            type_warning = relationship_type_warning(row["relationship_type"])
            if type_warning:
                warnings.append(f"{relation_id}: {type_warning}")
        for person_field in ("person_a_id", "person_b_id"):
            person_id = row.get(person_field, "")
            if person_id and person_id not in person_ids:
                errors.append(f"{relation_id}: неизвестный {person_field} {person_id}")
        for claim_id in split_ids(row.get("claim_ids", "")):
            if claim_id not in claim_by_id:
                errors.append(f"{relation_id}: неизвестный claim_id {claim_id}")
        artifact_refs = split_ids(row.get("supporting_artifact_ids", "")) + split_ids(
            row.get("contradicting_artifact_ids", "")
        )
        for artifact_id in artifact_refs:
            if artifact_id not in artifact_by_id:
                errors.append(f"{relation_id}: неизвестный artifact_id {artifact_id}")
        evidence_artifact_ids.update(artifact_refs)
        # Группа засчитывается, только если за ней стоит артефакт: прямой или через claim_ids.
        backing_ids = split_ids(row.get("supporting_artifact_ids", ""))
        contradictory = set(split_ids(row.get("contradicting_artifact_ids", "")))
        for claim_id in split_ids(row.get("claim_ids", "")):
            if claim_id in claim_by_id:
                backing_ids += split_ids(claim_by_id[claim_id].get("artifact_ids", ""))
                contradictory.update(split_ids(claim_by_id[claim_id].get("contradicting_artifact_ids", "")))
        groups = artifact_groups(backing_ids, artifact_by_id)
        for group in unbacked_declared_groups(
            row.get("independence_groups", ""), groups, backing_ids, malformed_artifact_groups
        ):
            errors.append(
                f"{relation_id}: independence_group {group} заявлен, но ни один из артефактов связи к нему не относится"
            )
        if status in CORROBORATED:
            if len(groups) < 2:
                warnings.append(
                    f"{relation_id}: статус {row.get('status')}, но указано независимых групп: {len(groups)}"
                )
            if not row.get("rationale"):
                warnings.append(f"{relation_id}: отсутствует rationale")
            if contradictory:
                warnings.append(
                    f"{relation_id}: статус {status}, но указаны противоречащие артефакты; "
                    "проверьте и объясните, разрешён ли существенный конфликт"
                )
        if status == "strongly-corroborated" and not has_direct_record(backing_ids, artifact_by_id):
            warnings.append(
                f"{relation_id}: strongly-corroborated без единой прямой записи "
                "с указанным происхождением и локатором оригинала, образа или официальной выписки"
            )

    # Итоговые отчёты: ссылки и статусы должны совпадать с реестрами.
    markers: dict[str, int] = {}
    reports: list[tuple[str, str, str]] = []  # (имя для сообщений, вид, текст)
    selected_reports: set[Path] = set()
    for value in args.report or DEFAULT_REPORTS:
        # Отчёт в деле называется путём от папки дела; явно указанный отчёт может лежать и вне дела.
        try:
            target = case_dir / case_relative(case_dir, value)
            name, roots = target.relative_to(case_dir).as_posix(), (case_dir,)
        except ValueError:
            target = Path(os.path.abspath(case_dir / Path(value).expanduser()))
            name, roots = str(target), ()
        identity = target
        if identity in selected_reports:
            continue
        selected_reports.add(identity)
        kind = REPORT_KINDS.get(target.suffix.casefold())
        if kind is None:
            errors.append(f"{name}: неизвестный вид отчёта, ожидается .md или .html")
            continue
        try:
            with checked_directory(target.parent, case_roots=roots) as (directory, descriptor):
                path = target.name if descriptor is not None else directory / target.name
                text = bounded_report_text(path, MAX_REPORT_BYTES, dir_fd=descriptor)
        except FileNotFoundError:
            text = None
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: не удалось безопасно прочитать отчёт ({type(exc).__name__}): {exc}")
            continue
        if text is None:
            if args.report:
                errors.append(f"{name}: отчёт не найден")
            continue
        reports.append((name, kind, text))
    if reports:
        known_ids: dict[str, set[str]] = {
            prefix: set() for prefix in ("A-", "C-", "R-", "P-")
        }
        for rows, field in [
            (artifacts, "artifact_id"),
            (claims, "claim_id"),
            (relationships, "relationship_id"),
            (persons, "person_id"),
        ]:
            for row in rows:
                if row.get(field, "") and id_prefix(row[field]) != row[field]:
                    known_ids.setdefault(id_prefix(row[field]), set()).add(row[field])
        statuses = {claim_id: row.get("status", "").casefold() for claim_id, row in claim_by_id.items()}
        statuses.update(
            (row["relationship_id"], row.get("status", "").casefold())
            for row in relationships
            if row.get("relationship_id")
        )
        confidences = {claim_id: row.get("confidence", "").casefold() for claim_id, row in claim_by_id.items()}
        confidences.update(
            (row["relationship_id"], row.get("confidence", "").casefold())
            for row in relationships
            if row.get("relationship_id")
        )
        # Маркеры берутся из Markdown-отчётов, а при их отсутствии — из HTML.
        markdown_markers: Counter = Counter()
        html_markers_total: Counter = Counter()
        for name, kind, text in reports:
            if kind == "markdown":
                report_errors, report_markers = audit_report(text, known_ids, statuses, name)
                errors.extend(report_errors)
                warnings.extend(audit_inline_statuses(text, statuses, confidences, name))
                markdown_markers.update(report_markers)
                continue
            # HTML is read as local text only; no script, URL or stylesheet execution.
            try:
                parsed = ReportHTMLReader(text)
            except (OSError, UnicodeError, ValueError) as exc:
                warnings.append(f"{name}: не удалось прочитать текст ({type(exc).__name__}); "
                                "сверьте отчёт средствами агента")
                continue
            html_text = parsed.text()
            html_errors, html_markers = audit_report(html_text, known_ids, statuses, name, check_markdown=False)
            errors.extend(html_errors)
            warnings.extend(audit_inline_statuses(html_text, statuses, confidences, name))
            warnings.extend(audit_html_tables(parsed.rows, statuses, confidences, name))
            html_markers_total.update(html_markers)
        if any(kind == "markdown" for _, kind, _ in reports):
            markers = dict(markdown_markers)
        elif any(kind == "html" for _, kind, _ in reports):
            markers = dict(html_markers_total)

    # Журнал поисков необязателен; находка без артефакта — предупреждение.
    search_rows: list[dict[str, str]] = []
    artifacts_without_search_rows: list[str] | None = None
    finds_not_used: list[str] | None = None
    search_errors: list[str] = []
    search_warnings: list[str] = []
    search_id_parts: dict[str, list[str]] = {}
    selected_logs: set[Path] = set()
    for value in args.search_log or DEFAULT_SEARCH_LOGS:
        try:
            relative = case_relative(case_dir, value)
        except ValueError as exc:
            search_errors.append(f"--search-log {exc}")
            continue
        name = relative.as_posix()
        path = case_dir / relative
        try:
            identity = path.resolve(strict=True)
            identity.relative_to(case_dir)
            if not identity.is_file():
                search_errors.append(f"{name}: журнал поиска не является обычным файлом")
                continue
        except FileNotFoundError:
            if args.search_log or path.is_symlink():
                search_errors.append(f"{name}: журнал поиска не найден")
            continue
        except (OSError, RuntimeError) as exc:
            search_errors.append(f"{name}: ошибка чтения: {exc}")
            continue
        except ValueError:
            search_errors.append(f"{name}: журнал поиска ведёт за пределы папки дела")
            continue
        if identity in selected_logs:
            continue
        selected_logs.add(identity)
        part_rows, part_errors = read_csv(path, {"search_id", "result_status", "artifact_ids"}, name)
        # Preserve row-level warnings, but a failed read cannot establish an empty log.
        if part_rows:
            search_warnings.extend(part_errors)
        else:
            search_errors.extend(part_errors)
        for row in part_rows:
            if row.get("search_id"):
                search_id_parts.setdefault(row["search_id"], []).append(name)
        search_rows.extend(part_rows)
    errors.extend(search_errors)
    warnings.extend(search_warnings)
    for search_id, parts in sorted(search_id_parts.items()):
        if len(parts) > 1:
            errors.append(f"Дублирующийся ID поиска {search_id}: " + ", ".join(sorted(set(parts))))
    if selected_logs:
        searched_artifact_ids: set[str] = set()
        found_artifact_ids: set[str] = set()
        for row in search_rows:
            for person_id in split_ids(row.get("target_person_ids", "")):
                if person_id not in person_ids:
                    warnings.append(
                        f"{row.get('search_id') or '<без ID>'}: в target_person_ids указан {person_id}, "
                        "которого нет в реестре лиц этого дела"
                    )
            artifact_ids = split_ids(row.get("artifact_ids", ""))
            searched_artifact_ids.update(artifact_ids)
            outcome = row.get("result_status", "").strip().casefold()
            if outcome and outcome not in {"found", "partial", "blocked", "not-found", "no_results"}:
                warnings.append(f"{row.get('search_id') or '<без ID>'}: неизвестный result_status")
            if outcome == "found":
                found_artifact_ids.update(artifact_ids)
            for artifact_id in artifact_ids:
                if artifact_id not in artifact_by_id:
                    warnings.append(
                        f"{row.get('search_id') or '<без ID>'}: неизвестный artifact_id {artifact_id} в журнале поиска"
                    )
            if outcome == "found" and not row.get("artifact_ids", "").strip():
                warnings.append(
                    f"{row.get('search_id') or '<без ID>'}: result_status=found, но artifact_ids пуст — "
                    "находка не зарегистрирована как артефакт"
                )
        if not search_errors and not search_warnings:
            artifacts_without_search_rows = sorted(artifact_by_id.keys() - searched_artifact_ids)
            # Находка, которая называет лиц дела, но ни на что не опирается: её ещё не разобрали.
            finds_not_used = sorted(
                artifact_id
                for artifact_id in found_artifact_ids - evidence_artifact_ids
                if split_ids(artifact_by_id.get(artifact_id, {}).get("person_ids", ""))
            )

    # Сводка готовности: что ещё не снято. Не ошибки — для решения, выдавать ли отчёт.
    summary = {
        "claims_by_status": dict(Counter(row.get("status", "") or "пусто" for row in claims)),
        "relationships_by_status": dict(
            Counter(row.get("status", "") or "пусто" for row in relationships)
        ),
        "report_markers": markers,
    }
    if artifacts_without_search_rows is not None:
        summary["artifacts_without_search_rows"] = artifacts_without_search_rows
    if finds_not_used is not None:
        summary["finds_not_used_in_claims"] = finds_not_used

    if args.check_chronology:
        summary["chronology"] = chronology(persons, relationships, args.limits, errors, warnings)

    if args.verify_local_files:
        summary["local_files"] = verify_local_files(case_dir, artifacts, errors, warnings)

    result = {
        "case_dir": str(case_dir),
        "counts": {
            "persons": len(persons),
            "artifacts": len(artifacts),
            "claims": len(claims),
            "relationships": len(relationships),
            "searches": len(search_rows),
        },
        "summary": summary,
        "errors": errors,
        "warnings": warnings,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Проверено дело: {case_dir}")
        print(
            "Записей: "
            f"лица={len(persons)}, артефакты={len(artifacts)}, "
            f"утверждения={len(claims)}, связи={len(relationships)}, поиски={len(search_rows)}"
        )
        open_statuses = ("hypothesis", "single-source", "unresolved", "contradicted", "пусто")
        print("\nСВОДКА:")
        for label, key in [("утверждения", "claims_by_status"), ("связи", "relationships_by_status")]:
            counts = summary[key]
            line = ", ".join(f"{status}={counts[status]}" for status in sorted(counts))
            pending = sum(counts.get(status, 0) for status in open_statuses)
            print(f"- {label}: {line or 'нет'}; без кроссподтверждения: {pending}")
        if args.check_chronology:
            stats = summary["chronology"]
            print(f"- хронология: биологических связей={stats['biological_links']}, "
                  f"связей с родителями без проверки (не biological)={stats['unchecked_parent_links']}, "
                  f"не разобрано непустых дат={stats['skipped_estimates']}")
            forms = stats.get("unparsed_date_forms") or {}
            if forms:
                print("- даты, которые проверка не читает (вид записи, цифры заменены на 9): "
                      + ", ".join(f"{form} — {count}" for form, count in forms.items()))
        if args.verify_local_files:
            counts = summary["local_files"]
            print(f"- локальные файлы: совпало={counts['matched']}, расхождений={counts['mismatched']}, "
                  f"недоступно={counts['unavailable']}, без привязки={counts['unattributed']}, "
                  f"пропущено={counts['skipped']} (без локального пути={counts['without_local_target']}, "
                  f"без пригодной суммы={counts['without_digest']})")
            if counts["unresolved_without_digest"]:
                print("- без пригодной суммы и подтверждённого файла в папке дела: "
                      + ", ".join(counts["unresolved_without_digest"]))
        if markers:
            print("- в отчёте: " + ", ".join(f"[{name}]={count}" for name, count in markers.items()))
        if artifacts_without_search_rows:
            print("- артефакты без строки журнала (включая материалы пользователя): "
                  + ", ".join(artifacts_without_search_rows))
        if finds_not_used:
            print("- находки из журнала с лицами дела, на которые не опирается ни одно утверждение "
                  "или связь: " + ", ".join(finds_not_used))
        if errors:
            print("\nОШИБКИ:")
            for item in errors:
                print(f"- {item}")
        if warnings:
            print("\nПРЕДУПРЕЖДЕНИЯ:")
            for item in warnings:
                print(f"- {item}")
        if not errors and not warnings:
            print("Ошибок и предупреждений в проверенных данных не найдено.")

    if errors:
        return 1
    if warnings and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
