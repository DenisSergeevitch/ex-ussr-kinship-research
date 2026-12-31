"""PDF preflight accepts ordinary report prose and still rejects broken/active HTML."""

from __future__ import annotations

import base64
import hashlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.build_pdf import PRINT_CSP, check_html, embed_images, inspect_html, inspect_report, static_report

try:
    from PIL import Image, PngImagePlugin
except ImportError:
    Image = None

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

    def test_unsupported_file_is_not_opened_for_embedding(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            (report.parent / "note.txt").write_text("Synthetic note", encoding="utf-8")
            with patch("scripts.build_pdf.bounded_file_bytes") as read:
                problems, _, images = inspect_report('<img src="note.txt">', report)
            self.assertTrue(problems)
            self.assertFalse(images)
            read.assert_not_called()

    def test_oversized_image_is_rejected_before_opening(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            (report.parent / "large.png").write_bytes(b"x" * 17)
            with patch("scripts.build_pdf.MAX_IMAGE_BYTES", 16), patch("scripts.research_common.os.open") as open_file:
                problems, _, images = inspect_report('<img src="large.png">', report)
            self.assertTrue(problems)
            self.assertFalse(images)
            open_file.assert_not_called()

    @unittest.skipIf(Image is None, "Pillow is required to decode local images")
    def test_non_image_with_png_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            (report.parent / "bad.png").write_bytes(b"Synthetic non-image")
            problems, _, images = inspect_report('<img src="bad.png">', report)
            self.assertTrue(problems)
            self.assertFalse(images)

    @unittest.skipIf(Image is None, "Pillow is required to decode local images")
    def test_decoded_size_and_total_embedding_are_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            with Image.new("RGB", (2, 2)) as image:
                image.save(report.parent / "photo.png")
            src = '<img src="photo.png">'
            with patch("scripts.build_pdf.MAX_IMAGE_PIXELS", 3):
                problems, _, images = inspect_report(src, report)
            self.assertTrue(problems)
            self.assertFalse(images)
            _, _, first = inspect_report(src, report)
            with patch("scripts.build_pdf.MAX_EMBEDDED_BYTES", len(first[0][3])):
                problems, _, images = inspect_report(src * 2, report)
            self.assertTrue(problems)
            self.assertEqual(len(images), 1)

    @unittest.skipIf(Image is None, "Pillow is required to decode local images")
    def test_print_embeds_only_decoded_pixels_and_disallows_browser_file_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("note", "Synthetic private metadata")
            photo = report.parent / "photo тест.png"
            with Image.new("RGB", (1, 1), (17, 34, 51)) as image:
                image.save(photo, pnginfo=metadata)
            with photo.open("ab") as handle:
                handle.write(b"Synthetic trailing bytes")
            src = '<p>Picture</p>\n<img alt="A &amp; B" src="photo%20тест.png">'
            problems, missing, images = inspect_report(src, report)
            self.assertEqual((problems, missing), ([], []))
            rendered = embed_images(src, images)
            prefix = '<p>Picture</p>\n<img alt="A &amp; B" src="data:image/png;base64,'
            self.assertTrue(rendered.startswith(prefix))
            png = base64.b64decode(rendered[len(prefix):-2], validate=True)
            self.assertNotIn(b"Synthetic", png)
            with Image.open(io.BytesIO(png)) as image:
                self.assertEqual(image.getpixel((0, 0)), (17, 34, 51, 255))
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
