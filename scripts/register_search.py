#!/usr/bin/env python3
"""Register source-search leads (FamilySearch, GWAR, or any site via a manual JSON) in an existing case without asserting identities."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder

from gwar import DOCUMENT_ENTITY, hit_key, is_document_index
from hash_artifact import sha256_file
from research_common import (MAX_RESPONSE_BYTES, SourceError, atomic_bytes, bounded_file_bytes,
                             checked_directory, configure_utf8_stdio, fingerprint, outside_skill,
                             output_json, state_lock, timestamp)


def read_register(path, id_field):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        if not fields or id_field not in fields:
            raise SourceError(f"Некорректный реестр {path.name}.")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise SourceError(f"Повреждена строка CSV: {path.name}.")
    ids = [row[id_field] for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise SourceError(f"Пустые или повторные ID в {path.name}.")
    return fields, rows


def save_register(path, fields, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    atomic_bytes(path, stream.getvalue().encode("utf-8"))


def next_id(rows, field, prefix):
    numbers = [int(match.group(1)) for row in rows if (match := re.fullmatch(re.escape(prefix) + r"(\d+)", row[field]))]
    # Ширина номера берётся из реестра: в деле могут быть A-001…A-242 (3 знака),
    # в шаблоне навыка — A-0001 (4 знака). Новый ID продолжает местную нумерацию.
    width = max((len(match.group(1)) for row in rows
                 if (match := re.fullmatch(re.escape(prefix) + r"(\d+)", row[field]))), default=4)
    return f"{prefix}{max(numbers, default=0) + 1:0{width}d}"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def is_text(value):
    """Необязательное текстовое поле: строка или пусто (null)."""
    return value is None or isinstance(value, str)


def is_record_id(value):
    return isinstance(value, (str, int)) and not isinstance(value, bool) and str(value).strip() != ""


def fs_link(record, people):
    """Public link of a FamilySearch candidate: the page seen, the principal's record ARK, or the whole record."""
    principals = [person for person in people.values() if person.get("principal")]
    ark = (principals[0].get("ark") or "") if len(principals) == 1 else ""
    if record.get("browser_url"):
        return record["browser_url"]
    if ark.startswith("https://www.familysearch.org/"):
        return ark
    if ark and not urllib.parse.urlsplit(ark).scheme:
        return "https://www.familysearch.org/ark:/61903/1:1:" + urllib.parse.quote(ark, safe="")
    if (record.get("record_ark") or "").startswith("1:2:"):
        return "https://www.familysearch.org/ark:/61903/" + urllib.parse.quote(record["record_ark"], safe=":")
    return ""  # No public locator observed; retain the local source snapshot.


def fs_items(data):
    candidates = data.get("candidates")
    if not isinstance(candidates, list):
        raise SourceError("Передайте результат локального анализа фрагментов FamilySearch.")
    for number, candidate in enumerate(candidates, 1):
        if not isinstance(candidate, dict):
            raise SourceError(f"FamilySearch: кандидат {number} должен быть объектом.")
        record, rid = candidate.get("record"), candidate.get("rid")
        if not is_record_id(rid) or not isinstance(record, dict) or not isinstance(record.get("persons"), dict) or not record["persons"]:
            raise SourceError(f"Некорректный кандидат FamilySearch {number}: нужны rid и непустой record.persons.")
        people = record["persons"]
        if not all(isinstance(person, dict) for person in people.values()):
            raise SourceError(f"FamilySearch: у кандидата {number} каждое лицо в record.persons должно быть объектом.")
        for person in people.values():
            names = person.get("names")
            if (not is_text(person.get("name")) or not is_text(person.get("ark"))
                    or not (names is None or isinstance(names, list) and all(isinstance(name, str) for name in names))):
                raise SourceError(f"FamilySearch: у кандидата {number} поля name, names и ark лица должны быть строками.")
        if not all(is_text(record.get(field)) for field in ("browser_url", "captured_at", "identifier_kind", "record_ark")):
            raise SourceError(f"FamilySearch: у кандидата {number} поля browser_url, captured_at, identifier_kind "
                              "и record_ark должны быть строками.")
        if not isinstance(candidate.get("locations", []), list):
            raise SourceError(f"FamilySearch: у кандидата {number} поле locations должно быть списком.")
        locations = candidate.get("locations", [])
        local = (record.get("identifier_kind") or "").startswith("local-")
        reference = {"RID": "" if local else rid, "local_observation_id": rid if local else "", "locations": locations}
        if record.get("record_ark"):
            # Shared by every person of one record; separate from their own 1:1 ARKs.
            reference["record_ark"] = record["record_ark"]
        url = fs_link(record, people)
        names = list(dict.fromkeys(name for person in people.values() for name in (person.get("names") or [person.get("name", "")]) if name))
        yield {"id": str(rid), "snapshot": record, "locations": locations,
               "captured_at": record.get("captured_at") or "", "source_title": "FamilySearch — индекс записи " + str(rid),
               "source_url_or_path": url, "repository_or_archive": "FamilySearch; архив оригинала уточнить",
               "archival_reference": encode(reference),
               "names_as_written": "; ".join(names),
               "summary": "Кандидат из текстового фрагмента индекса; личность и родство требуют проверки."}


