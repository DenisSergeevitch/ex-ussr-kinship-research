"""Тесты init_case.py: создание дела и сброс с --force без потери данных."""

from __future__ import annotations

import subprocess
import contextlib
import io
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import init_case

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
ROW = "P-0001,Иван,deceased,,,,,,,,,,,,,"


class InitCaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        # init_case.py prints resolved paths; on Windows the temporary folder may be a
        # short 8.3 name (C:\Users\RUNNER~1\...) that resolves to the long one.
        self.case = Path(self.tmp.name).resolve() / "case"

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

    @unittest.skipUnless(os.name == "posix", "POSIX private permissions and symlinks")
    def test_backups_are_private_and_force_never_follows_case_file_links(self):
        self.assertEqual(self.init().returncode, 0)
        self.add_person()
        self.assertEqual(self.init("--force").returncode, 0)
        backup = next(self.case.glob("init-backup-*"))
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((backup / "person-register.csv").stat().st_mode), 0o600)
        outside = self.case.parent / "outside.csv"; outside.write_text("preserve", encoding="utf-8")
        register = self.case / "person-register.csv"; register.unlink(); register.symlink_to(outside)
        self.assertEqual(self.init("--force").returncode, 2)
        self.assertEqual(outside.read_text(encoding="utf-8"), "preserve")
        self.assertTrue(register.is_symlink())

    def test_backup_failure_prevents_reset(self):
        self.assertEqual(self.init().returncode, 0)
        self.add_person()
        before = (self.case / "person-register.csv").read_bytes()
        argv = ["init_case.py", "--case-dir", str(self.case), "--research-question", "q", "--force"]
        with patch.object(sys, "argv", argv), patch.object(init_case, "backup_existing", side_effect=OSError("synthetic failure")), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(init_case.main(), 2)
        self.assertEqual((self.case / "person-register.csv").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
