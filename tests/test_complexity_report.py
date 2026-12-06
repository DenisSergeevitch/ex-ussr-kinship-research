"""The informational complexity report used in CI (.github/scripts/complexity_report.py)."""

from __future__ import annotations

import importlib.util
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
        self.assertIn("| `x.py` `grows` | 2 → 4 (+2) | 4 → 6 |", changed)
        self.assertIn("| `x.py` `added` | new, 2 | 2 |", changed)
        self.assertIn("| `x.py` `removed` | removed, was 2 | was 2 |", changed)
        self.assertNotIn("reformatted", changed)
        rows = [line for line in changed.splitlines() if line.startswith("| `")]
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
        self.assertIn("`bad.py`", notes[0])


if __name__ == "__main__":
    unittest.main()
