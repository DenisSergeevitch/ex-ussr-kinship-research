"""Validate the offline VGD directories without opening the forum."""

import csv
import re
import unittest
from pathlib import Path


REFS = Path(__file__).resolve().parents[1] / "references"


class VgdReferencesTest(unittest.TestCase):
    def rows(self, filename, header, first_link):
        with (REFS / filename).open(encoding="utf-8", newline="") as stream:
            actual, *rows = csv.reader(stream, delimiter="\t")
        self.assertEqual(actual, header)
        self.assertTrue(rows)
        for line, row in enumerate(rows, 2):
            with self.subTest(table=filename, line=line):
                self.assertEqual(len(row), len(header))
                for cell in row:
                    self.assertTrue(cell.strip())
                    self.assertNotIn(cell.lstrip()[0], "=+-@")
                links = [cell for cell in row[first_link:] if cell != "–"]
                self.assertTrue(links)
                self.assertEqual(len(links), len(set(links)))
                for url in links:
                    self.assertRegex(url, r"^https://forum\.vgd\.ru/[0-9]+/$")
        return rows

    def test_territories_have_search_terms_and_directory_links(self):
        columns = ["Order", "Territory search term", "Suggested check"]
        columns.extend("Forum section " + str(i) for i in range(1, 5))
        rows = self.rows("vgd-territories.tsv", columns, 3)
        self.assertEqual([int(row[0]) for row in rows], list(range(1, 90)))
        self.assertEqual(len({row[1] for row in rows}), len(rows))
        self.assertTrue(any("Чернигов" in row[1] for row in rows))

    def test_place_lookup_preserves_namesakes_in_distinct_sections(self):
        columns = ["Forum group", "Place or source label", "Forum section"]
        rows = self.rows("vgd-places.tsv", columns, 2)
        self.assertEqual(len(rows), len({row[2] for row in rows}))
        groups = {group for group, name, _ in rows if name == "Спасский уезд"}
        self.assertTrue({"Рязанская область", "Тамбовская область"} <= groups)
        for group, label, _ in rows:
            for name in (group, label):
                self.assertNotRegex(name, r"[A-Za-z][А-Яа-яЁё]|[А-Яа-яЁё][A-Za-z]")

    def test_guide_links_to_tables_without_individual_posts(self):
        guide = (REFS / "vgd-regional-guides.md").read_text(encoding="utf-8")
        tables = re.findall(r"\]\((vgd-[a-z-]+\.tsv)\)", guide)
        self.assertCountEqual(tables, ["vgd-places.tsv", "vgd-territories.tsv"])
        self.assertNotRegex(guide, r"forum\.vgd\.ru/post/|#pp[0-9]+")
