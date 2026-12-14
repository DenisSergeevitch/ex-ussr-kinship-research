"""Check selection and boundaries on a realistic interrupted research log."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "coverage_view.py"
FIELDS = ["search_id", "target_person_ids", "research_goal", "query", "source_or_domain", "filters",
          "result_status", "artifact_ids", "blocker", "next_step", "extra"]


class CoverageViewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "search-log.csv"

    def write(self, rows):
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def run_view(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.path), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_partial_catalog_blocked_and_unassigned_stay_distinct(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1; P-2", "source_or_domain": "archive catalog",
             "query": "1888", "result_status": "found", "next_step": "find scans"},
            {"search_id": "S-2", "target_person_ids": "P-1", "source_or_domain": "transcription",
             "query": "1888", "filters": "surname only; incomplete index", "result_status": "not-found"},
            {"search_id": "S-3", "target_person_ids": "P-1", "source_or_domain": "alternate copy",
             "result_status": "blocked", "blocker": "login", "extra": "1888 page not read"},
            {"search_id": "S-4", "source_or_domain": "notes", "query": "1888", "next_step": "identify target"},
            {"search_id": "S-5", "target_person_ids": "P-10", "query": "1888"},
        ])
        before = self.path.read_bytes()
        run = self.run_view("--person", "P-1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-2", "S-3"])
        self.assertEqual(view["selected"][1]["row"]["filters"], "surname only; incomplete index")
        self.assertEqual(view["selected"][2]["row"]["extra"], "1888 page not read")
        self.assertEqual(view["unassigned"][0]["row"]["search_id"], "S-4")
        self.assertEqual(view["inputs"][0]["excluded_other_person"], 1)
        self.assertEqual(self.path.read_bytes(), before)
        narrowed = json.loads(self.run_view("--person", "P-1", "--term", "alternate", "--term", "notes").stdout)
        self.assertEqual([x["row"]["search_id"] for x in narrowed["selected"]], ["S-3"])
        self.assertEqual(narrowed["unassigned"][0]["row"]["search_id"], "S-4")
        self.assertEqual([x["row"]["search_id"] for x in narrowed["context"]], ["S-1", "S-2"])

    def test_short_old_log_preserves_missing_columns_and_unknown_targets(self):
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["search_id", "target_person_ids", "query", "result_status"])
            writer.writeheader()
            writer.writerow({"search_id": "S-1", "target_person_ids": "P-1", "query": "old index", "result_status": "not-found"})
        run = self.run_view("--person", "P-1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertIn("filters", view["inputs"][0]["missing_columns"])
        self.assertNotIn("filters", view["selected"][0]["row"])
        self.path.write_text("search_id,query\nS-1,old record\n", encoding="utf-8")
        view = json.loads(self.run_view("--person", "P-1").stdout)
        self.assertIn("target_person_ids", view["inputs"][0]["missing_columns"])
        self.assertEqual(view["selected"], [])
        self.assertEqual(view["unassigned"][0]["row"]["search_id"], "S-1")

    def test_time_filter_retains_corrections_and_other_person_mentions(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1", "query": "catalog 1887–1889"},
            {"search_id": "S-2", "target_person_ids": "P-1", "query": "1888 indexed names"},
            {"search_id": "S-3", "target_person_ids": "P-1", "query": "correction to S-2"},
            {"search_id": "S-4", "target_person_ids": "P-2", "query": "P-1 is named as parent"},
            {"search_id": "S-5", "target_person_ids": "P-2", "query": "P-10 and other family"},
            {"search_id": "S-6", "target_person_ids": "P-3", "query": "1888 alternate parish"},
            {"search_id": "S-7", "query": "untargeted correction"},
        ])
        view = json.loads(self.run_view("--person", "P-1", "--term", "1888").stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])
        self.assertEqual([x["row"]["search_id"] for x in view["context"]], ["S-1", "S-3"])
        self.assertEqual([x["row"]["search_id"] for x in view["related"]], ["S-4", "S-6"])
        self.assertEqual(view["related"][0]["match_reasons"], ["person_id_in_text"])
        self.assertEqual(view["related"][1]["match_reasons"], ["term"])
        self.assertEqual([x["row"]["search_id"] for x in view["unassigned"]], ["S-7"])
        self.assertEqual(view["inputs"][0]["excluded_other_person"], 1)

    def test_separate_cases_allow_duplicate_ids_but_not_duplicate_within_a_log(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1", "query": "case one"}])
        second = Path(self.temp.name) / "other.csv"
        with second.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow({"search_id": "S-1", "target_person_ids": "P-1", "query": "case two"})
        args = [sys.executable, str(SCRIPT), str(self.path), str(second), "--person", "P-1"]
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
        run = subprocess.run(args + ["--separate-cases"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["query"] for x in view["selected"]], ["case one", "case two"])
        self.assertNotEqual(view["selected"][0]["log"], view["selected"][1]["log"])
        self.write([{"search_id": "S-1"}, {"search_id": "S-1"}])
        self.assertNotEqual(self.run_view("--person", "P-1", "--separate-cases").returncode, 0)

    def test_rejects_malformed_and_duplicate_rows_without_partial_output(self):
        self.write([{"search_id": "S-1"}, {"search_id": "S-1"}])
        run = self.run_view("--person", "P-1")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.assertIn("duplicate", run.stderr)
        self.path.write_text(",".join(FIELDS) + "\nshort,row\n", encoding="utf-8")
        self.assertNotEqual(self.run_view("--term", "row").returncode, 0)

    def test_multiple_logs_unicode_multiline_and_search_alternatives(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1", "query": "Коваленко\nЛевчук"}])
        second = Path(self.temp.name) / "second.csv"
        with second.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow({"search_id": "S-2", "target_person_ids": "P-1, P-2", "query": "Ясное"})
        run = subprocess.run([sys.executable, str(SCRIPT), str(self.path), str(second),
                              "--person", "P-1", "--term", "левчук", "--term", "ясное"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-2"])
        self.assertEqual(view["selected"][0]["ending_line"], 3)
        self.assertEqual(len(view["inputs"]), 2)

    def test_exact_reference_distinguishes_longer_call_numbers(self):
        self.write([
            {"search_id": "S-1", "source_or_domain": "Archive (Ф.12/3/1)."},
            {"search_id": "S-2", "query": "Ф.12/3/10, Ф.12/3/1а, Ф.12/3/1/2"},
            {"search_id": "S-3", "query": "АФ.12/3/1, Ф.12/3/1.2, Ф.12/3/1-2, Ф.12/3/1‑а, Ф.12/3/1–2"},
            {"search_id": "S-4", "query": "ф.12/3/1, reverse"},
            {"search_id": "S-5", "query": "ФX12/3/1"},
        ])
        broad = json.loads(self.run_view("--term", "Ф.12/3/1").stdout)
        self.assertEqual([x["row"]["search_id"] for x in broad["selected"]], ["S-1", "S-2", "S-3", "S-4"])
        run = self.run_view("--exact-reference", "Ф.12/3/1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertTrue(view["selection"]["exact_references"])
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-4"])
        self.assertEqual(view["inputs"][0]["excluded_terms"], 3)

    def test_exact_reference_keeps_person_context_and_alternate_citations(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1", "query": "F-7/1/12"},
            {"search_id": "S-2", "target_person_ids": "P-1", "query": "F-7/1/1"},
            {"search_id": "S-3", "target_person_ids": "P-2", "filters": "Ф-7/1/1"},
            {"search_id": "S-4", "query": "F-7/1/1a"},
        ])
        run = self.run_view("--person", "P-1", "--exact-reference", "F-7/1/1", "--exact-reference", "Ф-7/1/1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])
        self.assertEqual([x["row"]["search_id"] for x in view["context"]], ["S-1"])
        self.assertEqual([x["row"]["search_id"] for x in view["related"]], ["S-3"])
        self.assertFalse(view["unassigned"][0]["matches_terms"])

    def test_legacy_pipe_encodes_json_as_utf8(self):
        self.write([{"search_id": "S-1", "query": "Київ 1887–1889"}])
        run = subprocess.run([sys.executable, str(SCRIPT), str(self.path), "--term", "1887"],
                             capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout.decode("utf-8"))["selected"][0]["row"]["query"], "Київ 1887–1889")

    def test_malformed_header_or_empty_selection_rejected(self):
        self.path.write_text("search_id,search_id\n1,2\n", encoding="utf-8")
        run = self.run_view("--person", "P-1")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.write([{"search_id": "S-1"}])
        self.assertNotEqual(self.run_view().returncode, 0)
        self.assertNotEqual(self.run_view("--term", " ").returncode, 0)
        self.assertNotEqual(self.run_view("--exact-reference", " ").returncode, 0)
        self.assertNotEqual(self.run_view("--term", "x", "--exact-reference", "y").returncode, 0)
        self.path.write_bytes(self.path.read_bytes() + b"\x00")
        self.assertNotEqual(self.run_view("--person", "P-1").returncode, 0)

    def test_id_separator_rules_match_case_registers(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1|P-2"},
                    {"search_id": "S-2", "target_person_ids": "P-1; P-2"}])
        view = json.loads(self.run_view("--person", "P-1").stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])

    def test_resumption_fixture_keeps_actual_scopes_and_unassigned(self):
        fixture = SCRIPT.parent.parent / "evals" / "behavior" / "coverage-resumption" / "case" / "search-log.csv"
        run = subprocess.run([sys.executable, str(SCRIPT), str(fixture), "--person", "P-1"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        rows = {item["row"]["search_id"]: item["row"] for item in view["selected"]}
        self.assertEqual(set(rows), {"S-1", "S-2", "S-3", "S-4"})
        self.assertEqual(rows["S-1"]["source_or_domain"], "archive catalog")
        self.assertIn("incompleteness unknown", rows["S-2"]["filters"])
        self.assertIn("frame 25 missing", rows["S-3"]["filters"])
        self.assertEqual(rows["S-4"]["result_status"], "blocked")
        self.assertEqual([x["row"]["search_id"] for x in view["unassigned"]], ["S-5"])


if __name__ == "__main__":
    unittest.main()
