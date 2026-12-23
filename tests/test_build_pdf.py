"""PDF preflight accepts ordinary report prose and still rejects broken/active HTML."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.build_pdf import inspect_html, print_pdf

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build_pdf.py"
PROSE = (
    "The hypothesis remains unresolved. The birth date is corroborated by a "
    "single-source extract, while another account is contradicted. "
    "Archive call number A-1234; citation C-0002; IG-family; artifact_id."
)


class PdfPreflight(unittest.TestCase):
    def test_english_prose_and_identifiers_are_allowed(self):
        problems, missing = inspect_html(f"<p>{PROSE}</p>", Path("report.html"))
        self.assertEqual((problems, missing), ([], []))

    def test_unfilled_placeholders_are_rejected(self):
        for source in ("<p><Name></p>", "<p><ФИО></p>", "<p>&lt;" + "x" * 400 + "&gt;</p>",
                       "<title>&lt;Report title&gt;</title>"):
            with self.subTest(source=source[:30]):
                problems, _ = inspect_html(source, Path("report.html"))
                self.assertTrue(problems)

    def test_active_html_and_unavailable_images_are_rejected(self):
        for source in (
            "<script>alert(1)</script>",
            '<a href="javascript:alert(1)">source</a>',
            '<img src="https://example.org/photo.jpg">',
            '<img src="missing-photo.jpg">',
        ):
            with self.subTest(source=source):
                problems, missing = inspect_html(source, Path("report.html"))
                self.assertTrue(problems or missing)

    def test_cli_accepts_report_and_legacy_flag_without_safety_bypass(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            for extra in ([], ["--allow-service-ids"]):
                report.write_text(f"<p>{PROSE}</p>", encoding="utf-8")
                command = [sys.executable, str(SCRIPT), "--html", str(report), "--check-only", *extra]
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
                report.write_text("<script>forbidden()</script>", encoding="utf-8")
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)


class PdfBrowserProfile(unittest.TestCase):
    def test_only_windows_seeds_the_disposable_profile_before_each_attempt(self):
        for platform in ("win32", "linux"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as folder:
                report = Path(folder) / "report.html"
                report.write_text("<p>Report</p>", encoding="utf-8")
                profiles = []

                def render(command, **kwargs):
                    options = dict(arg.split("=", 1) for arg in command if "=" in arg)
                    profile = Path(options["--user-data-dir"])
                    pdf = Path(options["--print-to-pdf"])
                    self.assertEqual(profile.parent, pdf.parent)
                    self.assertNotEqual(profile.parent, report.parent.resolve())
                    state = profile / "Local State"
                    if platform == "win32":
                        settings = json.loads(state.read_text(encoding="utf-8"))["password_manager"]
                        self.assertIs(settings["os_password_blank"], False)
                        self.assertEqual(settings["os_password_last_changed"], "13344473600123456")
                        self.assertNotIn(profile, profiles)
                    else:
                        self.assertFalse(state.exists())
                    profiles.append(profile)
                    if "--headless=new" in command:
                        return subprocess.CompletedProcess(command, 1, stderr=b"retry")
                    self.assertIn("--headless", command)
                    pdf.write_bytes(b"%PDF-1.4\n/Type /Page\n%%EOF")
                    return subprocess.CompletedProcess(command, 0, stderr=b"")

                with patch("scripts.build_pdf.sys.platform", platform), \
                        patch("scripts.build_pdf.time.time_ns", return_value=1_700_000_000_123_456_789), \
                        patch("scripts.build_pdf.subprocess.run", side_effect=render):
                    self.assertEqual(print_pdf("chrome", report, report.with_suffix(".pdf")), 0)
                self.assertEqual(len(profiles), 2)
                self.assertTrue(all(not path.exists() for path in profiles))


if __name__ == "__main__":
    unittest.main()
