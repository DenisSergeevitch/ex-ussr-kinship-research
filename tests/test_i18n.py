"""Script messages: language choice and complete catalogs for every tr() call."""

from __future__ import annotations

import ast
import json
import os
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.i18n import LOCALES, language, supported, tr

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"


def fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name is not None}


def messages() -> dict[str, str]:
    """Every literal message passed to tr(), with the file that uses it."""
    found: dict[str, str] = {}
    for path in sorted(SCRIPTS.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr":
                first = node.args[0] if node.args else None
                if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
                    raise AssertionError(f"{path.name}:{node.lineno}: tr() needs a literal message")
                found[first.value] = path.name
    return found


class Language(unittest.TestCase):
    def test_override_then_posix_order(self):
        cases = [
            ({}, "en"),
            ({"LANG": "ru_RU.UTF-8"}, "ru"),
            ({"LANG": "ru_RU.UTF-8", "KINSHIP_LANG": "en"}, "en"),
            ({"LANG": "en_US.UTF-8", "KINSHIP_LANG": "ru"}, "ru"),
            ({"LANG": "en_US.UTF-8", "LC_MESSAGES": "ru_RU.UTF-8"}, "ru"),
            ({"LANG": "ru_RU.UTF-8", "LC_ALL": "C"}, "en"),
            ({"LANG": "ru_RU.UTF-8", "LC_ALL": "C.UTF-8"}, "en"),
            ({"LANG": "xx_YY.UTF-8"}, "en"),
            ({"KINSHIP_LANG": "../ru"}, "en"),
        ]
        for environ, expected in cases:
            with self.subTest(environ=environ), patch("scripts.i18n.windows_language", return_value=None):
                self.assertEqual(language(environ), expected)

    def test_locale_name_forms(self):
        for value in ("ru", "ru_RU", "ru-RU", "ru_RU.UTF-8", "ru_RU@euro", "ru:en"):
            with self.subTest(value=value):
                self.assertEqual(supported(value), "ru")


class Translate(unittest.TestCase):
    def test_any_field_name_is_allowed(self):
        with patch.dict(os.environ, {"KINSHIP_LANG": "en"}):
            self.assertEqual(tr("Error: {message}", message="x"), "Error: x")


class Catalogs(unittest.TestCase):
    def test_every_catalog_matches_the_messages(self):
        used = messages()
        self.assertTrue(used)
        catalogs = sorted(LOCALES.glob("*.json"))
        self.assertTrue(catalogs)
        for path in catalogs:
            with self.subTest(catalog=path.name):
                catalog = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(sorted(set(used) - set(catalog)), [], "untranslated")
                self.assertEqual(sorted(set(catalog) - set(used)), [], "no longer used")
                for message, translation in catalog.items():
                    self.assertEqual(fields(translation), fields(message), message)


class Cli(unittest.TestCase):
    def run_check(self, **environ: str) -> str:
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            report.write_text("<p>Report</p>", encoding="utf-8")
            env = dict(environ)
            if os.name == "nt" and "SystemRoot" in os.environ:
                env["SystemRoot"] = os.environ["SystemRoot"]
            result = subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "build_pdf.py"), "--html", str(report), "--check-only"],
                capture_output=True, env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.decode("utf-8")

    def test_english_by_default_and_russian_from_locale(self):
        self.assertEqual(self.run_check(LANG="C").strip(), "Check passed.")
        self.assertEqual(self.run_check(LANG="ru_RU.UTF-8").strip(), "Проверка пройдена.")
        self.assertEqual(self.run_check(LANG="ru_RU.UTF-8", KINSHIP_LANG="en").strip(), "Check passed.")


if __name__ == "__main__":
    unittest.main()
