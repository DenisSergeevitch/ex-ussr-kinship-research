"""Exercise the download CLI with synthetic viewer and CDN responses."""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gwar

JPEG = b"\xff\xd8\xffsynthetic\xff\xd9"
DOC = gwar.BASE + "/documents/view/?id=42"
DEAL = gwar.BASE + "/documents/view/42/"


class DownloadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "scans"
        self.client = gwar.SourceClient(gwar.BASE, interval=0)
        self.client.opener.open = self.respond
        self.images = []
        self.mode = None

    def respond(self, request, timeout):
        path = urlsplit(request.full_url).path
        if path.startswith("/documents/"):
            kind = "deal" if path.endswith("42/") else "document"
            if self.mode == "wrong type":
                kind = "deal"
            body = ("{'_type':'%s','_id':'42','_source':{'name':'Title'}}" % kind).encode()
        elif request.data:
            query = json.loads(request.data)
            owner = "deal_box_id" if "deal_box_id" in query["queryFields"] else "parent_id"
            offset = query["from"]
            n = 0 if self.mode == "repeat" else offset
            page = {owner: "41" if self.mode == "foreign" else 42,
                    "path": "../bad" if self.mode == "unsafe" else f"folder\\scan {n}.jpg"}
            if self.mode == "reverse":
                page["position_in_doc"] = 2 - n
            hits = [{"_id": str(n), "_source": page}]
            if self.mode == "wrong entity":
                hits[0]["_type"] = "document"
            if offset and self.mode == "short":
                hits = []
            body = json.dumps({"hits": {"total": 2, "hits": hits}}).encode()
        else:
            self.assertIn(request.get_header("Referer"), (DOC, DEAL))
            self.images.append(path)
            if self.mode == "limit":
                raise gwar.SourceError("rate limit", 429)
            body = b"<html>" if self.mode == "interrupt" and "201.jpg" in path else JPEG
            if self.mode == "login":
                body = b"  <html><form>Sign in</form></html>"
        response = io.BytesIO(body)
        response.status = 200
        return response

    def cli(self, *args):
        with patch.object(gwar, "source_client", return_value=self.client):
            return gwar.main(["download", "-o", str(self.out), *args])

    def test_batch_and_renditions(self):
        links = self.root / "links.txt"
        links.write_text(f"See {DOC} and ({DEAL})", encoding="utf-8")
        self.assertEqual(self.cli(DOC, "-f", str(links)), 0)
        self.assertEqual(len(self.images), 4)
        self.assertEqual(self.images[0], "/cdn/imagesfww/folder/scan%200.jpg")
        info = json.loads((self.out / "deal-42-imagesfww/info.json").read_text())
        self.assertEqual(info["document"]["name"], "Title")
        self.assertEqual(info["url"], DEAL)
        self.assertEqual(self.cli("--original", DOC), 0)
        self.assertIn("/imageloadfull/", self.images[-1])
        self.assertEqual(len(list(self.out.rglob("*.jpg"))), 6)

    def test_progress_with_legacy_windows_stdout(self):
        self.out = self.root / "сканы"
        with io.TextIOWrapper(io.BytesIO(), encoding="cp1252") as stream:
            with patch.object(sys, "stdout", stream):
                self.assertEqual(self.cli(DOC), 0)
        self.assertEqual(len(self.images), 2)

    def test_resume_and_repair(self):
        self.mode = "interrupt"
        self.assertEqual(self.cli(DOC), 1)
        self.assertEqual(len(list(self.out.rglob("*.jpg"))), 1)
        self.mode = None
        self.assertEqual(self.cli(DOC), 0)
        self.assertEqual(len(self.images), 3)
        first = self.out / "document-42-imagesfww/0001.jpg"
        first.write_bytes(JPEG.replace(b"synthetic", b"damaged"))
        self.assertEqual(self.cli(DOC), 0)
        self.assertEqual(first.read_bytes(), JPEG)
        self.assertEqual(len(self.images), 4)

    def test_invalid_lists(self):
        for mode in ("wrong type", "foreign", "repeat", "short", "unsafe", "wrong entity"):
            with self.subTest(mode=mode):
                self.mode = mode
                self.assertEqual(self.cli(DOC), 1)
        self.assertFalse(self.images)

    def test_record_limit_before_images(self):
        self.assertEqual(self.cli(DOC, "--max-pages", "1"), 1)
        self.assertFalse(self.images)
        self.assertEqual(self.cli(DOC, "--max-pages", "2"), 0)
        self.assertEqual(len(self.images), 2)

    def test_login_page_stops_batch(self):
        self.mode = "login"
        self.assertEqual(self.cli(DOC, DEAL), 1)
        self.assertEqual(len(self.images), 1)
        self.assertFalse(list(self.out.rglob("*.jpg")))

    def test_stop_batch_on_limit(self):
        self.mode = "limit"
        self.assertEqual(self.cli(DOC, DEAL), 1)
        self.assertEqual(len(self.images), 1)

    def test_position_order_and_changed_list(self):
        self.mode = "reverse"
        self.assertEqual(self.cli(DOC), 0)
        self.assertTrue(self.images[0].endswith("scan%201.jpg"))
        self.mode = None
        self.assertEqual(self.cli(DOC), 1)
        self.assertEqual(len(self.images), 2)

    def test_unrelated_output_preserved(self):
        folder = self.out / "document-42-imagesfww"
        folder.mkdir(parents=True)
        existing = folder / "0001.jpg"
        existing.write_bytes(b"keep")
        self.assertEqual(self.cli(DOC), 1)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertFalse(self.images)

    def test_invalid_inputs(self):
        for value in ("42", "https://notgwar.mil.ru/documents/view/42/", DOC + "abc"):
            self.assertEqual(self.cli(value), 1)
        self.assertFalse(self.out.exists())
