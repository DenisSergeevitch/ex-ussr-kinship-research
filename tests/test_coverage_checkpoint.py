"""Replay a split local journal against stale plans and explicit assignments."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from scripts import coverage_checkpoint as cp


class Checkpoint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        self.write("person-register", [{"person_id": "P-1"}, {"person_id": "P-10"}])
        self.write("artifact-register", [{"artifact_id": "A-1", "person_ids": "P-1"},
                                         {"artifact_id": "A-2", "person_ids": "P-10"}])
        self.write("search-log", [])
        self.scope = {"person": "P-1", "year": 1875, "record": "parish"}
        self.token = cp.sf.marker(self.scope, "citation", "copy.pdf")
        self.plan = self.case / "saved.json"
        self.data = {"scope": self.scope, "questions": [], "routes": [],
                     "citations": [{"marker": self.token, "locator": "copy.pdf", "state": "inspect-find"}]}
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")

    def write(self, name, rows, out=None):
        with (Path(cp.__file__).parents[1] / "assets" / (name + ".csv")).open(encoding="utf-8-sig") as f:
            fields = next(csv.reader(f))
        path = self.case / (out or (name + ".csv"))
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def row(self, sid, **kw):
        row = dict(search_id=sid, target_person_ids="P-1", filters=self.token, query="1875 p. 12",
                   source_or_domain="copy.pdf", result_status="not-found")
        row.update(kw)
        return row

    def test_conflict_across_logs_and_repeated_plan(self):
        self.write("search-log", [self.row("S-1", result_status="found", artifact_ids="A-1")])
        log = self.write("search-log", [self.row("S-2")], "more.csv")
        before = {p: p.read_bytes() for p in self.case.iterdir()}
        view = cp.checkpoint(self.case, [self.plan, self.plan], logs=[log])
        self.assertEqual(view["counts"], {"review-history": 1})
        self.assertEqual(view["checks"][0]["attempts"], ["S-1", "S-2"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.case.iterdir()})
        self.write("search-log", [self.row("S-1")], "more.csv")
        with self.assertRaises(ValueError):
            cp.checkpoint(self.case, [self.plan], logs=[log])

    def test_scoped_states_and_blockers(self):
        for state, changes in (("blocked", {"blocker": "login"}), ("partial", {"result_status": "partial"}),
                               ("review-attempt", {"result_status": "found", "artifact_ids": "A-2"}),
                               ("review-attempt", {"source_or_domain": "another.pdf"}),
                               ("review-attempt", {"query": ""}), ("searched-scope-only", {}),
                               ("review-context", {"filters": self.token + "x"})):
            with self.subTest(changes=changes):
                self.write("search-log", [self.row("S-1", **changes)])
                check = cp.checkpoint(self.case, [self.plan])["checks"][0]
                self.assertEqual(check["state"], state)
                if "source_or_domain" in changes:
                    self.assertEqual(check["verify_source"], ["S-1"])

    def test_other_people_and_missing_targets_do_not_count(self):
        self.write("search-log", [self.row("S-1", target_person_ids="P-10"), self.row("S-2", target_person_ids="")])
        view = cp.checkpoint(self.case, [self.plan])
        self.assertEqual(view["counts"], {"no-linked-check": 1})
        self.assertEqual(view["checks"][0]["other_or_unassigned"], ["S-1", "S-2"])
        self.assertEqual(view["unassigned"], ["S-2"])

    def test_assignment_marker_and_replay(self):
        tasks = self.case / "tasks.json"
        tasks.write_text(json.dumps([dict(person="P-1", key=k, question="Read", locator="copy.pdf")
                                     for k in ("birth", "marriage")]), encoding="utf-8")
        first, second = cp.checkpoint(self.case, [], [tasks])["checks"]
        self.assertNotEqual(first["marker"], second["marker"])
        self.assertEqual(first["key"], "birth")
        self.write("search-log", [self.row("S-1", filters=json.dumps({"followups": [first["marker"]]}))])
        view = cp.checkpoint(self.case, [], [tasks])
        self.assertEqual(view["counts"], {"searched-scope-only": 1, "review-context": 1})

    def test_anchor_must_still_belong_to_target(self):
        self.scope["artifact"] = "A-1"
        self.data["citations"][0]["marker"] = cp.sf.marker(self.scope, "citation", "copy.pdf")
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        cp.checkpoint(self.case, [self.plan])
        self.write("person-register", [{"person_id": "P-1", "source_artifact_ids": "A-1"}])
        self.write("artifact-register", [{"artifact_id": "A-1", "person_ids": ""}])
        self.write("search-log", [self.row("S-1", filters=self.data["citations"][0]["marker"],
                                           result_status="found", artifact_ids="A-1")])
        self.assertEqual(cp.checkpoint(self.case, [self.plan])["counts"], {"inspect-find": 1})
        for rows in ([], [{"artifact_id": "A-1", "person_ids": "P-10"}]):
            self.write("artifact-register", rows)
            with self.assertRaisesRegex(ValueError, "anchor"):
                cp.checkpoint(self.case, [self.plan])

    def test_new_citation_survives_either_plan_order(self):
        url = "https://example.org"
        self.data["routes"] = [{"url": url, "label": "Portal", "reason": "terms",
                                "marker": cp.sf.marker(self.scope, "route", [url, "Portal"])}]
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        second = self.case / "fresh.json"
        self.data["routes"][0]["reason"] = "cited-host"
        second.write_text(json.dumps(self.data), encoding="utf-8")
        for paths in ([second, self.plan], [self.plan, second]):
            view = cp.checkpoint(self.case, paths)
            self.assertEqual(view["optional_routes"], 0)
            self.assertEqual([c["reason"] for c in view["checks"] if c["kind"] == "route"], ["cited-host"])

    def test_archive_review_flag_survives_replay(self):
        token = cp.sf.marker(self.scope, "archival", "source-key")
        self.data["archival_citations"] = [{"key": "source-key", "locator": "ГАСО",
                                           "marker": token, "verify_repository": True}]
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        view = cp.checkpoint(self.case, [self.plan])
        self.assertTrue(next(c for c in view["checks"] if c["marker"] == token)["verify_repository"])

    def test_optional_routes_and_stale_scope(self):
        url = "https://example.org"
        self.data["routes"] = [{"url": url, "label": "Portal", "reason": "regional",
                                "marker": cp.sf.marker(self.scope, "route", [url, "Portal"])}]
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertEqual(cp.checkpoint(self.case, [self.plan])["optional_routes"], 1)
        self.assertEqual(len(cp.checkpoint(self.case, [self.plan], full=True)["checks"]), 2)
        self.scope["year"] += 1
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        with self.assertRaises(ValueError):
            cp.checkpoint(self.case, [self.plan])
