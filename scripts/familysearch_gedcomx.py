"""Analyze FamilySearch records saved as GedcomX JSON, e.g. read through an MCP tool.

Field names follow the GedcomX JSON format:
https://github.com/FamilySearch/gedcomx/blob/master/specifications/json-format-specification.md
"""

from __future__ import annotations

import hashlib
import json
import urllib.parse
from datetime import datetime
from pathlib import Path

from familysearch_browser import ARK_PATH, fs_url, load_json
from i18n import tr
from research_common import SourceError, timestamp

SITE = "https://www.familysearch.org/ark:/61903/"
PERSISTENT = "http://gedcomx.org/Persistent"


def text(value):
    return value if isinstance(value, str) else ""


def short_type(uri):
    """`http://gedcomx.org/Christening` → `Christening`; `data:,Occupation` → `Occupation`."""
    return text(uri).rsplit("/", 1)[-1].split(",")[-1]


def ark_of(value):
    """`kind:SUFFIX` for a FamilySearch ARK link without its query, or "" for any other value."""
    try:
        parsed = urllib.parse.urlsplit(value) if isinstance(value, str) else None
    except ValueError:
        return ""
    if parsed is None or parsed.scheme != "https" or parsed.netloc not in ("www.familysearch.org", "familysearch.org"):
        return ""
    match = ARK_PATH.fullmatch(parsed.path)
    return match.group(1) + ":" + match.group(2) if match else ""


def objects(value, where):
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise SourceError(tr("{where} must be a list of objects", where=where))
    return value


def original(value):
    return text(value.get("original")) if isinstance(value, dict) else ""


def facts(value, where):
    """Facts as indexed: type, original date and place, value; empty parts are left out."""
    result = []
    for fact in objects(value, where):
        observed = {"type": short_type(fact.get("type")) or "Fact", "date": original(fact.get("date")),
                    "place": original(fact.get("place")), "value": text(fact.get("value"))}
        result.append({key: item for key, item in observed.items() if item})
    return result


def names(person, where):
    found = []
    for name in objects(person.get("names"), where + ".names"):
        for form in objects(name.get("nameForms"), where + ".names[].nameForms"):
            full = text(form.get("fullText")).strip()
            parts = " ".join(text(part.get("value")) for part in objects(form.get("parts"), where + ".names[].parts"))
            if full or parts.strip():
                found.append(full or " ".join(parts.split()))
    return list(dict.fromkeys(found))


def person_ark(person, where):
    """The person's own record ARK (1:1:…) suffix, or "" when none was saved."""
    identifiers = person.get("identifiers") or {}
    if not isinstance(identifiers, dict):
        raise SourceError(tr("{where} must be an object", where=where + ".identifiers"))
    values = identifiers.get(PERSISTENT) or []
    if not isinstance(values, list):
        raise SourceError(tr("{where} must be a list of links", where=where + ".identifiers"))
    suffixes = [fs_url(value, "1:1", where + ".identifiers").path.split("1:1:")[-1] for value in values]
    if len(set(suffixes)) > 1:
        raise SourceError(tr("{where}: several record links for one person", where=where))
    return suffixes[0] if suffixes else ""


def read_person(person, where, fallback_id):
    pid = person.get("id", fallback_id)
    if not isinstance(pid, str) or not pid:
        raise SourceError(tr("{where}: a person needs its id within the record", where=where))
    found = names(person, where)
    gender = person.get("gender") if isinstance(person.get("gender"), dict) else {}
    display = person.get("display") if isinstance(person.get("display"), dict) else {}
    return pid, {"name": found[0] if found else "", "names": found, "ark": person_ark(person, where),
                 "local_id": "id" not in person,
                 "principal": person.get("principal") is True, "indexed_label": text(display.get("role")),
                 "gender": short_type(gender.get("type")), "facts": facts(person.get("facts"), where + ".facts")}