# Report/hospital card routes reported by the contributor in PR #50 (2026-10-27);
# POW card route reported by the contributor in PR #64 (2026-10-28).
GWAR_CARD_PAGES = ("chelovek_donesenie", "chelovek_gospital", "chelovek_plen")


def is_gwar_document(data, hit):
    return (data.get("builder") == "Documents"
            or hit.get("_type") == DOCUMENT_ENTITY
            or is_document_index(hit.get("_index")))


def gwar_document_item(hit, identity, captured_at):
    source = hit["_source"]
    title = str(source.get("document_name") or "").strip()
    url = "https://gwar.mil.ru/documents/"
    if re.fullmatch(r"[0-9]+", str(hit["_id"])):
        url = f"https://gwar.mil.ru/documents/view/?id={hit['_id']}"
    archive = str(source.get("archive") or "").strip()
    ref = {"card": identity}
    for key in ("fund_num", "inventory_num", "deal_num", "document_type", "document_number", "document_author"):
        if source.get(key):
            ref[key] = source[key]
    date_from = str(source.get("document_date_from") or "").strip()
    date_to = str(source.get("document_date_to") or "").strip()
    record_date = str(source.get("document_date") or "").strip()
    if not record_date:
        record_date = f"{date_from}..{date_to}" if date_from and date_to and date_from != date_to else (date_from or date_to)
    return {"id": identity, "snapshot": hit, "captured_at": captured_at,
            "source_title": "GWAR — " + (title or str(hit["_id"])),
            "source_url_or_path": url,
            "repository_or_archive": f"GWAR; {archive}" if archive else "GWAR; архив оригинала уточнить",
            "archival_reference": encode(ref),
            "record_date": record_date,
            "place_as_written": "",
            "names_as_written": "",
            "summary": "Запись каталога документов Первой мировой; состав и связь с лицом требуют проверки по документу."}


def gwar_items(data):
    if not isinstance(data.get("hits"), list):
        raise SourceError("Для GWAR передайте результат search, volost или documents.")
    if not is_text(data.get("captured_at")):
        raise SourceError("captured_at должен быть строкой.")
    for number, hit in enumerate(data["hits"], 1):
        if not isinstance(hit, dict) or not is_record_id(hit.get("_id")) or not isinstance(hit.get("_source"), dict):
            raise SourceError(f"Некорректная карточка GWAR {number}: нужны объект с _id и _source.")
        source = hit["_source"]
        identity = hit_key(hit)
        if is_gwar_document(data, hit):
            yield gwar_document_item(hit, identity, data.get("captured_at") or "")
            continue
        name = " ".join(str(source.get(field) or "") for field in ("last_name", "first_name", "middle_name")).strip()
        url = "https://gwar.mil.ru/heroes/"
        if hit.get("_type") in GWAR_CARD_PAGES and re.fullmatch(r"[0-9]+", str(hit["_id"])):
            url += f"{hit['_type']}{hit['_id']}/"
        yield {"id": identity, "snapshot": hit, "captured_at": data.get("captured_at") or "",
               "source_title": "GWAR — " + (name or str(hit["_id"])),
               "source_url_or_path": url, "repository_or_archive": "GWAR; архив оригинала уточнить",
               "archival_reference": encode({"card": identity, "documents_pages": source.get("documents_pages", {}),
                                              "military_unit_name": source.get("military_unit_name", "")}),
               "record_date": str(source.get("event_date_from") or ""),
               # Report cards usually leave birth_place empty and fill volost/uezd/gubernia.
               "place_as_written": ", ".join(str(source[field]) for field in (
                   "birth_place", "birth_place_volost", "birth_place_uezd", "birth_place_gubernia") if source.get(field)),
               "names_as_written": name,
               "summary": "Карточка Первой мировой; место и одноимённые лица требуют проверки по документу."}


