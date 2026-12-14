"""Exercise the local selector against the maintained guide and a changing one."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import coverage_checklist as checklist


class ChecklistTest(unittest.TestCase):
    def test_selecting_every_topic_reconstructs_section(self):
        text = checklist.GUIDE.read_text(encoding="utf-8")
        start = text.index("## 12. Coverage checklists")
        section = text[start:].split("\n## ", 1)[0].rstrip()
        names = checklist.select(text, []).splitlines()
        self.assertEqual(len(names), section.count("\n### ") - 1)
        self.assertEqual(checklist.select(text, names).rstrip(), section)

    def test_union_is_ordered_deduplicated_and_bounded(self):
        common = "## 12. Coverage checklists\nScope\n### General checks\nLimits\n"
        parish = "### Parish registers\nA\n#### Details\nB\n"
        revision = "### Revision lists\nC\n"
        guide = ("## 11. Earlier\n" + common + parish + "### Civil records\nD\n" +
                 revision + "## 13. Later\n### Other\nE\n")
        self.assertEqual(checklist.select(guide, ["REV", "par", "parish"]),
                         common + parish + revision)

    def test_miss_ambiguity_and_missing_safeguards_are_errors(self):
        text = checklist.GUIDE.read_text(encoding="utf-8")
        for args in (["parish", "absent"], ["  "], ["p"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                checklist.select(text, args)
        with self.assertRaises(ValueError):
            checklist.select(text.replace("### General checks", "### Other"), ["parish"])

    def test_from_case_directory(self):
        with tempfile.TemporaryDirectory() as case:
            cmd = [sys.executable, "-I", str(Path(checklist.__file__).resolve()), "Parish"]
            result = subprocess.run(cmd, cwd=case, capture_output=True, check=True)
            selected = result.stdout.decode("utf-8").replace("\r\n", "\n")
            self.assertIn("### General checks", selected)
            self.assertIn("### Parish registers", selected)
            self.assertEqual(selected.count("\n### "), 2)
            result = subprocess.run(cmd + ["missing-topic"], cwd=case, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
