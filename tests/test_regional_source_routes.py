"""Ensure the navigation index points to actual source catalogue entries."""

import re
import unittest
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]


class RegionalSourceRoutesTest(unittest.TestCase):
    def test_janka_catalogue_and_search_use_current_host(self):
        catalogue = (ROOT / "references" / "seed-sources.md").read_text(encoding="utf-8")
        rows = [line.split("|") for line in catalogue.splitlines() if line.lstrip().startswith("|")]
        row = next(fields for fields in rows if len(fields) >= 5 and fields[2].strip() == "Янка / Janka")
        catalogue_url = urlparse(row[3].strip())
        self.assertEqual((catalogue_url.scheme, catalogue_url.hostname), ("https", "jankaby.com"))
        self.assertIn(catalogue_url.path, ("", "/"))

        guide = (ROOT / "references" / "source-strategy.md").read_text(encoding="utf-8")
        self.assertIn("### Янка / Janka", guide)
        section = guide.split("### Янка / Janka", 1)[1].split("\n### ", 1)[0]
        links = [urlparse(url) for url in re.findall(r"\[[^]]+\]\((https://[^)]+)\)", section)]
        self.assertTrue(any((url.scheme, url.hostname, url.path) ==
                            ("https", catalogue_url.hostname, "/poisk.html") for url in links),
                        "Janka search link missing or stale")

    def test_all_navigation_labels_resolve_to_exact_catalogue_rows(self):
        catalogue = (ROOT / "references" / "seed-sources.md").read_text(encoding="utf-8")
        available = {}
        for line in catalogue.splitlines():
            if line.lstrip().startswith("|"):
                fields = line.split("|")
                if len(fields) >= 5:
                    available.setdefault(fields[2].strip(), set()).update(
                        part.strip() for part in fields[1].split("/")
                    )
        index = (ROOT / "references" / "regional-source-routes.md").read_text(encoding="utf-8")
        labels = re.findall(r"^[ \t]*\|[^\n]*?\|\s*`([^`]+)`\s*\|\s*$", index, re.MULTILINE)
        self.assertTrue(labels, "no catalogue labels discovered in index")
        self.assertEqual(set(labels) - set(available), set(), "stale source labels cannot resolve to catalogue rows")
        for label in labels:
            self.assertNotIn("Q", available[label], f"quarantined source in regional navigation: {label}")

    def test_sections_keep_representative_routes_and_parse_all_rows(self):
        index = (ROOT / "references" / "regional-source-routes.md").read_text(encoding="utf-8")
        sections = re.split(r"(?m)^## ", index)[1:]
        parsed = {}
        for section in sections:
            heading, _, body = section.partition("\n")
            rows = [line.lstrip() for line in body.splitlines() if line.lstrip().startswith("|")][2:]
            self.assertTrue(rows, heading)
            labels = []
            for row in rows:
                match = re.fullmatch(r"\|[^|\n]+\|\s*`([^`]+)`\s*\|\s*", row)
                self.assertIsNotNone(match, f"unparseable route in {heading}: {row}")
                labels.append(match.group(1))
            parsed[heading] = set(labels)
        self.assertIn("НИАБ в г. Гродно", parsed["Historical Belarus: find custodian, parish and surviving records"])
        self.assertIn("Янка / Janka", parsed["Historical Belarus: find custodian, parish and surviving records"])
        self.assertIn("UaRoots", parsed["Historical Ukraine: find the file and possible copies"])
        self.assertIn("ЦДІАЛ (Львов)", parsed["Historical Ukraine: find the file and possible copies"])
        self.assertIn("AGAD (Варшава)", parsed["Cross-regional routes"])
        self.assertIn("Каталог сохранившихся переписных листов 1897 г.", parsed["Cross-regional routes"])


if __name__ == "__main__":
    unittest.main()
