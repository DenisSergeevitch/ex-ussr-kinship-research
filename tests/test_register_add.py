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


class CaseMixin:
    """Temporary case and helpers; defines no tests itself."""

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


class RegisterAddCase(CaseMixin, unittest.TestCase):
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

    def test_artifact_allows_pending_group_but_rejects_multiple_groups(self) -> None:
        code, out, _ = self.add("artifact", {"source_title": "doc", "independence_group": "A;B"})
        self.assertEqual(code, 1)
        code, out, _ = self.add("artifact", {"source_title": "doc"})
        self.assertEqual(code, 0, out)
        row = self.rows("artifact-register.csv")[0]
        self.assertEqual(row["independence_group"], "")
        self.assertEqual(row["directness"], "lead-only")
        self.assertEqual(row["originality"], "unknown")
        self.assertEqual(row["status"], "lead-only")

    def test_unrelated_broken_register_does_not_block_an_append(self) -> None:
        path = self.case / "claims-register.csv"
        original = b"claim_id,claim_id\nC-0001,C-0002\n"
        path.write_bytes(original)
        code, out, err = self.add("person", {"preferred_label": "A"})
        self.assertEqual(code, 0, err)
        self.assertEqual(path.read_bytes(), original)

    def test_malformed_headers_and_new_values_preserve_the_register(self) -> None:
        path = self.case / "person-register.csv"
        original = path.read_bytes()
        code, out, err = self.add("person", {"preferred_label": "invalid\0text"})
        self.assertEqual(code, 1, err)
        self.assertEqual(path.read_bytes(), original)
        for invalid in (b"person_id,notes,notes\nP-0001,first,second\n",
                        b"person_id,notes\nP-0001,invalid\0text\n"):
            with self.subTest(header=invalid.splitlines()[0]):
                path.write_bytes(invalid)
                code, _, err = self.add("person", {"preferred_label": "A"})
                self.assertEqual(code, 2, err)
                self.assertEqual(path.read_bytes(), invalid)



class RegisterFormat(CaseMixin, unittest.TestCase):
    def test_writes_keep_the_register_line_endings_and_bom(self) -> None:
        path = self.case / "person-register.csv"
        # Start from an LF register whatever the checkout's line-ending settings.
        template = path.read_bytes().replace(b"\r\n", b"\n")
        path.write_bytes(template)
        code, _, err = self.add("person", {"preferred_label": "A"})
        self.assertEqual(code, 0, err)
        data = path.read_bytes()
        self.assertNotIn(b"\r", data)
        self.assertTrue(data.startswith(template), "the header and earlier lines must stay byte-identical")

        # A register saved by a spreadsheet keeps CRLF and its BOM.
        path.write_bytes(b"\xef\xbb\xbf" + data.replace(b"\n", b"\r\n"))
        code, _, err = self.add("person", {"preferred_label": "B"})
        self.assertEqual(code, 0, err)
        data = path.read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertEqual([r["person_id"] for r in self.rows("person-register.csv")], ["P-0001", "P-0002"])

    def test_embedded_line_endings_survive_register_rewrites(self) -> None:
        path = self.case / "person-register.csv"
        header = path.read_bytes().rstrip(b"\r\n")
        label = "One\rTwo\nThree\r\nFour"
        for ending in (b"\n", b"\r\n", b"\r"):
            with self.subTest(ending=ending):
                path.write_bytes(header + ending)
                code, _, err = self.add("person", {"preferred_label": label})
                self.assertEqual(code, 0, err)
                code, _, err = self.add("person", {"preferred_label": "Later"})
                self.assertEqual(code, 0, err)
                self.assertTrue(path.read_bytes().endswith(ending))
                labels = [r["preferred_label"] for r in self.rows("person-register.csv")]
                self.assertEqual(labels, [label, "Later"])

    def test_save_register_keeps_lf_registers(self) -> None:
        artifacts, log = self.case / "artifact-register.csv", self.case / "search-log.csv"
        for path in (artifacts, log):
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
        fields, rows = research_common.read_register(artifacts, "artifact_id")
        research_common.save_register(artifacts, fields, rows)
        fields, rows = research_common.read_register(log, "search_id")
        research_common.save_register(log, fields, rows)
        self.assertNotIn(b"\r", artifacts.read_bytes())
        self.assertNotIn(b"\r", log.read_bytes())


class SharedRegisterLock(CaseMixin, unittest.TestCase):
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