MANUAL_TEXT_FIELDS = ("source_url_or_path", "source_url", "local_path", "repository_or_archive",
                      "archival_reference", "record_date", "place_as_written", "names_as_written",
                      "language_script", "summary", "independence_group", "source_type", "legibility",
                      "person_ids")
MANUAL_ITEM_KEYS = {"id", "source_title", "snapshot", *MANUAL_TEXT_FIELDS}


def local_copy_hash(case, locator):
    """Хеш указанной копии: относительный путь считается от корня дела.

    Не подменять отсутствующую копию одноимённым файлом в другом каталоге
    или хешем снапшота. Пустой результат оставляет проверку копии открытой.
    """
    try:
        path = Path(locator).expanduser()
        if not path.is_absolute():
            path = case / path
        return sha256_file(path) if path.is_file() else ""
    except (OSError, ValueError, RuntimeError):
        return ""


def is_url_locator(locator):
    """Recognize URL syntax without mistaking drive letters or colon filenames for schemes."""
    if re.match(r"^[A-Za-z]:", locator):
        return False
    return bool(re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", locator))


def locator_values(item, snapshot, fields):
    """Разложить локатор по колонкам конкретного реестра.

    Дело может хранить внешнюю ссылку и локальную копию раздельно
    (`source_url`/`local_path`) или одной колонкой (`source_url_or_path`).
    Скрипт подстраивается под шапку реестра, а не диктует её.
    """
    combined = (item.get("source_url_or_path") or "").strip()
    combined_is_url = is_url_locator(combined)
    explicit_url = (item.get("source_url") or "").strip()
    url = explicit_url or (combined if combined_is_url else "")
    local = (item.get("local_path") or "").strip() or (combined if not combined_is_url else "")
    fallback = str(snapshot)  # Публичной ссылки нет — остаётся путь к снапшоту (от корня дела, если он внутри).
    values = {}
    if "source_url" in fields:
        values["source_url"] = url
    if "local_path" in fields:
        values["local_path"] = local or ("" if url else fallback)
    if "source_url_or_path" in fields:
        values["source_url_or_path"] = explicit_url or combined or local or fallback
    return values


def manual_items(data):
    """Validate a hand-described search in any source and yield items shaped like fs_items/gwar_items."""
    domain, query = data.get("source_or_domain"), data.get("query")
    if not isinstance(domain, str) or not domain.strip():
        raise SourceError("Для manual укажите непустой source_or_domain.")
    if not (isinstance(query, dict) and query) and not (isinstance(query, str) and query.strip()):
        raise SourceError("Для manual укажите query: непустой объект или строку.")
    if "captured_at" in data and not isinstance(data["captured_at"], str):
        raise SourceError("captured_at должен быть строкой.")
    if not isinstance(data.get("items"), list):
        raise SourceError("Для manual items должен быть списком (пустым, если находок нет).")
    for number, item in enumerate(data["items"], 1):
        if not isinstance(item, dict):
            raise SourceError(f"manual: элемент {number} должен быть объектом.")
        unknown = sorted(set(item) - MANUAL_ITEM_KEYS)
        if unknown:
            raise SourceError(f"manual: элемент {number} содержит неизвестные поля: {', '.join(unknown)}.")
        for field in ("id", "source_title"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise SourceError(f"manual: у элемента {number} нужно непустое поле {field}.")
        for field in MANUAL_TEXT_FIELDS:
            if field in item and not isinstance(item[field], str):
                raise SourceError(f"manual: поле {field} элемента {number} должно быть строкой.")
        if "snapshot" in item and not isinstance(item["snapshot"], dict):
            raise SourceError(f"manual: поле snapshot элемента {number} должно быть объектом.")
        yield {"id": item["id"], "snapshot": {"source_or_domain": domain.strip(), **item}, "captured_at": data.get("captured_at", ""),
               "source_title": item["source_title"],
               **{field: item.get(field, "") for field in MANUAL_TEXT_FIELDS if field not in ("repository_or_archive", "summary")},
               "repository_or_archive": item.get("repository_or_archive") or "уточнить по источнику",
               "summary": item.get("summary") or "Наводка из ручного поиска; личность и родство требуют проверки."}


def without_capture(value):
    if isinstance(value, dict):
        return {key: without_capture(item) for key, item in value.items() if key != "captured_at"}
    if isinstance(value, list):
        return [without_capture(item) for item in value]
    return value


def snapshot_content(source, snapshot):
    """Content comparison for keys and interrupted registration recovery."""
    snapshot = without_capture(snapshot)
    raw = snapshot.get("raw") if isinstance(snapshot, dict) else None
    if source == "familysearch" and isinstance(raw, dict) and "gedcomx" in raw:
        # Formatting alone changes the input bytes, not the observed JSON record.
        snapshot = {key: value for key, value in snapshot.items() if key != "input_sha256"}
    return snapshot


def snapshot_key(source, identity, snapshot):
    snapshot = snapshot_content(source, snapshot)
    if source == "gwar" and isinstance(snapshot, dict):
        # Search ranking varies between name and locality queries of the same card.
        snapshot = {key: value for key, value in snapshot.items() if key not in ("_score", "sort", "_explanation")}
    return fingerprint({"source": source, "id": identity, "snapshot": snapshot})


def generated_fs_reference(previous, item):
    """Recognize citations the registrar can enrich without changing manual references."""
    try:
        reference = json.loads(previous.get("archival_reference", ""))
        incoming = json.loads(item["archival_reference"])
    except (ValueError, TypeError):
        return
    keys = {"RID", "local_observation_id", "locations", "record_ark"}
    if not isinstance(reference, dict) or set(reference) - keys:
        return
    if any(reference.get(key, "") != incoming.get(key, "") for key in ("RID", "local_observation_id", "record_ark")):
        return
    old_locations, new_locations = reference.get("locations"), item["locations"]
    if not isinstance(old_locations, list) or not isinstance(new_locations, list):
        return
    if any(not isinstance(loc, dict) or (loc.get("image_url") is not None and not isinstance(loc["image_url"], str))
           for loc in old_locations + new_locations):
        return
    if any(set(loc) - {"page_url", "image_url", "scope"} for loc in old_locations):
        return
    return reference


def previous_fs_capture(artifacts, item):
    record = item["snapshot"]
    if record.get("identifier_kind") != "record-ark":
        return None
    raw = record.get("raw")
    if not isinstance(raw, dict) or not isinstance(raw.get("browser_row"), dict):
        return None
    row_without_image = {k: v for k, v in raw["browser_row"].items() if k != "image_url"}
    rid = encode(item["id"])
    match = None
    for previous in artifacts:
        if rid not in previous.get("archival_reference", ""):
            continue
        reference = generated_fs_reference(previous, item)
        if reference is None:
            continue
        images = {loc["image_url"] for loc in reference["locations"] if loc.get("image_url")}
        if len(images | {loc["image_url"] for loc in item["locations"] if loc.get("image_url")}) > 1:
            continue
        # Older registers hashed the row exactly as captured, including a blank or absent locator.
        prior_rows = [row_without_image]
        prior_rows.extend({**row_without_image, "image_url": image} for image in (None, "", *images))
        for prior_row in prior_rows:
            prior_record = {**record, "raw": {**raw, "browser_row": prior_row}}
            marker = "source_key=" + snapshot_key("familysearch", item["id"], prior_record)
            if marker in previous.get("access_notes", ""):
                if match is not None:
                    return None  # An unqualified capture cannot select among different artifacts.
                match = previous
                break
    return match


def previous_gwar_document(case, artifacts, item):
    """Find earlier artifacts of the same GWAR document after the catalogue was reindexed.

    The identity keeps the dated index (gwar_document_YYYY_MM_DD) so registered keys stay
    valid. A new index alone does not make a new document: an earlier artifact matches when
    type and id agree and its saved snapshot, unchanged since registration, has exactly the
    same document fields. Changed content is a new observation and is not merged.
    Returns the matching artifact rows.
    """
    hit = item["snapshot"]
    if not is_document_index(hit.get("_index")):
        return []
    suffix = "|" + "|".join(str(hit.get(field, "")) for field in ("_type", "_id"))
    needle = encode(suffix)[1:-1]
    matches = []
    for previous in artifacts:
        reference_text = previous.get("archival_reference", "")
        if needle not in reference_text:
            continue  # Cheap filter before parsing every row of a large register.
        try:
            reference = json.loads(reference_text)
        except ValueError:
            continue  # A reference written by hand.
        card = reference.get("card") if isinstance(reference, dict) else None
        if (not isinstance(card, str) or card == item["id"] or not card.endswith(suffix)
                or not is_document_index(card[:-len(suffix)]) or "|" in card[:-len(suffix)]):
            continue
        notes = previous.get("access_notes", "")
        located = re.search(r"(?:^|; )snapshot=([^;]+)", notes)
        relative = Path(located.group(1)) if located else None
        if (relative is None or relative.parent != Path("sources/gwar")
                or not re.fullmatch(r"[a-f0-9]{64}\.json", relative.name)
                or "sha256_of=snapshot" not in notes.split("; ")):
            continue
        try:
            with checked_directory(case / relative.parent, case_roots=(case,)) as (directory, descriptor):
                path = directory / relative.name if descriptor is None else relative.name
                raw = bounded_file_bytes(path, MAX_RESPONSE_BYTES, dir_fd=descriptor, label="snapshot")
            if raw is None or hashlib.sha256(raw).hexdigest() != previous.get("sha256"):
                continue
            snapshot = json.loads(raw)
        except (OSError, ValueError):
            continue
        if not isinstance(snapshot, dict) or snapshot.get("source") != "gwar" or snapshot.get("source_record_id") != card:
            continue
        saved = snapshot.get("record")
        if isinstance(saved, dict) and hit_key(saved) == card and saved.get("_source") == hit["_source"]:
            matches.append(previous)
    return matches


def merge_fs_locations(previous, item):
    reference = generated_fs_reference(previous, item)
    if reference is None:
        return
    old_locations, new_locations = reference["locations"], item["locations"]
    merged = list(old_locations)
    for location in new_locations:
        if location not in merged:
            merged.append(location)
    if merged != old_locations:
        reference["locations"] = merged
        previous["archival_reference"] = encode(reference)


def same_record_note(source, artifacts, item):
    """Name earlier artifacts of the same FamilySearch record without judging independence."""
    record = item["snapshot"]
    if source != "familysearch" or "record_ark" not in record:
        return ""
    record_ark = record.get("record_ark") or ""
    arks = {person.get("ark") for person in record["persons"].values() if person.get("ark")}
    same = []
    for row in artifacts:
        locator = row.get("source_url") or row.get("source_url_or_path") or ""
        try:
            parsed = urllib.parse.urlsplit(locator.partition(" ; ")[0])
        except ValueError:
            continue
        if parsed.scheme != "https" or parsed.netloc not in ("www.familysearch.org", "familysearch.org"):
            continue
        try:
            reference = json.loads(row.get("archival_reference", ""))
        except ValueError:
            continue  # A reference written by hand.
        if not isinstance(reference, dict):
            continue
        prior_record = reference.get("record_ark") or ""
        if record_ark and prior_record and record_ark != prior_record:
            continue  # A conflicting whole-record identity cannot be rescued by a person match.
        rid = reference.get("RID")
        if (record_ark and reference.get("record_ark") == record_ark) or (isinstance(rid, str) and rid in arks):
            same.append(row["artifact_id"])
    if not same:
        return ""
    return (f" Shared FamilySearch record/person locator with {', '.join(same)};"
            " assess source dependence from the document.")


def register(case, input_path, goal):
    case = outside_skill(case)
    input_bytes = Path(input_path).expanduser().read_bytes()
    data = json.loads(input_bytes.decode("utf-8-sig"))
    if not isinstance(data, dict) or data.get("source") not in ("familysearch", "gwar", "manual"):
        raise SourceError("Нужен JSON локального анализа FamilySearch, поиска GWAR или ручного поиска (source: manual).")
    source = data["source"]
    # Validate the complete input before changing any register.
    items = list({"familysearch": fs_items, "gwar": gwar_items, "manual": manual_items}[source](data))
    coverage = data.get("coverage")
    if source == "manual" and coverage is None:
        # Unknown coverage stays partial; do not force the researcher to invent completeness.
        coverage = {"complete": False}
    if not isinstance(coverage, dict) or type(coverage.get("complete")) is not bool:
        raise SourceError("В результате отсутствует отчёт о покрытии.")
    if source == "familysearch":
        if any(coverage.get(key) for key in ("unresolved_pages", "blocked_pages")):
            coverage = {**coverage, "complete": False}
    for name in ("person-register.csv", "claims-register.csv", "relationship-register.csv", "case-intake.yaml"):
        if not (case / name).is_file():
            raise SourceError("Сначала создайте дело через init_case.py.")
    with state_lock(case / ".register-search.lock"):
        artifact_path, log_path = case / "artifact-register.csv", case / "search-log.csv"
        artifact_fields, artifacts = read_register(artifact_path, "artifact_id")
        log_fields, logs = read_register(log_path, "search_id")
        required_artifact = {"artifact_id", "access_notes", "originality", "directness", "status", "sha256", "independence_group"}
        required_log = {"search_id", "filters", "artifact_ids", "result_status"}
        if not required_artifact.issubset(artifact_fields) or not required_log.issubset(log_fields):
            raise SourceError("Формат реестров не соответствует шаблонам навыка.")
        existing_keys = {}
        artifact_ids, added = [], 0
        for item in items:
            key = snapshot_key(source, item["id"], item["snapshot"])
            marker = "source_key=" + key
            previous = existing_keys.get(key) or next((row for row in artifacts if marker in row.get("access_notes", "")), None)
            if previous is None and source == "familysearch":
                previous = previous_fs_capture(artifacts, item)
            reindexed_candidates = []
            if previous is None and source == "gwar":
                reindexed_candidates = previous_gwar_document(case, artifacts, item)
                if len(reindexed_candidates) == 1:
                    previous = reindexed_candidates[0]
                    # Record the current index so later reruns match by key.
                    previous["access_notes"] += f"; {marker}; reindexed_as={item['id']}"
                    existing_keys[key] = previous
            if previous:
                if source == "familysearch":
                    merge_fs_locations(previous, item)
                artifact_ids.append(previous["artifact_id"])
                continue
            # Save the actual source payload, not just a surname-match excerpt.
            payload = {"source": source, "source_record_id": item["id"], "record": item["snapshot"],
                       "locations": item.get("locations", []), "registered_at": timestamp()}
            snapshot = case / "sources" / source / (key + ".json")
            # Reject symlinks that would put private case material inside the skill.
            outside_skill(snapshot)
            content = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            if snapshot.exists():
                content = snapshot.read_bytes()
                existing = json.loads(content)
                if (existing.get("source_record_id") != item["id"]
                        or snapshot_content(source, existing.get("record")) != snapshot_content(source, item["snapshot"])):
                    raise SourceError("Сохранённый артефакт не соответствует исходной записи.")
            else:
                atomic_bytes(snapshot, content)
            artifact_id = next_id(artifacts, "artifact_id", "A-")
            row = {field: "" for field in artifact_fields}
            row.update({key: value for key, value in item.items() if key in row})
            try:
                # Путь от корня дела с прямыми слешами: дело переносимо между ОС.
                snapshot_locator = snapshot.relative_to(case).as_posix()
            except ValueError:
                snapshot_locator = str(snapshot)
            locators = locator_values(item, snapshot_locator, artifact_fields)
            local = locators.get("local_path", "")
            combined = locators.get("source_url_or_path", "")
            if not local and combined and not (item.get("source_url") or "").strip() and not is_url_locator(combined):
                local = combined
            # Хеш относится к сохраняемому локатору копии; у URL без колонки
            # локальной копии сохраняется прежний хеш снапшота.
            digest = local_copy_hash(case, local) if local else hashlib.sha256(content).hexdigest()
            hash_note = (f"; sha256_of={local}" if local else "; sha256_of=snapshot") if digest else "; local_copy_hash=unavailable"
            row.update({"artifact_id": artifact_id, "captured_at": item["captured_at"] or timestamp(),
                        **locators,
                        "source_type": item.get("source_type") or ("unknown" if source == "manual" else "index"),
                        "originality": "unknown" if source == "manual" else "index",
                        "directness": "lead-only", "status": "lead-only",
                        "provenance_level": ("Ручная заметка; происхождение первоисточника не проверено"
                                             if source == "manual" else "источник индекса установлен; оригинал не проверен"),
                        "access_notes": f"{marker}; snapshot={snapshot_locator}{hash_note}",
                        "sha256": digest,
                        "reliability_notes": "Совпадение — кандидат. Происхождение и группу исходного документа проверить по источнику."
                        + (" Локальная копия недоступна для хеширования; её sha256 не установлен, снимок заметки сохранён отдельно." if local and not digest else "")
                        + (" Дата исходного получения неизвестна; captured_at — дата регистрации." if not item["captured_at"] else "")
                        + same_record_note(source, artifacts, item)
                        + (f" Same GWAR document under an earlier index as {', '.join(row['artifact_id'] for row in reindexed_candidates)};"
                           " not merged automatically, choose the artifact to keep." if len(reindexed_candidates) > 1 else "")})
            artifacts.append(row)
            existing_keys[key] = row
            artifact_ids.append(artifact_id)
            added += 1
        artifact_ids = list(dict.fromkeys(artifact_ids))
        complete = coverage["complete"] and not data.get("blocked")
        status = "found" if artifact_ids else "not-found"
        if not complete:
            status = "blocked" if data.get("blocked") else "partial"
        log_key = fingerprint({"source": source, "query": data.get("query"), "coverage": coverage,
                               "artifacts": artifact_ids, "goal": goal, "input": fingerprint(data)})
        log_marker = "search_key=" + log_key
        new_log = not any(log_marker in row.get("filters", "") for row in logs)
        if new_log:
            row = {field: "" for field in log_fields}
            row.update({"search_id": next_id(logs, "search_id", "S-"), "timestamp": timestamp(), "research_goal": goal,
                        "query": encode(data.get("query", {"apid": data.get("apid")})),
                        "source_or_domain": {"familysearch": "familysearch.org", "gwar": "gwar.mil.ru"}.get(source) or data["source_or_domain"],
                        "filters": encode({"key": log_marker, "coverage": coverage, "entities": data.get("entities"),
                                           "input": str(Path(input_path).expanduser().resolve()), "sha256": hashlib.sha256(input_bytes).hexdigest()}),
                        "result_status": status, "artifact_ids": ";".join(artifact_ids),
                        "blocker": encode(data["blocked"]) if data.get("blocked") else "",
                        "next_step": "Проверить оригиналы, различить кандидатов и установить независимость; покрытие ограничено указанным набором."})
            logs.append(row)
        # A rerun after an interruption between these writes reuses source_key and search_key.
        save_register(artifact_path, artifact_fields, artifacts)
        save_register(log_path, log_fields, logs)
        return {"added_artifacts": added, "artifact_ids": artifact_ids, "added_search_log": new_log,
                "result_status": status, "claims_created": 0, "persons_created": 0, "relationships_created": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Записать поисковые находки в существующие реестры как непроверенные артефакты.")
    parser.add_argument("--case-dir", required=True)
    parser.add_argument("--input", required=True, help="Результат FamilySearch browser-import, GWAR search/volost/documents или JSON ручного поиска (source: manual)")
    parser.add_argument("--research-goal", required=True)
    args = parser.parse_args(argv)
    try:
        output_json(register(args.case_dir, args.input, args.research_goal))
        return 0
    except (SourceError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("Ошибка: " + (str(exc) if isinstance(exc, SourceError) else "Некорректный файл или ошибка локального ввода/вывода."), file=sys.stderr)
        return 1


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
