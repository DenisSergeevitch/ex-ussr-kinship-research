"""Check the offline lookup tables and the targets of VGD post citations."""

import csv
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit


REFS = Path(__file__).resolve().parents[1] / "references"


class VgdReferencesTest(unittest.TestCase):
    def rows(self, filename, columns, first_link):
        with (REFS / filename).open(encoding="utf-8", newline="") as stream:
            header, *rows = csv.reader(stream, delimiter="\t")
        self.assertEqual(len(header), columns)
        self.assertTrue(rows)
        for line, row in enumerate(rows, 2):
            with self.subTest(table=filename, line=line):
                self.assertEqual(len(row), len(header))
                for cell in row:
                    self.assertTrue(cell.strip())
                    self.assertNotIn(cell.lstrip()[0], "=+-@")
                links = [cell for cell in row[first_link:] if cell != "–"]
                self.assertTrue(links)
                for url in links:
                    parts = urlsplit(url)
                    self.assertEqual((parts.scheme, parts.netloc), ("https", "forum.vgd.ru"))
                    self.assertFalse(parts.query or parts.fragment)
                    self.assertRegex(parts.path, r"^/\d+/(?:[\w-]+/(?:\d+\.htm)?)?$")
        return rows

    def test_territories_are_contiguous_in_census_order(self):
        rows = self.rows("vgd-territories.tsv", 9, 4)
        self.assertEqual([int(row[0]) for row in rows], list(range(1, 90)))
        self.assertEqual(len({row[1] for row in rows}), len(rows))
        self.assertTrue(any("137577/" in link for row in rows if "Чернигов" in row[1] for link in row[4:]))

    def test_place_lookup_uses_distinct_sections_and_searchable_names(self):
        rows = self.rows("vgd-places.tsv", 7, 2)
        self.assertEqual(len(rows), len({row[2] for row in rows}))
        for region, label, url, *_ in rows:
            self.assertRegex(urlsplit(url).path, r"^/\d+/$")
            for name in (region, label):
                self.assertNotRegex(name, r"[A-Za-z][А-Яа-яЁё]|[А-Яа-яЁё][A-Za-z]")
        self.assertTrue(any("ГАСПИТО" in row[1] for row in rows))
        self.assertTrue(any("Страны" in row[0] for row in rows))

    def test_post_citations_resolve_to_the_labelled_message(self):
        guide = (REFS / "vgd-regional-guides.md").read_text(encoding="utf-8")
        links = re.findall(r"\[([^\]]*)\]\((https://forum\.vgd\.ru/post/[^)]+)\)", guide)
        self.assertTrue(links)
        for label, url in links:
            with self.subTest(url=url):
                match = re.fullmatch(r"/post/\d+/[\w-]+/p(\d+)\.htm", urlsplit(url).path)
                self.assertIsNotNone(match)
                self.assertEqual(urlsplit(url).fragment, "pp" + match[1])
                if "№" in label:
                    self.assertEqual(label.split("№")[-1], match[1])
