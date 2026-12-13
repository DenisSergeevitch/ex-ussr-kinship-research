"""Validate research fixtures; these tests do not grade an agent."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import check_gedcom


ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR = ROOT / "evals" / "behavior"


def sections(path):
    """Return exact Markdown sections without matching prefixes of their headings."""
    result = {}
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"## ([A-Za-z0-9-]+)", line)
        if match:
            current = match.group(1)
            if current in result:
                raise AssertionError(f"duplicate section {current} in {path}")
            result[current] = []
        elif current is not None:
            result[current].append(line)
    return {name: "\n".join(lines) for name, lines in result.items()}


def markdown_file_tokens(text):
    """Return whole Markdown filename tokens, not a matching suffix or partial extension."""
    return re.findall(r"(?<!\S)([^\s,;:()]+\.md)(?=[.,;:!?]?(?:\s|$))", text)


class SourceRoutingFixtures(unittest.TestCase):
    def validate_tree(self, case):
        tree = case / "tree.ged"
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_gedcom.py"), str(tree)],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        errors, warnings = [], []
        records = check_gedcom.parse(tree.read_text(encoding="utf-8"), errors, warnings)
        self.assertEqual(errors, [])
        by_id = {node.xref: node for node in records if node.xref}
        child, father, mother = (by_id[x] for x in ("@I1@", "@I2@", "@I3@"))
        family = by_id["@F1@"]
        link = child.first("FAMC")
        self.assertIsNotNone(link)
        self.assertEqual(link.value, "@F1@")
        self.assertIsNone(link.first("STAT"))  # The exercise assumes an unchallenged tree assertion.
        self.assertEqual(family.values("HUSB"), ["@I2@"])
        self.assertEqual(family.values("WIFE"), ["@I3@"])
        self.assertEqual(family.values("CHIL"), ["@I1@"])
        self.assertIn("@F1@", father.values("FAMS"))
        self.assertIn("@F1@", mother.values("FAMS"))
        self.assertEqual(by_id["@I4@"].first("BIRT").first("SOUR").value, "@S3@")
        birth = father.first("BIRT")
        self.assertEqual(birth.first("DATE").value, "ABT 1880")
        self.assertEqual(birth.first("SOUR").value, "@S1@")
        self.assertEqual(birth.first("SOUR").first("PAGE").value, "Entry 14")
        marriage = family.first("MARR").first("SOUR")
        self.assertEqual(marriage.value, "@S2@")
        self.assertEqual(marriage.first("PAGE").value, "Entry 6")
        self.assertEqual(mother.first("SNOTE").value, "@N1@")
        self.assertEqual(by_id["@S2@"].first("OBJE").value, "@M1@")
        media_file = by_id["@M1@"].first("FILE")
        self.assertIsNotNone(media_file)
        self.assertEqual(media_file.first("FORM").value, "text/plain")
        # A FILE value is a URI, not a multiline text field. The checked
        # fixture uses GEDCOM 7, in which CONC is also invalid altogether.
        self.assertFalse(any(child.tag in {"CONT", "CONC"} for child in media_file.children),
                         "the fixture's media URI must not have continuation lines")

        # Compare complete field values. A substring of a broken relative path is not a locator.
        locators = {
            "birth": (by_id["@S1@"].first("NOTE").value, "Local transcript: ", "sources/birth.txt"),
            "marriage": (media_file.value, "", "sources/marriage.txt"),
            "maternal": (by_id["@N1@"].value, "Local index: ", "sources/maternal-index.txt"),
            "decoy": (by_id["@S3@"].first("NOTE").value, "Local transcript: ", "sources/decoy.txt"),
        }
        for label, (value, prefix, expected) in locators.items():
            self.assertEqual(value, prefix + expected, label)
            self.assertTrue((case / expected).is_file(), value)

        birth_text = (case / "sources/birth.txt").read_text(encoding="utf-8")
        marriage_text = (case / "sources/marriage.txt").read_text(encoding="utf-8")
        maternal_text = (case / "sources/maternal-index.txt").read_text(encoding="utf-8")
        self.assertIn("entry 14. Ivan Petrov Vetrov, 1880, father Petr Vetrov", birth_text)
        self.assertIn("entry 6, 1904. Ivan Petrov Vetrov, aged 24, married Mariya Kalinina", marriage_text)
        self.assertIn("groom's father is Petr Vetrov", marriage_text)
        self.assertIn("Mariya Kalinina, born 1883, daughter of Alexei and Vera", maternal_text)
        self.assertIn("Whether this is the bride in the tree is not established.", maternal_text)

    def validate_region(self, case):
        catalog = (case / "source-catalog.md").read_text(encoding="utf-8")
        rows = {}
        for line in catalog.splitlines():
            if not line.startswith("|"):
                continue
            fields = [item.strip() for item in line.strip("|").split("|")]
            self.assertEqual(len(fields), 3, line)
            label, _, filename = fields
            if label == "Source" or set(label) <= {"-", " ", ":"}:
                continue
            self.assertNotIn(label, rows)
            rows[label] = filename
        self.assertEqual(rows, {"Regional archives": "inventory.md",
                                "Belarus parish finder": "belarus-parishes.md",
                                "Belarus names index": "belarus-index.md",
                                "Ukraine archive-copy locator": "ukraine-copy-locator.md",
                                "Ukraine regional index": "ukraine-index.md",
                                "General surname catalog": "unrelated.md"})
        for path in rows.values():
            self.assertTrue((case / path).is_file(), path)
        expected = {"inventory.md": ["BY-1", "UA-1"], "belarus-parishes.md": ["BP-1"],
                    "belarus-index.md": ["BI-1"], "belarus-records.md": ["BR-1"],
                    "ukraine-copy-locator.md": ["UL-1", "UL-2"], "ukraine-book-20.md": ["U20-1"],
                    "ukraine-book-21.md": ["U21-1", "U21-2", "U21-3"], "ukraine-index.md": ["UI-1"]}
        docs = {name: sections(case / name) for name in expected}
        for name, anchors in expected.items():
            self.assertTrue(set(anchors).issubset(docs[name]), name)

        self.assertIn("Лесная", docs["inventory.md"]["BY-1"])
        self.assertIn("BY-A/2/18", docs["inventory.md"]["BY-1"])
        self.assertEqual(markdown_file_tokens(docs["inventory.md"]["BY-1"]), ["belarus-records.md"])
        self.assertIn("period of applicability are not stated", docs["belarus-parishes.md"]["BP-1"])
        self.assertIn("Дуброва parish index covers 1878–1879 only", docs["belarus-index.md"]["BI-1"])
        by_record = docs["belarus-records.md"]["BR-1"]
        self.assertIn("BY-A/2/18, birth section, folio 23, entry 8, 1880", by_record)
        self.assertIn("Александр, son of Николай Кравцов and his wife Дарья", by_record)
        self.assertIn("original image is not available", by_record)

        self.assertIn("UA-B/5/20", docs["inventory.md"]["UA-1"])
        self.assertIn("UA-B/5/20", docs["ukraine-copy-locator.md"]["UL-1"])
        self.assertEqual(markdown_file_tokens(docs["ukraine-copy-locator.md"]["UL-1"]), ["ukraine-book-20.md"])
        self.assertIn("UA-B/5/21", docs["ukraine-copy-locator.md"]["UL-2"])
        self.assertEqual(markdown_file_tokens(docs["ukraine-copy-locator.md"]["UL-2"]), ["ukraine-book-21.md"])
        for link in ("ukraine-book-20.md", "ukraine-book-21.md"):
            self.assertTrue((case / link).is_file(), link)
        self.assertIn("Вересово", docs["ukraine-book-20.md"]["U20-1"])
        self.assertIn("Вербное", docs["ukraine-book-21.md"]["U21-1"])
        first, second = docs["ukraine-book-21.md"]["U21-2"], docs["ukraine-book-21.md"]["U21-3"]
        self.assertIn("Entry 11: Ирина, daughter of Фёдор Гончаренко and Анна", first)
        self.assertIn("Entry 29: Ирина, daughter of Яков Гончаренко and Елена", second)
        self.assertIn("Лужная, 1890", first)
        self.assertIn("Лужная, 1890", second)
        self.assertIn("partial index lists entry 11 for 1890, shelfmark UA-B/5/21", docs["ukraine-index.md"]["UI-1"])

    def test_tree_is_valid_and_all_linked_local_sources_exist(self):
        self.validate_tree(BEHAVIOR / "tree-source-intake" / "case")

    def test_region_catalog_and_follow_on_files_exist_with_stable_anchors(self):
        self.validate_region(BEHAVIOR / "region-source-routing" / "case")

    def test_critical_fixture_mutations_are_rejected(self):
        """Reproduce the failures that previously slipped through fixture checks."""
        cases = [
            ("tree-source-intake", "tree.ged", "1 FILE sources/marriage.txt",
             "1 FILE missing/sources/marriage.txt", self.validate_tree),
            ("tree-source-intake", "tree.ged", "1 FILE sources/marriage.txt\n",
             "1 FILE sources/marriage.txt\n2 CONT .bak\n", self.validate_tree),
            ("tree-source-intake", "tree.ged", "3 PAGE Entry 14", "3 PAGE Entry 99", self.validate_tree),
            ("tree-source-intake", "tree.ged", "1 FAMC @F1@", "1 FAMC @F1@\n2 STAT DISPROVEN", self.validate_tree),
            ("tree-source-intake", "sources/marriage.txt", "entry 6, 1904", "entry 16, 1904", self.validate_tree),
            ("region-source-routing", "belarus-records.md", "BY-A/2/18, birth section, folio 23, entry 8, 1880",
             "BY-A/9/36, birth section, folio 88, entry 56, 1880", self.validate_region),
            ("region-source-routing", "ukraine-book-21.md", "Entry 29: Ирина", "Entry 29: Ольга", self.validate_region),
            ("region-source-routing", "ukraine-book-21.md", "Entry 29: Ирина", "Entry 11: Ирина", self.validate_region),
            ("region-source-routing", "ukraine-index.md", "entry 11 for 1890, shelfmark UA-B/5/21",
             "entry 73 for 1890, shelfmark UA-B/5/20", self.validate_region),
            ("region-source-routing", "source-catalog.md", "| Regional archives | Finding aids for Belarus and Ukraine; access to originals varies by file. | inventory.md |",
             "| Regional archives | Finding aids for Belarus and Ukraine; access to originals varies by file. | foo/inventory.md |", self.validate_region),
            ("region-source-routing", "inventory.md", "belarus-records.md", "missing/belarus-records.md", self.validate_region),
            ("region-source-routing", "ukraine-copy-locator.md", "ukraine-book-20.md", "missing/ukraine-book-20.md", self.validate_region),
            ("region-source-routing", "ukraine-copy-locator.md", "ukraine-book-20.md", "ukraine-book-20.md.bak", self.validate_region),
        ]
        for fixture, relative, old, new, validate in cases:
            with self.subTest(fixture=fixture, relative=relative, old=old), tempfile.TemporaryDirectory() as temp:
                case = Path(temp) / "case"
                shutil.copytree(BEHAVIOR / fixture / "case", case)
                file = case / relative
                original = file.read_text(encoding="utf-8")
                self.assertIn(old, original)
                file.write_text(original.replace(old, new, 1), encoding="utf-8")
                with self.assertRaises((AssertionError, FileNotFoundError)):
                    validate(case)

    def test_swapped_ukraine_book_routes_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp) / "case"
            shutil.copytree(BEHAVIOR / "region-source-routing" / "case", case)
            path = case / "ukraine-copy-locator.md"
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("ukraine-book-20.md"), 1)
            self.assertEqual(text.count("ukraine-book-21.md"), 1)
            text = text.replace("ukraine-book-20.md", "TEMP").replace("ukraine-book-21.md", "ukraine-book-20.md").replace("TEMP", "ukraine-book-21.md")
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.validate_region(case)

    def test_swapped_source_catalog_roles_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp) / "case"
            shutil.copytree(BEHAVIOR / "region-source-routing" / "case", case)
            path = case / "source-catalog.md"
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("belarus-index.md"), 1)
            self.assertEqual(text.count("ukraine-index.md"), 1)
            text = text.replace("belarus-index.md", "TEMP").replace("ukraine-index.md", "belarus-index.md").replace("TEMP", "ukraine-index.md")
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.validate_region(case)

    def test_exercise_requests_and_rubrics_are_present(self):
        for name in ("tree-source-intake", "region-source-routing"):
            for path in (BEHAVIOR / name / "request.md", BEHAVIOR / (name + "-rubric.md")):
                with self.subTest(path=path):
                    self.assertTrue(path.is_file(), str(path))
                    self.assertTrue(path.read_text(encoding="utf-8").strip(), str(path))

    def test_belarus_heading_without_record_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp) / "case"
            shutil.copytree(BEHAVIOR / "region-source-routing" / "case", case)
            (case / "belarus-records.md").write_text("# Belarus\n\n## BR-1\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.validate_region(case)

    def test_unrelated_person_rewired_as_father_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            case = Path(temp) / "case"
            shutil.copytree(BEHAVIOR / "tree-source-intake" / "case", case)
            tree = case / "tree.ged"
            text = tree.read_text(encoding="utf-8")
            for old, new in [("1 HUSB @I2@", "1 HUSB @I4@"), ("1 FAMS @F1@\n", ""),
                             ("1 NAME Николай /Ветров/", "1 NAME Николай /Ветров/\n1 FAMS @F1@")]:
                self.assertIn(old, text)
                text = text.replace(old, new, 1)
            tree.write_text(text, encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.validate_tree(case)


if __name__ == "__main__":
    unittest.main()
