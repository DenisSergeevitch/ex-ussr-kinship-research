#!/usr/bin/env python3
"""Read-only selection of existing case search-log rows for a research question."""

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path


REQUIRED = {"search_id", "target_person_ids", "research_goal", "query",
            "source_or_domain", "filters", "result_status", "artifact_ids",
            "blocker", "next_step"}


def build_view(paths, person=None, terms=()):
    result = {"selection": {"person": person, "terms": list(terms)},
              "inputs": [], "selected": [], "unassigned": [],
              "limitations": ["Selections contain only supplied search logs; inspect plans, artifacts, corrections and omitted rows.",
                              "A row or status does not establish full source coverage or absence of a record."]}
    seen = set()
    for path in paths:
        raw = Path(path).read_bytes()
        if b"\x00" in raw:
            raise ValueError(f"{path}: NUL byte in CSV")
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        fields = reader.fieldnames
        if not fields or len(fields) != len(set(fields)) or not REQUIRED.issubset(fields):
            raise ValueError(f"{path}: missing required or duplicate CSV columns")
        stats = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                 "rows": 0, "excluded_other_person": 0, "excluded_terms": 0}
        result["inputs"].append(stats)
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num}: malformed CSV row")
            stats["rows"] += 1
            search_id = row["search_id"].strip()
            if not search_id or search_id in seen:
                raise ValueError(f"{path}:{reader.line_num}: missing or duplicate search_id {search_id!r}")
            seen.add(search_id)
            ids = {x.strip() for x in row["target_person_ids"].replace(",", ";").split(";") if x.strip()}
            if person and ids and person not in ids:
                stats["excluded_other_person"] += 1
                continue
            haystack = "\n".join(row.values()).casefold()
            if terms and not any(term.casefold() in haystack for term in terms):
                stats["excluded_terms"] += 1
                continue
            entry = {"log": str(path), "ending_line": reader.line_num, "row": row}
            result["unassigned" if person and not ids else "selected"].append(entry)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", help="existing search-log CSV files")
    parser.add_argument("--person", help="exact target_person_id")
    parser.add_argument("--term", action="append", default=[], help="literal case-insensitive term; repeat for alternatives")
    args = parser.parse_args(argv)
    if not args.person and not args.term:
        parser.error("supply --person and/or --term")
    if (args.person is not None and not args.person.strip()) or any(not t.strip() for t in args.term):
        parser.error("person and terms cannot be empty")
    try:
        data = build_view(args.logs, args.person, args.term)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"coverage_view: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
