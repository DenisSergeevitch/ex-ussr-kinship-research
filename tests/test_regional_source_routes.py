"""Keep regional navigation aligned with the source catalogue and its quarantine labels."""

import re
import unittest
from urllib.parse import urlparse
from pathlib import Path


REFERENCES = Path(__file__).resolve().parents[1] / "references"


class RegionalSourceRoutesTest(unittest.TestCase):
    def test_janka_catalogue_and_search_use_current_host(self):
        catalogue = (REFERENCES / "seed-sources.md").read_text(encoding="utf-8")
        rows = [line.split("|") for line in catalogue.splitlines() if line.lstrip().startswith("|")]
        row = next(fields for fields in rows if len(fields) >= 5 and fields[2].strip() == "Янка / Janka")
        catalogue_url = urlparse(row[3].strip())
        self.assertEqual((catalogue_url.scheme, catalogue_url.hostname), ("https", "jankaby.com"))
        self.assertIn(catalogue_url.path, ("", "/"))

        guide = (REFERENCES / "source-strategy.md").read_text(encoding="utf-8")
        self.assertIn("### Янка / Janka", guide)
        section = guide.split("### Янка / Janka", 1)[1].split("\n### ", 1)[0]
        links = [urlparse(url) for url in re.findall(r"\[[^]]+\]\((https://[^)]+)\)", section)]
        self.assertTrue(any((url.scheme, url.hostname, url.path) ==
                            ("https", catalogue_url.hostname, "/poisk.html") for url in links),
                        "Janka search link missing or stale")

    def test_routes_resolve_to_nonquarantined_entries(self):
        classes = {}
        for line in (REFERENCES / "seed-sources.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("|"):
                _, grade, label, *_ = line.split("|")
                classes.setdefault(label.strip(), set()).update(g.strip() for g in grade.split("/"))

        index = (REFERENCES / "regional-source-routes.md").read_text(encoding="utf-8")
        rows = [line for line in index.splitlines() if line.startswith("|") and "`" in line]
        self.assertTrue(rows)
        for row in rows:
            label = row.split("`")[1]
            with self.subTest(label=label):
                self.assertIn(label, classes)
                self.assertNotIn("Q", classes[label])


if __name__ == "__main__":
    unittest.main()
