"""Тесты audit_evidence.py на временных делах, созданных init_case.py.

Запуск: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.audit_evidence import (
    MAX_REPORT_BYTES, ReportHTMLReader, artifact_groups, audit_report, checksum_target, has_direct_record,
)

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
CLI_SCRIPTS = ("audit_evidence.py", "build_pdf.py", "check_gedcom.py", "familysearch.py", "gwar.py",
               "hash_artifact.py", "init_case.py", "register_search.py", "kinship_charts.py",
               "register_add.py")

ARTIFACT = "{id},,title,url,,,,,,,P-0001,,,,direct,image-of-original,{group},clear,,,{claims},,"
CLAIM = "{id},text,P-0001,birth,{artifacts},{groups},,{status},moderate,rationale,"
PERSON = "{id},,,,,,,,,,,,,,,"
RELATION = "{id},P-0001,parent-of,P-0002,biological,{claims},{artifacts},,{groups},{status},moderate,rationale"


class AuditCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.case = Path(self.tmp.name) / "case"
        subprocess.run(
            [sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(self.case),
             "--research-question", "q"],
            check=True, capture_output=True,
        )
        self.append("person-register.csv", PERSON.format(id="P-0001"), PERSON.format(id="P-0002"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def append(self, name: str, *lines: str) -> None:
        with (self.case / name).open("a", encoding="utf-8") as handle:
            handle.write("".join(line + "\n" for line in lines))

    def audit(self, *flags: str) -> dict:
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(self.case), "--json", *flags],
            capture_output=True, encoding="utf-8",
        )
        return json.loads(proc.stdout)

    def update_row(self, name: str, record_id: str, **changes: str) -> None:
        path = self.case / name
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames, list(reader)
        for row in rows:
            if row[fields[0]] == record_id:
                row.update(changes)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def two_artifacts(self, second_group: str = "G2") -> None:
        self.append(
            "artifact-register.csv",
            ARTIFACT.format(id="A-0001", group="G1", claims="C-0001"),
            ARTIFACT.format(id="A-0002", group=second_group, claims="C-0001"),
        )

    def test_chronology_opt_in_strict_json_and_privacy(self):
        self.update_row("person-register.csv", "P-0001", birth_estimate="1928")
        self.update_row("person-register.csv", "P-0002", birth_estimate="1908-03-12",
                        death_estimate="1888", living_status="unknown", preferred_label="Не выводить имя")
        self.append("relationship-register.csv", RELATION.format(
            id="R-0001", claims="", artifacts="", groups="", status="single-source"))
        before = {f: f.read_bytes() for f in self.case.glob("*.csv")}
        default = self.run_script("audit_evidence.py", "--strict", "--json")
        self.assertEqual(default.returncode, 0, default.stdout)
        self.assertNotIn("chronology", json.loads(default.stdout)["summary"])

        flags = ("--check-chronology", "--strict")
        result = self.run_script("audit_evidence.py", *flags, "--json")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["errors"]), 2)
        self.assertIn("[CHR001] P-0002", report["errors"][0])
        self.assertIn("[CHR002] R-0001", report["errors"][1])
        self.assertEqual(report["summary"]["chronology"]["biological_links"], 1)
        text = self.run_script("audit_evidence.py", "--check-chronology")
        self.assertEqual(text.returncode, 1)
        for error in report["errors"]:
            self.assertIn(error, text.stdout)
        for value in ("Не выводить имя", "1908-03-12", "1888"):
            self.assertNotIn(value, text.stdout + result.stdout)
        self.assertEqual(self.audit(*flags), report)
        self.assertEqual(before, {f: f.read_bytes() for f in self.case.glob("*.csv")})

    def test_chronology_warning_exit_and_limits(self):
        self.update_row("person-register.csv", "P-0001", birth_estimate="1800", death_estimate="1915")
        flags = ("--check-chronology", "--json")
        result = self.run_script("audit_evidence.py", *flags)
        self.assertEqual(result.returncode, 0)
        self.assertIn("[CHR005]", json.loads(result.stdout)["warnings"][0])
        self.assertEqual(self.run_script("audit_evidence.py", *flags, "--strict").returncode, 1)
        self.assertEqual(self.run_script("audit_evidence.py", *flags, "--strict", "--max-lifespan", "115").returncode, 0)
        for args in [("--max-lifespan", "120"), (*flags, "--max-posthumous-days", "-1"),
                     (*flags, "--min-parent-age", "60", "--max-parent-age", "50")]:
            self.assertEqual(self.run_script("audit_evidence.py", *args).returncode, 2)

    def test_chronology_parent_and_posthumous_thresholds(self):
        self.update_row("person-register.csv", "P-0001", birth_estimate="1880-04-01", death_estimate="1900-01-01")
        self.update_row("person-register.csv", "P-0002", birth_estimate="1900-04-01")
        self.append("relationship-register.csv", RELATION.format(
            id="R-0001", claims="", artifacts="", groups="", status="single-source"))
        flags = ("--check-chronology", "--strict")
        self.assertEqual(self.audit(*flags)["warnings"], [])
        for flag, value, code in [("--min-parent-age", "21", "CHR003"), ("--max-parent-age", "19", "CHR004"),
                                  ("--max-posthumous-days", "89", "CHR006")]:
            with self.subTest(flag=flag):
                self.assertIn(code, self.audit(*flags, flag, value)["warnings"][0])

    def test_chronology_optional_columns_and_unparsed_estimates(self):
        self.update_row("person-register.csv", "P-0001", birth_estimate="about 1881 (age 43 in 1924)")
        self.assertEqual(self.audit("--check-chronology")["summary"]["chronology"]["skipped_estimates"], 1)
        (self.case / "person-register.csv").write_text("person_id\nP-0001\nP-0002\n", encoding="utf-8")
        result = self.audit("--check-chronology")
        self.assertEqual(result["errors"] + result["warnings"], [])
        self.assertEqual(result["summary"]["chronology"]["skipped_estimates"], 0)

    def test_person_sources_and_search_targets_resolve_in_the_case(self):
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("person-register.csv", "P-0001", source_artifact_ids="A-0001; A-9999")
        self.append("search-log.csv", "S-0001,,P-0001; P-9999,,,,,,not-found,,,,")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["warnings"]), 2)
        self.assertTrue(any("P-0001" in w and "A-9999" in w for w in result["warnings"]))
        self.assertTrue(any("S-0001" in w and "P-9999" in w for w in result["warnings"]))

        self.update_row("person-register.csv", "P-0001", source_artifact_ids="A-0001")
        self.update_row("search-log.csv", "S-0001", target_person_ids="P-0001,P-0002")
        self.assertEqual(self.audit()["warnings"], [])

    def test_optional_reference_columns_can_be_absent(self):
        for name, field in [("person-register.csv", "source_artifact_ids"),
                            ("search-log.csv", "target_person_ids")]:
            path = self.case / name
            with path.open(encoding="utf-8", newline="") as src:
                reader = csv.DictReader(src)
                fields = [key for key in reader.fieldnames if key != field]
                rows = list(reader)
            with path.open("w", encoding="utf-8", newline="") as dst:
                writer = csv.DictWriter(dst, fieldnames=fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
        self.assertEqual(self.audit()["errors"], [])
        self.assertEqual(self.audit()["warnings"], [])

    def test_row_with_extra_fields_is_reported_not_crash(self):
        self.append("person-register.csv", PERSON.format(id="P-0003") + ",лишнее, поле")
        result = self.audit()
        self.assertTrue(any("person-register.csv: строка 4 содержит больше полей" in e for e in result["errors"]))
        self.assertEqual(result["counts"]["persons"], 3)

    def test_row_with_missing_fields_is_reported(self):
        # Строка короче заголовка: URL попадает в captured_at и т. д. — раньше аудит это пропускал.
        self.append("artifact-register.csv", "A-0001,https://example.org,index,Title,2026-10-28,,index-copy,clear,G1")
        result = self.audit()
        self.assertTrue(any(
            "artifact-register.csv: строка 2 содержит меньше полей, чем заголовок (9 из 23)" in e
            for e in result["errors"]
        ))

    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / script), "--case-dir", str(self.case), *args],
                              capture_output=True, encoding="utf-8")

    def write_bytes_register(self, name: str, body: bytes) -> None:
        path = self.case / name
        header = path.read_bytes().splitlines()[0]
        path.write_bytes(header + b"\n" + body)

    def test_cp1251_register_is_reported_not_crash(self):
        # Excel на русской Windows сохраняет CSV в cp1251: нужна понятная ошибка, а не трассировка.
        self.write_bytes_register("person-register.csv", "P-0001,Иванов Иван,,,,,,,,,,,,,,\n".encode("cp1251"))
        proc = self.run_script("audit_evidence.py", "--json")
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode, 1)
        errors = json.loads(proc.stdout)["errors"]
        self.assertTrue(any("person-register.csv: не удалось прочитать как UTF-8" in e
                            and "сохраните файл в кодировке UTF-8" in e for e in errors), errors)

    def test_nul_byte_and_csv_parse_errors_are_reported_not_crash(self):
        for body in (b"P-0001,a\x00b,,,,,,,,,,,,,,\n", b"P-0001," + b"x" * 200_000 + b",,,,,,,,,,,,,,\n"):
            with self.subTest(size=len(body)):
                self.write_bytes_register("person-register.csv", body)
                proc = self.run_script("audit_evidence.py", "--json")
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.returncode, 1)
                errors = json.loads(proc.stdout)["errors"]
                self.assertTrue(any(e.startswith("person-register.csv: ошибка разбора CSV") for e in errors), errors)

    def test_utf8_bom_register_is_still_read(self):
        path = self.case / "person-register.csv"
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(self.audit()["errors"], [])

    def test_kinship_charts_reports_cp1251_register_not_crash(self):
        self.write_bytes_register("person-register.csv", "P-0001,Иванов Иван,,,,,,,,,,,,,,\n".encode("cp1251"))
        proc = self.run_script("kinship_charts.py", "--root", "P-0001",
                               "--out", str(Path(self.tmp.name) / "chart.html"))
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("person-register.csv: не удалось прочитать как UTF-8", proc.stderr)

    def test_intentional_id_gaps_do_not_fail_strict_audit(self):
        # Removed or merged rows may leave gaps; IDs must not be renumbered to satisfy the audit.
        self.append("search-log.csv", "S-0010,,,,,,,,not-found,,,,", "S-0013,,,,,,,,not-found,,,,")
        proc = self.run_script("audit_evidence.py", "--json", "--strict")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["warnings"], [])

    def test_fresh_case_is_clean(self):
        # Плейсхолдеры шаблона отчёта (A-...., R-0001 при пустых реестрах) не дают ошибок.
        result = self.audit()
        self.assertEqual(result["errors"], [])

    def test_cyrillic_output_survives_legacy_pipe_encoding(self):
        # На Windows вывод в pipe идёт в cp1252; PYTHONIOENCODING воспроизводит это на любой ОС.
        env = {"PYTHONIOENCODING": "cp1252"}
        if sys.platform == "win32" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        for script in CLI_SCRIPTS:
            with self.subTest(script=script):
                proc = subprocess.run([sys.executable, str(SCRIPTS / script), "--help"],
                                      capture_output=True, encoding="utf-8", env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
        proc = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(self.case)],
                              capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Проверено дело", proc.stdout)
        proc = subprocess.run([sys.executable, str(SCRIPTS / "hash_artifact.py"), str(self.case / "missing")],
                              capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("Ошибка: файл не найден", proc.stderr)
        for script in ("audit_evidence.py", "build_pdf.py", "hash_artifact.py", "init_case.py"):
            with self.subTest(script=script, isolated=True):
                proc = subprocess.run([sys.executable, "-I", str(SCRIPTS / script), "--help"],
                                      capture_output=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_init_creates_research_state(self):
        text = (self.case / "research-state.md").read_text(encoding="utf-8")
        template = SCRIPTS.parent / "assets" / "research-state.template.md"
        self.assertEqual(text, template.read_text(encoding="utf-8"))

    def test_partial_report_without_claims_has_no_length_gate(self):
        self.append("final-report.md", *[f"Ограничение поиска {n}: источник недоступен." for n in range(15)])
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertFalse(any("реестр утверждений пуст" in w for w in result["warnings"]), result["warnings"])

    def test_found_search_without_artifact_warns(self):
        row = "S-0001,,,,q,,,,{status},{artifacts},,,"
        self.append("search-log.csv", row.format(status="found", artifacts=""))
        result = self.audit()
        self.assertEqual(result["counts"]["searches"], 1)
        self.assertTrue(
            any("S-0001" in w and "artifact_ids пуст" in w for w in result["warnings"]), result["warnings"]
        )

    def test_unknown_search_outcome_warns_without_echoing_case_text(self):
        for i, status in enumerate(("partial", "Blocked", "no_results", "not-found", "private-status"), 1):
            self.append("search-log.csv", f"S-{i:04},,,,q,,,,{status},,,,")
        result = self.audit()
        self.assertFalse(result["errors"])
        warnings = [w for w in result["warnings"] if "result_status" in w]
        self.assertEqual(len(warnings), 1)
        self.assertIn("S-0005", warnings[0])
        self.assertNotIn("private-status", warnings[0])

    def test_partial_search_unknown_artifact_warns(self):
        self.append("search-log.csv", "S-0001,,,,q,,,,partial,A-9999,,,")
        result = self.audit()
        self.assertTrue(any("S-0001" in w and "A-9999" in w for w in result["warnings"]), result["warnings"])

    def test_found_search_with_artifact_or_not_found_is_clean(self):
        row = "S-0001,,,,q,,,,{status},{artifacts},,,"
        self.two_artifacts()
        self.append("search-log.csv", row.format(status="found", artifacts="A-0001"),
                    row.replace("S-0001", "S-0002").format(status="not-found", artifacts=""))
        result = self.audit()
        self.assertFalse(any("artifact_ids пуст" in w for w in result["warnings"]), result["warnings"])

    def test_declared_group_without_artifact_is_error(self):
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims="C-0001"))
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="G1;G2", status="corroborated"))
        result = self.audit()
        self.assertTrue(any("C-0001: independence_group G2" in e for e in result["errors"]))
        self.assertTrue(any("C-0001: статус corroborated" in w for w in result["warnings"]))

    def test_backed_groups_corroborate(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="G1;G2", status="corroborated"))
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])

    def test_multiple_source_groups_need_explanation_not_status_upgrade(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="G1;G2", status="single-source"))
        # Один документ содержит номер награды, другой дату: вся связка не подтверждена дважды.
        for rationale, should_warn in [
            ("Номер награды виден на предмете; приказ подтверждает дату, но не номер.", False),
            ("", True),
            ("   ", True),
        ]:
            with self.subTest(rationale=rationale):
                self.update_row("claims-register.csv", "C-0001", rationale=rationale)
                result = self.audit()
                self.assertEqual(result["errors"], [])
                self.assertEqual(any(w.startswith("C-0001:") for w in result["warnings"]), should_warn)

    def test_copies_share_group(self):
        self.two_artifacts(second_group="G1")
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="G1", status="corroborated"))
        result = self.audit()
        self.assertTrue(any("найдено независимых групп: 1" in w for w in result["warnings"]))

    def test_group_case_and_whitespace_do_not_create_independence(self):
        self.assertEqual(
            artifact_groups(["A-0001", "A-0002"], {
                "A-0001": {"independence_group": " G1 "},
                "A-0002": {"independence_group": "   "},
            }),
            {"g1"},
        )
        self.two_artifacts(second_group="  g1  ")
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0003", group="   ", claims="C-0001"))
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002;A-0003", groups="G1;g1", status="corroborated"))
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="g1",
                                    status="corroborated"))
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertIn("A-0003: не указан independence_group", result["warnings"])
        self.assertTrue(any("C-0001: статус corroborated, но найдено независимых групп: 1" in w
                            for w in result["warnings"]))
        self.assertTrue(any("R-0001: статус corroborated, но указано независимых групп: 1" in w
                            for w in result["warnings"]))

    def test_relationship_type_lookalikes_are_reported(self):
        """parent вместо parent-of молча выпадал из схем, а аудит ошибок не находил."""
        kinds = {
            "R-0001": ("parent", "parent-of"), "R-0002": ("Parent_Of", "parent-of"),
            "R-0003": ("child-of", "parent-of"), "R-0004": ("wife-of", "spouse-of"),
            "R-0005": ("", None),
            "R-0006": ("parent-of", None), "R-0007": ("spouse-of", None), "R-0008": ("spouse", None),
            "R-0009": ("sibling-of", None), "R-0010": ("associate-of", None),
        }
        for record_id, (kind, _) in kinds.items():
            self.append("relationship-register.csv",
                        RELATION.format(id=record_id, claims="", artifacts="", groups="", status="hypothesis"))
            self.update_row("relationship-register.csv", record_id, relationship_type=kind)
        result = self.audit()
        self.assertEqual(result["errors"], [])
        found = {w.split(":")[0]: w for w in result["warnings"] if "relationship_type" in w}
        self.assertEqual(set(found), {"R-0001", "R-0002", "R-0003", "R-0004", "R-0005"})
        for record_id, (_, expected) in kinds.items():
            if expected:
                self.assertIn(f"возможно, нужен {expected}", found[record_id])
        self.assertIn("не указан relationship_type", found["R-0005"])

    def test_missing_relationship_type_column_is_not_reported_per_row(self):
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="", artifacts="", groups="", status="hypothesis"))
        path = self.case / "relationship-register.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        fields = [name for name in rows[0] if name != "relationship_type"]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        self.assertFalse(any("relationship_type" in w for w in self.audit()["warnings"]))

    def test_strong_corroboration_needs_one_direct_original_record(self):
        self.two_artifacts()
        self.update_row("artifact-register.csv", "A-0001", originality="derivative", provenance_level="documented")
        self.update_row("artifact-register.csv", "A-0002", directness="indirect", provenance_level="documented")
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="strongly-corroborated"))
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="",
                                    status="strongly-corroborated"))
        warnings = self.audit()["warnings"]
        for record_id in ("C-0001", "R-0001"):
            self.assertTrue(any(w.startswith(record_id + ": strongly-corroborated без единой прямой записи")
                                for w in warnings))

    def test_direct_record_accepts_split_locator_columns(self):
        """Прямая запись ищется и в раздельных source_url/local_path."""
        base = {"directness": "direct", "originality": "original", "provenance_level": "documented"}
        self.assertTrue(has_direct_record(["A-0001"], {"A-0001": {**base, "source_url": "https://example.org"}}))
        self.assertTrue(has_direct_record(["A-0001"], {"A-0001": {**base, "local_path": "sources/scan.jpg"}}))
        self.assertFalse(has_direct_record(["A-0001"], {"A-0001": {**base, "source_url": " ", "local_path": "\t"}}))

    def test_strong_corroboration_checks_provenance_and_locator(self):
        self.assertFalse(has_direct_record(["A-0001"], {
            "A-0001": {"directness": "direct", "originality": "original", "provenance_level": "documented",
                       "source_url_or_path": "   ", "archival_reference": "   "},
        }))
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="strongly-corroborated"))
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="",
                                    status="strongly-corroborated"))
        self.update_row("artifact-register.csv", "A-0002", directness="indirect")
        for provenance, locator, qualifies in [
            ("", "url", False),
            ("unknown", "url", False),
            ("documented", "", False),
            ("documented", "   ", False),
            ("documented", "url", True),
        ]:
            with self.subTest(provenance=provenance, locator=locator):
                self.update_row("artifact-register.csv", "A-0001", provenance_level=provenance,
                                source_url_or_path=locator)
                result = self.audit()
                self.assertEqual(result["errors"], [])
                for record_id in ("C-0001", "R-0001"):
                    missing_record = any(w.startswith(record_id + ": strongly-corroborated без единой прямой записи")
                                         for w in result["warnings"])
                    self.assertEqual(missing_record, not qualifies)

    def test_corroborated_conflicts_warn_for_claims_and_relationships(self):
        self.two_artifacts()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0003", group="G3", claims=""))
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="corroborated"))
        self.update_row("claims-register.csv", "C-0001", contradicting_artifact_ids="A-0003")
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="", status="corroborated"),
                    RELATION.format(id="R-0002", claims="", artifacts="A-0001;A-0002", groups="", status="corroborated"))
        self.update_row("relationship-register.csv", "R-0002", contradicting_artifact_ids="A-0003")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        for record_id in ("C-0001", "R-0001", "R-0002"):
            self.assertTrue(any(w.startswith(record_id + ": статус corroborated, но указаны противоречащие артефакты")
                                for w in result["warnings"]))

    def test_person_references_and_relationship_status_are_checked(self):
        self.two_artifacts()
        self.update_row("artifact-register.csv", "A-0001", person_ids="P-9999")
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="single-source"))
        self.update_row("claims-register.csv", "C-0001", subject_person_ids="P-9998")
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="", status="invented"))
        self.update_row("relationship-register.csv", "R-0001", person_b_id="P-9997")
        result = self.audit()
        for expected in ("A-0001: неизвестный person_id P-9999",
                         "C-0001: неизвестный subject_person_id P-9998",
                         "R-0001: неизвестный person_b_id P-9997"):
            self.assertIn(expected, result["errors"])
        self.assertIn("R-0001: неизвестный статус 'invented'", result["warnings"])

    def test_relationship_groups_come_from_claims(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="corroborated"))
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="G1;G2",
                                    status="corroborated"),
                    RELATION.format(id="R-0002", claims="", artifacts="A-0001", groups="G1;G9",
                                    status="corroborated"))
        result = self.audit()
        self.assertFalse(any(e.startswith("R-0001") for e in result["errors"]))
        self.assertTrue(any("R-0002: independence_group G9" in e for e in result["errors"]))

    def test_parent_claim_only_backs_the_linked_relationship(self):
        self.append("person-register.csv", PERSON.format(id="P-0003"))
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims="C-0001"))
        self.append("claims-register.csv",
                    "C-0001,P-0001 is parent of P-0002,P-0001;P-0002,parentage,A-0001,G1,,single-source,moderate,act,")
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="G1", status="single-source"),
                    "R-0002,P-0003,parent-of,P-0002,biological,,,,G1,hypothesis,low,other candidate")

        # The scan reached through C-0001 backs R-0001 without a second copy.
        # A competing parent of the same child cannot borrow that source.
        result = self.audit()
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("R-0002: independence_group G1", result["errors"][0])

        self.update_row("relationship-register.csv", "R-0002", independence_groups="")
        self.update_row("relationship-register.csv", "R-0001", claim_ids="")
        result = self.audit()
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("R-0001: independence_group G1", result["errors"][0])

    def test_report_unknown_ids_are_errors(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="single-source"))
        self.append("final-report.md", "", "Вывод [A-0001; A-0099], см. C-0042.")
        errors = self.audit()["errors"]
        self.assertTrue(any("A-0099" in e for e in errors))
        self.assertTrue(any("C-0042" in e for e in errors))
        self.assertFalse(any("A-0001" in e for e in errors))

    def test_report_unknown_ids_with_empty_registers(self):
        self.append("final-report.md", "", "Вывод [A-0099], см. C-0042 и R-0003.")
        errors = self.audit()["errors"]
        for cited in ("A-0099", "C-0042", "R-0003"):
            self.assertTrue(any(cited in error for error in errors), cited)

    def test_large_report_does_not_prevent_auditing_the_other_report(self):
        with (self.case / "final-report.md").open("wb") as report:
            report.truncate(MAX_REPORT_BYTES + 1)
        (self.case / "report.html").write_text("<p>Source [A-0099].</p>", encoding="utf-8-sig")

        errors = self.audit()["errors"]
        self.assertTrue(any(error.startswith("final-report.md:") and str(MAX_REPORT_BYTES) in error
                            for error in errors), errors)
        self.assertTrue(any(error.startswith("report.html:") and "A-0099" in error for error in errors), errors)

    def test_report_archival_fonds_and_urls_are_not_ids(self):
        # Фонды советского периода (R-…) и пути в адресах архивов совпадают с форматом ID.
        self.append("final-report.md", "",
                    "Справка: ГАРФ, ф. R-7021, оп. 148; ЦГА СПб, Ф. R-9713; fond R-1234; фонд № R-55.",
                    "Опись: https://spbarchives.ru/cga/R-9713/4/65 и spbarchives.ru/cga/R-4321/1.",
                    "Сканы: www.example.org/A-0500/P-0600.")
        (self.case / "report.html").write_text(
            "<html><body><p><a href=\"https://spbarchives.ru/cga/R-9713/4/65\">ЦГА СПб, ф. R-9713</a>, "
            "spbarchives.ru/cga/R-4321/1</p></body></html>\n", encoding="utf-8")
        errors = self.audit()["errors"]
        for fond in ("R-7021", "R-9713", "R-1234", "R-55", "R-4321", "A-0500", "P-0600"):
            self.assertFalse(any(fond in error for error in errors), (fond, errors))

    def test_report_unknown_ids_next_to_fonds_are_still_errors(self):
        self.append("final-report.md", "",
                    "ГАРФ, ф. R-7021 — см. R-0003 и [A-0012/A-0013]; файл R-0004.",
                    "Шифр (fond R-1) не мешает C-0042.")
        errors = self.audit()["errors"]
        for cited in ("R-0003", "R-0004", "A-0012", "A-0013", "C-0042"):
            self.assertTrue(any(cited in error for error in errors), (cited, errors))
        self.assertFalse(any("R-7021" in error or "R-1," in error for error in errors), errors)

    def test_report_url_markup_does_not_hide_adjacent_registry_ids(self):
        text = ("[описание](https://example.org/(R-7021))C-9999 и ф. `R-7021`; [ART-0001/ART-9999] "
                "https://[::1]/R-7021")
        errors, _ = audit_report(text, {"C-": set(), "R-": set(), "ART-": {"ART-0001"}}, {})
        self.assertTrue(any("C-9999" in error for error in errors))
        self.assertTrue(any("ART-9999" in error for error in errors))
        self.assertFalse(any("R-7021" in error for error in errors))

    def test_adjacent_markdown_links_mask_each_url_but_keep_visible_ids(self):
        text = "[one](https://example.org/R-7021)[two](https://example.org/?ref=C-9999)"
        errors, _ = audit_report(text, {"C-": set(), "R-": set()}, {})
        self.assertEqual(errors, [])
        errors, _ = audit_report(text + "[C-8888](https://example.org/?ref=C-7777)", {"C-": set(), "R-": set()}, {})
        self.assertEqual(len(errors), 1)
        self.assertIn("C-8888", errors[0])

    def test_report_status_must_match_register(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="single-source"))
        self.append("relationship-register.csv",
                    RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="",
                                    status="single-source"))
        self.append("final-report.md", "", "### R-0001: P-0001 — отец — P-0002", "",
                    "**Статус:** `corroborated`", "",
                    "| C-0001 | текст | corroborated | A-0001 |  |  |")
        errors = self.audit()["errors"]
        self.assertTrue(any("R-0001 — в отчёте corroborated, в реестре single-source" in e for e in errors))
        self.assertTrue(any("C-0001 — в отчёте corroborated, в реестре single-source" in e for e in errors))

    def test_inline_status_and_confidence_drift_warns(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="single-source"))
        self.append("final-report.md", "",
                    "Вывод (C-0001, `corroborated`, moderate).",
                    "Ещё раз: C-0001 · single-source, high.",
                    "Верно: C-0001 · single-source, moderate.",
                    "История: C-0001; тогда hypothesis, теперь иначе.",
                    "Переход: (C-0001, `hypothesis` → `single-source`).")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        warnings = [e for e in result["warnings"] if e.startswith("final-report.md:")]
        self.assertEqual(len(warnings), 2, warnings)
        self.assertIn("статус corroborated, в реестре single-source", warnings[0])
        self.assertIn("уверенность high, в реестре moderate", warnings[1])

    def test_html_report_ids_and_inline_statuses_are_checked(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="hypothesis"))
        (self.case / "report.html").write_text(
            "<html><head><style>.x::after { content: 'A-0099'; }</style></head><body>\n"
            "<p>Вывод <span class=\"tag ok\">подтверждено</span> <code>C-0001 · corroborated, moderate</code></p>\n"
            "<p>См. [A-0077] и (C-0001, <code>hypothesis</code>, moderate).</p>\n"
            "<table><tr><td><code>P-0001</code></td><td>26</td></tr></table>\n"
            "<!-- черновик: C-0099 -->\n"
            "<a\n href=\"#x\">многострочный тег</a>\n"
            "<table><tr><td>C-0001</td><td>текст</td>\n<td class=\"t\"><span>corroborated (high)</span></td></tr></table>\n"
            "<p>Переход: C-0001, hypothesis → corroborated; (C-0001, <code>hypothesis</code> → corroborated).</p>\n"
            "</body></html>\n", encoding="utf-8")
        result = self.audit()
        errors, warnings = result["errors"], result["warnings"]
        self.assertTrue(any("report.html: ссылка на A-0077" in e for e in errors), errors)
        diagnostics = errors + warnings
        self.assertFalse(any("A-0099" in e for e in diagnostics), diagnostics)
        self.assertFalse(any("P-000126" in e for e in diagnostics), diagnostics)
        self.assertFalse(any("C-0099" in e for e in diagnostics), diagnostics)
        self.assertTrue(any(e.startswith("report.html:2: C-0001") for e in warnings), warnings)
        self.assertTrue(any(e.startswith("report.html:8: C-0001") for e in warnings), warnings)
        self.assertFalse(any(e.startswith(("report.html:3:", "report.html:10:")) for e in warnings), warnings)

    def test_selected_reports_are_audited_under_their_own_names(self):
        self.two_artifacts()
        reports = self.case / "reports"
        reports.mkdir()
        (reports / "branch-a.html").write_text("<p>Источник [A-0001].</p>", encoding="utf-8")
        (reports / "branch-b.html").write_text("<p>Источник [A-0077].</p>", encoding="utf-8")
        (reports / "notes.md").write_text("См. C-0042.\n", encoding="utf-8")
        (self.case / "report.html").write_text("<p>Источник [A-0055].</p>", encoding="utf-8")
        result = self.audit("--report", "reports/branch-a.html", "--report", "reports/branch-b.html",
                            "--report", str(reports / "notes.md"))
        errors = result["errors"]
        self.assertTrue(any(e.startswith("reports/branch-b.html: ссылка на A-0077") for e in errors), errors)
        self.assertTrue(any(e.startswith("reports/notes.md: ссылка на C-0042") for e in errors), errors)
        self.assertFalse(any("branch-a.html" in e or "A-0055" in e for e in errors), errors)
        # Без --report проверяются только корневые отчёты, как раньше.
        self.assertEqual([e for e in self.audit()["errors"] if "ссылка" in e],
                         ["report.html: ссылка на A-0055, которого нет в реестрах"])

    def test_explicit_report_outside_the_case_and_missing_report(self):
        outside = Path(self.tmp.name) / "site" / "branch.html"
        outside.parent.mkdir()
        outside.write_text("<p>Источник [A-0099].</p>", encoding="utf-8")
        errors = self.audit("--report", str(outside), "--report", "reports/absent.html")["errors"]
        self.assertTrue(any(e.startswith(f"{outside}: ссылка на A-0099") for e in errors), errors)
        self.assertIn("reports/absent.html: отчёт не найден", errors)
        self.assertTrue(any("неизвестный вид отчёта" in e
                            for e in self.audit("--report", "notes.txt")["errors"]))
        self.assertEqual(self.audit()["errors"], [])

    def test_search_log_parts_are_combined_and_ids_must_be_unique(self):
        header = (self.case / "search-log.csv").read_text(encoding="utf-8").splitlines()[0]
        parts = self.case / "search-log"
        parts.mkdir()
        (parts / "2026-11.csv").write_text(header + "\nS-0001,,,,,,,,not-found,,,,\n", encoding="utf-8")
        (parts / "2026-12.csv").write_text(header + "\nS-0002,,P-9999,,,,,,not-found,,,,\n", encoding="utf-8")
        result = self.audit("--search-log", "search-log/2026-11.csv", "--search-log", "search-log/2026-12.csv")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["counts"]["searches"], 2)
        self.assertTrue(any("S-0002" in w and "P-9999" in w for w in result["warnings"]), result["warnings"])

        with (parts / "2026-12.csv").open("a", encoding="utf-8") as handle:
            handle.write("S-0001,,,,,,,,not-found,,,,\n")
        errors = self.audit("--search-log", "search-log/2026-11.csv", "--search-log", "search-log/2026-12.csv")["errors"]
        self.assertIn("Дублирующийся ID поиска S-0001: search-log/2026-11.csv, search-log/2026-12.csv", errors)

    def test_optional_search_log_may_be_absent_but_must_be_readable_if_present(self):
        path = self.case / "search-log.csv"
        self.write_bytes_register("search-log.csv", b"S-0001,,,,\xff,,,,not-found,,,,\n")
        proc = self.run_script("audit_evidence.py", "--json")
        self.assertEqual(proc.returncode, 1)
        result = json.loads(proc.stdout)
        self.assertTrue(any("search-log.csv: не удалось прочитать как UTF-8" in e for e in result["errors"]))
        self.assertNotIn("artifacts_without_search_rows", result["summary"])
        path.unlink()
        self.assertEqual(self.run_script("audit_evidence.py", "--json").returncode, 0)
        path.mkdir()
        self.assertEqual(self.run_script("audit_evidence.py", "--json").returncode, 1)

    def test_a_find_that_no_claim_rests_on_is_listed_in_the_summary(self):
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.append("search-log.csv", "S-0001,,,,q,,,,found,A-0001,,,")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["summary"]["finds_not_used_in_claims"], ["A-0001"])

        text = self.run_script("audit_evidence.py").stdout
        self.assertIn("не опирается ни одно утверждение или связь: A-0001", text)

        # A claim that rests on the find takes it off the list.
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="G1", status="single-source"))
        self.assertEqual(self.audit()["summary"]["finds_not_used_in_claims"], [])

    def test_a_relationship_or_a_contradicting_role_also_uses_a_find(self):
        for number in (1, 2, 3):
            self.append("artifact-register.csv", ARTIFACT.format(id=f"A-000{number}", group=f"G{number}", claims=""))
        self.append("search-log.csv", "S-0001,,,,q,,,,found,A-0001;A-0002;A-0003,,,")
        self.append("relationship-register.csv", RELATION.format(
            id="R-0001", claims="", artifacts="A-0001", groups="G1", status="single-source"))
        self.append("claims-register.csv", CLAIM.format(
            id="C-0001", artifacts="", groups="", status="contradicted").replace(",contradicted,", "A-0002,contradicted,"))
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["summary"]["finds_not_used_in_claims"], ["A-0003"])

    def test_an_unnamed_or_unfound_artifact_stays_off_the_list(self):
        self.append("artifact-register.csv",
                    ARTIFACT.format(id="A-0001", group="G1", claims="").replace(",P-0001,", ",,"))
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0002", group="G2", claims=""))
        self.append("search-log.csv", "S-0001,,,,q,,,,found,A-0001,,,", "S-0002,,,,q,,,,lead,A-0002,,,")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["summary"]["finds_not_used_in_claims"], [])

    def test_partial_log_selection_checks_readable_rows_without_claiming_missing_links(self):
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.append("search-log.csv", "S-0001,,,,q,,,,not-found,,,,")
        (self.case / "bad.csv").write_bytes(b"search_id,result_status,artifact_ids\nS-0002,found,\xff\n")
        for part in ("bad.csv", "missing.csv", "../outside.csv"):
            with self.subTest(part=part):
                proc = self.run_script("audit_evidence.py", "--json", "--search-log", "search-log.csv",
                                       "--search-log", part)
                self.assertEqual(proc.returncode, 1)
                result = json.loads(proc.stdout)
                self.assertTrue(any(part in e for e in result["errors"]))
                self.assertEqual(result["counts"]["searches"], 1)
                self.assertEqual(result["warnings"], [])
                self.assertNotIn("artifacts_without_search_rows", result["summary"])

    def test_external_relative_report_is_relative_to_the_case(self):
        report = self.case.parent / "branch.html"
        report.write_text("<p>Source [A-0099].</p>", encoding="utf-8")
        errors = self.audit("--report", "../branch.html")["errors"]
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(str(report.resolve()), errors[0])
        self.assertIn("A-0099", errors[0])

    def test_repeated_report_and_log_aliases_are_read_once(self):
        report = self.case / "report.html"
        report.write_text("<p>[illegible] Source [A-0099].</p>", encoding="utf-8")
        self.append("search-log.csv", "S-0001,,,,,,,,not-found,,,,")
        result = self.audit("--report", "report.html", "--report", str(report),
                            "--search-log", "search-log.csv", "--search-log", str(self.case / "search-log.csv"))
        self.assertEqual(len(result["errors"]), 1, result["errors"])
        self.assertEqual(result["counts"]["searches"], 1)
        self.assertEqual(result["summary"]["report_markers"].get("неразборчиво"), 1)

    def test_search_log_part_must_exist_and_stay_in_the_case(self):
        outside = Path(self.tmp.name) / "other.csv"
        outside.write_text((self.case / "search-log.csv").read_text(encoding="utf-8"), encoding="utf-8")
        errors = self.audit("--search-log", "search-log/absent.csv", "--search-log", "../other.csv",
                            "--search-log", str(outside))["errors"]
        self.assertIn("search-log/absent.csv: журнал поиска не найден", errors)
        self.assertIn("--search-log ../other.csv: путь вне папки дела", errors)
        self.assertIn(f"--search-log {outside}: путь вне папки дела", errors)

    def test_duplicate_search_id_in_the_default_log_and_linked_part(self):
        self.append("search-log.csv", "S-0001,,,,,,,,not-found,,,,", "S-0001,,,,,,,,not-found,,,,")
        self.assertIn("Дублирующийся ID поиска S-0001: search-log.csv", self.audit()["errors"])
        outside = Path(self.tmp.name) / "other.csv"
        outside.write_text("search_id,result_status,artifact_ids\n", encoding="utf-8")
        try:
            os.symlink(outside, self.case / "linked.csv")
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symbolic links unavailable: {exc}")
        self.assertIn("linked.csv: журнал поиска ведёт за пределы папки дела",
                      self.audit("--search-log", "linked.csv")["errors"])

    def test_historical_inline_status_does_not_fail_default_audit(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="corroborated"))
        self.append("final-report.md", "История: ранее было (C-0001, hypothesis, moderate).")
        proc = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"),
                               "--case-dir", str(self.case), "--json"],
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["errors"], [])
        self.assertTrue(any("возможное расхождение" in w for w in result["warnings"]))

    def test_markdown_like_html_prose_is_not_a_hard_status_gate(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="single-source"))
        (self.case / "report.html").write_text(
            "<p>Историческая цитата:</p><pre>| C-0001 | corroborated |</pre>", encoding="utf-8")
        self.assertEqual(self.audit()["errors"], [])

    def test_html_attributes_and_entities_preserve_real_text_and_source_lines(self):
        raw = ('<p title="> C-0099">A-0001&#10; shown</p>\n'
               '<script>const secret = "C-0088";</script><!-- A-0077 -->\n'
               '<table><tr><td>C-0001</td><td title="> R-0099">HYPOTHESIS (HIGH)</td></tr></table>')
        parsed = ReportHTMLReader(raw)
        self.assertEqual(parsed.text().count("\n"), 2)
        self.assertIn("A-0001", parsed.text())
        self.assertFalse(any(value in parsed.text() for value in ("C-0099", "C-0088", "A-0077", "R-0099")))
        self.assertEqual(parsed.rows, [(3, ["C-0001", "HYPOTHESIS (HIGH)"])])


    def test_summary_counts_open_items(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001", groups="", status="hypothesis"))
        self.append("final-report.md", "Фамилия [неразборчиво], отец [предположительно: Пётр].")
        self.append("final-report.md", "Surname [illegible], place [tentative: Odessa].")
        summary = self.audit()["summary"]
        self.assertEqual(summary["claims_by_status"], {"hypothesis": 1})
        self.assertEqual(summary["report_markers"], {"неразборчиво": 2, "предположительно": 2})

    def test_skipped_digest_counts_and_unresolved_ids(self):
        folder = self.case / "pages"
        folder.mkdir()
        (folder / "scan.jpg").write_bytes(b"scan")
        (folder / "a; b.jpg").write_bytes(b"image")
        locators = ["https://example.invalid/item;parameter", "", "pages/scan.jpg", "pages/*.jpg",
                    "missing; pages/scan.jpg; https://example.invalid/id", "pages/a; b.jpg",
                    str((folder / "scan.jpg").resolve()), "pages", "../outside.jpg", "~/private.jpg"]
        for n, locator in enumerate(locators, 1):
            aid = f"A-{n:04}"
            self.append("artifact-register.csv", ARTIFACT.format(id=aid, group=f"G{n}", claims=""))
            self.update_row("artifact-register.csv", aid, source_url_or_path=locator)
        result = self.audit("--verify-local-files")
        self.assertFalse(result["errors"] or result["warnings"], result)
        counts = result["summary"]["local_files"]
        self.assertEqual(counts["skipped"], 10)
        self.assertEqual(counts["without_local_target"], 2)
        self.assertEqual(counts["without_digest"], 8)
        self.assertEqual(counts["unresolved_without_digest"], ["A-0004", "A-0008", "A-0009", "A-0010"])
        self.update_row("artifact-register.csv", "A-0003", sha256="bad")
        result = self.audit("--verify-local-files")
        self.assertEqual(result["summary"]["local_files"], counts)
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("A-0003", result["warnings"][0])

    def test_unhashed_files_do_not_follow_links_or_probe_outside_the_case(self):
        outside = self.case.parent / "outside.jpg"
        outside.write_bytes(b"outside")
        locators = [str(outside.resolve()), "../outside.jpg", "linked/outside.jpg", "alias.jpg"]
        if os.name != "nt":  # Windows symlinks can require an elevated account.
            (self.case / "linked").symlink_to(self.case.parent, target_is_directory=True)
            (self.case / "alias.jpg").symlink_to(outside)
        ids = []
        for n, locator in enumerate(locators, 1):
            ids.append(f"A-{n:04}")
            self.append("artifact-register.csv", ARTIFACT.format(id=ids[-1], group=f"G{n}", claims=""))
            self.update_row("artifact-register.csv", ids[-1], source_url_or_path=locator)
        result = self.audit("--verify-local-files")
        self.assertFalse(result["errors"] or result["warnings"], result)
        self.assertEqual(result["summary"]["local_files"]["unresolved_without_digest"], ids)

    def test_verify_local_files_detects_changes_and_missing_files_only_on_request(self):
        path = self.case / "scan with spaces.bin"
        path.write_bytes(b"first version")
        digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=digest,
                        source_url_or_path=f"https://example.invalid/folio ; {path.name}")
        self.assertEqual(self.audit("--verify-local-files")["summary"]["local_files"]["matched"], 1)

        path.write_bytes(b"second version")
        normal = self.audit()
        self.assertFalse(normal["errors"] or normal["warnings"])
        self.assertNotIn("local_files", normal["summary"])
        changed = self.audit("--verify-local-files")
        self.assertEqual(changed["summary"]["local_files"]["mismatched"], 1)
        self.assertIn("A-0001", changed["errors"][0])

        path.unlink()
        missing = self.audit("--verify-local-files")
        self.assertEqual(missing["summary"]["local_files"]["unavailable"], 1)
        self.assertIn("A-0001", missing["warnings"][0])

    def test_local_checks_honor_snapshot_provenance_and_split_locators(self):
        snapshot = self.case / "snapshot.json"
        snapshot.write_bytes(b"index entry")
        digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
        copy = self.case / "original.bin"
        copy.write_bytes(b"original")
        register = self.case / "artifact-register.csv"
        header = register.read_text(encoding="utf-8").replace("source_url_or_path", "source_url,local_path")
        fields = next(csv.reader([header.strip()]))
        with register.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            note = f"source_key=synthetic; snapshot={snapshot.name}"
            for index, (local, notes, sha) in enumerate([
                (str(copy), note, digest),                           # older register_search snapshot
                (str(copy), note + "; sha256_of=snapshot; reviewed", digest),
                (str(copy), note + f"; sha256_of={copy}", hashlib.sha256(copy.read_bytes()).hexdigest()),
                (str(copy), note + "; local_copy_hash=unavailable", hashlib.sha256(copy.read_bytes()).hexdigest()),
                ("", "", digest),                                   # remote-only, no hash target
                (str(copy), "", ""),                                # no reference digest
            ], 1):
                writer.writerow(dict(artifact_id=f"A-{index:04}", independence_group=f"G{index}", sha256=sha,
                                     local_path=local, source_url="https://example.invalid/item", access_notes=notes))
        checked = self.audit("--verify-local-files")
        self.assertFalse(checked["warnings"] or checked["errors"])
        self.assertEqual(checked["summary"]["local_files"]["matched"], 4)
        self.assertEqual(checked["summary"]["local_files"]["skipped"], 2)

    def test_unavailable_snapshot_does_not_fall_back_to_a_matching_copy(self):
        path = self.case / "scan.bin"
        path.write_bytes(b"identical bytes")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=digest, source_url_or_path=path.name,
                        access_notes="source_key=synthetic; snapshot=missing.json; sha256_of=snapshot")
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["unavailable"], 1)
        self.assertIn("missing.json", checked["warnings"][0])

    def test_explicit_copy_hash_target_does_not_fall_back_to_another_file(self):
        copy = self.case / "different.bin"
        copy.write_bytes(b"expected bytes")
        digest = hashlib.sha256(copy.read_bytes()).hexdigest()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=digest, source_url_or_path=copy.name,
                        access_notes="source_key=synthetic; snapshot=note.json; sha256_of=original.bin")
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["unavailable"], 1)
        self.assertIn("original.bin", checked["warnings"][0])
        (self.case / "original.bin").write_bytes(b"expected bytes")
        copy.write_bytes(b"different bytes")
        self.assertEqual(self.audit("--verify-local-files")["summary"]["local_files"]["matched"], 1)

    def test_locator_listing_several_files_matches_the_digest_of_one_of_them(self):
        (self.case / "crop.jpg").write_bytes(b"crop")
        (self.case / "full.jpg").write_bytes(b"full page")
        digest = hashlib.sha256(b"full page").hexdigest()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=digest,
                        source_url_or_path="crop.jpg; full.jpg; https://example.invalid/folio")
        checked = self.audit("--verify-local-files")
        self.assertFalse(checked["warnings"] or checked["errors"])
        self.assertEqual(checked["summary"]["local_files"]["matched"], 1)

        (self.case / "full.jpg").write_bytes(b"edited page")
        changed = self.audit("--verify-local-files")
        self.assertEqual(changed["errors"], [])
        self.assertEqual(changed["summary"]["local_files"]["unattributed"], 1)
        self.assertIn("A-0001", changed["warnings"][0])
        self.assertIn("2 из 2", changed["warnings"][0])

        for name in ("crop.jpg", "full.jpg"):
            (self.case / name).unlink()
        missing = self.audit("--verify-local-files")
        self.assertEqual(missing["summary"]["local_files"]["unavailable"], 1)

    def test_single_local_entry_before_links_is_the_hash_referent(self):
        page = self.case / "page.jpg"
        page.write_bytes(b"page")
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=hashlib.sha256(b"page").hexdigest(),
                        source_url_or_path="page.jpg; https://example.invalid/a; https://example.invalid/b")
        self.assertEqual(self.audit("--verify-local-files")["summary"]["local_files"]["matched"], 1)
        page.write_bytes(b"changed")
        changed = self.audit("--verify-local-files")
        self.assertEqual(changed["summary"]["local_files"]["mismatched"], 1)
        self.assertIn("page.jpg", changed["errors"][0])

    def test_snapshot_hash_referent_is_not_widened_to_listed_files(self):
        (self.case / "a.bin").write_bytes(b"other")
        (self.case / "b.bin").write_bytes(b"expected bytes")
        digest = hashlib.sha256(b"expected bytes").hexdigest()
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=digest, source_url_or_path="a.bin; b.bin",
                        access_notes="source_key=synthetic; snapshot=missing.json; sha256_of=snapshot")
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["unavailable"], 1)
        self.assertEqual(checked["summary"]["local_files"]["matched"], 0)

    def test_url_first_and_sparse_lists_still_check_the_local_copy(self):
        page = self.case / "page.bin"
        page.write_bytes(b"page")
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        digest = hashlib.sha256(b"page").hexdigest()
        for locator in ("https://example.invalid/item; page.bin",
                        "https://example.invalid/item ; page.bin",
                        "; page.bin; ; page.bin; https://example.invalid/item; "):
            with self.subTest(locator=locator):
                self.update_row("artifact-register.csv", "A-0001", sha256=digest,
                                source_url_or_path=locator)
                checked = self.audit("--verify-local-files")
                self.assertEqual(checked["summary"]["local_files"]["matched"], 1)
                self.assertFalse(checked["errors"] or checked["warnings"])
        page.write_bytes(b"changed")
        self.assertEqual(self.audit("--verify-local-files")["summary"]["local_files"]["mismatched"], 1)

    def test_uri_semicolons_do_not_name_local_files(self):
        (self.case / "parameter").write_bytes(b"same bytes")
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=hashlib.sha256(b"same bytes").hexdigest(),
                        source_url_or_path="https://example.invalid/item;parameter")
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["skipped"], 1)
        self.assertFalse(checked["errors"] or checked["warnings"])

    def test_literal_semicolon_filename_and_explicit_path_are_not_widened(self):
        literal = self.case / "full; crop.bin"
        literal.write_bytes(b"full")
        (self.case / "crop.bin").write_bytes(b"crop")
        self.append("artifact-register.csv", ARTIFACT.format(id="A-0001", group="G1", claims=""))
        self.update_row("artifact-register.csv", "A-0001", sha256=hashlib.sha256(b"crop").hexdigest(),
                        source_url_or_path=literal.name)
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["mismatched"], 1)
        self.assertEqual(checked["summary"]["local_files"]["matched"], 0)

        path = self.case / "artifact-register.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames + ["local_path"], list(reader)
        rows[0].update(local_path="missing.bin", source_url_or_path="full; crop.bin")
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["unavailable"], 1)
        self.assertEqual(checked["summary"]["local_files"]["matched"], 0)

    def test_checksum_target_keeps_drive_and_colon_paths_local(self):
        for locator in ("C://scans/page.bin", r"C:\scans\page.bin", "scan:page.bin"):
            self.assertEqual(checksum_target({"source_url_or_path": locator}), locator)

    def test_registered_snapshot_and_copy_are_verified_against_their_own_bytes(self):
        copy = self.case / "copy.bin"; copy.write_bytes(b"synthetic copy")
        payload = {"source": "manual", "source_or_domain": "synthetic", "query": "synthetic", "items": [
            {"id": "snapshot-only", "source_title": "Synthetic note", "source_url": "https://example.invalid/item"}]}
        input_path = self.case / "input.json"

        def register():
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            subprocess.run([sys.executable, str(SCRIPTS / "register_search.py"), "--case-dir", str(self.case),
                            "--input", str(input_path), "--research-goal", "synthetic"], check=True, capture_output=True)

        register()
        path = self.case / "artifact-register.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream); fields = reader.fieldnames; rows = list(reader)
        fields = ["source_url" if f == "source_url_or_path" else f for f in fields] + ["local_path"]
        for row in rows:
            row["source_url"] = row.pop("source_url_or_path"); row["local_path"] = ""
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
        payload["items"] = [{"id": "copy", "source_title": "Synthetic copy", "source_url": "https://example.invalid/item",
                             "local_path": copy.name}]
        register()
        checked = self.audit("--verify-local-files")
        self.assertEqual(checked["summary"]["local_files"]["matched"], 2)
        self.assertEqual(checked["errors"], [])

    def test_multiple_groups_on_one_artifact_report_the_source_of_the_error(self):
        self.two_artifacts()
        self.update_row("artifact-register.csv", "A-0001", independence_group="G1; G2, G3")
        self.append(
            "claims-register.csv",
            CLAIM.format(id="C-0001", artifacts="A-0001", groups="g1;G2;G3;G9", status="corroborated"),
        )
        self.append(
            "relationship-register.csv",
            RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="G1;G9",
                            status="corroborated"),
        )
        result = self.audit()
        self.assertEqual(len(result["errors"]), 3)
        self.assertIn("одну группу", result["errors"][0])
        self.assertTrue(all("G9" in error for error in result["errors"][1:]))
        self.assertEqual(sum("групп: 0" in warning for warning in result["warnings"]), 2)

    def test_search_summary_lists_unlinked_artifacts_only_with_readable_search_log(self):
        self.two_artifacts()
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="A-0001;A-0002", groups="", status="hypothesis"))
        self.append("search-log.csv", "S-0001,,,,q,,,,found,A-0001,,,")
        result = self.audit()
        self.assertEqual(result["summary"]["artifacts_without_search_rows"], ["A-0002"])
        self.assertFalse(result["errors"] or result["warnings"])
        self.append("search-log.csv", "S-0002,malformed")
        self.assertNotIn("artifacts_without_search_rows", self.audit()["summary"])
        (self.case / "search-log.csv").unlink()
        self.assertNotIn("artifacts_without_search_rows", self.audit()["summary"])

    def test_warns_for_unrecognised_nonempty_confidence(self):
        self.append("claims-register.csv",
                    CLAIM.format(id="C-0001", artifacts="", groups="", status="hypothesis"))
        self.append(
            "relationship-register.csv",
            RELATION.format(id="R-0001", claims="C-0001", artifacts="", groups="", status="hypothesis"),
        )
        self.update_row("claims-register.csv", "C-0001", confidence="medium-high")
        self.update_row("relationship-register.csv", "R-0001", confidence="very low")
        result = self.audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["warnings"]), 2)
        self.assertIn("C-0001: confidence 'medium-high'", result["warnings"][0])
        self.assertIn("R-0001: confidence 'very low'", result["warnings"][1])
        self.update_row("claims-register.csv", "C-0001", confidence="")
        self.update_row("relationship-register.csv", "R-0001", confidence="high")
        self.assertEqual(self.audit()["warnings"], [])


if __name__ == "__main__":
    unittest.main()
