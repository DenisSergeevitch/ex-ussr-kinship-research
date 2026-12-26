#!/usr/bin/env python3
"""Read-only inventory of source leads attached to selected GEDCOM records.

No network access or file writes. Output includes private tree data: keep it local.
"""

from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

if __package__:
    from . import check_gedcom as ged
    from .research_common import bounded_file_bytes, configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_gedcom as ged
    from research_common import bounded_file_bytes, configure_utf8_stdio

MAX_BYTES = 64 * 1024 * 1024
MAX_VISITS = 200000
MAX_REFERENCE_DEPTH = 32
REFERENCE_TAGS = {"SOUR", "NOTE", "SNOTE", "OBJE", "REPO"}
CITATION_TAGS = {"SOUR", "PAGE", "TITL", "CALN", "REPO", "_ARCHIVE", "_FOND", "_OPIS", "_DELO"}
ARCHIVE_WORDS = re.compile(r"(?i)(?:\b(?:fond|fonds|opis|folio|archive|фонд|опись|справа|архив)\b|(?:^|\s)(?:ф|оп|д|л)\.[ \t]*\d)")
URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
EVENTS = set("BIRT BAPM CHR CHRA MARR MARB MARC MARL MARS DIV DIVF ANUL ENGA DEAT BURI CREM CENS RESI "
             "EVEN IMMI EMIG ADOP NATU BARM BASM BLES CONF FCOM GRAD ORDN PROB RETI WILL".split())
POINTER = re.compile(r"^@[^@\s]+@$")
SECRET_KEY_PART = re.compile(r"(?i)(?:^|[_-])(?:token|secret|password|passwd|pass|credential|signature|sig|authorization|auth|session|api[_-]?key|key|code)(?:$|[_-])")
SECRET_ASSIGNMENT = re.compile(
    r"(?i)(?<![\w-])(password|passwd|пароль|(?:access|refresh|id|auth)[_-]?token|token|"
    r"api[_-]?key|(?:client[_-]?)?secret(?:[_-]?key)?|session[_-]?id|(?:auth|access)[_-]?code|sig|authorization)\s*[:=]\s*"
    r'''(?:(?:bearer|basic)[ \t\r\n]+[^\s,;]+|"(?:\\.|\\(?=$)|[^"\\])*(?:"|$)|'(?:\\.|\\(?=$)|[^'\\])*(?:'|$)|[^\s,;]+)''')
# Quotes terminate URL matching below. Mask a quoted query/fragment value first,
# including unknown names, so its trailing text cannot escape with the URL prefix.
QUOTED_URL_PARAMETER = re.compile(
    r'''([?&#;][^\s"'=]{1,256}\s*=)\s*("(?:\\.|\\(?=$)|[^"\\])*(?:"|$)|'(?:\\.|\\(?=$)|[^'\\])*(?:'|$))''')
PUBLIC_ARCHIVE_KEYS = {"archive_code", "i", "frame", "view", "page"}


def secret_key(key):
    """Recognize common snake_case, hyphenated and camelCase query parameters."""
    if SECRET_KEY_PART.search(key):
        return True
    key = re.sub(r"[^a-z0-9]", "", key.casefold())
    return key in {"password", "passwd", "pass", "token", "key", "code", "auth", "sig", "authorization"} or any(
        part in key for part in ("token", "secret", "password", "passwd", "credential", "signature",
                                "apikey", "accesskey", "privatekey", "authorization", "sessionid", "authcode", "accesscode"))


def private_url(url):
    try:
        parts = urlsplit(url)
        if parts.username or parts.password:
            return True
        fields = parse_qsl(parts.query.replace(";", "&"), keep_blank_values=True)
        fields += parse_qsl(parts.fragment.replace(";", "&"), keep_blank_values=True)
        # Permit the ambiguous archive_code only when every parameter of the
        # complete URL is a recognized short numeric locator. This heuristic
        # does not establish that these values are public or non-sensitive.
        if any(key.casefold() == "archive_code" for key, _ in fields):
            return not all(key.casefold() in PUBLIC_ARCHIVE_KEYS and
                           re.fullmatch(r"[0-9]{1,12}", value) for key, value in fields)
        return any(secret_key(key) for key, _ in fields)
    except ValueError:
        return True


def clean(value):
    """Suppress common secrets; this is not a complete personal-data filter."""
    cleaned = QUOTED_URL_PARAMETER.sub(lambda m: m.group(1) + "[REDACTED]", value)
    cleaned = URL.sub(lambda m: "[REDACTED_SENSITIVE_URL]" if private_url(m.group()) else m.group(), cleaned)
    return SECRET_ASSIGNMENT.sub(lambda m: m.group(1) + "=[REDACTED]", cleaned)


