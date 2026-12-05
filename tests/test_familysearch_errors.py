"""FamilySearch fragment errors name the file, the row and the kind of link."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import familysearch_browser as browser  # noqa: E402
import research_common as common  # noqa: E402

PAGE = "https://www.familysearch.org/en/search/record/results"
ARK = "https://www.familysearch.org/ark:/61903/"


def fragment(*rows):
    return {"url": PAGE, "captured_at": "2026-12-05T10:00:00Z", "scope": {"description": "test"},
            "index_state": "indexed", "rows": list(rows)}


def row(url, name="Anna Example", **extra):
    return {"url": url, "name": name, "text": name, **extra}


class FragmentErrors(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def write(self, name, content):
        path = self.folder / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return path

    def run_cli(self, *files):
        env = {k: v for k, v in os.environ.items() if k not in ("KINSHIP_LANG", "LC_ALL", "LC_MESSAGES", "LANG")}
        env["KINSHIP_LANG"] = "en"
        result = subprocess.run([sys.executable, str(SCRIPTS / "familysearch.py"), "browser-import", *map(str, files)],
                                capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_unreadable_files_name_the_file_and_reason(self):
        good = self.write("good.json", fragment(row(ARK + "1:1:AAAA-BBB")))
        broken = self.write("broken.json", b'{"url": ')
        legacy = self.write("legacy.json", json.dumps(fragment(row(ARK + "1:1:AAAA-BBB", "Анна")),
                                                      ensure_ascii=False).encode("cp1251"))
        missing = self.folder / "missing.json"
        stderr = self.run_cli(good, broken, legacy, missing)
        self.assertIn("problems in the fragments: 3", stderr)
        self.assertIn(f"{broken}: invalid JSON at line 1", stderr)
        self.assertIn(f"{legacy}: not UTF-8 text", stderr)
        self.assertIn(f"{missing}: cannot read the file", stderr)

    def test_every_bad_row_is_reported_with_its_place(self):
        first = self.write("first.json", fragment(row(ARK + "1:1:AAAA-BBB"), row(ARK + "1:1:CCCC-DDD", name="")))
        second = self.write("second.json", fragment(row(ARK + "1:1:EEEE-FFF", image_url=ARK + "1:1:GGGG-HHH")))
        with self.assertRaises(common.SourceError) as caught:
            browser.browser_import([first, second], [])
        message = str(caught.exception)
        self.assertIn(f"{first}, rows[1]: a browser row needs", message)
        self.assertIn(f"{second}, rows[0]: image_url: a FamilySearch image link (3:1:…) is expected", message)
        self.assertNotIn("rows[0]: a browser row", message)

    def test_link_kinds_are_explained(self):
        cases = {
            "2:1:9779-MFB": "submitted genealogy",
            "4:1:L65R-XJ7": "Family Tree person",
            "1:2:9MWZ-YBY9": "whole record",
            "1:1:..": "record link (1:1:…) is expected",
            "3:1:939K-5BFZ-D": "record link (1:1:…) is expected",
        }
        for suffix, expected in cases.items():
            with self.subTest(suffix=suffix):
                path = self.write("kind.json", fragment(row(ARK + suffix)))
                with self.assertRaises(common.SourceError) as caught:
                    browser.browser_import([path], [])
                self.assertIn(expected, str(caught.exception))
        for value in (None, 42, "http://www.familysearch.org/ark:/61903/1:1:AAAA-BBB", "https://[::1"):
            with self.subTest(value=value), self.assertRaises(common.SourceError):
                browser.fs_url(value, "1:1")

    def test_messages_follow_the_language(self):
        broken = self.write("broken.json", b"[")
        env = {k: v for k, v in os.environ.items() if k not in ("KINSHIP_LANG", "LC_ALL", "LC_MESSAGES", "LANG")}
        env["KINSHIP_LANG"] = "ru"
        result = subprocess.run([sys.executable, str(SCRIPTS / "familysearch.py"), "browser-import", str(broken)],
                                capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("Ошибка: проблем во фрагментах: 1", result.stderr)
        self.assertIn("некорректный JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
