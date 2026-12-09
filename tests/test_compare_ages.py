"""Checks for conditional comparisons of historical ages."""

import contextlib
import io
import json
import unittest

from scripts.compare_ages import main


class AgeComparisonTest(unittest.TestCase):
    def run_comparison(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = main(list(args))
        self.assertEqual(status, 0)
        return json.loads(out.getvalue())

    def test_inconsistent_ages_produce_disjoint_conditional_windows(self):
        result = self.run_comparison("--observation", "1850:32", "--observation", "1852:30")
        self.assertEqual([x["possible_birth_years"] for x in result["observations"]],
                         [[1817, 1818], [1821, 1822]])
        self.assertIsNone(result["common_birth_years"])
        self.assertEqual(result["assessment"], "no_overlap_under_assumptions")
        self.assertIn("does not disprove", result["limitations"][-1])

    def test_matching_ages_and_year_boundaries(self):
        result = self.run_comparison("--observation", "1850:32", "--observation", "1852:34")
        self.assertEqual(result["common_birth_years"], [1817, 1818])
        self.assertEqual(result["assessment"], "overlap_under_assumptions")
        self.assertIn("does not prove identity", result["limitations"][-1])

    def test_partial_overlap_and_multiple_records(self):
        result = self.run_comparison("--observation", "1900:20", "--observation", "1901:20",
                                     "--observation", "1902:22")
        self.assertEqual(result["common_birth_years"], [1880, 1880])

    def test_zero_age_retains_previous_and_current_birth_year(self):
        result = self.run_comparison("--observation", "1900:0", "--observation", "1901:1")
        self.assertEqual(result["common_birth_years"], [1899, 1900])

    def test_rejects_unknown_invalid_or_impossible_inputs(self):
        for values in (("--observation", "unknown:30", "--observation", "1852:30"),
                       ("--observation", "1850:-1", "--observation", "1852:30"),
                       ("--observation", "1850:1850", "--observation", "1852:30"),
                       ("--observation", "1850:32",),
                       ("--observation", "0:32", "--observation", "1852:30")):
            with self.subTest(values=values), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    main(list(values))
                self.assertEqual(exc.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
