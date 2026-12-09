"""Checks for conditional comparisons of historical ages."""

import contextlib
import datetime
import io
import json
import unittest

from scripts.compare_ages import compare, main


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

    def test_windows_match_independent_calendar_enumeration(self):
        # Check actual possible birthdays on dates spanning a leap reference year.
        for age in (0, 1, 25, 32):
            observed = set()
            for year in range(2000 - age - 2, 2000 - age + 2):
                birth = datetime.date(year, 1, 1)
                while birth.year == year:
                    for month, day in ((1, 1), (2, 29), (12, 31)):
                        on_date = datetime.date(2000, month, day)
                        if birth <= on_date:
                            actual = on_date.year - birth.year - ((on_date.month, on_date.day) <
                                                                 (birth.month, birth.day))
                            if actual == age:
                                observed.add(birth.year)
                    birth += datetime.timedelta(days=1)
            window = compare([(2000, age), (2000, age)])["common_birth_years"]
            self.assertEqual(observed, set(range(window[0], window[1] + 1)))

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
