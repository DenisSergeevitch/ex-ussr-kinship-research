import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import table_index

try:
    import openpyxl
    import defusedxml
except ImportError:
    openpyxl = None


def make_symlink(test, link, target):
    # В Windows без прав разработчика символические ссылки недоступны.
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError) as exc:
        if os.name != "nt":
            raise
        test.skipTest(f"символические ссылки недоступны: {exc}")


class TableIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "index.csv"

    def write_csv(self, rows):
        with self.path.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(rows)

    def test_yo_and_ye_match_in_search_and_grouping(self):
        self.write_csv([["Фамилия", "Отец"], ["Семёнов", "Пётр"], ["СЕМЕНОВ", "Петр"],
                        ["Семе\u0308нов", "Иван"], ["Семин", "Петр"]])
        for variant in ("Семенов", "Семёнов"):
            with self.subTest(variant=variant):
                result = table_index.analyze(self.path, None, ["Фамилия"], [variant], [])
                self.assertEqual([hit["row"] for hit in result["ungrouped_matches"]], [2, 3, 4])
                self.assertEqual(result["ungrouped_matches"][0]["values"]["Фамилия"], "Семёнов")
        result = table_index.analyze(self.path, None, ["Фамилия"], ["Семенов"], ["Отец"])
        self.assertEqual([[hit["row"] for hit in group["rows"]] for group in result["groups"]], [[2, 3, 5], [4]])

    def test_json_parent_role_locator_and_missing_fields(self):
        path = self.path.with_suffix(".json")
        data = {"meta": {"scope": "partial"}, "records": [
            {"name": "Mara", "father": "Petro  Yarem", "mother": "Olena", "ark": "example/1"},
            {"name": "Petro Yarem", "father": "", "mother": None, "ark": "example/2"},
            {"name": "Another", "mother": "Olena", "ark": "example/3"},
            {},
        ]}
        path.write_text(json.dumps(data), encoding="utf-8")
        result = table_index.analyze(path, None, ["name", "father", "mother"],
                                     ["petro yarem"], [], False, "records")
        hits = result["ungrouped_matches"]
        self.assertEqual(result["rows_examined"], 4)
        self.assertEqual(result["source"]["records_key"], "records")
        self.assertEqual(result["source"]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual([(h["record_index"], h["matched_columns"]) for h in hits],
                         [(0, ["father"]), (1, ["name"])])
        self.assertEqual(hits[0]["values"]["ark"], "example/1")
        self.assertEqual(result["empty_search_fields"], {"name": 1, "father": 3, "mother": 2})
        self.assertIn("не установленные личности или родство", result["notice"])

    def test_json_search_later_columns_and_grouping(self):
        path = self.path.with_suffix(".json")
        data = [{"name": "Pavel", "father": "Ivan", "house": "A"},
                {"name": "Kateryna", "mother": "Marya", "father": "Ivan", "house": "A"},
                {"name": "Other", "father": "Ivan", "house": "B"}]
        path.write_text(json.dumps(data), encoding="utf-8")
        result = table_index.analyze(path, None, ["mother"], ["marya"], ["house"])
        self.assertEqual([row["record_index"] for row in result["groups"][0]["rows"]], [0, 1])
        self.assertEqual(result["groups"][0]["rows"][1]["matched_columns"], ["mother"])
        self.assertEqual(result["empty_search_fields"], {"mother": 2})

    def test_json_invalid_data_has_no_partial_output(self):
        path = self.path.with_suffix(".json")
        cmd = [sys.executable, table_index.__file__, str(path), "--records-key", "records",
               "--name-column", "name", "--variant", "Petro"]
        for raw in ('{"records": [{"name": "Petro"}, {"name": {"full": "Petro"}}]}',
                    '{"records": [{"name": "Petro", "name": "Other"}]}',
                    '{"other": []}',
                    '{"records": [{"name": "\\ud800"}]}'):
            with self.subTest(raw=raw):
                path.write_text(raw, encoding="utf-8")
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertTrue(proc.stderr)

    def test_json_size_bounds_and_no_overwrite(self):
        path = self.path.with_suffix(".json")
        path.write_text('[{"name":"Petro"},{"name":"Other"}]', encoding="utf-8")
        original = path.read_bytes()
        with mock.patch.object(table_index, "MAX_ROWS", 1):
            with self.assertRaisesRegex(ValueError, "лимит записей"):
                table_index.analyze(path, None, ["name"], ["Petro"], [])
        with mock.patch.object(table_index, "MAX_INPUT_BYTES", 2):
            with self.assertRaisesRegex(ValueError, "превышает лимит"):
                table_index.analyze(path, None, ["name"], ["Petro"], [])
        proc = subprocess.run([sys.executable, table_index.__file__, str(path), "--name-column", "name",
                               "--variant", "Petro", "--out", str(path)], capture_output=True)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(path.read_bytes(), original)

    def test_json_cli_creates_result_with_source_location(self):
        path = self.path.with_suffix(".json")
        path.write_text('{"registry":[{"name":"Child","father":"Petro",'
                        '"link":"https://example.org/entry/1"}]}', encoding="utf-8")
        out = self.path.parent / "result.json"
        proc = subprocess.run([sys.executable, table_index.__file__, str(path), "--records-key", "registry",
                               "--name-column", "name", "--name-column", "father",
                               "--variant", "Petro", "--out", str(out)], capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8"))
        result = json.loads(out.read_text(encoding="utf-8"))
        hit = result["ungrouped_matches"][0]
        self.assertEqual((hit["record_index"], hit["matched_columns"]), (0, ["father"]))
        self.assertEqual(hit["values"]["link"], "https://example.org/entry/1")

    def test_search_variants_groups_and_missing_keys(self):
        self.write_csv([
            ["имя", "отец", "мать", "запись"],
            ["Петров", "Иван", "Анна", "10"],
            ["ПЕТРОВА", "ИВАН", "Анна", "11"],
            ["Другая", "Иван", "Анна", "12"],
            ["Петров", "Иван", "", "13"],
            ["Петровский", "Фёдор", "Мария", "14"],
        ])
        r = table_index.analyze(self.path, None, ["имя"], ["петров", "петрова"], ["отец", "мать"])
        self.assertEqual(r["rows_examined"], 5)
        self.assertEqual([row["row"] for row in r["groups"][0]["rows"]], [2, 3, 4])
        self.assertEqual(r["groups"][0]["rows"][2]["matched_variants"], [])
        self.assertEqual(r["ungrouped_matches"][0]["row"], 5)
        self.assertNotIn("Петровский", json.dumps(r, ensure_ascii=False))
        self.assertEqual(r["source"]["sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_contains_and_multiline_csv_row_locator(self):
        self.write_csv([["имя", "пометка"], ["Другая", "первая\nвторая"], ["Петровский", ""]])
        r = table_index.analyze(self.path, None, ["имя"], ["петров"], [], True)
        self.assertEqual(r["ungrouped_matches"][0]["row"], 4)

    def test_bad_input_fails_without_partial_output(self):
        self.write_csv([["имя", "имя"], ["А", "Б"]])
        proc = subprocess.run([sys.executable, table_index.__file__, str(self.path), "--name-column", "имя", "--variant", "А"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertIn("уникальными", proc.stderr)

    def test_missing_field_and_empty_variant_rejected(self):
        self.write_csv([["имя"], ["Анна"]])
        with self.assertRaisesRegex(ValueError, "нет столбцов"):
            table_index.analyze(self.path, None, ["нет"], ["Анна"], [])
        with self.assertRaisesRegex(ValueError, "непустые варианты"):
            table_index.analyze(self.path, None, ["имя"], ["  "], [])

    def test_trailing_empty_csv_cells_are_not_columns(self):
        self.path.write_text("имя,запись,\nПетров,10,\nИванов,11, \n", encoding="utf-8")
        r = table_index.analyze(self.path, None, ["имя"], ["петров"], [])
        self.assertEqual(r["ungrouped_matches"][0]["values"], {"имя": "Петров", "запись": "10"})
        self.path.write_text("имя,запись\nПетров,10,,\n", encoding="utf-8")
        r = table_index.analyze(self.path, None, ["имя"], ["петров"], [])
        self.assertEqual(r["ungrouped_matches"][0]["row"], 2)
        self.path.write_text("имя,запись,\nПетров,10,лишнее\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "строка 2: полей больше"):
            table_index.analyze(self.path, None, ["имя"], ["петров"], [])
        self.path.write_text("имя,,запись\nПетров,,10\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "непустыми"):
            table_index.analyze(self.path, None, ["имя"], ["петров"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_trailing_formatted_empty_xlsx_cells_are_not_columns(self):
        from openpyxl.styles import Font
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        sheet = book.active
        sheet.append(["имя", "запись"])
        sheet.append(["Петров", "10"])
        sheet["C1"].font = Font(bold=True)
        sheet["C2"].font = Font(bold=True)
        sheet["D2"] = "  "
        book.save(path)
        book.close()
        r = table_index.analyze(path, None, ["имя"], ["петров"], [])
        self.assertEqual(r["ungrouped_matches"][0]["values"], {"имя": "Петров", "запись": "10"})
        book = openpyxl.load_workbook(path)
        book.active["E2"] = "лишнее"
        book.save(path)
        book.close()
        with self.assertRaisesRegex(ValueError, "строка 2: полей больше"):
            table_index.analyze(path, None, ["имя"], ["петров"], [])

    def test_output_never_overwrites_existing_file_or_source(self):
        self.write_csv([["имя"], ["Анна"]])
        original = self.path.read_bytes()
        cmd = [sys.executable, table_index.__file__, str(self.path), "--name-column", "имя", "--variant", "Анна", "--out"]
        proc = subprocess.run(cmd + [str(self.path)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(self.path.read_bytes(), original)
        output = self.path.with_suffix(".json")
        self.assertEqual(subprocess.run(cmd + [str(output)], capture_output=True).returncode, 0)
        saved = output.read_bytes()
        self.assertEqual(subprocess.run(cmd + [str(output)], capture_output=True).returncode, 2)
        self.assertEqual(output.read_bytes(), saved)

    def test_private_output_and_existing_symlinks(self):
        output = self.path.with_suffix(".json")
        table_index.write_new_result(output, b'{"ok":true}\n')
        if os.name == "posix":  # chmod в Windows меняет только «только чтение»
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(output.parent.glob(".table-*")), [])
        dangling = output.parent / "dangling.json"
        target = output.parent / "absent.json"
        make_symlink(self, dangling, target)
        with self.assertRaises(FileExistsError):
            table_index.write_new_result(dangling, b"{}")
        self.assertFalse(target.exists())
        self.assertTrue(dangling.is_symlink())
        self.assertEqual(list(output.parent.glob(".table-*")), [])

    def test_output_inside_skill_rejected_before_creation(self):
        destination = Path(table_index.__file__).resolve().parent / "table-result.json"
        with self.assertRaises(table_index.SourceError):
            table_index.write_new_result(destination, b"{}")
        self.assertFalse(destination.exists())

    def test_input_budget_and_table_width_fail_without_output(self):
        self.write_csv([["имя", "поле"], ["Анна", "=1+1"]])
        with mock.patch.object(table_index, "MAX_INPUT_BYTES", 2):
            with self.assertRaisesRegex(ValueError, "файл превышает"):
                table_index.analyze(self.path, None, ["имя"], ["Анна"], [])
        with mock.patch.object(table_index, "MAX_COLUMNS", 1):
            with self.assertRaisesRegex(ValueError, "столбцов"):
                table_index.analyze(self.path, None, ["имя"], ["Анна"], [])
        result = table_index.analyze(self.path, None, ["имя"], ["Анна"], [])
        self.assertEqual(result["ungrouped_matches"][0]["values"]["поле"], "=1+1")

    def test_source_symlink_and_non_regular_file(self):
        self.write_csv([["имя"], ["Анна"]])
        # Windows не открывает директорию через os.open: PermissionError до проверки fstat.
        with self.assertRaises(PermissionError if os.name == "nt" else ValueError):
            table_index.read_payload(self.path.parent)
        link = self.path.parent / "linked.csv"
        make_symlink(self, link, self.path)
        result = table_index.analyze(link, None, ["имя"], ["Анна"], [])
        self.assertEqual(result["source"]["sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_sparse_csv_rows_budget_the_padded_width(self):
        self.write_csv([["имя", "поле", "другое"], ["Анна"], ["Мария"]])
        with mock.patch.object(table_index, "MAX_CELLS", 6):
            with self.assertRaisesRegex(ValueError, "ячеек"):
                table_index.analyze(self.path, None, ["имя"], ["Анна"], [])

    def test_logical_text_budget_counts_repeated_headers_and_values(self):
        for rows, limit in [
            ([["long_header_name_here"], ["Ann"], ["Other"]], 60),
            ([["name"], ["RepeatedLongText"], ["RepeatedLongText"], ["RepeatedLongText"]], 40),
        ]:
            with self.subTest(rows=rows):
                self.write_csv(rows)
                with mock.patch.object(table_index, "MAX_LOGICAL_TEXT", limit):
                    with self.assertRaisesRegex(ValueError, "логического текста"):
                        table_index.analyze(self.path, None, [rows[0][0]], [rows[1][0]], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_logical_text_budget_counts_each_decoded_occurrence(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["name"])
        for _ in range(3):
            book.active.append(["RepeatedLongText"])
        book.save(path)
        book.close()
        with mock.patch.object(table_index, "MAX_LOGICAL_TEXT", 40):
            with self.assertRaisesRegex(ValueError, "логического текста"):
                table_index.analyze(path, None, ["name"], ["RepeatedLongText"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_hidden_rows_are_searchable_and_counted_before_filtering(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        sheet = book.active
        sheet.append(["имя", "семья"])
        sheet.append(["Анна", "A"])
        sheet.append(["Мария", "A"])
        sheet.append(["Анна", None])
        sheet.append(["Борис", "B"])
        # Hidden header, match, non-match and blank. Row 6 is a gap.
        for number in (1, 2, 5, 7):
            sheet.row_dimensions[number].hidden = True
        sheet["A8"] = "Иван"
        book.save(path)
        book.close()

        header, rows, name = table_index.read_table(path, path.read_bytes(), None)
        self.assertEqual((header, name, rows[-1][0]), (["имя", "семья"], "Sheet", 8))
        result = table_index.analyze(path, None, ["имя"], ["Анна"], ["семья"])
        self.assertEqual(result["source"]["date_system"], "1900")
        self.assertEqual(result["source"]["sheet_state"], "visible")
        self.assertEqual(result["rows_examined"], 5)
        self.assertEqual(result["hidden_rows_examined"], 2)
        group = result["groups"][0]["rows"]
        self.assertEqual([(r["row"], r["row_hidden"]) for r in group], [(2, True), (3, False)])
        self.assertEqual(group[1]["matched_columns"], [])
        self.assertEqual(result["ungrouped_matches"][0]["row"], 4)
        self.assertFalse(result["ungrouped_matches"][0]["row_hidden"])

        empty = table_index.analyze(path, None, ["имя"], ["Нет такого имени"], [])
        self.assertEqual(empty["hidden_rows_examined"], 2)
        self.assertEqual(empty["ungrouped_matches"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_sheet_state_and_date_system_are_independent_of_row_flag(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.epoch = openpyxl.utils.datetime.CALENDAR_MAC_1904
        sheet = book.create_sheet("Акты")
        sheet.sheet_state = "veryHidden"
        sheet.append(["имя", "дата"])
        sheet.append(["Анна", 1])
        sheet["B2"].number_format = "dd.mm.yyyy"
        book.save(path)
        book.close()

        result = table_index.analyze(path, "Акты", ["имя"], ["Анна"], [])
        self.assertEqual(result["source"]["date_system"], "1904")
        self.assertEqual(result["source"]["sheet_state"], "veryHidden")
        self.assertEqual(result["hidden_rows_examined"], 0)
        row = result["ungrouped_matches"][0]
        self.assertFalse(row["row_hidden"])
        self.assertEqual(row["values"]["дата"], "1904-01-02 00:00:00")

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_sheet_selection_rows_and_formula(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        one = book.active
        one.title = "Другой"
        sheet = book.create_sheet("Рождения")
        sheet.append(["имя", "родитель"])
        sheet.append(["Анна", "Иван"])
        sheet.append(["Мария", "Иван"])
        book.save(path)
        book.close()
        with self.assertRaisesRegex(ValueError, "укажите --sheet"):
            table_index.analyze(path, None, ["имя"], ["Анна"], ["родитель"])
        r = table_index.analyze(path, "Рождения", ["имя"], ["анна"], ["родитель"])
        self.assertEqual([row["row"] for row in r["groups"][0]["rows"]], [2, 3])
        book = openpyxl.load_workbook(path)
        book["Рождения"]["A3"] = "=1+1"
        book.save(path)
        book.close()
        with self.assertRaisesRegex(ValueError, "формула в строке 3"):
            table_index.analyze(path, "Рождения", ["имя"], ["анна"], ["родитель"])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_formula_header_and_disabled_xml_protection(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["=1+1"])
        book.active.append(["Анна"])
        book.save(path)
        book.close()
        with self.assertRaisesRegex(ValueError, "формула в строке 1"):
            table_index.analyze(path, None, ["=1+1"], ["Анна"], [])
        with mock.patch.object(openpyxl, "DEFUSEDXML", False):
            with self.assertRaisesRegex(ValueError, "defusedxml"):
                table_index.analyze(path, None, ["=1+1"], ["Анна"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_xlsx_dimensions_are_not_coverage_and_resource_limits_fail(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["имя"])
        book.active.append(["Анна"])
        book.active.append(["Мария"])
        book.save(path)
        book.close()
        payload = path.read_bytes()
        for dimensions in [b"A1:A1", b"A1:XFD1048576"]:
            buffer = io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(payload)) as original, zipfile.ZipFile(buffer, "w") as altered:
                for item in original.infolist():
                    content = original.read(item)
                    if item.filename == "xl/worksheets/sheet1.xml":
                        content = content.replace(b'A1:A3', dimensions)
                    altered.writestr(item, content)
            path.write_bytes(buffer.getvalue())
            result = table_index.analyze(path, None, ["имя"], ["Мария"], [])
            self.assertEqual(result["rows_examined"], 2)
            self.assertEqual(result["ungrouped_matches"][0]["row"], 3)
        with mock.patch.object(table_index, "MAX_ROWS", 2):
            with self.assertRaisesRegex(ValueError, "лимит строк"):
                table_index.analyze(path, None, ["имя"], ["Анна"], [])
        with mock.patch.object(table_index, "MAX_EXPANDED_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "лимит распаковки"):
                table_index.analyze(path, None, ["имя"], ["Анна"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_malformed_xlsx_fails_before_output(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["имя"])
        book.save(path)
        book.close()
        buffer = io.BytesIO()
        with zipfile.ZipFile(path) as original, zipfile.ZipFile(buffer, "w") as altered:
            for item in original.infolist():
                content = b"<broken" if item.filename == "xl/workbook.xml" else original.read(item)
                altered.writestr(item, content)
        path.write_bytes(buffer.getvalue())
        output = path.with_suffix(".json")
        proc = subprocess.run([sys.executable, table_index.__file__, str(path), "--name-column", "имя", "--variant", "Анна", "--out", str(output)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertFalse(output.exists())

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_sparse_xlsx_rows_budget_the_padded_width(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["имя", "поле", "другое"])
        book.active.append(["Анна"])
        book.active.append(["Мария"])
        book.save(path)
        book.close()
        with mock.patch.object(table_index, "MAX_CELLS", 6):
            with self.assertRaisesRegex(ValueError, "ячеек"):
                table_index.analyze(path, None, ["имя"], ["Анна"], [])

    @unittest.skipIf(openpyxl is None, "optional openpyxl/defusedxml unavailable")
    def test_unordered_or_duplicate_xlsx_references_cannot_silently_drop_values(self):
        path = self.path.with_suffix(".xlsx")
        book = openpyxl.Workbook()
        book.active.append(["key", "name"])
        book.active.append(["group", "Fictional"])
        book.save(path)
        book.close()
        payload = path.read_bytes()
        namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        for problem in ["cells", "rows", "duplicate", "mismatched_row"]:
            with self.subTest(problem=problem):
                buffer = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(payload)) as original, zipfile.ZipFile(buffer, "w") as altered:
                    for item in original.infolist():
                        content = original.read(item)
                        if item.filename == "xl/worksheets/sheet1.xml":
                            root = ET.fromstring(content)
                            data = root.find(namespace + "sheetData")
                            if problem == "cells":
                                data[1][:] = list(reversed(data[1]))
                            elif problem == "rows":
                                data[:] = list(reversed(data))
                            elif problem == "duplicate":
                                data[1][1].set("r", "A2")
                            else:
                                data[1][1].set("r", "B3")
                            content = ET.tostring(root)
                        altered.writestr(item, content)
                path.write_bytes(buffer.getvalue())
                with self.assertRaisesRegex(ValueError, "порядок|адрес"):
                    table_index.analyze(path, None, ["name"], ["Fictional"], [])


if __name__ == "__main__":
    unittest.main()
