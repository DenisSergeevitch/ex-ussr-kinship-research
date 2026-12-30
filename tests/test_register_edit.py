"""register_edit.py tests on a temporary case made by init_case.py."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import register_edit  # noqa: E402
from research_common import REGISTER_LOCK  # noqa: E402


class RegisterEdit(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.case = Path(self.tmp.name) / "case"
        subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(self.case),
                        "--research-question", "q"], check=True, capture_output=True)
        self.add("person", {"preferred_label": "A", "living_status": "deceased"})
        self.add("claim", {"claim_text": "t", "subject_person_ids": "P-0001", "claim_type": "birth",
                           "status": "single-source", "confidence": "moderate", "rationale": "first reason"})

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def add(self, register: str, row: dict) -> None:
        subprocess.run([sys.executable, str(SCRIPTS / "register_add.py"), "--case-dir", str(self.case),
                        "--register", register, "--json", "-"],
                       input=json.dumps(row, ensure_ascii=False), check=True, capture_output=True, encoding="utf-8")

    def edit(self, *flags: str):
        return subprocess.run([sys.executable, str(SCRIPTS / "register_edit.py"), "--case-dir", str(self.case),
                               *flags], capture_output=True, encoding="utf-8",
                              env={**os.environ, "KINSHIP_LANG": "en"})

    def rows(self, name: str) -> list[dict[str, str]]:
        with (self.case / name).open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_only_the_named_row_is_written_again(self):
        path = self.case / "claims-register.csv"
        self.add("claim", {"claim_text": "second, with a comma", "subject_person_ids": "P-0001",
                           "claim_type": "birth", "status": "hypothesis", "confidence": "low"})
        before = path.read_bytes().split(b"\n")
        done = self.edit("--register", "claim", "--id", "C-0001", "--set", "status=corroborated")
        self.assertEqual(done.returncode, 0, done.stderr)
        after = path.read_bytes().split(b"\n")
        self.assertEqual(len(before), len(after))
        changed = [index for index, line in enumerate(before) if line != after[index]]
        self.assertEqual(len(changed), 1, [before[i] for i in changed])
        self.assertEqual(self.rows("claims-register.csv")[0]["status"], "corroborated")

    def test_a_replaced_rationale_goes_to_the_history_in_order(self):
        text = self.case / "next.txt"
        text.write_text("second reason\n", encoding="utf-8")
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set-file", f"rationale={text}", "--previous-date", "2026-11-24",
                                   "--today", "2026-12-28").returncode, 0)
        self.assertEqual(self.rows("claims-register.csv")[0]["rationale"], "second reason")
        history = self.rows("claims-history.csv")
        self.assertEqual([(r["claim_id"], r["seq"], r["date"], r["moved"], r["text"]) for r in history],
                         [("C-0001", "0", "2026-11-24", "2026-12-28", "first reason")])

        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001", "--set", "rationale=third reason",
                                   "--today", "2026-12-29").returncode, 0)
        history = self.rows("claims-history.csv")
        self.assertEqual([r["seq"] for r in history], ["0", "1"])
        self.assertEqual(history[1]["text"], "second reason")

    def test_history_is_left_alone_when_asked_or_when_there_is_nothing_to_keep(self):
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", "rationale=other", "--no-history").returncode, 0)
        self.assertFalse((self.case / "claims-history.csv").exists())
        self.add("claim", {"claim_text": "no reason yet", "subject_person_ids": "P-0001", "claim_type": "birth",
                           "status": "hypothesis", "confidence": "low"})
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0002", "--set", "rationale=first").returncode, 0)
        self.assertFalse((self.case / "claims-history.csv").exists())

    def test_dry_run_and_refusals_write_nothing(self):
        path = self.case / "claims-register.csv"
        before = path.read_bytes()
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", "status=corroborated", "--dry-run").returncode, 0)
        self.assertEqual(path.read_bytes(), before)
        # A rationale is the case that also touches the history file.
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", "rationale=other", "--dry-run").returncode, 0)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.case / "claims-history.csv").exists())
        for flags, expected in (
            (("--register", "claim", "--id", "C-0001", "--set", "claim_id=C-0009"), "An ID is not changed"),
            (("--register", "claim", "--id", "C-0001", "--set", "status=a", "--set", "status=b"), "column once"),
            (("--register", "claim", "--id", "C-0001", "--set", "status=proven"), "invalid status"),
            (("--register", "claim", "--id", "C-0001", "--set", "confidence=sure"), "invalid confidence"),
            (("--register", "claim", "--id", "C-0001", "--set", "status=hypothesis", "--today", "x\ny"), "--today"),
            (("--register", "claim", "--id", "C-0001", "--set", "status=hypothesis", "--previous-date", "2026"),
             "--previous-date"),
            (("--register", "claim", "--id", "C-0404", "--set", "status=hypothesis"), "no row C-0404"),
            (("--register", "claim", "--id", "C-0001", "--set", "nosuch=1"), "no column nosuch"),
            (("--register", "claim", "--id", "C-0001", "--set", "status"), "--set COLUMN=VALUE"),
            (("--register", "claim", "--id", "C-0001"), "Nothing to change"),
            (("--register", "claim", "--id", "C-0001", "--set", "rationale=one\ntwo"), "has a line break"),
        ):
            with self.subTest(flags=flags):
                done = self.edit(*flags)
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(expected, done.stderr)
                self.assertEqual(path.read_bytes(), before)

    def test_a_failed_history_write_leaves_the_rationale_in_place(self):
        (self.case / "claims-history.csv").write_text("claim_id,text\nC-0001,x\n", encoding="utf-8")
        before = (self.case / "claims-register.csv").read_bytes()
        done = self.edit("--register", "claim", "--id", "C-0001", "--set", "rationale=other")
        self.assertEqual(done.returncode, 2)
        self.assertIn("needs the columns", done.stderr)
        self.assertEqual((self.case / "claims-register.csv").read_bytes(), before)

    def test_repeated_ids_are_refused_instead_of_changing_the_first(self):
        path = self.case / "claims-register.csv"
        body = path.read_text(encoding="utf-8")
        path.write_text(body + body.splitlines()[1] + "\n", encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001", "--set", "status=hypothesis").returncode, 2)
        self.assertEqual(path.read_bytes(), before)

    def test_ambiguous_ids_or_history_do_not_overwrite_private_text(self):
        path = self.case / "claims-register.csv"
        before = path.read_bytes()
        args = ("--register", "claim", "--id", "C-0001", "--set", "rationale=private revision")
        preview = self.edit(*args, "--dry-run")
        self.assertEqual(preview.returncode, 0)
        self.assertIn("C-0001.rationale", preview.stdout)
        self.assertNotIn("first reason", preview.stdout)
        self.assertNotIn("private revision", preview.stdout)
        path.write_bytes(before + before.splitlines(keepends=True)[1].replace(b"C-0001", b" C-0001 "))
        self.assertEqual(self.edit(*args).returncode, 2)
        path.write_bytes(before)
        history = self.case / "claims-history.csv"
        for records in ("C-0001,1,short", "C-0001,1,,,a\n C-0001,01,,,b"):
            body = ("claim_id,seq,date,moved,text\n" + records + "\n").encode()
            history.write_bytes(body)
            self.assertEqual(self.edit(*args).returncode, 2)
            self.assertEqual(history.read_bytes(), body)
            self.assertEqual(path.read_bytes(), before)

    def test_bom_and_crlf_survive_a_change(self):
        path = self.case / "claims-register.csv"
        body = path.read_text(encoding="utf-8")
        path.write_bytes(b"\xef\xbb\xbf" + body.replace("\n", "\r\n").encode("utf-8"))
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", "confidence=high").returncode, 0)
        raw = path.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertEqual(self.rows("claims-register.csv")[0]["confidence"], "high")

    def test_a_value_with_a_comma_or_quote_keeps_its_row_readable(self):
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", 'rationale=For: "Ivan, son of Petr". Against: none.',
                                   "--no-history").returncode, 0)
        self.assertEqual(self.rows("claims-register.csv")[0]["rationale"],
                         'For: "Ivan, son of Petr". Against: none.')

    HEADER = "claim_id,claim_text,status,confidence,rationale"

    def write_claims(self, body: str) -> bytes:
        raw = body.encode("utf-8")
        (self.case / "claims-register.csv").write_bytes(raw)
        return raw

    def test_quoted_line_breaks_and_mixed_endings_in_other_rows_survive(self):
        first = f'{self.HEADER}\r\nC-1,"two\nlines, ""quoted""",hypothesis,low,"a\r\nb"\r\n'
        last = '\nC-3,"x\ry",hypothesis,low,r3'  # A blank line, a lone CR in quotes, no final newline.
        self.write_claims(first + "C-2,b,hypothesis,low,r2\n" + last)
        done = self.edit("--register", "claim", "--id", "C-2", "--set", "confidence=high")
        self.assertEqual(done.returncode, 0, done.stderr)
        path = self.case / "claims-register.csv"
        self.assertEqual(path.read_bytes().decode("utf-8"), first + "C-2,b,hypothesis,high,r2\n" + last)
        # The edited row keeps its own quoted CR and stays without a final newline.
        self.assertEqual(self.edit("--register", "claim", "--id", "C-3", "--set", "confidence=high").returncode, 0)
        self.assertTrue(path.read_bytes().endswith(b'\nC-3,"x\ry",hypothesis,high,r3'))

    def test_a_record_that_holds_two_rows_is_refused_not_dropped(self):
        for name, body in (
            ("stray quotes", 'C-1,plank 5" wide,hypothesis,low,r1\nC-2,plank 6" wide,hypothesis,low,r2\n'),
            ("lone CR", "C-1,a,hypothesis,low,r1\rC-2,b,hypothesis,low,r2\n"),
        ):
            with self.subTest(name):
                before = self.write_claims(f"{self.HEADER}\n{body}")
                done = self.edit("--register", "claim", "--id", "C-1", "--set", "confidence=high")
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn("stray quote or line break", done.stderr)
                self.assertEqual((self.case / "claims-register.csv").read_bytes(), before)

    def test_values_that_no_tool_could_read_back_are_refused(self):
        path = self.case / "claims-register.csv"
        before = path.read_bytes()
        source = self.case / "value.txt"
        for text, expected in (("new\0text", "NUL"), ("x" * 200_000, "too long")):
            with self.subTest(expected):
                source.write_text(text, encoding="utf-8")
                done = self.edit("--register", "claim", "--id", "C-0001", "--set-file", f"rationale={source}")
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(expected, done.stderr)
                self.assertEqual(path.read_bytes(), before)
                self.assertFalse((self.case / "claims-history.csv").exists())

    def test_a_mistyped_case_or_the_skill_folder_is_refused_without_a_trace(self):
        flags = ["--register", "claim", "--id", "C-0001", "--set", "status=hypothesis", "--dry-run"]
        missing = Path(self.tmp.name) / "nosuch"
        skill = SCRIPTS.parent / "assets"
        for folder, expected in ((missing / "deeper", "No register"), (skill, "вне папки навыка")):
            with self.subTest(folder.name):
                done = subprocess.run([sys.executable, str(SCRIPTS / "register_edit.py"), "--case-dir", str(folder),
                                       *flags], capture_output=True, encoding="utf-8",
                                      env={**os.environ, "KINSHIP_LANG": "en"})
                self.assertEqual(done.returncode, 2, done.stdout)
                self.assertIn(expected, done.stderr)
        self.assertFalse(missing.exists())

    def test_a_held_lock_stops_the_edit(self):
        path = self.case / "claims-register.csv"
        before = path.read_bytes()
        (self.case / REGISTER_LOCK).write_text("1", encoding="utf-8")
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001", "--set", "confidence=high").returncode, 2)
        self.assertEqual(path.read_bytes(), before)
        self.assertTrue((self.case / REGISTER_LOCK).exists())

    def test_an_interrupted_save_keeps_the_old_reason_and_is_not_logged_twice(self):
        flags = ["--case-dir", str(self.case), "--register", "claim", "--id", "C-0001", "--set", "rationale=next"]
        save = register_edit.Register.save

        def fail_on_register(table):
            if table.path.name == "claims-register.csv":
                raise OSError("disk full")
            return save(table)

        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            with mock.patch.object(register_edit.Register, "save", fail_on_register):
                self.assertEqual(register_edit.main(flags), 2)
            self.assertEqual(self.rows("claims-register.csv")[0]["rationale"], "first reason")
            self.assertEqual([r["text"] for r in self.rows("claims-history.csv")], ["first reason"])
            self.assertEqual(register_edit.main(flags), 0)
        self.assertEqual(self.rows("claims-register.csv")[0]["rationale"], "next")
        self.assertEqual([r["text"] for r in self.rows("claims-history.csv")], ["first reason"])

    def test_history_numbers_follow_the_snapshot_and_an_empty_file_gets_a_header(self):
        path = self.case / "claims-history.csv"
        path.write_text("claim_id,seq,date,moved,text\n C-0001, 0,,2026-12-01,older reason\n", encoding="utf-8")
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001", "--set", "rationale=b").returncode, 0)
        self.assertEqual([r["seq"].strip() for r in self.rows(path.name)], ["0", "1"])
        path.write_bytes(b"")
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001", "--set", "rationale=c").returncode, 0)
        self.assertEqual([(r["seq"], r["text"]) for r in self.rows(path.name)], [("0", "b")])

    def test_an_unchanged_value_does_not_touch_the_file(self):
        path = self.case / "claims-register.csv"
        os.utime(path, ns=(10**18, 10**18))
        self.assertEqual(self.edit("--register", "claim", "--id", "C-0001",
                                   "--set", "rationale= first reason ").returncode, 0)
        self.assertEqual(path.stat().st_mtime_ns, 10**18)
        self.assertFalse((self.case / "claims-history.csv").exists())


if __name__ == "__main__":
    unittest.main()
