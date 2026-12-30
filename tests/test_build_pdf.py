"""PDF preflight accepts ordinary report prose and still rejects broken/active HTML."""

from __future__ import annotations

import base64
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.build_pdf import PRINT_CSP, check_html, embed_images, inspect_html, inspect_report, static_report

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

    def test_network_images_are_rejected_before_path_lookup(self):
        windows_share = "\\" * 2 + "invalid.test" + "\\share\\photo.png"
        encoded_share = "".join(f"%{ord(c):02X}" for c in windows_share)
        for src in (windows_share, encoded_share, "file://invalid.test/share/photo.png"):
            with self.subTest(src=src), patch("scripts.build_pdf.local_path") as lookup:
                problems, _ = inspect_html(f'<img src="{src}">', Path("report.html"))
                self.assertTrue(problems)
                lookup.assert_not_called()

    def test_print_embeds_local_images_and_disallows_browser_file_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            (report.parent / "photo тест.png").write_bytes(b"image")
            src = '<p>Picture</p>\n<img alt="A &amp; B" src="photo%20тест.png">'
            problems, missing, images = inspect_report(src, report)
            self.assertEqual((problems, missing), ([], []))
            self.assertEqual(
                embed_images(src, images),
                '<p>Picture</p>\n<img alt="A &amp; B" src="data:image/png;base64,aW1hZ2U=">',
            )
            self.assertIn("img-src data:", PRINT_CSP)
            self.assertNotIn("file:", PRINT_CSP.split("base-uri")[0])

    def test_only_the_bundled_viewer_is_removed_before_printing(self):
        template = (SCRIPT.parent.parent / "assets" / "report.template.html").read_text(encoding="utf-8")
        start = template.index('<script id="family-explorer">')
        viewer = template[start:template.index("</script>", start) + len("</script>")]
        # A stale content policy silently disables the interactive report.
        script = viewer.split(">", 1)[1].split("</script>", 1)[0]
        digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", template)
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            prose = f"<p>{PROSE}</p>"
            report.write_text(prose + viewer, encoding="utf-8")
            self.assertEqual(static_report(report), prose)
            self.assertEqual(check_html(report), ([], []))
            for active in (viewer.replace("</script>", "extra()</script>"), viewer + viewer,
                           viewer + "<script>extra()</script>", viewer + '<img src="https://example.org/a">'):
                with self.subTest(suffix=active[-45:]):
                    report.write_text(prose + active, encoding="utf-8")
                    self.assertTrue(any(check_html(report)))

    def test_cli_accepts_report_and_legacy_flag_without_safety_bypass(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            for extra in ([], ["--allow-service-ids"]):
                report.write_text(f"<p>{PROSE}</p>", encoding="utf-8")
                command = [sys.executable, str(SCRIPT), "--html", str(report), "--check-only", *extra]
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
                report.write_text("<script>forbidden()</script>", encoding="utf-8")
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)


if __name__ == "__main__":
    unittest.main()
