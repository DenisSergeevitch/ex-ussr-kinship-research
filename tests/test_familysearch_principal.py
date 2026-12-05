"""The record subject is recognized by the page label and by the GedcomX role."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import familysearch_browser as browser  # noqa: E402

ARK = "https://www.familysearch.org/ark:/61903/1:1:AAAA-BBB"


class PrincipalTests(unittest.TestCase):
    def persons(self, subject):
        people = [{"name": "Anna Example", **subject}, {"name": "Mira Other", "label": "Mother"}]
        fragment = {"url": "https://www.familysearch.org/en/search/record/results", "scope": {"description": "test"},
                    "captured_at": "2026-12-05T10:00:00Z", "index_state": "indexed",
                    "rows": [{"url": ARK, "name": "Anna Example", "text": "Anna Example", "people": people}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fragment.json"
            path.write_text(json.dumps(fragment), encoding="utf-8")
            return browser.browser_import([path], [])["candidates"][0]["record"]["persons"]

    def test_page_label_and_gedcomx_role_name_the_same_subject(self):
        for subject in ({"label": "Primary"}, {"label": "Principal"}, {"label": " principal "},
                        {"label": "Principal", "principal": True}, {"principal": True}):
            with self.subTest(subject=subject):
                persons = self.persons(subject)
                self.assertNotIn("principal", persons)  # No second, synthetic copy of the subject.
                self.assertEqual(persons["observed-1"]["ark"], "AAAA-BBB")
                self.assertTrue(persons["observed-1"]["principal"])

    def test_namesake_in_another_role_is_not_the_subject(self):
        persons = self.persons({"label": "Godparent"})
        self.assertTrue(persons["principal"]["principal"])
        self.assertEqual(persons["principal"]["ark"], "AAAA-BBB")
        self.assertFalse(persons["observed-1"]["principal"])
        self.assertEqual(persons["observed-1"]["ark"], "")


if __name__ == "__main__":
    unittest.main()
