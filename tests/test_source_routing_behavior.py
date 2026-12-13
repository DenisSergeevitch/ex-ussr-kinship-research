"""Validate research fixtures; these tests do not grade an agent."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR = ROOT / "evals" / "behavior"


class SourceRoutingFixtures(unittest.TestCase):
    def test_tree_is_valid_and_all_linked_local_sources_exist(self):
        case = BEHAVIOR / "tree-source-intake" / "case"
        tree = case / "tree.ged"
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_gedcom.py"), str(tree)],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        content = tree.read_text(encoding="utf-8")
        locators = re.findall(r"sources/[\w.-]+\.txt", content)
        self.assertCountEqual(locators, ["sources/birth.txt", "sources/marriage.txt",
                                         "sources/maternal-index.txt", "sources/decoy.txt"])
        for locator in locators:
            self.assertTrue((case / locator).is_file(), locator)
        records = {m.group(1): m.group(0) for m in re.finditer(r"(?ms)^0 (@[^@]+@) [^\n]+\n.*?(?=^0 |\Z)", content)}
        self.assertIn("1 FAMC @F1@", records["@I1@"])
        self.assertIn("1 BIRT\n2 DATE ABT 1880\n2 SOUR @S1@", records["@I2@"])
        self.assertIn("1 MARR\n2 SOUR @S2@", records["@F1@"])
        self.assertIn("1 OBJE @M1@", records["@S2@"])
        self.assertIn("1 SNOTE @N1@", records["@I3@"])
        self.assertIn("sources/maternal-index.txt", records["@N1@"])
        self.assertIn("sources/birth.txt", records["@S1@"])
        self.assertIn("sources/marriage.txt", records["@M1@"])
        self.assertIn("2 FORM text/plain", content)
        self.assertIn("Petr Vetrov", (case / "sources/birth.txt").read_text(encoding="utf-8"))
        self.assertIn("groom's father is Petr Vetrov", (case / "sources/marriage.txt").read_text(encoding="utf-8"))
        self.assertIn("Alexei and Vera", (case / "sources/maternal-index.txt").read_text(encoding="utf-8"))

    def test_region_catalog_and_follow_on_files_exist_with_stable_anchors(self):
        case = BEHAVIOR / "region-source-routing" / "case"
        catalog = (case / "source-catalog.md").read_text(encoding="utf-8")
        names = re.findall(r"[\w-]+\.md", catalog)
        self.assertCountEqual(names, ["inventory.md", "belarus-parishes.md", "belarus-index.md",
                                     "ukraine-copy-locator.md", "ukraine-index.md", "unrelated.md"])
        for path in names:
            self.assertTrue((case / path).is_file(), path)
        expected = {"inventory.md": ["BY-1", "UA-1"], "belarus-parishes.md": ["BP-1"],
                    "belarus-index.md": ["BI-1"], "belarus-records.md": ["BR-1"],
                    "ukraine-copy-locator.md": ["UL-1", "UL-2"], "ukraine-book-20.md": ["U20-1"],
                    "ukraine-book-21.md": ["U21-1", "U21-2", "U21-3"], "ukraine-index.md": ["UI-1"]}
        for name, anchors in expected.items():
            lines = (case / name).read_text(encoding="utf-8").splitlines()
            for anchor in anchors:
                self.assertIn("## " + anchor, lines, name)
        self.assertIn("1878–1879 only", (case / "belarus-index.md").read_text(encoding="utf-8"))
        self.assertIn("belarus-records.md", (case / "inventory.md").read_text(encoding="utf-8"))
        locator = (case / "ukraine-copy-locator.md").read_text(encoding="utf-8")
        self.assertIn("ukraine-book-20.md", locator)
        self.assertIn("ukraine-book-21.md", locator)
        self.assertIn("Вересово", (case / "ukraine-book-20.md").read_text(encoding="utf-8"))
        book = (case / "ukraine-book-21.md").read_text(encoding="utf-8")
        self.assertIn("Фёдор Гончаренко and Анна", book)
        self.assertIn("Яков Гончаренко and Елена", book)


if __name__ == "__main__":
    unittest.main()
