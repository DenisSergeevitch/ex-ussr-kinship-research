#!/usr/bin/env python3
"""Read-only selection of existing case search-log rows for a research question."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path


if __package__:
    from .audit_evidence import split_ids
    from .research_common import bounded_file_bytes, configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from audit_evidence import split_ids
    from research_common import bounded_file_bytes, configure_utf8_stdio

MAX_LOG_BYTES = 32 * 1024 * 1024
REQUIRED = {"search_id"}
EXPECTED = {"target_person_ids", "research_goal", "query", "source_or_domain", "filters",
            "result_status", "artifact_ids", "blocker", "next_step"}


def matches_terms(row, terms, reference_pattern):
    if not terms:
        return None
    if reference_pattern:
        return any(reference_pattern.search(value.casefold()) for value in row.values())
    haystack = "\n".join(row.values()).casefold()
    return any(term in haystack for term in terms)


def build_view(paths, person=None, terms=(), separate_cases=False, *, exact_references=False):
    terms = list(terms)
    result = {"selection": {"person": person, "terms": terms, "separate_cases": separate_cases},
              "inputs": [], "selected": [], "context": [], "unassigned": [], "related": [],
              "limitations": ["Selections contain only supplied search logs; inspect plans, artifacts, corrections and omitted rows.",
                              "Context and related matches are leads, not established identities or relationships. Review selected-person context and unassigned rows even when filtering by terms.",
                              "Matching IDs in separate cases do not establish that the people are identical.",
                              "A row or status does not establish full source coverage or absence of a record."]}
    seen = set()
    seen_paths = set()
    person_pattern = re.compile(r"(?<![\w-])" + re.escape(person) + r"(?![\w-])", re.IGNORECASE) if person else None
    folded_terms = [term.casefold() for term in terms]
    reference_pattern = None
    if exact_references and folded_terms:
        result["selection"]["exact_references"] = True
        alternatives = "|".join(map(re.escape, folded_terms))
        # Attached slashes and dashes continue a reference. A final period can end a sentence.
        part = r"[\w/\u2010-\u2014-]"
        reference_pattern = re.compile(rf"(?<!{part})(?<!\d\.)(?:{alternatives})(?!{part}|\.\d)")
    for path in paths:
        resolved = str(Path(path).resolve())
        if resolved in seen_paths:
            raise ValueError(f"{path}: same input path supplied more than once")
        seen_paths.add(resolved)
        raw = bounded_file_bytes(path, MAX_LOG_BYTES, label=str(path))
        if raw is None:
            raise FileNotFoundError(f"{path}: missing search log")
        if b"\x00" in raw:
            raise ValueError(f"{path}: NUL byte in CSV")
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        fields = reader.fieldnames
        if not fields or len(fields) != len(set(fields)) or not REQUIRED.issubset(fields):
            raise ValueError(f"{path}: missing required or duplicate CSV columns")
        stats = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                 "missing_columns": sorted(EXPECTED.difference(fields)),
                 "rows": 0, "excluded_other_person": 0, "excluded_terms": 0}
        result["inputs"].append(stats)
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num}: malformed CSV row")
            stats["rows"] += 1
            search_id = row["search_id"].strip()
            scoped_id = (resolved if separate_cases else None, search_id)
            if not search_id or scoped_id in seen:
                raise ValueError(f"{path}:{reader.line_num}: missing or duplicate search_id {search_id!r}")
            seen.add(scoped_id)
            ids = set(split_ids(row.get("target_person_ids", "")))
            matches_term = matches_terms(row, folded_terms, reference_pattern)
            entry = {"log": str(path), "ending_line": reader.line_num, "row": row,
                     "matches_terms": matches_term}
            if person and not ids:
                result["unassigned"].append(entry)
            elif person and person not in ids:
                non_target = "\n".join(value for key, value in row.items() if key != "target_person_ids")
                mentions_person = bool(person_pattern.search(non_target))
                if mentions_person or matches_term:
                    entry["match_reasons"] = (["person_id_in_text"] if mentions_person else []) + (["term"] if matches_term else [])
                    result["related"].append(entry)
                else:
                    stats["excluded_other_person"] += 1
            elif terms and not matches_term:
                if person:
                    result["context"].append(entry)
                else:
                    stats["excluded_terms"] += 1
            else:
                result["selected"].append(entry)
    return result


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", help="existing search-log CSV files")
    parser.add_argument("--person", help="exact target_person_id")
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument("--term", action="append", default=[], help="literal case-insensitive term; repeat for alternatives")
    filters.add_argument("--exact-reference", action="append", default=[], metavar="REF",
                         help="match a complete archival reference in any field; repeat for alternatives")
    parser.add_argument("--separate-cases", action="store_true", help="each input log is an independent case with its own IDs")
    args = parser.parse_args(argv)
    terms = args.term or args.exact_reference
    if not args.person and not terms:
        parser.error("supply --person, --term or --exact-reference")
    if (args.person is not None and not args.person.strip()) or any(not t.strip() for t in terms):
        parser.error("person and terms cannot be empty")
    try:
        data = build_view(args.logs, args.person, terms, args.separate_cases,
                          exact_references=bool(args.exact_reference))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"coverage_view: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
