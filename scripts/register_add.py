#!/usr/bin/env python3
"""Append rows to case registers with the next free ID and reference checks before writing.

The helper does not weigh evidence or raise statuses. It only assigns the next
free ID and checks that references and declared independence groups rest on
records that already exist. Run audit_evidence.py after writing.

Examples:
    python scripts/register_add.py --case-dir ~/kinship-cases/case --register artifact --json new.json
    python scripts/register_add.py --case-dir ~/kinship-cases/case --register claim --json - --dry-run < claim.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from audit_evidence import (VALID_CLAIM_STATUSES, VALID_CONFIDENCE, artifact_groups, split_ids,
                            unbacked_declared_groups)
from i18n import tr
from research_common import (SourceError, configure_utf8_stdio, next_id, outside_skill,
                             read_register, register_lock, save_register)

REGISTERS = {
    "artifact": ("artifact-register.csv", "artifact_id", "A-"),
    "claim": ("claims-register.csv", "claim_id", "C-"),
    "person": ("person-register.csv", "person_id", "P-"),
    "relationship": ("relationship-register.csv", "relationship_id", "R-"),
    "search": ("search-log.csv", "search_id", "S-"),
}

# Which fields refer to which register.
REFERENCES = {
    "artifact": {"person_ids": "person", "related_claim_ids": "claim"},
    "claim": {"subject_person_ids": "person", "artifact_ids": "artifact", "contradicting_artifact_ids": "artifact"},
    "relationship": {"person_a_id": "person", "person_b_id": "person", "claim_ids": "claim",
                     "supporting_artifact_ids": "artifact", "contradicting_artifact_ids": "artifact"},
    "search": {"target_person_ids": "person", "artifact_ids": "artifact"},
    "person": {"source_artifact_ids": "artifact"},
}

# References that may point forward: a claim is usually created after its artifact.
# They are reported in the output, because the audit flags them until the claim exists.
FORWARD_OK = {("artifact", "related_claim_ids")}

# Fields that hold exactly one ID, as audit_evidence.py reads them.
SINGLE_ID = {("relationship", "person_a_id"), ("relationship", "person_b_id")}


def load(case, kind):
    name, id_field, _ = REGISTERS[kind]
    path = case / name
    fields, rows = read_register(path, id_field)
    return path, fields, rows


def read_input(value):
    if value == "-":
        # Decode bytes as for a file: the console encoding (e.g. cp1251) and a BOM must not alter the JSON.
        stream = getattr(sys.stdin, "buffer", None)
        text = stream.read().decode("utf-8-sig") if stream is not None else sys.stdin.read().lstrip("\ufeff")
    else:
        text = Path(value).expanduser().read_text(encoding="utf-8-sig")
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise SourceError(tr("Pass a JSON object or a list of objects with register fields."))
    return data


def malformed_groups(group_index):
    """Artifacts whose group lists several groups; the audit reports them once, on the artifact."""
    return {artifact_id: {part.casefold() for part in split_ids(row.get("independence_group", ""))}
            for artifact_id, row in group_index.items()
            if ";" in row.get("independence_group", "") or "," in row.get("independence_group", "")}


def validate(kind, rows, fields, existing, case_ids, group_index, claims):
    """Return (problems, forward references); rules follow audit_evidence.py."""
    name, id_field, prefix = REGISTERS[kind]
    problems, forward = [], []
    known_ids = {row[id_field] for row in existing}
    malformed = malformed_groups(group_index)
    for number, row in enumerate(rows, 1):
        label = row.get(id_field) or tr("row {number}", number=number)
        unknown = sorted(set(row) - set(fields))
        if unknown:
            problems.append(tr("{label}: unknown fields {fields} (header of {name})", label=label, fields=", ".join(unknown), name=name))
        if row.get(id_field):
            if not row[id_field].startswith(prefix):
                problems.append(tr("{label}: ID must start with {prefix}", label=label, prefix=prefix))
            if row[id_field] in known_ids:
                problems.append(tr("{label}: ID already exists in {name}", label=label, name=name))
            known_ids.add(row[id_field])
        for field, target in REFERENCES.get(kind, {}).items():
            value = row.get(field, "")
            if (kind, field) in SINGLE_ID:
                if value and value not in case_ids[target]:
                    problems.append(tr("{label}: {field} refers to missing {ref}", label=label, field=field, ref=value))
                continue
            for ref in split_ids(value):
                if ref in case_ids[target]:
                    continue
                if (kind, field) not in FORWARD_OK:
                    problems.append(tr("{label}: {field} refers to missing {ref}", label=label, field=field, ref=ref))
                elif not re.fullmatch(re.escape(REGISTERS[target][2]) + r"\d+", ref):
                    problems.append(tr("{label}: {field} has a malformed ID {ref}", label=label, field=field, ref=ref))
                else:
                    forward.append(f"{label}: {field} {ref}")
        if kind == "artifact":
            group = row.get("independence_group", "").strip()
            if ";" in group or "," in group:
                problems.append(tr("{label}: independence_group must hold one group", label=label))
        if kind in ("claim", "relationship"):
            if row.get("status", "") not in VALID_CLAIM_STATUSES:
                problems.append(tr("{label}: invalid status {value}", label=label, value=repr(row.get("status"))))
            if row.get("confidence", "") not in VALID_CONFIDENCE:
                problems.append(tr("{label}: invalid confidence {value}", label=label, value=repr(row.get("confidence"))))
            artifacts_field = "artifact_ids" if kind == "claim" else "supporting_artifact_ids"
            groups_field = "supporting_independence_groups" if kind == "claim" else "independence_groups"
            backing = split_ids(row.get(artifacts_field, ""))
            if kind == "relationship":
                # As in the audit, a relationship's groups may rest on its claims' artifacts.
                for claim_id in split_ids(row.get("claim_ids", "")):
                    backing += split_ids(claims.get(claim_id, {}).get("artifact_ids", ""))
            valid = artifact_groups(backing, group_index)
            for group in unbacked_declared_groups(row.get(groups_field, ""), valid, backing, malformed):
                problems.append(tr("{label}: group {group} belongs to none of {field}", label=label, group=group, field=artifacts_field))
    return problems, forward


def string_problems(kind, rows):
    """Non-string values are reported before any string operation can fail on them."""
    _, id_field, _ = REGISTERS[kind]
    problems = []
    for number, row in enumerate(rows, 1):
        label = row.get(id_field) if isinstance(row.get(id_field), str) and row.get(id_field) else tr("row {number}", number=number)
        for field, value in row.items():
            if not isinstance(value, str):
                problems.append(tr("{label}: value of {field} must be a string", label=label, field=field))
            elif "\0" in value:
                problems.append(tr("{label}: value of {field} contains a NUL byte", label=label, field=field))
    return problems


def main():
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case-dir", required=True)
    parser.add_argument("--register", required=True, choices=sorted(REGISTERS))
    parser.add_argument("--json", required=True, help=tr("JSON file (object or list) or '-' for stdin"))
    parser.add_argument("--dry-run", action="store_true", help=tr("Only check and show IDs; do not write"))
    args = parser.parse_args()
    try:
        case = outside_skill(args.case_dir)
        name = REGISTERS[args.register][0]
        # Check before taking the lock: a mistyped case path must not create a folder.
        if not case.is_dir() or not (case / name).is_file():
            raise SourceError(tr("No register {name} in case {case}.", name=name, case=case))
        new_rows = read_input(args.json)
        problems = string_problems(args.register, new_rows)
        if problems:
            print(json.dumps({"written": False, "problems": problems}, ensure_ascii=False, indent=2))
            return 1
        with register_lock(case):
            needed = {args.register}
            needed.update(target for field, target in REFERENCES[args.register].items()
                          if any(row.get(field, "").strip() for row in new_rows))
            loaded = {kind: load(case, kind) for kind in needed if (case / REGISTERS[kind][0]).is_file()}
            if args.register == "relationship" and "claim" in loaded and "artifact" not in loaded:
                selected = {ref for row in new_rows for ref in split_ids(row.get("claim_ids", ""))}
                if any(row["claim_id"] in selected and row.get("artifact_ids", "").strip()
                       for row in loaded["claim"][2]) and (case / REGISTERS["artifact"][0]).is_file():
                    loaded["artifact"] = load(case, "artifact")
            if args.register not in loaded:
                raise SourceError(tr("No register {name} in case {case}.", name=name, case=case))
            path, fields, existing = loaded[args.register]
            _, id_field, prefix = REGISTERS[args.register]
            prepared, assigned = [], []
            pool = list(existing)
            for row in new_rows:
                row = {key: value.strip() for key, value in row.items()}
                if args.register == "artifact":
                    for field, default in (("originality", "unknown"), ("directness", "lead-only"),
                                           ("status", "lead-only")):
                        if field in fields:
                            row.setdefault(field, default)
                if not row.get(id_field):
                    row[id_field] = next_id(pool, id_field, prefix)
                pool.append({id_field: row[id_field]})
                prepared.append(row)
                assigned.append(row[id_field])
            case_ids = {kind: {r[REGISTERS[kind][1]] for r in loaded[kind][2]} if kind in loaded else set()
                        for kind in REGISTERS}
            case_ids[args.register] |= set(assigned)
            group_index = {r["artifact_id"]: r for r in loaded["artifact"][2]} if "artifact" in loaded else {}
            if args.register == "artifact":
                group_index.update({r["artifact_id"]: r for r in prepared})
            claims = {r["claim_id"]: r for r in loaded["claim"][2]} if "claim" in loaded else {}
            if args.register == "claim":
                claims.update({r["claim_id"]: r for r in prepared})
            problems, forward = validate(args.register, prepared, fields, existing, case_ids, group_index, claims)
            if problems:
                print(json.dumps({"written": False, "problems": problems}, ensure_ascii=False, indent=2))
                return 1
            if not args.dry_run:
                complete = [{field: row.get(field, "") for field in fields} for row in prepared]
                save_register(path, fields, existing + complete)
        result = {"written": not args.dry_run, "register": name, "assigned_ids": assigned,
                  "next_step": f'python3 "{Path(__file__).resolve().parent / "audit_evidence.py"}" --case-dir "{case}"'}
        if forward:
            result["pending_references"] = forward
            result["note"] = tr("These claims do not exist yet; the audit reports them until they are added.")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (SourceError, OSError, ValueError, csv.Error) as exc:
        # ValueError covers JSONDecodeError and UnicodeDecodeError.
        print(tr("Error: {message}", message=exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