def read_relationship(relationship, persons, where):
    ends = []
    for end in ("person1", "person2"):
        reference = relationship.get(end)
        resource = text(reference.get("resource") if isinstance(reference, dict) else None)
        if resource.startswith("#"):
            pid = resource[1:]
            if pid in persons and persons[pid].get("local_id"):
                pid = ""  # Generated local keys do not turn dangling source links into assertions.
        else:
            ark = ark_of(resource)
            matches = [pid for pid, person in persons.items() if ark.startswith("1:1:") and person["ark"] == ark[4:]]
            pid = matches[0] if len(matches) == 1 else ""
        if pid not in persons:
            raise SourceError(tr("{where}: {end} does not name a person of this record", where=where, end=end))
        ends.append(pid)
    return {"type": short_type(relationship.get("type")), "person1": ends[0], "person2": ends[1],
            "facts": facts(relationship.get("facts"), where + ".facts")}


def dicts(value):
    """Dict items of an optional FamilySearch extension list; other values are ignored."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def fallback_arks(document):
    """Record ARK in links.self and image ARKs in the ExtData field (IMAGE_ARK), where FamilySearch also keeps them."""
    links = document.get("links") if isinstance(document.get("links"), dict) else {}
    own = links.get("self") if isinstance(links.get("self"), dict) else {}
    records = [ark for ark in [ark_of(own.get("href"))] if ark.startswith("1:2:")]
    images = []
    for field in dicts(document.get("fields")):
        if short_type(field.get("type")) != "ExtData":
            continue
        for value in dicts(field.get("values")):
            try:
                data = json.loads(value["text"]) if text(value.get("text")).startswith("{") else None
            except (ValueError, RecursionError):
                continue
            ark = ark_of(data.get("IMAGE_ARK")) if isinstance(data, dict) else ""
            if ark.startswith("3:1:"):
                images.append(ark)
    return records, images


def read_sources(document):
    """Record ARK (1:2:…), image ARKs (3:1:…), collection title and citation."""
    records, images, collections, citations = [], [], [], []
    for description in objects(document.get("sourceDescriptions"), "sourceDescriptions"):
        ark = ark_of(description.get("about"))
        title, cited = (next((text(item.get("value")) for item in dicts(description.get(key))), "")
                        for key in ("titles", "citations"))
        if ark.startswith("3:1:"):
            images.append(ark)
        elif short_type(description.get("resourceType")) == "Collection" or text(description.get("id")).startswith("sd_c"):
            collections.append(title)
        elif ark.startswith("1:2:"):  # The record: its citation often holds the only event date.
            records.append(ark)
            citations.insert(0, cited)
        else:  # A person of the record, which FamilySearch also describes and cites.
            citations.append(cited)
    other_records, other_images = fallback_arks(document)
    records, images = list(dict.fromkeys(records + other_records)), list(dict.fromkeys(images + other_images))
    if len(records) > 1:
        raise SourceError(tr("several record links (1:2:…) in one file; save each record separately"))
    return {"record_ark": records[0] if records else "", "image_arks": images,
            "collection": next(filter(None, collections), ""), "citation": next(filter(None, citations), "")}


def read_record(document):
    if not isinstance(document, dict):
        raise SourceError(tr("a GedcomX record must be a JSON object"))
    if "entries" in document:
        raise SourceError(tr("this is a list of search results; save the record read by its link (1:1:… or 1:2:…)"))
    observed = objects(document.get("persons"), "persons")
    used = {person["id"] for person in observed if isinstance(person.get("id"), str)}
    pairs = []
    for index, person in enumerate(observed):
        fallback = "observed-%d" % (index + 1)
        while fallback in used:
            fallback += "-local"
        used.add(fallback)
        pairs.append(read_person(person, "persons[%d]" % index, fallback))
    persons = dict(pairs)
    if len(persons) != len(pairs):
        raise SourceError(tr("persons: the same id is used for two people"))
    if not persons:
        raise SourceError(tr("a GedcomX record needs persons"))
    relationships = [read_relationship(relationship, persons, "relationships[%d]" % index)
                     for index, relationship in enumerate(objects(document.get("relationships"), "relationships"))]
    return {"persons": persons, "relationships": relationships, **read_sources(document)}


def identity(record, content):
    """The candidate id: the principal's record ARK, else the record ARK, else the saved file."""
    principals = [person["ark"] for person in record["persons"].values() if person["principal"]]
    if len(principals) == 1 and principals[0]:
        return principals[0], "record-ark", SITE + "1:1:" + principals[0]
    if record["record_ark"]:
        return record["record_ark"], "whole-record-ark", SITE + record["record_ark"]
    return "gedcomx-file:" + hashlib.sha256(content).hexdigest()[:16], "local-gedcomx-file", ""


