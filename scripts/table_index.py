#!/usr/bin/env python3
"""Search a local CSV/XLSX/JSON index and group rows by explicitly selected fields."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import stat
import sys
import tempfile
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

from research_common import configure_utf8_stdio, SourceError, outside_skill

# These bound this in-memory helper, not the coverage of an investigation.
MAX_INPUT_BYTES = 32 * 1024 * 1024
MAX_EXPANDED_BYTES = 128 * 1024 * 1024
MAX_ZIP_MEMBERS = 1024
MAX_ROWS = 100_000
MAX_COLUMNS = 256
MAX_CELLS = 1_000_000
MAX_LOGICAL_TEXT = 16 * 1024 * 1024


def read_payload(path: Path) -> bytes:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("источник должен быть обычным файлом")
    except BaseException:
        os.close(descriptor)
        raise
    with os.fdopen(descriptor, "rb") as source:
        payload = source.read(MAX_INPUT_BYTES + 1)
    if len(payload) > MAX_INPUT_BYTES:
        raise ValueError("файл превышает лимит локального помощника")
    return payload


def check_row_size(rows: int, columns: int, cells: int):
    if rows > MAX_ROWS or columns > MAX_COLUMNS or cells > MAX_CELLS:
        raise ValueError("таблица превышает лимит строк, столбцов или ячеек")


def check_text_size(characters: int):
    if characters > MAX_LOGICAL_TEXT:
        raise ValueError("таблица превышает лимит логического текста")


def check_package(payload: bytes):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        members = archive.infolist()
        if (len(members) > MAX_ZIP_MEMBERS
                or sum(item.file_size for item in members) > MAX_EXPANDED_BYTES
                or len({item.filename for item in members}) != len(members)):
            raise ValueError("XLSX превышает лимит распаковки или содержит повторные части")
        if any(item.flag_bits & 1 for item in members):
            raise ValueError("зашифрованный XLSX не поддерживается")


class XlsxContext(NamedTuple):
    sheet_state: str
    date_system: str
    hidden_rows: set[int]


def check_worksheet_order(payload: bytes, part: str) -> set[int]:
    # openpyxl's streaming reader assumes ordered rows/cells and can silently
    # discard repeated or descending references. Reject those before results.
    from defusedxml.ElementTree import iterparse
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

    hidden_rows = set()
    row_number = 0
    column_number = 0
    with zipfile.ZipFile(io.BytesIO(payload)) as archive, archive.open(part) as source:
        for event, element in iterparse(source, events=("start", "end")):
            tag = element.tag.rsplit("}", 1)[-1]
            if event == "start" and tag == "row":
                number = int(element.get("r", row_number + 1))
                if number <= row_number:
                    raise ValueError("некорректный порядок строк XLSX")
                check_row_size(number, 0, 0)
                row_number, column_number = number, 0
                # Read-only openpyxl yields values but omits row dimensions.
                if element.get("hidden", "").strip() in ("1", "true"):
                    hidden_rows.add(number)
            elif event == "start" and tag == "c":
                reference = element.get("r")
                if reference:
                    letters, number = coordinate_from_string(reference)
                    column = column_index_from_string(letters)
                else:
                    column, number = column_number + 1, row_number
                if number != row_number or column <= column_number:
                    raise ValueError("некорректный порядок или адрес ячеек XLSX")
                check_row_size(number, column, 0)
                column_number = column
            if event == "end":
                element.clear()
    return hidden_rows


def normalize(value: str) -> str:
    # Indexes often write е for ё, so treat them alike, as build_register_db.py and gwar.py do.
    return " ".join(unicodedata.normalize("NFKC", value).casefold().replace("ё", "е").split())


def drop_trailing_empty(values: list[str]) -> list[str]:
    # A trailing comma or formatted-but-empty XLSX cells are not columns.
    end = len(values)
    while end and not str(values[end - 1]).strip():
        end -= 1
    return values[:end]


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"повторяющийся ключ JSON: {key!r}")
        result[key] = value
    return result


def read_json_table(payload: bytes, records_key: str | None):
    data = json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique_json_object)
    if records_key is not None:
        if not isinstance(data, dict) or records_key not in data:
            raise ValueError(f"нет массива JSON: {records_key!r}")
        data = data[records_key]
    if not isinstance(data, list):
        raise ValueError("JSON должен быть массивом записей; для объекта укажите --records-key")
    if len(data) > MAX_ROWS:
        raise ValueError("JSON превышает лимит записей")
    header, seen, text_size = [], set(), 0
    for index, row in enumerate(data):
        if not isinstance(row, dict):
            raise ValueError(f"запись JSON {index}: ожидался объект")
        for key, value in row.items():
            if not key.strip():
                raise ValueError(f"запись JSON {index}: пустой ключ")
            if key != key.strip():
                raise ValueError(f"запись JSON {index}: пробелы по краям ключа {key!r}")
            if isinstance(value, (dict, list)):
                raise ValueError(f"запись JSON {index}, поле {key!r}: поддерживаются только скалярные значения")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"запись JSON {index}, поле {key!r}: недопустимое число")
            try:
                key.encode("utf-8")
                if isinstance(value, str):
                    value.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError(f"запись JSON {index}: непарный символ Unicode") from exc
            if key not in seen:
                seen.add(key)
                header.append(key)
                if len(header) > MAX_COLUMNS:
                    raise ValueError("JSON превышает лимит столбцов")
            text_size += len(str(value)) if value is not None else 0
            if text_size > MAX_LOGICAL_TEXT:
                raise ValueError("JSON превышает лимит текста")
    if not header:
        raise ValueError("пустой JSON или записи без полей")
    if len(data) * len(header) > MAX_CELLS:
        raise ValueError("JSON превышает лимит ячеек")
    # A sparse input still expands every header into each output row.
    text_size += len(data) * sum(len(key) for key in header)
    if text_size > MAX_LOGICAL_TEXT:
        raise ValueError("JSON превышает лимит текста")
    rows = [(i + 1, ["" if row.get(key) is None else str(row[key]) for key in header])
            for i, row in enumerate(data)]
    return header, rows, None


def read_table(path: Path, payload: bytes, sheet: str | None, records_key: str | None = None):
    """Keep the original (header, rows, sheet) interface for direct callers."""
    return _read_table_with_context(path, payload, sheet, records_key)[:3]


def _read_table_with_context(path: Path, payload: bytes, sheet: str | None, records_key: str | None):
    suffix = path.suffix.lower()
    if suffix != ".json" and records_key is not None:
        raise ValueError("--records-key применяется только к JSON")
    if suffix == ".json":
        if sheet is not None:
            raise ValueError("--sheet применяется только к XLSX")
        return (*read_json_table(payload, records_key), None)
    if suffix == ".csv":
        if sheet is not None:
            raise ValueError("--sheet применяется только к XLSX")
        with io.StringIO(payload.decode("utf-8-sig"), newline="") as source:
            reader = csv.reader(source, strict=True)
            header = next(reader, None)
            if header is None:
                raise ValueError("пустой CSV")
            result = []
            cells = len(header)
            check_row_size(1, len(header), cells)
            header_text = sum(len(value) for value in header)
            text_size = header_text
            check_text_size(text_size)
            while True:
                start = reader.line_num + 1
                try:
                    row = next(reader)
                except StopIteration:
                    break
                cells += max(len(header), len(row))
                check_row_size(len(result) + 2, len(row), cells)
                text_size += header_text + sum(len(value) for value in row)
                check_text_size(text_size)
                result.append((start, row))
        return header, result, None, None
    if suffix != ".xlsx":
        raise ValueError("поддерживаются CSV, XLSX и JSON")
    check_package(payload)
    try:
        import openpyxl
        from defusedxml.common import DefusedXmlException
        from openpyxl.utils.exceptions import InvalidFileException, CellCoordinatesException
    except ImportError as exc:
        raise ValueError("для XLSX нужны openpyxl и defusedxml; CSV доступен без них") from exc
    if not openpyxl.DEFUSEDXML:
        raise ValueError("для XLSX требуется включённая защита defusedxml")
    book = None
    try:
        book = openpyxl.load_workbook(io.BytesIO(payload), read_only=True,
                                      data_only=False, keep_links=False, keep_vba=False)
        if sheet is None and len(book.sheetnames) != 1:
            raise ValueError("укажите --sheet: в книге несколько листов")
        name = sheet if sheet is not None else book.sheetnames[0]
        if name not in book.sheetnames:
            raise ValueError(f"лист {name!r} не найден")
        if not hasattr(book[name], "iter_rows"):
            raise ValueError("выберите лист таблицы, а не диаграммы")
        part = getattr(book[name], "_worksheet_path", None)
        if not isinstance(part, str):
            raise ValueError("неподдерживаемый потоковый лист XLSX")
        hidden_rows = check_worksheet_order(payload, part)
        context = XlsxContext(book[name].sheet_state, "1904" if book.epoch.year == 1904 else "1900", hidden_rows)
        # Do not trust a producer's dimensions: they can hide cells or invent
        # millions of empty rows. Bound the actual stream, preserving row gaps.
        book[name].reset_dimensions()
        rows = book[name].iter_rows()
        header_row = next(rows, None)
        if header_row is None:
            raise ValueError("пустой лист")
        check_row_size(1, len(header_row), len(header_row))
        if any(cell.data_type == "f" for cell in header_row):
            raise ValueError("формула в строке 1: сохраните копию со значениями")
        header_text = sum(len(str(cell.value)) for cell in header_row if cell.value is not None)
        text_size = header_text
        check_text_size(text_size)
        header = [str(cell.value).strip() if cell.value is not None else "" for cell in header_row]
        result = []
        cells = len(header)
        for number, row in enumerate(rows, start=2):
            cells += max(len(header), len(row))
            check_row_size(number, len(row), cells)
            # Count every decoded occurrence, including shared strings, and
            # the header keys repeated in each eventual row dictionary.
            text_size += header_text + sum(len(str(cell.value)) for cell in row if cell.value is not None)
            check_text_size(text_size)
            if any(cell.data_type == "f" for cell in row):
                raise ValueError(f"формула в строке {number}: сохраните копию со значениями")
            result.append((number, ["" if cell.value is None else str(cell.value) for cell in row]))
        return header, result, name, context
    except (ET.ParseError, SyntaxError, DefusedXmlException, InvalidFileException, CellCoordinatesException,
            KeyError, TypeError, IndexError, OverflowError, NotImplementedError) as exc:
        raise ValueError("некорректный или неподдерживаемый XLSX") from exc
    finally:
        if book is not None:
            book.close()


def analyze(path: Path, sheet: str | None, name_columns: list[str], variants: list[str], group_columns: list[str], contains: bool = False, records_key: str | None = None):
    is_json = path.suffix.lower() == ".json"
    payload = read_payload(path)
    header, source_rows, sheet, xlsx = _read_table_with_context(path, payload, sheet, records_key)
    header = [name.strip() for name in drop_trailing_empty(header)]
    if any(not name for name in header) or len(set(header)) != len(header):
        raise ValueError("заголовки должны быть непустыми и уникальными")
    columns = name_columns + group_columns
    if len(set(name_columns)) != len(name_columns) or len(set(group_columns)) != len(group_columns):
        raise ValueError("столбец повторяется")
    missing = [name for name in columns if name not in header]
    if missing:
        raise ValueError("нет столбцов: " + ", ".join(missing))
    terms = list(dict.fromkeys(normalize(v) for v in variants))
    if not terms or "" in terms:
        raise ValueError("укажите непустые варианты поиска")
    rows = []
    examined = 0
    hidden_examined = 0
    empty_search_fields = {column: 0 for column in name_columns}
    for number, values in source_rows:
        if not is_json:
            values = drop_trailing_empty(values)
            if not values:
                continue
        examined += 1
        row_hidden = xlsx is not None and number in xlsx.hidden_rows
        hidden_examined += int(row_hidden)
        if len(values) > len(header):
            raise ValueError(f"строка {number}: полей больше, чем заголовков")
        values += [""] * (len(header) - len(values))
        data = dict(zip(header, values))
        search_values = {column: normalize(data[column]) for column in empty_search_fields}
        for column, value in search_values.items():
            if not value:
                empty_search_fields[column] += 1
        found = []
        matched_columns = set()
        for term in terms:
            matches = [column for column, value in search_values.items()
                       if (term in value if contains else term == value)]
            if matches:
                found.append(term)
                matched_columns.update(matches)
        if not found and not group_columns:
            continue
        key = tuple(normalize(data[column]) for column in group_columns)
        entry = {"row": number, "values": data, "matched_variants": found,
                 "matched_columns": [column for column in search_values if column in matched_columns], "key": key}
        if xlsx:
            entry["row_hidden"] = row_hidden
        if is_json:
            entry["record_index"] = number - 1
        rows.append(entry)
    buckets = defaultdict(list)
    ungrouped = []
    for row in rows:
        key = row.pop("key")
        if group_columns and all(key):
            buckets[key].append(row)
        elif row["matched_variants"]:
            ungrouped.append(row)
    groups = [{"key": dict(zip(group_columns, key)), "rows": entries}
              for key, entries in buckets.items() if any(r["matched_variants"] for r in entries)]
    result = {
        "source": {"file": str(path), "sha256": hashlib.sha256(payload).hexdigest(), "sheet": sheet},
        "search": {"columns": name_columns, "variants": variants, "mode": "contains" if contains else "exact", "group_by": group_columns},
        "rows_examined": examined, "groups": groups, "ungrouped_matches": ungrouped,
        "notice": "Группы — совпадения полей, а не установленные личности или родство. Проверьте исходные записи и охват.",
    }
    if xlsx:
        result["source"]["sheet_state"] = xlsx.sheet_state
        result["source"]["date_system"] = xlsx.date_system
        result["hidden_rows_examined"] = hidden_examined
    if is_json:
        result["source"]["records_key"] = records_key
        result["empty_search_fields"] = empty_search_fields
    return result


def write_new_result(path: Path, encoded: bytes):
    # Reuse the case-output boundary, but not the replacing writer: results
    # must never replace an existing source, output or dangling symlink.
    outside_skill(path)
    destination = path.expanduser().absolute()
    destination = destination.parent.resolve() / destination.name
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".table-", delete=False) as pending:
            temporary = Path(pending.name)
            pending.write(encoded)
            pending.flush()
            os.fsync(pending.fileno())
        os.link(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--sheet", help="имя листа XLSX")
    parser.add_argument("--records-key", help="ключ массива записей в объекте JSON; для корневого массива не нужен")
    parser.add_argument("--name-column", action="append", required=True, help="столбец поиска; можно повторить")
    parser.add_argument("--variant", action="append", required=True, help="вариант написания; можно повторить")
    parser.add_argument("--group-by", action="append", default=[], help="поле группировки; можно повторить")
    parser.add_argument("--contains", action="store_true", help="искать подстроку вместо полного совпадения поля")
    parser.add_argument("--out", type=Path, help="новый JSON-файл; существующие файлы не перезаписываются")
    args = parser.parse_args(argv)
    try:
        result = analyze(args.file, args.sheet, args.name_column, args.variant, args.group_by, args.contains, args.records_key)
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            write_new_result(args.out, encoded.encode("utf-8"))
        else:
            print(encoded, end="")
    except (OSError, ValueError, SourceError, csv.Error, zipfile.BadZipFile, RecursionError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
