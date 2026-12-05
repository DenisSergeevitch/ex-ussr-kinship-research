"""Analyze targeted FamilySearch evidence fragments."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from pathlib import Path

from i18n import tr
from research_common import SourceError, timestamp

# A FamilySearch ARK path: the id type (1:1 record person, 1:2 record, 2:1 submitted
# genealogy, 3:1 image, 4:1 tree person) and a suffix such as TEST-ROW.
ARK_PATH = re.compile(r"/ark:/61903/(\d+:\d+):([0-9A-Za-z][0-9A-Za-z-]*)")


def fs_url(value, kind=None, field="url"):
    try:
        parsed = urllib.parse.urlsplit(value) if isinstance(value, str) and value else None
    except ValueError:
        parsed = None
    if parsed is None or parsed.scheme != "https" or parsed.netloc not in ("www.familysearch.org", "familysearch.org"):
        raise SourceError(tr("{field}: an HTTPS FamilySearch link without credentials is required", field=field))
    if not kind:
        return parsed
    # A bad link's query/fragment may contain private access parameters.
    display_url = urllib.parse.urlunsplit(parsed._replace(query="", fragment=""))
    match = ARK_PATH.fullmatch(parsed.path)
    found = match.group(1) if match else ""
    if found == kind:
        return parsed
    if found == "2:1":
        raise SourceError(tr("{field}: {url} is a submitted genealogy (FamilySearch Genealogies), not an indexed "
                             "record; keep it as a lead (references/familysearch-indexes.md)", field=field, url=display_url))
    if found == "4:1":
        raise SourceError(tr("{field}: {url} is a Family Tree person, not an indexed record", field=field, url=display_url))
    if found == "1:2" and kind == "1:1":
        raise SourceError(tr("{field}: {url} is a whole record; save the link of the person in it (1:1:…)",
                             field=field, url=display_url))
    if kind == "1:1":
        raise SourceError(tr("{field}: a FamilySearch record link (1:1:…) is expected: {url}", field=field, url=display_url))
    raise SourceError(tr("{field}: a FamilySearch image link (3:1:…) is expected: {url}", field=field, url=display_url))


def load_json(path):
    """Read a UTF-8 JSON file; problems name the file and the reason."""
    try:
        content = Path(path).expanduser().read_bytes()
    except OSError as exc:
        raise SourceError(tr("{file}: cannot read the file: {reason}", file=path, reason=exc.strerror or exc)) from exc
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SourceError(tr("{file}: not UTF-8 text (byte {position}); save the file as UTF-8",
                             file=path, position=exc.start)) from exc
    try:
        snapshot = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SourceError(tr("{file}: invalid JSON at line {line}, column {column}: {reason}",
                             file=path, line=exc.lineno, column=exc.colno, reason=exc.msg)) from exc
    except (ValueError, RecursionError) as exc:
        raise SourceError(tr("{file}: invalid JSON data: {reason}", file=path, reason=exc)) from exc
    # JSON escapes can encode lone surrogates even in a valid UTF-8 input file.
    # Reject those data errors here rather than crashing when writing the result.
    pending = [snapshot]
    try:
        while pending:
            value = pending.pop()
            if isinstance(value, str):
                value.encode("utf-8")
            elif isinstance(value, dict):
                pending.extend(value.keys())
                pending.extend(value.values())
            elif isinstance(value, list):
                pending.extend(value)
    except UnicodeEncodeError as exc:
        raise SourceError(tr("{file}: JSON text contains an unpaired Unicode surrogate", file=path)) from exc
    return content, snapshot


def is_principal(person):
    """Recognize an explicit record-subject label or flag without inferring kinship."""
    label = person.get("label")
    return person.get("principal") is True or (isinstance(label, str) and label.strip().lower() in ("primary", "principal"))


def snapshot_rows(snapshot, pages):
    rows, scope = snapshot.get("rows"), snapshot.get("scope")
    if not isinstance(rows, list) or not isinstance(scope, dict):
        raise SourceError(tr("a browser fragment needs url, scope and rows"))
    fs_url(snapshot.get("url"))
    state = snapshot.get("index_state", "indexed" if rows else "unresolved")
    if state not in ("indexed", "not-indexed", "unresolved", "blocked"):
        raise SourceError(tr("unknown index_state: {state}", state=state))
    if snapshot.get("loading"):
        state = "unresolved"
    evidence = snapshot.get("state_evidence", "")
    if not isinstance(evidence, str):
        raise SourceError(tr("state_evidence must hold the text observed in the source"))
    if state == "not-indexed" and not evidence.strip():
        raise SourceError(tr("not-indexed needs the source's explicit message in state_evidence"))
    if (state == "indexed") != bool(rows):
        raise SourceError(tr("index_state does not match the rows; do not save rows that were still loading "
                             "as checked (use unresolved and empty rows)"))
    context = {"url": snapshot["url"], "scope": scope, "captured_at": snapshot.get("captured_at", ""),
               "index_state": state, "state_evidence": evidence}
    pages.append(context)
    return [(row, context) for row in rows]


def browser_import(files, patterns):
    candidates, registry, hits, pages, seen = {}, [], {}, [], {}
    rows, inputs, problems = [], [], []
    for path in files:
        try:
            content, snapshot = load_json(path)
        except SourceError as exc:
            problems.append(str(exc))
            continue
        try:
            if not isinstance(snapshot, dict):
                raise SourceError(tr("a browser fragment must be a JSON object"))
            found = snapshot_rows(snapshot, pages)
        except SourceError as exc:
            problems.append(f"{path}: {exc}")
            continue
        inputs.append({"path": str(Path(path).expanduser().resolve()), "sha256": hashlib.sha256(content).hexdigest()})
        rows.extend((row, context, f"{path}, rows[{index}]") for index, (row, context) in enumerate(found))
    for row, context, where in rows:
        try:
            if not isinstance(row, dict) or not isinstance(row.get("name"), str) or not row["name"].strip() or not isinstance(row.get("text"), str):
                raise SourceError(tr("a browser row needs the original name, text and link"))
            observed_id = row.get("observed_id")
            if observed_id is not None and (not isinstance(observed_id, str) or not observed_id.strip()):
                raise SourceError(tr("a local observed_id must be a non-empty string"))
            parsed = fs_url(row.get("url"), "3:1" if observed_id else "1:1")
            if row.get("image_url"):
                fs_url(row["image_url"], "3:1", "image_url")
            ark = "" if observed_id else parsed.path.split("1:1:")[-1]
            rid = "browser-observation:" + observed_id if observed_id else ark
            original = {k: row[k] for k in ("name", "text", "url", "image_url", "people", "observed_id") if k in row}
            location = {"page_url": context["url"], "image_url": row.get("image_url", ""), "scope": context["scope"]}
            comparison = {k: v for k, v in original.items() if not ark or k != "image_url"}
            image_url = location["image_url"]
            if rid in seen:
                previous, known_image = seen[rid]
                if comparison != previous or (known_image and image_url and image_url != known_image):
                    raise SourceError(tr("rows of the same record {rid} differ; save the versions separately", rid=rid))
                if image_url and not known_image:
                    seen[rid] = (comparison, image_url)
                    if rid in candidates:
                        record = candidates[rid]["record"]
                        record["raw"]["browser_row"] = original
                        record["captured_at"] = context["captured_at"]
                if rid in candidates and location not in candidates[rid]["locations"]:
                    candidates[rid]["locations"].append(location)
                continue
            seen[rid] = (comparison, image_url)
            people = row.get("people") or []
            if not isinstance(people, list) or any(not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"] for p in people):
                raise SourceError(tr("people must be a list of observed names"))
        except SourceError as exc:
            problems.append(f"{where}: {exc}")
            continue
        observed = {f"observed-{i}": p for i, p in enumerate(people, 1)}
        namesakes = [pid for pid, p in observed.items() if p["name"] == row["name"]]
        subjects = [pid for pid in namesakes if is_principal(observed[pid])
                    or (len(namesakes) == 1 and not observed[pid].get("label"))]
        principal = subjects[0] if len(subjects) == 1 else "principal"
        if principal == "principal":
            observed = {"principal": {"name": row["name"]}, **observed}
        persons = {pid: {"name": p["name"], "names": [p["name"]], "ark": ark if pid == principal else "",
                         "principal": pid == principal, "indexed_label": p.get("label", "")}
                   for pid, p in observed.items()}
        matches = []
        for layer, label, regex in patterns:
            person_matches = [pid for pid, person in persons.items() if regex.search(person["name"])]
            if regex.search(row["text"]) or person_matches:
                for pid in person_matches or [None]:
                    match = {"rid": rid, "pid": pid, "name": persons[pid]["name"] if pid else row["name"],
                             "principal": persons[pid]["principal"] if pid else None, "ark": ark,
                             "layer": layer, "label": label, "match_scope": "observed-fragment"}
                    hits.setdefault(label, []).append(match)
                    matches.append(match)
        registry.append({"rid": rid, "name": row["name"], "ark": ark, "indexed_text": row["text"], "url": row["url"]})
        if patterns and not matches:
            continue
        record = {"persons": persons,
                  "browser_text": row["text"], "browser_url": row["url"],
                  "identifier_kind": "local-browser-observation" if observed_id else "record-ark",
                  "captured_at": context["captured_at"], "raw": {"browser_row": original}}
        candidates[rid] = {"rid": rid, "record": record, "locations": [location], "matches": matches}
    if problems:
        # Report every problem at once: fixing them one run at a time is slow with many fragments.
        raise SourceError(tr("problems in the fragments: {count}", count=len(problems))
                          + "".join("\n- " + problem for problem in problems))
    report = {"complete": False, "scope": "targeted-browser-fragments", "observed_rows": len(seen),
              "matched_rows": len(candidates), "pages": pages, "index_completeness": "not-established",
              "unresolved_pages": [p["url"] for p in pages if p["index_state"] == "unresolved"],
              "not_indexed_pages": [p["url"] for p in pages if p["index_state"] == "not-indexed"],
              "blocked_pages": [p["url"] for p in pages if p["index_state"] == "blocked"]}
    return {"source": "familysearch", "transport": "browser", "analyzed_at": timestamp(), "registry": registry,
            "hits": hits, "candidates": list(candidates.values()), "inputs": inputs, "query": [{"layer": layer, "label": label, "pattern": regex.pattern}
            for layer, label, regex in patterns], "coverage": report}
