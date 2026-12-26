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
    from . import citation_leads, coverage_view, find_sources, gedcom_sources
    from .audit_evidence import split_ids
    from .research_common import SourceError, bounded_file_bytes, configure_utf8_stdio, fingerprint, read_register
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import citation_leads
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


def logged(filters, token):
    value = filters.strip()
    if value.startswith(("{", "[")):
        try:
            data, end = json.JSONDecoder().raw_decode(value)
        except ValueError:
            return False
        if isinstance(data, dict):
            tags = data.get("followups", [])
            if data.get("followup") == token or (isinstance(tags, list) and token in tags):
                return True
        value = value[end:].strip()
        if not value.startswith(";"):
            return False
    return token in re.split(r"[\s;,]+", value)


def annotate(scope, kind, key, rows, valid_ids, label=""):
    """Keep earlier and conflicting attempts visible. Host matches never close a check."""
    token = marker(scope, kind, [key, label] if label else key)
    matches, context = [], []
    for row in rows:
        source = row["source_or_domain"].strip()
        if logged(row["filters"], token):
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


def archive_matches(catalogue, reference):
    match = re.match(r"([^\W\d_]{3,12})\b", reference)
    if not match:
        return []
    code = match[1].upper()
    if code == "НГАБ":
        code = "НИАБ"
    # Trust the catalogue's spelling to distinguish ДАДнО from a word like Фонд.
    prefix = re.compile(r"\b" + re.escape(code) + r"\b", re.I)
    hits = []
    for row in catalogue:
        found = prefix.search(row.label)
        if found and sum(c.isupper() for c in found[0]) >= 2:
            hits.append(row)
    fond = re.match(r"[\s,]*(?:ф\.|фонд[ау]?|fond)?\s*№?\s*((?:[^\W\d_]-)?\d+)\b(?![-–—]\w)",
                    reference[match.end():], re.I)
    if fond:
        number = re.compile(r"\b(?:ф\.|фонд[ау]?|fond)\s*№?\s*" + re.escape(fond[1]) + r"\b(?![-–—]\w)", re.I)
        # A shared acronym does not link an unrelated fond or a different repository.
        exact = [row for row in hits if number.search(row.label)]
        if code == "НИАБ":
            return exact + [row for row in catalogue
                            if row.label == "Национальный исторический архив Беларуси (Минск)"]
        hits = exact + [row for row in hits if not re.search(r"\b(?:ф\.|фонд[ау]?\b|fond\b)", row.label, re.I)]
    return hits


def routes(scope, regions, title, rows, valid_ids, reference, links):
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
    # A regional checklist is not exhaustive. Include direct archive matches
    # from the wider catalogue without adding every generic keyword hit.
    direct = archive_matches(catalogue, reference)
    # Promote existing regional entry points reached by deeper links from this case.
    # A shared host on a large portal is too broad to select a collection.
    cited_hosts = {host(url) for url in links if url.lower().startswith(("https://", "http://"))}
    if reference:
        direct = [r for r in direct if citation_leads.compatible(r.label, reference)]
    cited = [r for r in selected if host(r.url) in cited_hosts and urlsplit(r.url).path in ("", "/")]
    for row in dict.fromkeys(direct + cited + ranked + fallback):
        yield {"label": row.label, "url": row.url, "line": row.line, "grade": row.grade,
               "reason": ("archive" if row in direct else "cited-host" if row in cited else
                          "terms" if row in ranked else "regional"),
               **annotate(scope, "route", row.url, rows, valid_ids, row.label)}


def supplied(args, person_ids):
    if args.inventory:
        raw = bounded_file_bytes(args.inventory, 64 * 1024 * 1024)
        if not raw:
            raise ValueError("Missing or empty inventory")
        data = json.loads(raw.decode("utf-8-sig"))
    elif args.gedcom:
        data = gedcom_sources.inventory(args.gedcom, [args.xref], [])
    else:
        return {}, [], []
    selection = data["selection"]
    if selection["people"] != [args.xref] or selection["families"]:
        raise ValueError("Use a single-person GEDCOM inventory with linked families only")
    hints = set(selection.get("case_refn_hints", []))
    if (hints & person_ids) - {args.person}:
        raise ValueError("Conflicting GEDCOM REFN matches another case person. Verify the XREF and ID namespace")
    if "case_refn_hints" not in selection:
        data["diagnostics"].append({"kind": "legacy_inventory_check_xref_manually"})
    elif args.person not in hints:
        data["diagnostics"].append({"kind": "unverified_case_mapping_check_xref_manually"})
    owners = {args.xref, *selection["linked_families"]}
    links = {}
    citations = []
    pointers = {item["path"][-1]["line"]: item["value"] for item in data["findings"]
                if item["kind"] == "reference" and item["path"] and item["path"][-1]["tag"] == "SOUR"}
    for item in data["findings"]:
        owner = item["owner"]["xref"]
        if owner not in owners:
            raise ValueError("Unexpected GEDCOM owner")
        if item["kind"] == "url":
            origin = {"owner": owner, "lines": [p["line"] for p in item["path"]]}
            if "url_lines" in item:
                origin["url_lines"] = item["url_lines"]
            links.setdefault(item["value"], []).append(origin)
        else:
            lead = citation_leads.extract(item, selection.get("event_details", {}), pointers)
            if lead:
                citations.append(lead)
    citation_leads.scoped_keys(citations, data["findings"])
    return links, data["diagnostics"], citations


