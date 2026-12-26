#!/usr/bin/env python3
"""Reconcile local follow-up plans and explicit assignments with current same-case logs."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from . import source_followups as sf
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import source_followups as sf


def load(path):
    raw = sf.bounded_file_bytes(path, 64 * 1024 * 1024)
    if not raw:
        raise ValueError("Missing or empty input")
    return json.loads(raw.decode("utf-8-sig"))


def required(data, key):
    value = data[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected text in " + key)
    return value


def assignments(plans, tasks):
    for path in plans:
        data = load(path)
        scope = data["scope"]
        required(scope, "person")
        for group, kind, field in (("citations", "citation", "locator"), ("questions", "question", "key"),
                                   ("routes", "route", "url"), ("archival_citations", "archival", "key")):
            items = data.get(group, []) if kind == "archival" else data[group]
            if not isinstance(items, list):
                raise ValueError("Expected list of " + group)
            for item in items:
                value = required(item, field)
                label = required(item, "label") if kind == "route" else ""
                key = [value, label] if label else value
                if sf.marker(scope, kind, key) != required(item, "marker"):
                    raise ValueError("Marker mismatch. Regenerate the plan from this case")
                title = {"route": "label", "question": "action"}.get(kind, "locator")
                yield scope, kind, required(item, title), item
    for path in tasks:
        items = load(path)
        if not isinstance(items, list):
            raise ValueError("Expected list of assignments")
        for task in items:
            scope = {"person": required(task, "person")}
            question = required(task, "question")
            locator = required(task, "locator") if "locator" in task else ""
            key = [required(task, "key"), question, locator]
            yield scope, "task", question, {"marker": sf.marker(scope, "task", key),
                                            "key": task["key"], "locator": locator}


def summarize(attempts, valid, mismatches):
    if not attempts:
        return "no-linked-check"
    states = set()
    for row in attempts:
        status = row["result_status"].strip().casefold()
        ids = sf.split_ids(row["artifact_ids"])
        if row["blocker"].strip() or status == "blocked":
            states.add("blocked")
        elif status == "partial":
            states.add("partial")
        elif row["search_id"] in mismatches or not row["query"].strip() or not row["source_or_domain"].strip():
            states.add("review-attempt")
        elif status == "found" and ids and set(ids) <= valid:
            states.add("inspect-find")
        elif status in {"not-found", "no_results"} and not ids:
            states.add("searched-scope-only")
        else:
            states.add("review-attempt")
    return states.pop() if len(states) == 1 else "review-history"


def reconcile(rows, targets, person, token, title, locator):
    attempts, context, outside, mismatches = [], [], [], []
    for row in rows:
        sid = row["search_id"]
        source = row["source_or_domain"].strip()
        exact = sf.logged(row["filters"], token)
        if person in targets[sid] and exact:
            attempts.append(row)
            if locator and source != locator:
                mismatches.append(sid)
        elif exact or (source and source in (locator, title)):
            (context if person in targets[sid] else outside).append(sid)
    return attempts, context, outside, mismatches


def current_assignments(plans, tasks, anchors):
    """Check all snapshots before deduplication, keeping the strongest route reason."""
    rank = {"regional": 0, "terms": 1, "jurisdiction": 2, "cited-host": 3, "gedcom": 4, "archive": 5}
    chosen = {}
    for entry in assignments(plans, tasks):
        scope, kind, _, item = entry
        person = scope["person"]
        if person not in anchors:
            raise ValueError("Unknown person in plan")
        if scope.get("artifact") and scope["artifact"] not in anchors[person]:
            raise ValueError("Missing or reassigned anchor artifact. Regenerate the plan from this case")
        token = item["marker"]
        if token not in chosen or (kind == "route" and
                rank[item["reason"]] > rank[chosen[token][3]["reason"]]):
            chosen[token] = entry
    return chosen.values()


def checkpoint(case, plans, tasks=(), logs=(), full=False):
    _, people = sf.read_register(case / "person-register.csv", "person_id")
    _, artifacts = sf.read_register(case / "artifact-register.csv", "artifact_id")
    valid = {p["person_id"]: set() for p in people}
    for artifact in artifacts:
        for person in sf.split_ids(artifact["person_ids"]):
            if person in valid:
                valid[person].add(artifact["artifact_id"])
    # Match the planner's anchor rules. A one-way link is usable for planning
    # only when the artifact has no explicit attribution to another person.
    unassigned = {a["artifact_id"] for a in artifacts if not a["person_ids"].strip()}
    anchors = {p["person_id"]: valid[p["person_id"]] | (set(sf.split_ids(p.get("source_artifact_ids"))) & unassigned)
               for p in people}
    view = sf.coverage_view.build_view([case / "search-log.csv", *logs])
    if any(v["missing_columns"] for v in view["inputs"]):
        raise ValueError("Use full case search log columns")
    rows = [e["row"] for e in view["selected"]]
    targets = {r["search_id"]: set(sf.split_ids(r["target_person_ids"])) for r in rows}
    counts, checks, linked = Counter(), [], set()
    optional = 0
    persons = set()
    for scope, kind, title, item in current_assignments(plans, tasks, anchors):
        person = scope["person"]
        persons.add(person)
        token = item["marker"]
        locator = (item.get("locator") or item.get("url") or "") if kind != "archival" else ""
        attempts, context, outside, mismatches = reconcile(rows, targets, person, token, title, locator)
        linked.update(r["search_id"] for r in attempts)
        state = summarize(attempts, anchors[person], mismatches)
        if not attempts and context:
            state = "review-context"
        suggestion = kind == "route" and not attempts and item["reason"] in ("terms", "regional")
        if suggestion:
            optional += 1
            if not full:
                continue
        else:
            counts[state] += 1
        check = {"scope": scope, "kind": kind, "title": title, "marker": token, "state": state,
                 "attempts": [r["search_id"] for r in attempts]}
        if mismatches:
            check["verify_source"] = mismatches
        if kind in ("task", "question"):
            check["key"] = item["key"]
        if context:
            check["context"] = context
        if outside:
            check["other_or_unassigned"] = outside
        if suggestion:
            check["suggestion"] = True
        for key in ("after_review", "reason", "url", "finding_aid", "ambiguous", "verify_repository"):
            if key in item:
                check[key] = item[key]
        if kind == "task" and locator:
            check["locator"] = locator
        checks.append(check)
    if not persons:
        raise ValueError("No checks supplied")
    relevant = [r for r in rows if persons.intersection(targets[r["search_id"]])]
    fields = ("search_id", "source_or_domain", "result_status", "blocker", "artifact_ids", "next_step")
    checks.sort(key=lambda c: (bool(c.get("suggestion")), c["state"] == "searched-scope-only",
                               c["state"] == "blocked", bool(c.get("after_review"))))
    return {"counts": counts, "optional_routes": optional, "checks": checks,
            "history": [{k: r[k] for k in fields} for r in relevant if r["search_id"] in linked],
            "unlinked": [r["search_id"] for r in relevant if r["search_id"] not in linked],
            "unassigned": [sid for sid, ids in targets.items() if not ids],
            "limits": "Review unlinked attempts and actual scope before retrying. No state proves kinship or exhaustion."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, required=True)
    parser.add_argument("--plan", type=Path, action="append", default=[], help="saved source_followups JSON")
    parser.add_argument("--tasks", type=Path, action="append", default=[], help="explicit assignment list (JSON)")
    parser.add_argument("--search-log", type=Path, action="append", default=[], help="additional same-case CSV")
    parser.add_argument("--full", action="store_true", help="include untried generic route suggestions")
    args = parser.parse_args(argv)
    try:
        result = checkpoint(args.case_dir, args.plan, args.tasks, args.search_log, args.full)
        print(json.dumps(sf.gedcom_sources.clean_output(result), ensure_ascii=False, indent=2))
    except (OSError, ValueError, sf.SourceError, csv.Error, KeyError, TypeError, AttributeError, RecursionError) as exc:
        print(sf.gedcom_sources.clean(f"Cannot check coverage: {exc}"), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sf.configure_utf8_stdio()
    sys.exit(main())