class AuditAgreement(CaseMixin, unittest.TestCase):
    """register_add.py accepts and rejects what audit_evidence.py accepts and rejects."""

    def setUp(self) -> None:
        super().setUp()
        self.assertEqual(self.add("person", [{"preferred_label": "A"}, {"preferred_label": "B"}])[0], 0)
        self.assertEqual(self.add("artifact", [{"source_title": "t", "independence_group": "G"},
                                               {"source_title": "u", "independence_group": "H"}])[0], 0)
        self.assertEqual(self.add("claim", [{"claim_text": "c", "subject_person_ids": "P-0001", "artifact_ids": "A-0001",
                                             "supporting_independence_groups": "G", "status": "single-source",
                                             "confidence": "moderate"}])[0], 0)

    def audit(self):
        return subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(self.case)],
                              capture_output=True, encoding="utf-8")

    def test_relationship_groups_may_rest_on_its_claims(self) -> None:
        code, out, err = self.add("relationship", [{"person_a_id": "P-0001", "person_b_id": "P-0002", "claim_ids": "C-0001",
                                                    "independence_groups": "G", "status": "single-source",
                                                    "confidence": "moderate"}])
        self.assertEqual(code, 0, out)
        self.assertEqual(self.audit().returncode, 0, self.audit().stdout)

    def test_single_person_fields_take_one_id(self) -> None:
        code, out, _ = self.add("relationship", [{"person_a_id": "P-0001;P-0002", "person_b_id": "P-0002",
                                                  "status": "hypothesis", "confidence": "low"}])
        self.assertEqual(code, 1)
        self.assertIn("person_a_id", " ".join(out["problems"]))

    def test_non_string_values_are_reported_not_crashed(self) -> None:
        for row in ({"person_ids": ["P-0001"], "independence_group": "G"}, {"artifact_id": 7, "independence_group": "G"},
                    {"source_title": None, "independence_group": "G"}):
            with self.subTest(row=row):
                code, out, err = self.add("artifact", [row])
                self.assertEqual(code, 1, err)
                self.assertIn("must be a string", " ".join(out["problems"]))
                self.assertNotIn("Traceback", err)

    def test_bad_encoding_and_broken_csv_are_errors(self) -> None:
        source = Path(self.tmp.name) / "cp1251.json"
        source.write_bytes('{"preferred_label": "Иван"}'.encode("cp1251"))
        proc = subprocess.run([sys.executable, str(SCRIPTS / "register_add.py"), "--case-dir", str(self.case),
                               "--register", "person", "--json", str(source)],
                              capture_output=True, encoding="utf-8", env={**os.environ, "KINSHIP_LANG": "en"})
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        register = self.case / "person-register.csv"
        register.write_bytes(register.read_bytes() + b'P-0099,"broken\x00\n')
        code, _, err = self.add("person", [{"preferred_label": "C"}])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_mistyped_case_dir_creates_nothing(self) -> None:
        missing = Path(self.tmp.name) / "typo-case"
        proc = subprocess.run([sys.executable, str(SCRIPTS / "register_add.py"), "--case-dir", str(missing),
                               "--register", "person", "--json", "-"], input="{}",
                              capture_output=True, encoding="utf-8", env={**os.environ, "KINSHIP_LANG": "en"})
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(missing.exists())

    def test_malformed_artifact_group_is_reported_once_by_the_audit(self) -> None:
        rows = self.rows("artifact-register.csv")
        rows[1]["independence_group"] = "H;K"
        with (self.case / "artifact-register.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        code, out, _ = self.add("claim", [{"claim_text": "d", "subject_person_ids": "P-0001", "artifact_ids": "A-0002",
                                           "supporting_independence_groups": "H", "status": "hypothesis",
                                           "confidence": "low"}])
        self.assertEqual(code, 0, out)

    def test_forward_claim_references_are_reported_and_checked(self) -> None:
        code, out, _ = self.add("artifact", [{"source_title": "v", "independence_group": "K", "related_claim_ids": "C-0009"}])
        self.assertEqual(code, 0, out)
        self.assertEqual(out["pending_references"], ["A-0003: related_claim_ids C-0009"])
        code, out, _ = self.add("artifact", [{"source_title": "w", "independence_group": "K", "related_claim_ids": "C-00O1"}])
        self.assertEqual(code, 1)
        self.assertIn("C-00O1", " ".join(out["problems"]))


class StdinInput(CaseMixin, unittest.TestCase):
    def add_bytes(self, data: bytes, **env: str):
        return subprocess.run([sys.executable, str(SCRIPTS / "register_add.py"), "--case-dir", str(self.case),
                               "--register", "person", "--json", "-"],
                              input=data, capture_output=True, env={**os.environ, "KINSHIP_LANG": "en", **env})

    def test_stdin_is_utf8_with_or_without_bom_whatever_the_console_encoding(self) -> None:
        payload = json.dumps({"preferred_label": "Иван"}, ensure_ascii=False).encode("utf-8")
        for data, env in [(b"\xef\xbb\xbf" + payload, {}), (payload, {"PYTHONIOENCODING": "cp1251"})]:
            with self.subTest(bom=data.startswith(b"\xef"), env=env):
                proc = self.add_bytes(data, **env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual([r["preferred_label"] for r in self.rows("person-register.csv")], ["Иван", "Иван"])

    def test_stdin_that_is_not_utf8_is_an_error_without_writing(self) -> None:
        before = (self.case / "person-register.csv").read_bytes()
        proc = self.add_bytes(json.dumps({"preferred_label": "Иван"}, ensure_ascii=False).encode("cp1251"))
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn(b"Traceback", proc.stderr)
        self.assertEqual((self.case / "person-register.csv").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