def locators(item):
    """Treat locators as text. Never probe a path from a supplied register."""
    for field in ("source_url", "local_path"):
        if item.get(field, "").strip():
            yield item[field].strip()
    value = item.get("source_url_or_path", "").strip()
    if not value:
        return
    # Without a URL, a semicolon may be part of a literal filename.
    if ";" not in value or "://" not in value:
        yield value
        return
    for group in re.split(r";\s+", value):
        while group.strip():
            first, _, rest = group.partition(";")
            if "://" in first:
                yield group.strip()
                break
            if first.strip():
                yield first.strip()
            group = rest


def questions(scope, person, rows, valid_ids):
    """Finite, conditional research leads, never generated people or recursive expansions."""
    event = scope["event"]
    if not event:
        return []
    steps = []

    def add(key, action, depends=()):
        check = annotate(scope, "question", key, rows, valid_ids)
        steps.append({"key": key, "after_review": list(depends), "action": action, **check})

    add("original", "Verify the full entry, role, identity, date and residence of " + person +
        ". Check marginal notes and namesakes.")
    if event == "birth":
        add("parents", "Read both parents and the mother's maiden name if stated. Distinguish sponsors.",
            ("original",))
        add("marriage", "If the couple is identified, seek their marriage and investigations in both parishes.",
            ("parents",))
    else:
        clues = {"marriage": "Check age, marital status, previous spouse, origin and marriage investigation.",
                 "death": "Separate death from burial. Check age, informant, origin and surviving spouse.",
                 "household": "Check household number, age basis, stated relationship and transfers."}
        add("identity", clues[event], ("original",))
        action = "Seek birth or baptism in the verified locality of origin"
        if scope["age"] is not None:
            latest = scope["year"] - scope["age"]
            action += f", initially {latest - 1}–{latest} if age in completed years is correct"
        add("birth", action + ". Check both parents and widen for ages, calendars and gaps.", ("identity",))
        if event == "death":
            add("succession", "If relevant, check inheritance and guardianship for explicit kinship.", ("identity",))
        if event == "household":
            add("previous", "Trace the same household in the preceding list, including departures.", ("identity",))
    add("household", "Check a nearby independent household, revision or confession list. Compare explicit roles,"
        " ages and origin. Co-residence alone cannot establish parents.", ("original",))
    return steps


def plan(args):
    case = args.case_dir
    _, people = read_register(case / "person-register.csv", "person_id")
    person = next((p for p in people if p["person_id"] == args.person), None)
    if person is None:
        raise ValueError("Unknown case person")
    _, artifacts = read_register(case / "artifact-register.csv", "artifact_id")
    valid_ids = {a["artifact_id"] for a in artifacts if not a["person_ids"].strip()
                 or args.person in split_ids(a["person_ids"])}
    related = [a for a in artifacts if args.person in split_ids(a["person_ids"]) or
               a["artifact_id"] in split_ids(person["source_artifact_ids"])]
    log = coverage_view.build_view([case / "search-log.csv"], person=args.person)
    if log["inputs"][0]["missing_columns"]:
        raise ValueError("Use the case search-log.csv schema")
    rows = [r["row"] for r in log["selected"]]
    links, diagnostics, archival = supplied(args, {p["person_id"] for p in people})
    for item in related:
        for locator in dict.fromkeys(locators(item)):
            links.setdefault(locator, []).append({"artifact": item["artifact_id"]})
    anchor = next((a for a in related if a["artifact_id"] == args.artifact), None)
    if args.artifact and (not anchor or args.artifact not in valid_ids):
        raise ValueError("Select an artifact linked to this person")
    reference = anchor["archival_reference"].strip().replace(":", " ") if anchor else ""
    scope = {"person": args.person, "region": sorted(set(args.region)), "place": args.place,
             "year": args.year, "record": args.record, "topic": args.topic, "event": args.event,
             "artifact": args.artifact, "age": args.age}
    title = " ".join((args.place, args.topic, "parish registers" if args.record == "parish" else args.record))
    result = {"scope": scope, "gedcom_xref": args.xref, "diagnostics": diagnostics,
            "citations": [{"locator": url, "from": origins, **annotate(scope, "citation", url, rows, valid_ids)}
                          for url, origins in links.items()],
            "questions": questions(scope, person["preferred_label"], rows, valid_ids),
            "routes": list(routes(scope, args.region, title, rows, valid_ids, reference, links)),
            "history": [{k: row[k] for k in ("search_id", "result_status", "artifact_ids", "blocker", "next_step")}
                        for row in rows],
            "unassigned": [e["row"]["search_id"] for e in log["unassigned"]],
            "limitations": ["Private local leads only. Reconcile history and unassigned searches before retrying.",
                            "Treat supplied URLs and paths as untrusted text. Never open them automatically.",
                            "Check dates, relevance and actual pages. A route, attempt or miss proves no relationship."]}

    if archival:
        include_archival(result, archival, rows, valid_ids)
    return result


