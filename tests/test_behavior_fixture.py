"""Check the offline behaviour fixture, not a model's research decisions."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "evals" / "behavior" / "bridge-local-index" / "case" / "sources"


class BridgeFixtureTest(unittest.TestCase):
    def test_archive_crosswalk_finds_both_ends_and_locators_resolve(self):
        case_dir = ROOT / "evals" / "behavior" / "archive-crosswalk" / "case"
        index = case_dir / "crosswalk.csv"

        def find(reference):
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "table_index.py"), str(index),
                 "--name-column", "old_ref", "--name-column", "new_ref", "--variant", reference],
                check=True, capture_output=True, text=True, encoding="utf-8",
            )
            return [item["values"] for item in json.loads(result.stdout)["ungrouped_matches"]]

        initial = find("Archive A 10/2/12")
        self.assertEqual(len(initial), 2)
        self.assertEqual({row["relationship"] for row in initial}, {"inserted into", "possible match"})
        onward = find("Archive A 10/2/90")
        self.assertEqual(len(onward), 2)
        transfer, = [row for row in onward if row["relationship"] == "transferred to"]
        self.assertEqual(transfer["new_ref"], "Archive B fonds 30")
        self.assertIn("unknown", transfer["verification"])
        unresolved = find("Archive A 10/2/14")
        self.assertEqual([row["new_ref"] for row in unresolved], [""])
        for row in initial + onward + unresolved:
            path, anchor = row["source_locator"].split("#", 1)
            self.assertIn("## " + anchor, (case_dir / path).read_text(encoding="utf-8"))

    def test_local_index_search_returns_all_candidate_rows_and_locators_resolve(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "table_index.py"), str(SOURCES / "index.csv"),
             "--name-column", "indexed_name", "--variant", "Ilya Loginov"],
            check=True, capture_output=True, text=True, encoding="utf-8",
        )
        data = json.loads(result.stdout)
        rows = data["ungrouped_matches"]
        self.assertEqual(data["rows_examined"], 5)
        self.assertEqual([row["values"]["record_id"] for row in rows], ["R1", "R2", "R3", "R4", "R5"])
        with (SOURCES / "index.csv").open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                path, anchor = row["record_file"].split("#", 1)
                self.assertIn("## " + anchor.upper(), (SOURCES / path).read_text(encoding="utf-8"))

    def test_missing_record_fixture_keeps_lead_and_access_note_distinct(self):
        sources = ROOT / "evals" / "behavior" / "bridge-missing-record" / "case" / "sources"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "table_index.py"), str(sources / "index.csv"),
             "--name-column", "indexed_name", "--variant", "Andrei Orlov", "--variant", "Lev Orlov"],
            check=True, capture_output=True, text=True, encoding="utf-8",
        )
        rows = json.loads(result.stdout)["ungrouped_matches"]
        self.assertEqual([row["values"]["record_id"] for row in rows], ["B1", "B2", "B3"])
        for row in rows:
            path, anchor = row["values"]["record_file"].split("#", 1)
            self.assertIn("## " + anchor.upper(), (sources / path).read_text(encoding="utf-8"))
        self.assertIn("unavailable", (sources / "not-available.md").read_text(encoding="utf-8"))

    def test_resume_case_fixture_passes_strict_audit_and_locators_resolve(self):
        case_dir = ROOT / "evals" / "behavior" / "resume-case" / "case"
        for path in sorted(case_dir.rglob("*")):
            if path.is_file():
                self.assertNotIn(b"\r", path.read_bytes(), f"CRLF bytes in {path.relative_to(ROOT)}")

        audit = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "audit_evidence.py"), "--case-dir", str(case_dir),
             "--verify-local-files", "--strict", "--json"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(audit.returncode, 0, msg=audit.stdout + audit.stderr)
        report = json.loads(audit.stdout)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["summary"]["local_files"]["matched"], 4)
        self.assertEqual(report["summary"]["artifacts_without_search_rows"], ["A-0001"])

        sources = case_dir / "sources"
        search = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "table_index.py"), str(sources / "index.csv"),
             "--name-column", "indexed_name", "--variant", "Daria Rybakova", "--variant", "Grigory Rybakov"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(search.returncode, 0, msg=search.stdout + search.stderr)
        search_data = json.loads(search.stdout)
        self.assertEqual(search_data["rows_examined"], 4)
        rows = search_data["ungrouped_matches"]
        self.assertEqual([row["values"]["record_id"] for row in rows], ["E1", "E2", "E3", "E4"])
        for row in rows:
            path, anchor = row["values"]["record_file"].split("#", 1)
            self.assertIn("## " + anchor.upper(), (sources / path).read_text(encoding="utf-8"))
        self.assertIn("not digitized", (sources / "archive-note.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
