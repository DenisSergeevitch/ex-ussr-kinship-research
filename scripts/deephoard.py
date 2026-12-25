#!/usr/bin/env python3
"""Review one DeepHoard book and surname. Local JSON by default, optional read-only MCP."""
from __future__ import annotations

import argparse
import http.client
import json
import math
import os
import re
import sys
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

if __package__:
    from .gedcom_sources import clean_output
    from .research_common import bounded_file_bytes, configure_utf8_stdio, fingerprint
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gedcom_sources import clean_output
    from research_common import bounded_file_bytes, configure_utf8_stdio, fingerprint

MAX_BYTES = 8 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def payload(value):
    """Accept an unwrapped object, an MCP result or a JSON-RPC response."""
    require(isinstance(value, dict) and "error" not in value, "Invalid response or JSON-RPC error")
    if "jsonrpc" in value:
        value = value.get("result")
    require(isinstance(value, dict) and not value.get("isError"), "DeepHoard tool failed")
    if "content" in value:
        blocks = value["content"]
        require(isinstance(blocks, list) and len(blocks) == 1 and isinstance(blocks[0], dict)
                and blocks[0].get("type") == "text", "Expected one JSON text block")
        value = json.loads(blocks[0]["text"])
    require(isinstance(value, dict) and "error" not in value, "Invalid DeepHoard result")
    return value


def load(path):
    raw = bounded_file_bytes(path, MAX_BYTES)
    require(raw is not None, "Missing input file")
    return payload(json.loads(raw.decode("utf-8-sig")))


