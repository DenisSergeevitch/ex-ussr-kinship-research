"""Regression checks for standalone family reports."""

import re
import unittest
from pathlib import Path


TEMPLATE = (Path(__file__).resolve().parents[1] / "assets" / "report.template.html").read_text(encoding="utf-8")


class ReportTemplateFeatures(unittest.TestCase):
    def test_long_status_cannot_squeeze_years_into_another_column(self):
        for selector, expected in (
            ("person-card", "grid-template-columns:minmax(0,1fr)"),
            ("person-years", "grid-column:1/-1"),
            ("person-status", "grid-column:1/-1"),
        ):
            with self.subTest(selector=selector):
                rule = re.search(r"^\." + selector + r"\s*\{([^}]+)\}", TEMPLATE, re.M)
                self.assertIsNotNone(rule)
                declarations = re.sub(r"\s+", "", rule.group(1)).split(";")
                self.assertIn(expected, declarations)
                self.assertIn("min-width:0", declarations)

    def test_report_images_stay_offline(self):
        policy = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', TEMPLATE)
        self.assertIsNotNone(policy)
        self.assertIn("img-src file: data:", [rule.strip() for rule in policy.group(1).split(";")])
