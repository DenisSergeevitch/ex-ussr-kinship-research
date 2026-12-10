#!/usr/bin/env python3
"""Find literal variants in selected local case text files without changing them."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

EXTENSIONS = {".md", ".txt", ".csv", ".tsv", ".json", ".ged"}
MAX_FILES = 10000
MAX_DIRECTORIES = 10000
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_RESULTS = 1000
MAX_PREVIEW = 1000


def normalized(value):
    return unicodedata.normalize("NFC", value).casefold()


def lookup(root, terms):
    hits, failures = [], []
    counts = {"directories_scanned": 0, "files_considered": 0, "files_scanned": 0,
              "bytes_read": 0, "matching_lines": 0,
              "hidden_skipped": 0, "symlinks_skipped": 0, "other_files_skipped": 0}
    search_terms = [(term, normalized(term)) for term in terms]
    stopped = False

    def walk_error(exc):
        failures.append(f"directory error: {exc}")

    for directory, subdirs, names in os.walk(root, topdown=True, onerror=walk_error, followlinks=False):
        if counts["directories_scanned"] >= MAX_DIRECTORIES:
            failures.append("directory budget reached; remaining directories were not checked")
            break
        counts["directories_scanned"] += 1
        parent = Path(directory)
        keep = []
        for name in sorted(subdirs):
            path = parent / name
            if path.is_symlink():
                counts["symlinks_skipped"] += 1
            elif name.startswith("."):
                counts["hidden_skipped"] += 1
            else:
                keep.append(name)
        subdirs[:] = keep
        for name in sorted(names):
            path = parent / name
            if path.is_symlink():
                counts["symlinks_skipped"] += 1
                continue
            if name.startswith("."):
                counts["hidden_skipped"] += 1
                continue
            if path.suffix.lower() not in EXTENSIONS:
                counts["other_files_skipped"] += 1
                continue
            if counts["files_considered"] >= MAX_FILES or counts["bytes_read"] >= MAX_TOTAL_BYTES:
                failures.append("scan budget reached; remaining files were not checked")
                stopped = True
                break
            counts["files_considered"] += 1
            try:
                if not path.is_file():
                    failures.append(f"not a regular file: {path.relative_to(root)}")
                    continue
                with path.open("rb") as handle:
                    allowance = min(MAX_FILE_BYTES, MAX_TOTAL_BYTES - counts["bytes_read"])
                    raw = handle.read(allowance + 1)
                counts["bytes_read"] += len(raw)
                if len(raw) > allowance:
                    failures.append(f"file exceeds remaining scan budget: {path.relative_to(root)}")
                    if allowance < MAX_FILE_BYTES:
                        stopped = True
                        break
                    continue
                content = raw.decode("utf-8-sig")
            except (OSError, UnicodeError) as exc:
                failures.append(f"cannot read {path.relative_to(root)}: {exc}")
                continue
            counts["files_scanned"] += 1
            for line_number, line in enumerate(re.split(r"\r\n|\r|\n", content), 1):
                folded = normalized(line)
                found = [original for original, term in search_terms if term in folded]
                if not found:
                    continue
                counts["matching_lines"] += 1
                if len(hits) < MAX_RESULTS:
                    hits.append({"path": str(path.relative_to(root)), "line": line_number,
                                 "text": line[:MAX_PREVIEW], "text_truncated": len(line) > MAX_PREVIEW,
                                 "matched_terms": found})
        if stopped:
            break
    return {"root": str(root), "terms": terms, "extensions": sorted(EXTENSIONS),
            "counts": counts, "matches": hits, "matches_truncated": counts["matching_lines"] > len(hits),
            "incomplete": bool(failures), "failures": failures,
            "notice": "Literal line matches are leads, not proof of identity, source independence or complete research."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="local case directory; hidden entries and symlinks are excluded")
    parser.add_argument("--term", action="append", required=True, help="literal variant, repeat for alternatives")
    args = parser.parse_args(argv)
    if args.root.is_symlink() or not args.root.is_dir():
        parser.error("root must be an existing non-symlink directory")
    if any(not value.strip() or "\n" in value or "\r" in value for value in args.term):
        parser.error("terms must be nonempty and confined to one line")
    result = lookup(args.root, args.term)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["incomplete"] else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    raise SystemExit(main())