def searchable(record):
    """Names are matched per person; beacons also see dates, places, values and the citation."""
    parts = [record["citation"], record["collection"]]
    for item in list(record["persons"].values()) + record["relationships"]:
        parts.extend(value for fact in item["facts"] for key, value in fact.items() if key != "type")
    return "\n".join(part for part in parts if part)


def find_matches(rid, record, patterns, hits):
    matches = []
    for layer, label, regex in patterns:
        found = [pid for pid, person in record["persons"].items() if any(regex.search(name) for name in person["names"])]
        if found or regex.search(searchable(record)):
            for pid in found or [None]:
                person = record["persons"].get(pid, {})
                match = {"rid": rid, "pid": pid, "name": person.get("name", ""), "principal": person.get("principal"),
                         "ark": person.get("ark", ""), "layer": layer, "label": label, "match_scope": "gedcomx-record"}
                hits.setdefault(label, []).append(match)
                matches.append(match)
    return matches


def captured(value):
    if value is None:
        return ""
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise SourceError(tr("--captured-at: an ISO 8601 date and time is expected, e.g. 2026-12-05T10:00:00Z")) from None
    return value


def gedcomx_import(files, patterns, captured_at=None):
    captured_at = captured(captured_at)
    candidates, registry, hits, inputs, problems, seen = [], [], {}, [], [], {}
    for path in files:
        try:
            content, document = load_json(path)
        except SourceError as exc:  # Already names the file.
            problems.append(str(exc))
            continue
        try:
            record = read_record(document)
        except SourceError as exc:
            problems.append(f"{path}: {exc}")
            continue
        digest = hashlib.sha256(content).hexdigest()
        inputs.append({"path": str(Path(path).expanduser().resolve()), "sha256": digest})
        # Preserve source fields not projected for search, including qualifiers and attribution.
        record["raw"] = {"gedcomx": document}
        rid, kind, url = identity(record, content)
        if rid in seen:
            if seen[rid] != record:
                problems.append(f"{path}: " + tr("another saved version of record {rid} differs; "
                                                 "keep the versions in separate runs", rid=rid))
            continue
        seen[rid] = record
        principal = next((person for person in record["persons"].values() if person["principal"]), {})
        registry.append({"rid": rid, "name": principal.get("name", ""), "ark": principal.get("ark", ""),
                         "record_ark": record["record_ark"], "url": url})
        matches = find_matches(rid, record, patterns, hits)
        if patterns and not matches:
            continue
        scope = {"collection": record["collection"]} if record["collection"] else {}
        locations = [{"page_url": url, "image_url": SITE + image, "scope": scope} for image in record["image_arks"]]
        snapshot = {**record, "identifier_kind": kind, "captured_at": captured_at, "input_sha256": digest}
        candidates.append({"rid": rid, "record": snapshot, "matches": matches,
                           "locations": locations or [{"page_url": url, "image_url": "", "scope": scope}]})
    if problems:
        raise SourceError(tr("problems in the GedcomX files: {count}", count=len(problems))
                          + "".join("\n- " + problem for problem in problems))
    coverage = {"complete": False, "scope": "saved-gedcomx-records", "observed_rows": len(seen),
                "matched_rows": len(candidates), "pages": [], "index_completeness": "not-established",
                "unresolved_pages": [], "not_indexed_pages": [], "blocked_pages": []}
    return {"source": "familysearch", "transport": "gedcomx", "analyzed_at": timestamp(), "registry": registry,
            "hits": hits, "candidates": candidates, "inputs": inputs, "coverage": coverage,
            "query": [{"layer": layer, "label": label, "pattern": regex.pattern} for layer, label, regex in patterns]}
