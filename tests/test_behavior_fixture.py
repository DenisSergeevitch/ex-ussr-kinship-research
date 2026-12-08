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


if __name__ == "__main__":
    unittest.main()
