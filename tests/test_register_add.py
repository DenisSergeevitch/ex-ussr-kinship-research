"""register_add.py tests on a temporary case made by init_case.py."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import register_search  # noqa: E402
import research_common  # noqa: E402


class RegisterAddCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.case = Path(self.tmp.name) / "case"
        subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(self.case),
                        "--research-question", "q"], check=True, capture_output=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def add(self, register, rows, *extra):
        proc = subprocess.run([sys.executable, str(SCRIPTS / "register_add.py"), "--case-dir", str(self.case),
                               "--register", register, "--json", "-", *extra],
                              input=json.dumps(rows, ensure_ascii=False), capture_output=True, encoding="utf-8",
                              env={**os.environ, "KINSHIP_LANG": "en"})
        return proc.returncode, json.loads(proc.stdout) if proc.stdout.strip() else {}, proc.stderr

    def rows(self, name):
        with (self.case / name).open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_assigns_next_ids_and_writes(self) -> None:
        code, out, err = self.add("person", [{"preferred_label": "A"}, {"preferred_label": "B"}])
        self.assertEqual(code, 0, err)
        self.assertEqual(out["assigned_ids"], ["P-0001", "P-0002"])
        code, out, _ = self.add("person", {"preferred_label": "C"})
        self.assertEqual(out["assigned_ids"], ["P-0003"])
        self.assertEqual([r["person_id"] for r in self.rows("person-register.csv")], ["P-0001", "P-0002", "P-0003"])

    def test_rejects_duplicate_and_unknown_field(self) -> None:
        self.add("person", {"preferred_label": "A"})
        code, out, _ = self.add("person", {"person_id": "P-0001", "preferred_label": "dup"})
        self.assertEqual(code, 1)
        self.assertTrue(any("already exists" in p for p in out["problems"]))
        code, out, _ = self.add("person", {"preferred_label": "x", "no_such_field": "1"})
        self.assertEqual(code, 1)
        self.assertTrue(any("unknown fields" in p for p in out["problems"]))
        self.assertEqual(len(self.rows("person-register.csv")), 1)

    def test_claim_group_must_be_backed_by_artifact(self) -> None:
        self.add("person", {"preferred_label": "A"})
        code, _, err = self.add("artifact", {"source_title": "doc", "person_ids": "P-0001",
                                             "independence_group": "DOC-1", "related_claim_ids": "C-0001"})
        self.assertEqual(code, 0, err)
        code, out, _ = self.add("claim", {"claim_text": "t", "subject_person_ids": "P-0001", "artifact_ids": "A-0001",
                                          "supporting_independence_groups": "OTHER", "status": "single-source"})
        self.assertEqual(code, 1)
        self.assertTrue(any("OTHER" in p for p in out["problems"]))
        code, out, err = self.add("claim", {"claim_text": "t", "subject_person_ids": "P-0001", "artifact_ids": "A-0001",
                                            "supporting_independence_groups": "DOC-1", "status": "single-source",
                                            "confidence": "moderate"})
        self.assertEqual(code, 0, err)
        self.assertEqual(out["assigned_ids"], ["C-0001"])

    def test_missing_reference_and_dry_run(self) -> None:
        code, out, _ = self.add("artifact", {"source_title": "doc", "person_ids": "P-0099", "independence_group": "G"})
        self.assertEqual(code, 1)
        self.assertTrue(any("P-0099" in p for p in out["problems"]))
        self.add("person", {"preferred_label": "A"})
        code, out, _ = self.add("artifact", {"source_title": "doc", "person_ids": "P-0001", "independence_group": "G"},
                                "--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(out["written"])
        self.assertEqual(self.rows("artifact-register.csv"), [])

    def test_artifact_requires_single_group(self) -> None:
        code, out, _ = self.add("artifact", {"source_title": "doc", "independence_group": "A;B"})
        self.assertEqual(code, 1)
        code, out, _ = self.add("artifact", {"source_title": "doc"})
        self.assertEqual(code, 1)
        self.assertTrue(any("independence_group" in p for p in out["problems"]))


if __name__ == "__main__":
    unittest.main()


class SharedRegisterLock(RegisterAddCase):
    """register_add.py and register_search.py must exclude each other."""

    def test_register_add_refuses_while_another_writer_holds_the_lock(self) -> None:
        before = self.rows("person-register.csv")
        with research_common.register_lock(self.case):
            code, out, err = self.add("person", [{"preferred_label": "A"}])
        self.assertEqual(code, 2)
        self.assertIn(research_common.REGISTER_LOCK, err)
        self.assertEqual(self.rows("person-register.csv"), before)
        code, out, err = self.add("person", [{"preferred_label": "A"}])
        self.assertEqual(code, 0, err)

    def test_register_search_refuses_while_register_add_lock_is_held(self) -> None:
        source = Path(self.tmp.name) / "manual.json"
        source.write_text(json.dumps({"source": "manual", "source_or_domain": "example.org", "query": {"q": "x"},
                                      "items": [{"id": "x-1", "source_title": "Условная запись",
                                                 "source_url_or_path": "https://example.org/x-1"}]},
                                     ensure_ascii=False), encoding="utf-8")
        with research_common.register_lock(self.case):
            with self.assertRaises(research_common.SourceError):
                register_search.register(self.case, source, "Проверка блокировки")
        self.assertEqual(self.rows("artifact-register.csv"), [])
        self.assertEqual(register_search.register(self.case, source, "После блокировки")["added_artifacts"], 1)

    def test_every_register_writer_takes_the_shared_lock(self) -> None:
        for script in sorted(SCRIPTS.glob("*.py")):
            text = script.read_text(encoding="utf-8")
            if script.name == "research_common.py" or "save_register(" not in text:
                continue
            with self.subTest(script=script.name):
                self.assertIn("register_lock(", text)
                self.assertNotRegex(text, r"state_lock\([^)]*register")

