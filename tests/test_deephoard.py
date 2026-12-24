"""Synthetic desktop responses. No service, credentials, models or network."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import deephoard as dh
from scripts import register_search


def reply(data):
    return {"content": [{"type": "text", "text": json.dumps(data)}], "isError": False}


class DeepHoard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.job = dict(name="A", id="J1", status="done", phase="search", skip=[], frames=42, frames_read=42)
        self.status = dict(installed=True, tab="cyrillic", surnames=["Тестов"], on_hold=[],
                           list=[self.job, dict(self.job, id="J2", name="B")])
        self.counts = dict(book="A", surnames=[dict(surname="Тестов", sure=1, sure_or_maybe=2)])
        self.hit = dict(level="sure", rank=1, score=0.9, frame="p00072_L", read_as="Тестовъ",
                        crop_file="", page_file="missing.jpg", original_url="")
        self.hits = dict(book="A", surname="Тестов", finds=[self.hit])
        self.common = ["--book", "J1", "--surname", "тестов", "--reference", "F1/2/3",
                       "--limit", "1", "--expected-frames", "60"]

    def invoke(self, flags, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(dh.main(self.common + flags), code, err.getvalue())
        self.assertNotIn("test-secret", out.getvalue() + err.getvalue())
        if code:
            self.assertEqual(out.getvalue(), "")
        else:
            return json.loads(out.getvalue())

    def saved(self, *extra, code=0, same_run=True):
        args = ["--same-run"] if same_run else []
        for flag, data in [("status", self.status), ("counts", reply(self.counts)),
                           ("hits", {"jsonrpc": "2.0", "id": 3, "result": reply(self.hits)})]:
            path = self.root / (flag + ".json")
            path.write_text(json.dumps(data), encoding="utf-8")
            args += ["--" + flag, str(path)]
        return self.invoke(args + list(extra), code)

    def test_extent_and_limit_are_independent_of_completion(self):
        result = self.saved()
        self.assertEqual(result["coverage"]["flags"], ["frame-count-mismatch", "possibly-truncated"])
        self.assertFalse(result["coverage"]["complete"])
        self.assertIn("p00072_L", result["candidates"][0]["archival_reference"])
        self.assertNotIn("J2", str(result))

    def test_not_eligible_for_fresh_results(self):
        for delta, flag in [({"skip": ["Тестов"]}, "skipped"), ({"status": "error"}, "check-queue"),
                            ({"status": "running"}, "check-queue"), ({"phase": "download"}, "not-search-phase")]:
            with self.subTest(flag=flag), patch.dict(self.job, delta):
                result = self.saved()
                self.assertIn(flag, result["coverage"]["flags"])
                self.assertIsNone(result["candidates"])
        for delta in [{"surnames": []}, {"installed": False}]:
            with patch.dict(self.status, delta):
                self.saved("--manual", code=1)

    def test_held_keeps_existing_finds_but_never_overrides_skip(self):
        self.status["on_hold"] = ["Тестов"]
        result = self.saved()
        self.assertIn("on-hold", result["coverage"]["flags"])
        self.assertEqual(len(result["candidates"]), 1)
        self.assertFalse(result["coverage"]["complete"])
        with patch.dict(self.counts, {"surnames": []}):
            self.assertIsNone(self.saved()["candidates"])
        self.job["skip"] = ["Тестов"]
        self.assertIsNone(self.saved()["candidates"])

    def test_saved_inputs_require_same_run_even_for_unique_titles(self):
        for explicit_id in (False, True):
            if explicit_id:
                self.counts["id"] = self.hits["id"] = "J1"
            result = self.saved(same_run=False)
            self.assertIsNone(result["candidates"])
            self.assertIn("unverified-saved-run", result["coverage"]["flags"])
            self.saved("--manual", same_run=False, code=1)
            self.assertEqual(len(self.saved("--manual")["items"]), 1)
        self.counts["id"] = "J2"
        self.saved(code=1)

    def test_same_title_requires_saved_job_identity_in_both_payloads(self):
        self.status["list"][1]["name"] = "A"
        self.assertIn("ambiguous-saved-counts", self.saved()["coverage"]["flags"])
        self.counts["id"] = "J1"
        self.assertIn("ambiguous-saved-hits", self.saved()["coverage"]["flags"])
        self.saved("--manual", code=1)
        self.hits["id"] = "J2"
        self.saved(code=1)
        self.hits["id"] = "J1"
        self.assertEqual(len(self.saved("--manual")["items"]), 1)

    def test_weak_hits_do_not_fill_summary_and_sure_is_a_subset(self):
        self.hits["finds"].append(dict(self.hit, level="weak", rank=2))
        def flags():
            return self.saved("--limit", "30")["coverage"]["flags"]
        self.assertIn("possibly-truncated", flags())
        self.hits["finds"][1]["level"] = "maybe"
        self.assertNotIn("possibly-truncated", flags())
        self.hit["level"] = "maybe"
        self.assertIn("possibly-truncated", flags())
        self.counts["surnames"][0]["sure"] = 0
        self.hit["level"] = "sure"
        self.assertIn("check-summary", flags())
        self.counts["surnames"][0]["sure"] = 3
        self.saved(code=1)

    def test_missing_summary_vs_zero_finds(self):
        with patch.dict(self.counts, {"surnames": []}):
            self.assertIsNone(self.saved()["candidates"])
        self.hits["finds"] = []
        self.assertEqual(self.saved()["candidates"], [])
        self.saved("--manual", code=1)

    def test_crop_only_retains_the_lead_and_warns_about_the_missing_page(self):
        self.hit.update(page_file="", crop_file="crop.jpg")
        review = self.saved("--manual")
        self.assertIn("missing-page-locator", review["coverage"]["flags"])
        self.assertEqual(review["items"][0]["snapshot"]["crop_file"], "crop.jpg")
        self.hit["original_url"] = "https://example.org/book/72"
        self.assertNotIn("missing-page-locator", self.saved()["coverage"]["flags"])

    def test_sensitive_locators_and_nonlocal_image_paths_are_not_exported(self):
        for delta in [{"original_url": "https://user:test-secret@example.org/frame"},
                      {"original_url": "https://example.org/frame?token=test-secret"},
                      {"original_url": "http://localhost:9000/mcp/test-secret"},
                      {"read_as": "password=test-secret"},
                      {"page_file": r"\\other\share\page.jpg"}, {"page_file": "//other/share/page.jpg"},
                      {"crop_file": "https://example.org/crop.jpg"}, {"crop_file": "../crop.jpg"},
                      {"page_file": r"folder\..\page.jpg"}]:
            with self.subTest(field=next(iter(delta))), patch.dict(self.hit, delta):
                self.saved("--manual", code=1)
        with patch.dict(self.hit, page_file=r"C:\scans\page.jpg", crop_file="/scans/crop.jpg"):
            self.assertEqual(len(self.saved()["candidates"]), 1)

    def test_mixed_and_invalid_responses(self):
        for delta in [{"book": "B"}, {"id": "J2"}, {"surname": "Other"},
                      {"finds": [dict(self.hit, rank=2)]},
                      {"finds": [dict(self.hit, frame="")]}, {"finds": [dict(self.hit, id="J2")]},
                      {"finds": [dict(self.hit, score=float("nan"))]}]:
            with patch.dict(self.hits, delta):
                self.saved(code=1)
        for response in [{"error": {}}, {"isError": True}, {"content": []}]:
            with self.assertRaises(ValueError):
                dh.payload(response)

    def test_repeat_candidate_import_keeps_registers_separate(self):
        case = self.root / "case"
        subprocess.run([sys.executable, str(Path(dh.__file__).with_name("init_case.py")), "--case-dir",
                        str(case), "--research-question", "Review candidates"], check=True, capture_output=True)
        unchanged = {path: path.read_bytes() for path in case.glob("*.csv")
                     if path.name not in ("artifact-register.csv", "search-log.csv")}
        path = self.root / "result.json"
        handoff = self.saved("--manual")
        handoff["coverage"]["complete"] = True  # Simulate an edited file.
        path.write_text(json.dumps(handoff), encoding="utf-8")
        for count in (1, 0):
            report = register_search.register(case, path, "Review candidates")
            self.assertEqual(report["added_artifacts"], count)
            self.assertEqual(report["added_search_log"], count)
        self.assertEqual(unchanged, {p: p.read_bytes() for p in unchanged})
        self.assertIn("partial", (case / "search-log.csv").read_text(encoding="utf-8"))
        snapshot, = (case / "sources" / "manual").glob("*.json")
        original = {p: p.read_bytes() for p in case.glob("*.csv")}
        for content in (b"{}", None):
            if content is None:
                snapshot.unlink()
            else:
                snapshot.write_bytes(content)
            with self.assertRaises(register_search.SourceError):
                register_search.register(case, path, "Review candidates")
            self.assertEqual(original, {p: p.read_bytes() for p in original})
        self.assertFalse(snapshot.exists())

    @patch.object(dh.http.client, "HTTPConnection")
    def test_live_reads_only_the_requested_book(self, connection):
        requests = []
        conn = connection.return_value
        response = conn.getresponse.return_value

        def handle(method, path, body, headers):
            msg = json.loads(body)
            requests.append(msg)
            response.status = 202 if "id" not in msg else 200
            if msg["method"] == "initialize":
                result = dict(protocolVersion="2025-06-18", serverInfo=dict(name="deephoard"))
            elif msg["method"] == "tools/list":
                result = dict(tools=[dict(name=t) for t in ("status", "get_finds", "remove")])
            elif msg["method"] == "tools/call":
                params = msg["params"]
                result = reply(self.status if params["name"] == "status" else
                               self.hits if "surname" in params["arguments"] else self.counts)
            else:
                return
            response.read.return_value = json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)).encode()

        conn.request.side_effect = handle
        with patch.dict(os.environ, DEEPHOARD_MCP_URL="http://localhost:9000/mcp/test-secret"):
            self.invoke(["--live"])
            self.assertEqual([msg["params"] for msg in requests[3:]], [
                dict(name="status", arguments={}), dict(name="get_finds", arguments={"id": "J1"}),
                dict(name="get_finds", arguments=dict(id="J1", surname="Тестов", limit=1))])
            response.read.return_value = b""
            conn.request.side_effect = None
            response.status = 302
            self.invoke(["--live"], 1)

    @patch.object(dh.http.client, "HTTPConnection")
    def test_refuse_nonlocal_or_ambiguous_endpoint(self, connection):
        for url in ["https://example.org/mcp/test-secret", "http://localhost:123/mcp/test-secret?x=1",
                    "http://localhost:123@other/mcp/test-secret", "http://127.0.0.1:0/mcp/test-secret"]:
            with patch.dict(os.environ, DEEPHOARD_MCP_URL=url):
                self.invoke(["--live"], 1)
        connection.assert_not_called()