class LocalReader:
    """DeepHoard's stateless local JSON transport. No routing via a proxy or redirects."""

    def __init__(self):
        match = re.fullmatch(r"http://(?:localhost|127\.0\.0\.1):([0-9]{1,5})(/mcp/[A-Za-z0-9_-]+)",
                             os.environ.get("DEEPHOARD_MCP_URL", ""))
        require(match and 0 < int(match[1]) <= 65535, "Expected a local DEEPHOARD_MCP_URL")
        self.port, self.path, self.serial = int(match[1]), match[2], 0
        version = "2025-06-18"
        result = self.request("initialize", {"protocolVersion": version, "capabilities": {},
                                             "clientInfo": {"name": "kinship-reader", "version": "1"}})
        require(result.get("protocolVersion") == version and result["serverInfo"]["name"] == "deephoard",
                "Unexpected MCP server or protocol")
        self.request("notifications/initialized", {}, notify=True)
        self.tools = {t["name"] for t in self.request("tools/list", {})["tools"]}

    def request(self, method, params, notify=False):
        self.serial += 1
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            msg["id"] = self.serial
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("POST", self.path, json.dumps(msg).encode(),
                         {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
            response = conn.getresponse()
            require(response.status == (202 if notify else 200), "Local DeepHoard request failed")
            if notify:
                return None
            raw = response.read(MAX_BYTES + 1)
            require(len(raw) <= MAX_BYTES, "Response too large")
            data = json.loads(raw)
            require(isinstance(data, dict) and data.get("jsonrpc") == "2.0" and data.get("id") == self.serial,
                    "Unexpected JSON-RPC response")
            return payload(data)
        finally:
            conn.close()

    def call(self, name, **arguments):
        require(name in {"status", "get_finds"} and name in self.tools, "Missing or unsupported read tool")
        return self.request("tools/call", {"name": name, "arguments": arguments})


def names(values):
    require(isinstance(values, list) and all(isinstance(s, str) for s in values), "Invalid surname list")
    return {s.casefold() for s in values}


def inspect_book(status, book_id, surname, expected=None):
    books = [row for row in status["list"] if row["id"] == book_id]
    require(len(books) == 1 and books[0]["name"], "Missing or ambiguous book id")
    book = books[0]
    key = surname.casefold()
    checks = [
        (status.get("installed") is not True, "setup-unverified"),
        (status.get("tab") not in ("cyrillic", "latin"), "check-tab"),
        (status.get("tab") == "latin" and not status.get("latin_ready"), "latin-not-ready"),
        (key not in names(status["surnames"]), "not-selected"),
        (key in names(status["on_hold"]), "on-hold"),
        (key in names(book["skip"]), "skipped"),
        (book["phase"] != "search", "not-search-phase"),
        (book["status"] != "done" or bool(book.get("error")), "check-queue"),
    ]
    flags = [label for condition, label in checks if condition]
    total = book.get("frames")
    if type(total) is not int or total <= 0 or type(book.get("frames_read")) is not int or book["frames_read"] != total:
        flags.append("check-progress")
    if expected is None or type(total) is not int or total <= 0:
        flags.append("extent-unverified")
    elif total != expected:
        flags.append("frame-count-mismatch")
    return {"book": book_id, "name": book["name"], "surname": surname,
            "tab": status.get("tab"), "phase": book["phase"], "status": book["status"],
            "frames": total, "frames_read": book.get("frames_read"), "expected": expected,
            "flags": flags, "complete": False}


def listed(review, counts):
    if "note" in counts and not counts.get("surnames"):
        review["flags"].append("no-summary")
        return False
    require(counts.get("id", review["book"]) == review["book"] and
            counts.get("book") == review["name"] and isinstance(counts["surnames"], list),
            "Check book identity and availability of its summary")
    matching = [r for r in counts["surnames"] if r["surname"].casefold() == review["surname"].casefold()]
    if len(matching) != 1:
        review["flags"].append("surname-summary-unverified")
        return False
    # DeepHoard uses the stored spelling to locate a surname's results on disk.
    review["surname"] = matching[0]["surname"]
    count = matching[0]["sure_or_maybe"]
    require(type(count) is int and count >= 0, "Invalid candidate count")
    review["sure_or_maybe"] = count
    sure = matching[0].get("sure")
    if sure is not None:
        require(type(sure) is int and 0 <= sure <= count, "Invalid sure count")
        review["sure"] = sure
    return True


def candidates(review, hits, limit, reference):
    require(hits.get("id", review["book"]) == review["book"] and
            hits.get("surname") == review["surname"] and hits.get("book") == review["name"],
            "Expected the selected book and surname")
    rows = hits["finds"]
    require(isinstance(rows, list) and len(rows) <= limit, "Check the requested limit")
    sure = sum(row["level"] == "sure" for row in rows)
    combined = sure + sum(row["level"] == "maybe" for row in rows)
    expected_sure = review.get("sure", sure)
    if len(rows) == limit or combined < review["sure_or_maybe"] or sure < expected_sure:
        review["flags"].append("possibly-truncated")
    if combined > review["sure_or_maybe"] or sure > expected_sure:
        review["flags"].append("check-summary")
    items = []
    for rank, row in enumerate(rows, 1):
        require(type(row["rank"]) is int and row["rank"] == rank, "Expected a ranked result prefix")
        require(row.get("id", review["book"]) == review["book"], "Mixed book IDs")
        frame = row["frame"]
        require(isinstance(frame, str) and frame.strip(), "Missing frame label")
        require(type(row["score"]) in (int, float) and math.isfinite(row["score"]), "Invalid score")
        require(row["level"] in ("sure", "maybe", "weak") and
                all(isinstance(row[k], str) for k in ("read_as", "page_file", "crop_file")), "Invalid candidate")
        # Inspect text only. Never resolve a supplied file path or contact a share.
        for field in ("page_file", "crop_file"):
            path = row[field].strip().replace("\\", "/")
            require(not path.startswith("//") and "://" not in path and ".." not in PureWindowsPath(path).parts
                    and not re.search(r"[\x00-\x1f]", row[field]), "Invalid local image path")
        url = row.get("original_url", "")
        require(isinstance(url, str) and (not url or (re.fullmatch(r"https?://[^\s\\]+", url)
                                                     and urlsplit(url).hostname)), "Invalid source URL")
        if not url and not row["page_file"].strip() and "missing-page-locator" not in review["flags"]:
            review["flags"].append("missing-page-locator")
        key = fingerprint([reference, review["book"], frame])
        items.append({"id": fingerprint([key, review["surname"], row["rank"]]),
                      "source_title": "DeepHoard candidate | " + reference + " | " + frame,
                      "archival_reference": reference + ", frame " + frame,
                      "source_url": url, "source_type": "index",
                      "independence_group": "register-" + fingerprint(reference),
                      "summary": "Candidate only. Verify the whole act, role and original before use.",
                      "snapshot": {k: row[k] for k in ("rank", "level", "score", "read_as", "page_file", "crop_file")}})
    return items


def read_finds(client, args, review, status):
    # Even a unique title or a stable job ID can recur across different runs.
    if not client and not args.same_run:
        review["flags"].append("unverified-saved-run")
        return None
    ambiguous = not client and sum(b["name"] == review["name"] for b in status["list"]) > 1
    counts = client.call("get_finds", id=args.book) if client else load(args.counts)
    if ambiguous and "id" not in counts:
        review["flags"].append("ambiguous-saved-counts")
        return None
    if not listed(review, counts) or not (client or args.hits):
        return None
    hits = (client.call("get_finds", id=args.book, surname=review["surname"], limit=args.limit)
            if client else load(args.hits))
    if ambiguous and "id" not in hits:
        review["flags"].append("ambiguous-saved-hits")
        return None
    return candidates(review, hits, args.limit, args.reference)


def run(args):
    client = LocalReader() if args.live else None
    status = client.call("status") if client else load(args.status)
    review = inspect_book(status, args.book, args.surname, args.expected_frames)
    # Holding a surname preserves its earlier finds. A per-book skip is different.
    ready = not set(review["flags"]).difference({"extent-unverified", "frame-count-mismatch", "check-progress",
                                                "on-hold"})
    items = None
    if ready and (args.counts or client):
        items = read_finds(client, args, review, status)
    if items is None:
        review["flags"].append("finds-not-reviewed")
    if args.manual:
        require(items, "No candidates to register. Inspect the review and log actual coverage separately")
        return {"source": "manual", "source_or_domain": "DeepHoard", "items": items,
                "query": {"id": args.book, "surname": review["surname"], "limit": args.limit,
                          "reference": args.reference}, "coverage": review}
    return {"coverage": review, "candidates": items}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--live", action="store_true", help="read from local DeepHoard via DEEPHOARD_MCP_URL")
    source.add_argument("--status", type=Path, help="saved status JSON")
    parser.add_argument("--book", required=True, help="exact queue id")
    parser.add_argument("--reference", required=True, help="independently checked archival reference")
    parser.add_argument("--surname", required=True)
    parser.add_argument("--expected-frames", type=int)
    parser.add_argument("--counts", type=Path, help="saved get_finds(id) JSON")
    parser.add_argument("--hits", type=Path, help="saved get_finds(id, surname, limit) JSON")
    parser.add_argument("--same-run", action="store_true",
                        help="confirm from request records that all saved replies belong to this job and run")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--manual", action="store_true", help="prepare register_search.py input for review")
    args = parser.parse_args(argv)
    if args.live and (args.counts or args.hits or args.same_run) or args.hits and not args.counts:
        parser.error("Use --counts before --hits and keep saved responses separate from --live")
    if not 1 <= args.limit <= 200 or (args.expected_frames is not None and args.expected_frames < 1):
        parser.error("Invalid limit or expected frame count")
    if not all(s.strip() for s in (args.surname, args.reference, args.book)):
        parser.error("Empty selector")
    try:
        result = run(args)
        require(clean_output(result) == result, "Remove credentials from source data")
        output = json.dumps(result, ensure_ascii=False, allow_nan=False)
        require("/mcp/" not in output.casefold(), "Remove endpoint credentials from source data")
        print(output)
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError,
            OverflowError, RecursionError):
        print("Check local connection, selected book, surname and response formats. No result exported.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    sys.exit(main())
