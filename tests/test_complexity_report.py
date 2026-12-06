"""The informational complexity report used in CI (.github/scripts/complexity_report.py)."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".github" / "scripts" / "complexity_report.py"
SPEC = importlib.util.spec_from_file_location("complexity_report", SCRIPT)
complexity_report = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(complexity_report)


def measure(source: str) -> dict:
    found = complexity_report.measure(textwrap.dedent(source), "x.py")
    return {name: function.complexity for (_, name), function in found.items()}


class Counting(unittest.TestCase):
    def test_assertion_condition_is_not_counted_twice(self):
        self.assertEqual(measure("def f(a, b):\n    assert a and b\n"), {"f": 2})

    def test_branches_loops_handlers_and_operators(self):
        values = measure(
            """
            def f(items, flag):
                if flag and items:                  # +2
                    pass
                elif flag:                          # +1
                    pass
                for item in items:                  # +2 with else
                    pass
                else:
                    pass
                while flag:                         # +1
                    flag = False
                try:                                # +2: one handler and else
                    pass
                except ValueError:
                    pass
                else:
                    pass
                finally:
                    pass
                with open(items) as handle:         # +0
                    pass
                assert items                        # +1
                kept = [i for i in items if i if flag]  # +3
                return kept if kept else None       # +1
            """
        )
        self.assertEqual(values, {"f": 14})

    def test_nested_functions_and_methods_are_reported_on_their_own(self):
        values = measure(
            """
            class Reader:
                def read(self, rows):
                    def keep(row):
                        return row or None
                    key = lambda row: row if row else 0
                    return sorted(filter(keep, rows), key=key)

            def outer():
                pass

            def outer():
                pass
            """
        )
        self.assertEqual(values, {"Reader.read": 2, "Reader.read.keep": 2, "outer": 1, "outer#2": 1})


class Report(unittest.TestCase):
    BEFORE = """
        def grows(a):
            if a:
                return 1
            return 0

        def reformatted(a):
            return a

        def removed(a):
            return a and a
        """

    AFTER = """
        def grows(a):
            if a:
                return 1
            if a is None or a == 0:
                return 2
            return 0

        def reformatted( a ):
            # Formatting and comments are not a change.
            return a

        def added(a):
            return [x for x in a]
        """

    def report(self):
        before = complexity_report.measure(textwrap.dedent(self.BEFORE), "x.py")
        after = complexity_report.measure(textwrap.dedent(self.AFTER), "x.py")
        return complexity_report.report(after, before)

    def test_lists_changed_functions_with_before_and_after(self):
        text = self.report()
        changed = text.split("### Functions changed by this pull request")[1].split("###")[0]
        self.assertIn("| <code>x.py</code> <code>grows</code> | 2 → 4 (+2) | 4 → 6 |", changed)
        self.assertIn("| <code>x.py</code> <code>added</code> | new, 2 | 2 |", changed)
        self.assertIn("| <code>x.py</code> <code>removed</code> | removed, was 2 | was 2 |", changed)
        self.assertNotIn("reformatted", changed)
        rows = [line for line in changed.splitlines() if line.startswith("| <code>")]
        self.assertEqual(len(rows), 3)
        self.assertIn("grows", rows[0])  # the largest increase comes first

    def test_summary_without_base(self):
        after = complexity_report.measure(textwrap.dedent(self.AFTER), "x.py")
        text = complexity_report.report(after)
        self.assertNotIn("changed by this pull request", text)
        self.assertIn("3 functions, mean 2.3; by grade: A 3, B 0, C 0, D 0, E 0, F 0.", text)

    def test_unparsable_file_is_noted_not_fatal(self):
        notes = []
        found = complexity_report.collect([("bad.py", "def f(:\n"), ("ok.py", "def g():\n    pass\n")], notes)
        self.assertEqual([name for _, name in found], ["g"])
        self.assertEqual(len(notes), 1)
        self.assertIn("<code>bad.py</code>", notes[0])

    def test_deep_or_invalid_source_does_not_hide_other_files(self):
        notes, skipped = [], set()
        deep = "def deep():\n    return " + "1+" * 2000 + "1\n"
        found = complexity_report.collect(
            [("deep.py", deep), ("encoding.py", b"\xff"), ("ok.py", "def kept(): pass")], notes, skipped)
        self.assertEqual(list(found), [("ok.py", "kept")])
        self.assertEqual(skipped, {"deep.py", "encoding.py"})
        before = complexity_report.measure("def previous(): pass", "deep.py")
        text = complexity_report.report(found, before, notes, skipped)
        self.assertNotIn("removed, was", text)
        self.assertIn("Totals exclude skipped files", text)

    def test_untrusted_filenames_stay_inside_table_cells(self):
        name = "odd|`<img src=x>\n.py"
        text = complexity_report.report(complexity_report.measure("def f(): pass", name))
        self.assertNotIn("<img", text)
        self.assertIn("odd&#124;&#96;&lt;img src=x&gt;&#92;n.py", text)


class LocalGit(unittest.TestCase):
    def test_large_files_and_symlinks_are_skipped_without_losing_valid_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            (root / "scripts" / "ok.py").write_text("def kept(): pass\n", encoding="utf-8")
            (root / "scripts" / "large.py").write_bytes(b"#" * (complexity_report.MAX_SOURCE_BYTES + 1))
            target = root / "outside.py"
            target.write_text("def outsideTarget(): pass\n", encoding="utf-8")
            link = root / "scripts" / "link.py"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                pass  # Windows accounts may lack permission to create symlinks.
            result = subprocess.run([sys.executable, str(SCRIPT)], cwd=root, capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("source exceeds the advisory parser's size limit", result.stdout)
            self.assertIn("<code>kept</code>", result.stdout)
            self.assertNotIn("outsideTarget", result.stdout)
            if link.is_symlink():
                self.assertIn("not a regular source file", result.stdout)

    def test_merge_first_parent_and_unicode_sources_are_compared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                                      encoding="utf-8").stdout.strip()

            git("init", "-q")
            git("config", "user.name", "Synthetic test")
            git("config", "user.email", "synthetic@example.invalid")
            git("config", "commit.gpgsign", "false")
            git("config", "core.autocrlf", "false")
            (root / "scripts").mkdir()
            source = root / "scripts" / "кириллица.py"
            source.write_bytes("# coding: cp1251\ndef имя(flag):\n    return 1\n".encode("cp1251"))
            git("add", ".")
            git("commit", "-qm", "Synthetic base")
            base = git("rev-parse", "HEAD")
            git("checkout", "-qb", "topic")
            source.write_bytes("# coding: cp1251\ndef имя(flag):\n    return 1 if flag else 2\n".encode("cp1251"))
            git("commit", "-qam", "Synthetic topic")
            git("checkout", "-qb", "target", base)
            (root / "scripts" / "unrelated.py").write_text("def unrelated(): pass\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "Synthetic target advance")
            target = git("rev-parse", "HEAD")
            git("merge", "--no-ff", "topic", "-m", "Synthetic merge")
            self.assertEqual(git("rev-parse", "HEAD^1"), target)
            env = dict(os.environ, PYTHONIOENCODING="cp1252")
            result = subprocess.run([sys.executable, str(SCRIPT), "--base", "HEAD^1"], cwd=root,
                                    capture_output=True, encoding="utf-8", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            changed = result.stdout.split("### Functions changed by this pull request")[1].split("###")[0]
            self.assertIn("<code>кириллица.py</code> <code>имя</code> | 1 → 2 (+1)", changed)
            self.assertNotIn("unrelated", changed)

    def test_missing_revision_is_informational(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
            result = subprocess.run([sys.executable, str(SCRIPT), "--head", "missing-revision"],
                                    cwd=tmp, capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("No metrics were evaluated", result.stdout)


if __name__ == "__main__":
    unittest.main()
