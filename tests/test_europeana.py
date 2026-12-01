from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import europeana
import register_search
import research_common as common
from research_common import SourceError


class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.paths = []

    def request(self, path, body=None, as_json=True):
        self.paths.append(path)
        return self.payload


def item(number):
    return {"id": f"/100/item_{number}", "title": [f"Условный вид {number}"], "dataProvider": ["Условный музей"],
            "guid": f"https://www.europeana.eu/item/100/item_{number}?wskey=secret",
            "link": f"https://api.europeana.eu/record/v2/100/item_{number}.json?wskey=secret", "score": 1.0}


def page(numbers, total, **extra):
    return {"success": True, "totalResults": total, "itemsCount": len(numbers), "items": [item(n) for n in numbers], **extra}


class EuropeanaSearchTests(unittest.TestCase):
    def test_search_records_coverage_and_drops_key_bearing_links(self):
        client = FakeClient(page([1, 2], 2))
        result = europeana.search(client, "Условное", ["TYPE:IMAGE"], 1, 20)
        self.assertTrue(result["coverage"]["complete"])
        self.assertEqual(result["coverage"]["total_results"], 2)
        self.assertIn("qf=TYPE%3AIMAGE", client.paths[0])
        first = result["items"][0]
        self.assertEqual(first["source_url_or_path"], "https://www.europeana.eu/item/100/item_1")
        self.assertNotIn("secret", repr(result))
        self.assertEqual(first["repository_or_archive"], "Условный музей")

    def test_later_page_is_never_complete(self):
        result = europeana.search(FakeClient(page([3], 3)), "Условное", [], 3, 2)
        self.assertFalse(result["coverage"]["complete"])
        self.assertEqual(result["coverage"]["returned"], 1)

    def test_inconsistent_counts_and_duplicates_are_rejected(self):
        broken = page([1, 2], 5)
        broken["itemsCount"] = 3
        with self.assertRaises(SourceError):
            europeana.search(FakeClient(broken), "Условное", [], 1, 20)
        duplicate = page([1, 1], 2)
        with self.assertRaises(SourceError):
            europeana.search(FakeClient(duplicate), "Условное", [], 1, 20)
        with self.assertRaises(SourceError):
            europeana.search(FakeClient({"success": False}), "Условное", [], 1, 20)

    def test_fulltext_keeps_highlights_and_scope(self):
        client = FakeClient(page([1], 1, hits=[{"scope": "/100/item_1", "selectors": []}]))
        result = europeana.search(client, 'fulltext:"Условное"', [], 1, 20, fulltext=True)
        self.assertTrue(client.paths[0].startswith("/fulltext/search.json?"))
        self.assertEqual(result["coverage"]["scope"], "europeana-fulltext-results")
        self.assertEqual(len(result["highlights"]), 1)

    def test_record_identifier_is_validated(self):
        for bad in ("100", "/100/../x", "/100/item/extra", "/ /x"):
            with self.assertRaises(SourceError):
                europeana.record_path(bad)
        client = FakeClient({"success": True, "object": {"about": "/100/other"}})
        with self.assertRaises(SourceError):
            europeana.record(client, "/100/item_1")
        client = FakeClient({"success": True, "object": {"about": "/100/item_1"}})
        self.assertEqual(europeana.record(client, "100/item_1")["source_url_or_path"], "https://www.europeana.eu/item/100/item_1")


class EuropeanaRegistrationTests(unittest.TestCase):
    def test_search_output_registers_as_manual_leads_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            case = directory / "case"
            subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(case),
                            "--research-question", "Где снят условный вид?"], check=True, capture_output=True)
            path = directory / "europeana.json"
            common.save_json(path, europeana.search(FakeClient(page([1, 2], 2, hits=[])), "Условное", [], 1, 20, fulltext=True))
            first = register_search.register(case, path, "Исторические снимки места")
            second = register_search.register(case, path, "Исторические снимки места")
            self.assertEqual(first["added_artifacts"], 2)
            self.assertEqual(second["added_artifacts"], 0)
            with (case / "artifact-register.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual({row["archival_reference"] for row in rows}, {"Europeana ID /100/item_1", "Europeana ID /100/item_2"})
            self.assertNotIn("secret", (case / "artifact-register.csv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
