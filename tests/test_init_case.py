"""Тесты init_case.py: создание дела и сброс с --force без потери данных."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
ROW = "P-0001,Иван,deceased,,,,,,,,,,,,,"


class InitCaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.case = Path(self.tmp.name) / "case"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def init(self, *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(self.case),
             "--research-question", "q", *extra],
            capture_output=True, encoding="utf-8",
        )

    def add_person(self) -> None:
        with (self.case / "person-register.csv").open("a", encoding="utf-8") as handle:
            handle.write(ROW + "\n")

    def test_existing_case_is_not_touched_without_force(self):
        self.assertEqual(self.init().returncode, 0)
        self.add_person()
        proc = self.init()
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn(ROW, (self.case / "person-register.csv").read_text(encoding="utf-8"))
        self.assertEqual(list(self.case.glob("init-backup-*")), [])

    def test_force_keeps_previous_registers_in_backup(self):
        self.assertEqual(self.init().returncode, 0)
        self.add_person()
        (self.case / "notes.md").write_text("заметки", encoding="utf-8")

        proc = self.init("--force")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(ROW, (self.case / "person-register.csv").read_text(encoding="utf-8"))
        backups = list(self.case.glob("init-backup-*"))
        self.assertEqual(len(backups), 1, backups)
        self.assertIn(str(backups[0]), proc.stdout)
        self.assertIn(ROW, (backups[0] / "person-register.csv").read_text(encoding="utf-8"))
        self.assertTrue((backups[0] / "case-intake.yaml").is_file())
        self.assertEqual((self.case / "notes.md").read_text(encoding="utf-8"), "заметки")

    def test_repeated_force_does_not_overwrite_backup(self):
        self.assertEqual(self.init().returncode, 0)
        self.add_person()
        self.assertEqual(self.init("--force").returncode, 0)
        self.assertEqual(self.init("--force").returncode, 0)
        backups = sorted(self.case.glob("init-backup-*"))
        self.assertEqual(len(backups), 2, backups)
        self.assertTrue(any(ROW in (b / "person-register.csv").read_text(encoding="utf-8") for b in backups))

    def test_force_on_new_directory_makes_no_backup(self):
        proc = self.init("--force")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(list(self.case.glob("init-backup-*")), [])


if __name__ == "__main__":
    unittest.main()
