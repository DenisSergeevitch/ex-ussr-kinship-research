"""Local cross-file search over synthetic material."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.case_lookup import main


class CaseLookup(unittest.TestCase):
    def run_lookup(self, root, *terms):
        out = io.StringIO()
        args = [str(root)]
        for term in terms:
            args.extend(("--term", term))
        with contextlib.redirect_stdout(out):
            status = main(args)
        return status, json.loads(out.getvalue())

    def test_multiple_formats_variants_and_original_text_remain_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "nested").mkdir()
            files = {"journal.md": "Фонд 2151/2/25\n", "nested/records.csv": "имя\nСытник\n",
                     "tree.ged": "1 NAME СИТНИК /Тест/\n", "other.txt": "Nothing\n"}
            for name, content in files.items():
                (root / name).write_text(content, encoding="utf-8")
            status, data = self.run_lookup(root, "2151/2/25", "Сытник", "ситник")
            self.assertEqual(status, 0)
            self.assertEqual(data["counts"]["matching_lines"], 3)
            self.assertEqual({Path(x["path"]).as_posix() for x in data["matches"]},
                             {"journal.md", "nested/records.csv", "tree.ged"})
            for name, content in files.items():
                self.assertEqual((root / name).read_text(encoding="utf-8"), content)

    def test_decomposed_unicode_matches_without_rewriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "names.md"
            path.write_text("Cafe\u0301\n", encoding="utf-8")
            status, data = self.run_lookup(tmp, "CAFÉ")
            self.assertEqual(status, 0)
            self.assertEqual(data["matches"][0]["text"], "Cafe\u0301")

    def test_line_locator_counts_cr_lf_and_crlf_not_unicode_separators(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "notes.md").write_bytes("first\rsecond\r\nthird\u2028hit\n".encode("utf-8"))
            status, data = self.run_lookup(tmp, "hit")
            self.assertEqual(status, 0)
            self.assertEqual(data["matches"][0]["line"], 3)

    def test_unreadable_encoding_is_partial_and_keeps_good_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("hello\n", encoding="utf-8")
            (root / "b.md").write_bytes(b"\xff\xfe")
            status, data = self.run_lookup(root, "hello")
            self.assertEqual(status, 1)
            self.assertTrue(data["incomplete"])
            self.assertEqual(data["counts"]["files_scanned"], 1)
            self.assertEqual(data["matches"][0]["path"], "a.md")

    def test_hidden_and_symlink_paths_are_excluded(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            (root / ".hidden").mkdir()
            (root / ".hidden" / "a.md").write_text("needle", encoding="utf-8")
            (Path(outside) / "secret.md").write_text("needle", encoding="utf-8")
            try:
                (root / "link.md").symlink_to(Path(outside) / "secret.md")
            except OSError:
                self.skipTest("symlink creation unavailable")
            status, data = self.run_lookup(root, "needle")
            self.assertEqual(status, 0)
            self.assertEqual(data["matches"], [])
            self.assertEqual(data["counts"]["hidden_skipped"], 1)
            self.assertEqual(data["counts"]["symlinks_skipped"], 1)

    def test_limits_are_reported_without_claiming_full_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("hit\nhit\n", encoding="utf-8")
            (root / "b.md").write_text("x" * 40, encoding="utf-8")
            with patch("scripts.case_lookup.MAX_RESULTS", 1), patch("scripts.case_lookup.MAX_FILE_BYTES", 20):
                status, data = self.run_lookup(root, "hit")
            self.assertEqual(status, 1)
            self.assertEqual(data["counts"]["matching_lines"], 2)
            self.assertTrue(data["matches_truncated"])
            self.assertTrue(data["incomplete"])
            self.assertIn("b.md", data["failures"][0])

    def test_directory_and_total_byte_budgets_leave_results_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("hit\n", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "b.md").write_text("hit\n", encoding="utf-8")
            for setting, limit in (("MAX_DIRECTORIES", 1), ("MAX_TOTAL_BYTES", 5)):
                with self.subTest(setting=setting), patch("scripts.case_lookup." + setting, limit):
                    status, data = self.run_lookup(root, "hit")
                    self.assertEqual(status, 1)
                    self.assertTrue(data["incomplete"])
                    self.assertEqual(data["counts"]["matching_lines"], 1)

    def test_cli_outputs_json_without_writing_to_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "журнал.md"
            file.write_text("Дело 25\n", encoding="utf-8")
            before = file.read_bytes()
            script = Path(__file__).resolve().parents[1] / "scripts" / "case_lookup.py"
            proc = subprocess.run([sys.executable, str(script), str(root), "--term", "дело"],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["matches"][0]["path"], file.name)
            self.assertEqual(file.read_bytes(), before)

    def test_blank_or_multiline_term_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            for term in ("", " ", "x\ny"):
                with self.subTest(term=term), self.assertRaises(SystemExit) as exc:
                    main([tmp, "--term", term])
                self.assertEqual(exc.exception.code, 2)