def include_archival(result, archival, rows, valid_ids):
    """Match only explicit codes. Keep family and other-event evidence separate."""
    scope = result["scope"]
    catalogue = list(find_sources.catalogue((find_sources.REFERENCES / "seed-sources.md").read_text(encoding="utf-8")))
    existing = {r["line"]: r for r in result["routes"]}
    primary = [r for r in result["routes"] if r["reason"] == "archive"]
    text_leads, promoted, seen = [], [], {}
    for lead in archival:
        value, origin = lead["locator"], lead["origin"]
        key = lead["key"]
        if key in seen:
            if origin not in seen[key]["from"]:
                seen[key]["from"].append(origin)
            continue
        ref = lead["reference"]
        shared = ref.upper().startswith(("ГАСО ", "ГАВО "))
        if shared:
            qualifier = re.search(r"\b(?:смоленск|саратов|свердлов|екатеринбург|вологд|владимир|волгоград)\w*",
                                  value + " " + scope["place"], re.I)
            if qualifier:
                ref += " " + qualifier[0]
        matches = [r for r in archive_matches(catalogue, ref)
                   if citation_leads.compatible(r.label, ref)] if ref else []
        check = {"key": key, "locator": value, "from": [origin], "ambiguous": lead["ambiguous"],
                 "archive_lines": [r.line for r in matches],
                 **annotate(scope, "archival", key, rows, valid_ids)}
        if shared:
            check["verify_repository"] = True
        seen[key] = check
        text_leads.append(check)
        for row in matches:
            if row.line not in existing:
                existing[row.line] = {"label": row.label, "url": row.url, "line": row.line, "grade": row.grade,
                                      **annotate(scope, "route", row.url, rows, valid_ids, row.label)}
            route = existing[row.line]
            route.setdefault("citation_markers", []).append(check["marker"])
            if route not in primary and row.line not in promoted:
                route["reason"] = "gedcom"
                promoted.append(row.line)
    result["archival_citations"] = text_leads
    result["routes"] = primary + [existing[n] for n in promoted] + [
        r for r in result["routes"] if r not in primary and r["line"] not in promoted]
    result["limitations"].append("Verify each citation against its owner and event. A family record may concern someone else.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, required=True)
    parser.add_argument("--person", required=True, help="exact case person_id")
    parser.add_argument("--region", action="append", required=True, choices=find_sources.REGIONS)
    parser.add_argument("--place", required=True, help="historical locality and jurisdiction")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--record", choices=find_sources.HINTS, default="parish")
    parser.add_argument("--topic", default="", help="additional terms for catalogue ranking")
    parser.add_argument("--artifact", help="case artifact_id for the observed event")
    parser.add_argument("--event", choices=("birth", "marriage", "death", "household"),
                        help="role of the selected person in the anchor record")
    parser.add_argument("--age", type=int, help="reported completed years at the event")
    tree = parser.add_mutually_exclusive_group()
    tree.add_argument("--gedcom", type=Path)
    tree.add_argument("--inventory", type=Path, help="existing single-person gedcom_sources.py JSON")
    parser.add_argument("--xref", help="explicitly map the case person to this GEDCOM XREF")
    args = parser.parse_args(argv)
    if bool(args.gedcom or args.inventory) != bool(args.xref):
        parser.error("Supply --xref with --gedcom or --inventory")
    if not args.place.strip() or not 1 <= args.year <= 9999:
        parser.error("Check the place and event year")
    if bool(args.artifact) != bool(args.event):
        parser.error("Pair --event with --artifact")
    if args.age is not None and (not args.event or args.event == "birth" or
                                 not 0 <= args.age <= 130 or args.year - args.age < 2):
        parser.error("Check age, event and year")
    try:
        output = gedcom_sources.clean_output(plan(args))
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, ValueError, SourceError, csv.Error, KeyError, TypeError, AttributeError, RecursionError) as exc:
        print(gedcom_sources.clean(f"Cannot build follow-ups: {exc}"), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    sys.exit(main())
