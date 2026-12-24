#!/usr/bin/env python3
"""Compare regional routes and supplied citations with one person's local search log."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import coverage_view, find_sources, gedcom_sources
    from .audit_evidence import split_ids
    from .research_common import SourceError, bounded_file_bytes, configure_utf8_stdio, fingerprint, read_register
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import coverage_view
    import find_sources
    import gedcom_sources
    from audit_evidence import split_ids
    from research_common import SourceError, bounded_file_bytes, configure_utf8_stdio, fingerprint, read_register


def host(locator):
    value = locator.strip()
    if "://" not in value:
        value = "//" + value
    try:
        return re.sub(r"^www\.", "", (urlsplit(value).hostname or "").casefold())
    except ValueError:
        return ""


def marker(scope, kind, key):
    return "followup=" + fingerprint([scope, kind, key])[:20]


def annotate(scope, kind, key, rows, valid_ids, label=""):
    """Keep earlier and conflicting attempts visible. Host matches never close a check."""
    token = marker(scope, kind, key)
    matches, context = [], []
    for row in rows:
        source = row["source_or_domain"].strip()
        if token in re.split(r"[\s;,]+", row["filters"]):
            matches.append(row)
        elif source and (source == key or source == label or
                         (kind != "question" and host(source) and host(source) == host(key))):
            context.append(row["search_id"])
    state = "review-context" if context else "no-linked-check"
    if matches:
        outcomes = set()
        for row in matches:
            status = row["result_status"].strip().casefold()
            ids = split_ids(row["artifact_ids"])
            if row["blocker"].strip() or status == "blocked":
                outcomes.add("blocked")
            elif status == "found" and ids and set(ids) <= valid_ids:
                outcomes.add("inspect-find")
            elif status in {"not-found", "no_results"} and not ids:
                outcomes.add("searched-scope-only")
            else:
                outcomes.add("review-attempt")
        state = outcomes.pop() if len(outcomes) == 1 else "review-history"
    return {"marker": token, "state": state, "attempts": [r["search_id"] for r in matches],
            "context": context}


def routes(scope, regions, title, rows, valid_ids):
    refs = find_sources.REFERENCES
    labels = set()
    routing = (refs / "regional-source-routes.md").read_text(encoding="utf-8")
    for region in regions:
        labels.update(find_sources.regional_labels(routing, region))
    catalogue = list(find_sources.catalogue((refs / "seed-sources.md").read_text(encoding="utf-8")))
    find_sources.check_labels(catalogue, labels)
    selected = [r for r in catalogue if r.label in labels]
    record, year = scope["record"], scope["year"]
    ranked = find_sources.suggestions(selected, [title], record, year, labels)
    fallback = sorted(selected, key=lambda r: find_sources.priority(r, record, year), reverse=True)
    seen = set()
    for row in ranked + fallback:
        if (row.url, row.label) in seen:
            continue
        seen.add((row.url, row.label))
        yield {"label": row.label, "url": row.url, "line": row.line,
               **annotate(scope, "route", row.url, rows, valid_ids, row.label)}


def supplied(args):
    if args.inventory:
        raw = bounded_file_bytes(args.inventory, 64 * 1024 * 1024)
        if not raw:
            raise ValueError("Missing or empty inventory")
        data = json.loads(raw.decode("utf-8-sig"))
    elif args.gedcom:
        data = gedcom_sources.inventory(args.gedcom, [args.xref], [])
    else:
        return {}, []
    selection = data["selection"]
    if selection["people"] != [args.xref] or selection["families"]:
        raise ValueError("Use a single-person GEDCOM inventory with linked families only")
    owners = {args.xref, *selection["linked_families"]}
    links = {}
    for item in data["findings"]:
        owner = item["owner"]["xref"]
        if owner not in owners:
            raise ValueError("Unexpected GEDCOM owner")
        if item["kind"] == "url":
            links.setdefault(item["value"], []).append(
                {"owner": owner, "lines": [p["line"] for p in item["path"]]})
    return links, data["diagnostics"]


def plan(args):
    case = args.case_dir
    _, people = read_register(case / "person-register.csv", "person_id")
    person = next((p for p in people if p["person_id"] == args.person), None)
    if person is None:
        raise ValueError("Unknown case person")
    _, artifacts = read_register(case / "artifact-register.csv", "artifact_id")
    valid_ids = {a["artifact_id"] for a in artifacts}
    related = [a for a in artifacts if args.person in split_ids(a["person_ids"]) or
               a["artifact_id"] in split_ids(person["source_artifact_ids"])]
    log = coverage_view.build_view([case / "search-log.csv"], person=args.person)
    if log["inputs"][0]["missing_columns"]:
        raise ValueError("Use the case search-log.csv schema")
    rows = [r["row"] for r in log["selected"]]
    links, diagnostics = supplied(args)
    for item in related:
        locator = item["source_url_or_path"].strip()
        if locator:
            links.setdefault(locator, []).append({"artifact": item["artifact_id"]})
    scope = {"person": args.person, "region": sorted(set(args.region)), "place": args.place,
             "year": args.year, "record": args.record, "topic": args.topic}
    title = " ".join((args.place, args.topic, args.record, "registers" if args.record == "parish" else ""))
    return {"scope": scope, "gedcom_xref": args.xref, "diagnostics": diagnostics,
            "citations": [{"locator": url, "from": origins, **annotate(scope, "citation", url, rows, valid_ids)}
                          for url, origins in links.items()],
            "routes": list(routes(scope, args.region, title, rows, valid_ids)),
            "history": [{k: row[k] for k in ("search_id", "result_status", "artifact_ids", "blocker", "next_step")}
                        for row in rows],
            "unassigned": [e["row"]["search_id"] for e in log["unassigned"]],
            "limitations": ["Private local leads only. Reconcile history and unassigned searches before retrying.",
                            "Check dates, relevance and actual pages. A route, attempt or miss proves no relationship."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, required=True)
    parser.add_argument("--person", required=True, help="exact case person_id")
    parser.add_argument("--region", action="append", required=True, choices=find_sources.REGIONS)
    parser.add_argument("--place", required=True, help="historical locality and jurisdiction")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--record", choices=find_sources.HINTS, default="parish")
    parser.add_argument("--topic", default="", help="additional terms for catalogue ranking")
    tree = parser.add_mutually_exclusive_group()
    tree.add_argument("--gedcom", type=Path)
    tree.add_argument("--inventory", type=Path, help="existing single-person gedcom_sources.py JSON")
    parser.add_argument("--xref", help="explicitly map the case person to this GEDCOM XREF")
    args = parser.parse_args(argv)
    if bool(args.gedcom or args.inventory) != bool(args.xref):
        parser.error("Supply --xref with --gedcom or --inventory")
    if not args.place.strip() or not 1 <= args.year <= 9999:
        parser.error("Check the place and event year")
    try:
        output = gedcom_sources.clean_output(plan(args))
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, ValueError, SourceError, csv.Error, KeyError, TypeError, AttributeError, RecursionError) as exc:
        print(f"Cannot build follow-ups: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    sys.exit(main())
