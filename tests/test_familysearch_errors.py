"""FamilySearch fragment errors name the file, the row and the kind of link."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
        # Assertions quote English messages; pin the language whatever the locale.
        language = patch.dict(os.environ, {"KINSHIP_LANG": "en"})
        language.start()
        self.addCleanup(language.stop)

    def write(self, name, content):
        path = self.folder / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return path

    def run_cli(self, *files):
        env = {"KINSHIP_LANG": "en"}
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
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
            "2:1:TEST-GENEALOGY": "submitted genealogy",
            "4:1:TEST-PERSON": "Family Tree person",
            "1:2:TEST-RECORD": "whole record",
            "1:1:..": "record link (1:1:…) is expected",
            "3:1:TEST-IMAGE": "record link (1:1:…) is expected",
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

    def test_invalid_link_diagnostics_do_not_echo_access_secrets(self):
        for value in ("https://username:secret@www.familysearch.org/ark:/61903/1:1:TEST-ROW",
                      ARK + "2:1:TEST-GENEALOGY?access_token=secret#secret"):
            with self.subTest(value=value), self.assertRaises(common.SourceError) as caught:
                browser.fs_url(value, "1:1")
            self.assertNotIn("secret", str(caught.exception))
            self.assertNotIn("username", str(caught.exception))

    def test_decoded_input_errors_are_file_scoped_without_tracebacks(self):
        escaped = json.dumps(fragment(row(ARK + "1:1:TEST-ROW", name="\ud800"))).encode("ascii")
        surrogate = self.write("surrogate.json", escaped)
        deep = self.write("deep.json", ("[" * 1500 + "0" + "]" * 1500).encode("ascii"))
        stderr = self.run_cli(surrogate, deep)
        self.assertIn("problems in the fragments: 2", stderr)
        self.assertIn(f"{surrogate}: JSON text contains an unpaired Unicode surrogate", stderr)
        # Interpreters may reject the depth during decoding or return a non-object.
        self.assertTrue(any(f"{deep}: {reason}" in stderr for reason in
                            ("invalid JSON data", "a browser fragment must be a JSON object")), stderr)

    def test_messages_follow_the_language(self):
        broken = self.write("broken.json", b"[")
        env = {"KINSHIP_LANG": "ru"}
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        result = subprocess.run([sys.executable, str(SCRIPTS / "familysearch.py"), "browser-import", str(broken)],
                                capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("Ошибка: проблем во фрагментах: 1", result.stderr)
        self.assertIn("некорректный JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
