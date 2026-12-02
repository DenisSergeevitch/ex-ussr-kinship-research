"""Фрагмент-доказательство: вырезка с контекстом и рамка вокруг записи."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from scripts.mark_evidence import context_box, main, parse_color

try:
    from PIL import Image
except ImportError:  # Pillow — необязательная зависимость
    Image = None


class Arguments(unittest.TestCase):
    def test_context_is_clamped_to_frame(self):
        self.assertEqual(context_box((0.02, 0.5, 0.5, 0.6), None, 0.05), (0.0, 0.45, 0.55, 0.65))

    def test_mark_must_lie_inside_explicit_crop(self):
        self.assertEqual(context_box((0.2, 0.2, 0.3, 0.3), (0.1, 0.1, 0.4, 0.4), 0.05), (0.1, 0.1, 0.4, 0.4))
        with self.assertRaises(ValueError):
            context_box((0.2, 0.2, 0.5, 0.3), (0.1, 0.1, 0.4, 0.4), 0.05)

    def test_color(self):
        self.assertEqual(parse_color("#ff0000"), (255, 0, 0))
        for bad in ("red", "ff00", "gg0000"):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                parse_color(bad)


@unittest.skipIf(Image is None, "Pillow не установлен")
class Marking(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_fragment_has_context_and_red_outline(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp, "page.png"), Path(tmp, "fragment.png")
            Image.new("RGB", (1000, 2000), "white").save(src)
            before = src.read_bytes()
            code, stdout, _ = self.run_main(str(src), "--box", "0.2,0.5,0.6,0.52",
                                            "--out", str(out), "--context", "0.1", "--line", "3")
            self.assertEqual(code, 0)
            self.assertEqual(stdout.strip(), str(out))
            self.assertEqual(src.read_bytes(), before)
            with Image.open(out) as fragment:
                self.assertEqual(fragment.size, (600, 440))
                # рамка начинается на 100 px (запас 0.1 × 1000) и 200 px (0.1 × 2000)
                self.assertEqual(fragment.getpixel((100, 220)), (255, 0, 0))
                self.assertEqual(fragment.getpixel((300, 200)), (255, 0, 0))
                self.assertEqual(fragment.getpixel((300, 220)), (255, 255, 255))
                self.assertEqual(fragment.getpixel((10, 10)), (255, 255, 255))

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp, "page.png"), Path(tmp, "fragment.png")
            Image.new("RGB", (100, 100), "white").save(src)
            out.write_bytes(b"keep")
            code, _, err = self.run_main(str(src), "--box", "0.1,0.1,0.5,0.5", "--out", str(out))
            self.assertEqual(code, 2)
            self.assertIn("перезапись запрещена", err)
            self.assertEqual(out.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