def clean_output(value):
    """Apply the same conservative redaction to diagnostics and owner metadata."""
    if isinstance(value, str):
        return clean(value)
    if isinstance(value, list):
        return [clean_output(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_output(item) for key, item in value.items()}
    return value


def finding(kind, owner, path, value, **extra):
    safe = clean(value)
    item = {"kind": kind, "owner": owner, "path": path, "value": safe}
    if safe != value:
        item["redacted"] = True
    item.update(extra)
    return item


def segments(node):
    yield node.line, node.value or ""
    for child in node.children:
        if child.tag == "CONC":
            yield child.line, child.value or ""
        elif child.tag == "CONT":
            yield child.line, "\n" + (child.value or "")


def joined(node):
    """Reconstruct continuation text without changing its whitespace or URI tokens."""
    return "".join(text for _, text in segments(node))


def url_lines(node, matches):
    """Physical spans in unmodified joined text, separate from the logical GEDCOM path."""
    ends, lines = [], []
    offset = 0
    for line, text in segments(node):
        if text:
            offset += len(text)
            ends.append(offset)
            lines.append(line)
    for match in matches:
        yield lines[bisect_right(ends, match.start()):bisect_left(ends, match.end()) + 1]


def part(node):
    result = {"tag": node.tag, "line": node.line}
    if node.xref:
        result["xref"] = node.xref
    return result


def read_tree(path):
    raw = bounded_file_bytes(path, MAX_BYTES, label="GEDCOM input")
    if raw is None:
        raise FileNotFoundError(f"GEDCOM input does not exist: {path}")
    if b"\x00" in raw:
        raise ValueError("input contains NUL bytes or uses an unsupported encoding")
    recovered = []
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        repaired, recovered = ged.join_conc_split_characters(raw)
        if not recovered:
            raise ValueError("input is not UTF-8") from None
        try:
            text = repaired.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("input remains invalid UTF-8 after CONC recovery") from None
    errors, warnings = [], []
    records = ged.parse(text, errors, warnings)
    if errors:
        # Parser diagnostics may contain a private fragment; never echo it.
        raise ValueError("malformed GEDCOM structure; inspect input locally with check_gedcom.py")
    version = ged.detect_version(records)
    if version not in {"5.5.1", "7"}:
        raise ValueError("unsupported or missing GEDCOM version (expected 5.5.1 or 7)")
    head = records[0] if records else None
    char = head.first("CHAR") if head else None
    if version == "5.5.1" and (not char or char.value != "UTF-8"):
        raise ValueError("GEDCOM 5.5.1 input must declare CHAR UTF-8")
    by_id = {}
    for record in records:
        if record.xref:
            if record.xref in by_id:
                raise ValueError("duplicate record XREF; inspect input locally")
            by_id[record.xref] = record
    return raw, records, by_id, version, recovered


def inventory(path, people, families, all_records=False):
    selected_people = set(people)
    selected_families = set(families)
    if all_records and (selected_people or selected_families):
        raise ValueError("--all cannot be combined with --person or --family")
    raw, records, by_id, version, recovered = read_tree(path)
    for xref in sorted(selected_people):
        if xref not in by_id or by_id[xref].tag != "INDI":
            raise ValueError("selected person XREF is missing or is not INDI")
    for xref in sorted(selected_families):
        if xref not in by_id or by_id[xref].tag != "FAM":
            raise ValueError("selected family XREF is missing or is not FAM")
    if all_records:
        selected_people = {r.xref for r in records if r.tag == "INDI" and r.xref}
        selected_families = {r.xref for r in records if r.tag == "FAM" and r.xref}

    linked_families = set()
    diagnostics = []
    if all_records:
        diagnostics.extend({"kind": "unidentified_record", "type": r.tag, "line": r.line}
                           for r in records if r.tag in {"INDI", "FAM"} and not r.xref)
    for xref in sorted(selected_people):
        person = by_id[xref]
        for node in ged.walk([person]):
            if node.tag == "FAMC" or (node.tag == "FAMS" and node.parent is person):
                for status in (child for child in node.children if child.tag in {"STAT", "PEDI"} and child.value):
                    diagnostics.append({"kind": "family_link_qualifier", "owner": xref, "line": node.line,
                                        "pointer": node.value, "qualifier": status.tag, "value": joined(status)})
                family = by_id.get(node.value)
                if family and family.tag == "FAM":
                    linked_families.add(node.value)
                else:
                    diagnostics.append({"kind": "unresolved_family", "owner": xref,
                                        "line": node.line, "pointer": node.value})
    # Include one-sided FAM membership too, without asserting a relationship.
    for record in records:
        if record.tag == "FAM" and record.xref and any(
                c.tag in {"HUSB", "WIFE", "CHIL"} and c.value in selected_people for c in record.children):
            linked_families.add(record.xref)

    roots = [r for r in records if r.xref and (r.xref in selected_people or
             r.xref in selected_families or r.xref in linked_families)]
    findings = []
    contexts = {}
    visited_shared = set()
    visits = 0
    for root in roots:
        owner = {"xref": root.xref, "type": root.tag, "line": root.line,
                 "selection": "explicit" if root.xref in selected_people or root.xref in selected_families else "linked-family"}
        if root.tag == "FAM":
            owner["members"] = [{"role": c.tag, "xref": c.value, "line": c.line}
                                for c in root.children if c.tag in {"HUSB", "WIFE", "CHIL"} and c.value]
            for member in (c for c in root.children if c.tag in {"HUSB", "WIFE", "CHIL"}):
                target = by_id.get(member.value)
                if not target or target.tag != "INDI":
                    diagnostics.append({"kind": "unresolved_family_member", "owner": root.xref,
                                        "line": member.line, "pointer": member.value, "role": member.tag})
        stack = [(root, [part(root)], frozenset({root.xref}), 0)]
        while stack:
            node, path_parts, active, depth = stack.pop()
            visits += 1
            if visits > MAX_VISITS:
                raise ValueError("reference traversal limit exceeded; narrow selection")
            if len(path_parts) > 512:
                diagnostics.append({"kind": "nesting_limit", "owner": root.xref, "line": node.line})
                continue
            value = joined(node)
            if node.tag not in {"CONC", "CONT"} and value:
                safe_value = clean(value)
                if safe_value != value:
                    diagnostics.append({"kind": "redacted_value", "owner": root.xref,
                                        "line": node.line, "path": path_parts})
                pointer = bool(POINTER.fullmatch(value))
                is_ref = node.tag in REFERENCE_TAGS or node.tag.startswith("_")
                if pointer and is_ref:
                    # The pointer itself is retained even if it cannot be resolved.
                    findings.append(finding("reference", owner, path_parts, value))
                    target = by_id.get(value)
                    expected = ged.POINTER_TARGETS.get(node.tag)
                    if value == "@VOID@" and version == "7":
                        diagnostics.append({"kind": "void_reference", "owner": root.xref, "line": node.line})
                    elif not target or (expected and target.tag != expected):
                        diagnostics.append({"kind": "unresolved_reference", "owner": root.xref,
                                            "line": node.line, "pointer": value, "expected": expected})
                    elif target.tag in REFERENCE_TAGS:
                        if value in active:
                            diagnostics.append({"kind": "reference_cycle", "owner": root.xref, "line": node.line, "pointer": value})
                        elif depth >= MAX_REFERENCE_DEPTH:
                            diagnostics.append({"kind": "reference_depth_limit", "owner": root.xref, "line": node.line, "pointer": value})
                        else:
                            visited_shared.add(value)
                            stack.append((target, path_parts + [part(target)], active | {value}, depth + 1))
                    else:
                        diagnostics.append({"kind": "untraversed_pointer_target", "owner": root.xref,
                                            "line": node.line, "pointer": value, "target_type": target.tag})
                elif node.tag in CITATION_TAGS:
                    findings.append(finding("citation", owner, path_parts, value))
                elif ((node.tag in {"AUTH", "PUBL", "TEXT"} and any(p["tag"] == "SOUR" for p in path_parts))
                      or (node.tag == "NAME" and any(p["tag"] == "REPO" for p in path_parts))
                      or (node.tag in {"TRAN", "LANG"} and any(p["tag"] == "OBJE" for p in path_parts)
                          and any(p["tag"] == "FILE" for p in path_parts))):
                    findings.append(finding("source_context", owner, path_parts, value))
                elif node.tag in {"NOTE", "SNOTE"}:
                    findings.append(finding("note", owner, path_parts, value))
                elif node.tag == "FILE":
                    findings.append(finding("file", owner, path_parts, value))
                elif ARCHIVE_WORDS.search(value):
                    findings.append(finding("archive_text", owner, path_parts, value))
                # Never rediscover a URL suppressed inside a password or other
                # redacted value by searching the original, uncleaned text.
                matches = list(URL.finditer(safe_value))
                if matches:
                    context_id = f"CTX-{len(contexts) + 1}"
                    contexts[context_id] = safe_value
                    spans = url_lines(node, matches) if value == safe_value and not recovered else None
                    for match in matches:
                        item = finding("url", owner, path_parts, match.group(), context_id=context_id)
                        if spans is not None:
                            lines = next(spans)
                            if lines != [node.line]:
                                item["url_lines"] = lines
                        findings.append(item)
            for child in reversed(node.children):
                if child.tag not in {"CONT", "CONC"}:
                    stack.append((child, path_parts + [part(child)], active, depth))
    result = {"input": {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(), "version": version,
                      "recovered_conc_lines": recovered},
            "selection": {"people": sorted(selected_people), "families": sorted(selected_families),
                          "linked_families": sorted(linked_families - selected_families)},
            "findings": findings, "contexts": contexts, "diagnostics": diagnostics,
            "untraversed_shared_records": [{"xref": r.xref, "type": r.tag, "line": r.line} for r in records
                                           if r.xref and r.tag in REFERENCE_TAGS and r.xref not in visited_shared],
            "limitations": ["Local inventory only; URLs are unverified and may include punctuation. Inspect the original context.",
                            "Tree membership is not proof of identity, ancestry, biological parentage or source independence.",
                            "Unknown tags and formats may contain additional references; inspect originals and diagnostics.",
                            "Family link qualifiers are reported as written; family membership is not validated or established.",
                            "Untraversed shared records may be unlinked or belong to an unselected person; they were not read as leads.",
                            "Common URL credentials and secret assignments are redacted; other sensitive data may remain.",
                            "This output can contain private information. Do not send it to an external service by default."]}
    if len(selected_people) == 1 and not selected_families:
        # Preserve only case-shaped hints for local reconciliation. REFN is user-defined.
        subject = by_id[next(iter(selected_people))]
        # Preserve event context once per cited event, without walking other people.
        events = {node.line: node for root in roots for node in root.children
                  if node.tag in EVENTS}
        details = {}
        for item in findings:
            path = item["path"]
            if len(path) < 2 or path[1]["line"] not in events:
                continue
            node = events[path[1]["line"]]
            if str(node.line) not in details:
                details[str(node.line)] = {tag: joined(node.first(tag)) for tag in ("DATE", "PLAC", "TYPE")
                                           if node.first(tag) is not None}
        if details:
            result["selection"]["event_details"] = details
        result["selection"]["case_refn_hints"] = sorted({
            child.value for child in subject.children
            if child.tag == "REFN" and re.fullmatch(r"P-[0-9]+", child.value or "")
            and not any(part.tag in {"CONT", "CONC"} or
                        (part.tag == "TYPE" and joined(part).strip().casefold() != "case")
                        for part in child.children)
        })
    return clean_output(result)


def review_rows(result):
    """Render the already scrubbed inventory as filterable JSON Lines."""
    yield {"input": result["input"], "selection": result["selection"],
           "path_columns": ["tag", "line", "xref?"],
           "counts": {key: len(result[key]) for key in
                      ("diagnostics", "findings", "contexts", "untraversed_shared_records")}}
    for diagnostic in result["diagnostics"]:
        yield {"diagnostic": diagnostic}
    # The walk emits one contiguous block per root. Keep each family roster
    # once, but make the owner of even an isolated finding explicit.
    previous = None
    for item in result["findings"]:
        owner = item["owner"]
        if owner["line"] != previous:
            yield {"owner": owner}
            previous = owner["line"]
        path = [[p["tag"], p["line"], p["xref"]] if "xref" in p else [p["tag"], p["line"]]
                for p in item["path"]]
        yield {"finding": dict(item, owner=owner["xref"], path=path)}
    for key, value in result["contexts"].items():
        yield {"context_id": key, "context": value}
    for record in result["untraversed_shared_records"]:
        yield {"untraversed_shared_record": record}
    yield {"limitations": result["limitations"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gedcom", help="local UTF-8 GEDCOM 5.5.1 or 7 file")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--review", action="store_true",
                        help="JSON Lines for one-pass review, diagnostics first, one row per finding")
    parser.add_argument("--person", action="append", default=[], help="exact INDI XREF; repeatable")
    parser.add_argument("--family", action="append", default=[], help="exact FAM XREF; repeatable")
    parser.add_argument("--all", action="store_true", help="include all individuals and families, including living people")
    output.add_argument("--compact", action="store_true", help="omit JSON whitespace, retaining all fields")
    args = parser.parse_args(argv)
    if not (args.person or args.family or args.all):
        parser.error("select --person and/or --family, or explicitly select --all")
    try:
        result = inventory(args.gedcom, args.person, args.family, args.all)
        if args.review:
            for row in review_rows(result):
                print(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            return 0
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(f"gedcom_sources: {exc}", file=sys.stderr)
        return 2
    formatting = {"separators": (",", ":")} if args.compact else {"indent": 2}
    print(json.dumps(result, ensure_ascii=False, **formatting))
    return 0


if __name__ == "__main__":
    configure_utf8_stdio()
    sys.exit(main())
