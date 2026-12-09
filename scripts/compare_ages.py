#!/usr/bin/env python3
"""Compare birth-year windows implied by ages at known reference years.

Each --observation is YEAR:AGE. Years are the dates to which the ages refer,
not necessarily the dates when documents were written. The calculation assumes
ages are exact completed years; source errors and other age conventions require
separate historical assessment. This helper does not identify people.
"""

from __future__ import annotations

import argparse
import json
import re


def observation(value):
    if not re.fullmatch(r"[0-9]{1,4}:[0-9]{1,4}", value):
        raise argparse.ArgumentTypeError("expected a known reference year and age as YEAR:AGE")
    year, age = map(int, value.split(":"))
    if not 1 <= year <= 9999 or year - age - 1 < 1:
        raise argparse.ArgumentTypeError("reference year and age must yield birth years from 1 to 9999")
    return year, age


def compare(observations):
    rows = [
        {"reference_year": year, "reported_age": age,
         "possible_birth_years": [year - age - 1, year - age]}
        for year, age in observations
    ]
    lower = max(row["possible_birth_years"][0] for row in rows)
    upper = min(row["possible_birth_years"][1] for row in rows)
    return {
        "observations": rows,
        "common_birth_years": [lower, upper] if lower <= upper else None,
        "assessment": "overlap_under_assumptions" if lower <= upper else "no_overlap_under_assumptions",
        "assumptions": [
            "Each age is exact completed years as of its supplied reference year.",
            "The reference year, age reading and calendar-year convention are correct.",
        ],
        "limitations": [
            "Year-level windows are not exact dates; an observation date within its year is unknown.",
            "Different conventions, inaccurate or rounded ages, and uncertain dates can change the result.",
            "Overlap does not prove identity; non-overlap alone does not disprove it.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observation", action="append", type=observation, required=True,
                        help="known reference year and reported completed age as YEAR:AGE; repeat")
    args = parser.parse_args(argv)
    if len(args.observation) < 2:
        parser.error("provide at least two --observation values")
    print(json.dumps(compare(args.observation), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
