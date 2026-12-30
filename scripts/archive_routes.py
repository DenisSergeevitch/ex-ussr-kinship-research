"""Shared call-number and jurisdiction hints for the local catalogue."""
import re
from pathlib import Path


def normalize(text):
    return text.casefold().replace("ё", "е").replace("ї", "ї").replace("ѣ", "е").replace("ъ", "")


MINSK = "Национальный исторический архив Беларуси (Минск)"
GRODNO = "НИАБ в г. Гродно"
FOND_ID = r"(?:[^\W\d_]-)?\d+[^\W\d_]?"
FOND = FOND_ID + r"\b(?!\s*[-–—]\s*\w|\s+(?:(?:года|годов|року|років)\b|гг?\.))"
LABEL = r"\b(?:ф(?:\.|\b)|фонд[ауі]?\b|fonds?\b)\s*№?\s*"
NUMBER = re.compile(LABEL + "(" + FOND + ")", re.I)
SEPARATOR = r"[\s.,:/;]*"
AFTER_CODE = re.compile(SEPARATOR + r"(?:" + LABEL + r")?(" + FOND + ")", re.I)
KYIV = re.compile(r"\b(ЦДІАК)\b[\s.,:;]*(?:України\b)?[\s.,:;]*(?:м\.?\s+Київ\b)?", re.I)
GRODNO_OFFICE = re.compile(r"^\s*[,(-]?\s*(?:(?:в|у|ў)\s+)?(?:г\.\s*)?(?:гродн[оеа]|гарадні|hrodna|grodno)\b", re.I)


INVENTORY_LABEL = r"(?:в?оп(?:\.|\b)|опись\b|опис\b|inventory\b)"
# A slash may separate the fond from a labelled inventory as well: "ф. 1290/оп. 6".
# The label itself is never the number, also when the inventory is left blank.
INVENTORY = re.compile(
    r"[\s.,:;]*(?:/\s*" + INVENTORY_LABEL + r"?|" + INVENTORY_LABEL + r")\s*№?\s*(?!" + INVENTORY_LABEL + r")(\w+)", re.I
)


def id_key(text):
    return text.casefold().lstrip("0") or "0"


def matching_fond(label, fond, inventory):
    for match in NUMBER.finditer(label):
        if match[1].casefold() == fond.casefold():
            other = INVENTORY.match(label[match.end():])
            if not (inventory and other) or id_key(inventory[1]) == id_key(other[1]):
                return True
    return False


SHARED = {
    "ГАСО": {"саратов": "саратов", "свердлов": "свердлов", "екатеринбург": "свердлов", "смоленск": "смоленск"},
    "ГАВО": {"вологд": "вологд", "владимир": "владимир", "волгоград": "волгоград", "воронеж": "воронеж"},
}


def region_names(code, text):
    return {name for stem, name in SHARED.get(code, {}).items() if re.search(r"\b" + stem, text, re.I)}


def regional_hits(code, text, rows):
    """Distinguish repositories with shared initials using explicit regional names."""
    names = region_names(code, text)
    return [row for row in rows if ("архив" in normalize(row.label) or NUMBER.search(row.label))
            and any(name in normalize(row.label) for name in names)]


def archive_matches(catalogue, reference, context=""):
    """Match archive codes at word boundaries, never a fond number alone."""
    if not reference:
        return []
    reference = KYIV.sub(r"\1 ", reference)
    codes = {}
    for row in catalogue:
        for code in re.findall(r"\b[^\W\d_]{3,12}\b", row.label):
            if sum(c.isupper() for c in code) >= 2:
                codes.setdefault(code.upper(), []).append(row)
    result = []
    for match in re.finditer(r"\b[^\W\d_]{3,12}\b", reference):
        code = match[0].upper()
        code = {"НГАБ": "НИАБ", "NIAB": "НИАБ", "ДАЧГО": "ДАЧО"}.get(code, code)
        if code in {"НИАБГР", "НГАБГР", "NIABGR"}:
            result.extend(r for r in catalogue if r.label == GRODNO)
            continue
        tail = reference[match.end():]
        number = AFTER_CODE.match(tail)
        hits = codes.get(code, [])
        if code == "НИАБ" and GRODNO_OFFICE.match(tail):
            result.extend(r for r in hits if r.label == GRODNO)
            continue
        if code != "НИАБ" and not code.startswith(("ДА", "ЦД", "ЦГ", "ГА", "РГ", "ЦА", "НАР")):
            continue
        if code in SHARED:
            candidates = regional_hits(code, reference, hits) or regional_hits(code, context, hits)
            if candidates:
                hits = candidates
                tail = re.sub(r"^\s*\([^()]+\)", "", tail, count=1)
                number = AFTER_CODE.match(tail)
            else:
                hits = [r for r in hits if NUMBER.search(r.label)]
        if number:
            inventory = INVENTORY.match(tail[number.end():])
            result.extend(r for r in hits if matching_fond(r.label, number[1], inventory))
        if code == "НИАБ":
            result.extend(r for r in catalogue if r.label == MINSK)
        else:
            result.extend(r for r in hits if not NUMBER.search(r.label))
    return list(dict.fromkeys(result))


def jurisdiction_matches(rows, text, year, record):
    """Use dated, documented hints. More specific districts take precedence within a province."""
    if not text:
        return {}
    tokens = re.findall(r"[^\W\d_]+", normalize(text))
    table = Path(__file__).resolve().parents[1] / "references" / "jurisdictions.tsv"
    selected = {}
    for line in table.read_text(encoding="utf-8").splitlines()[1:]:
        area, level, first, last, kinds, places, destinations, source = line.split("\t")
        if year is not None and not int(first) <= year <= int(last):
            continue
        if record and record not in kinds.split():
            continue
        # Match adjacent name/unit pairs. Могилівський повіт Подільської губернії
        # must not join the name of the district to the governorate qualifier.
        groups = [tuple(group.split("|")) for group in places.split()]
        if not any(all(tokens[i + j].startswith(group) for j, group in enumerate(groups))
                   for i in range(len(tokens) - len(groups) + 1)):
            continue
        selected.setdefault(area, []).append((int(level), destinations, source))
    matches = {}
    for area, candidates in selected.items():
        best = max(item[0] for item in candidates)
        for level, destination, source in candidates:
            if level == best:
                for row in rows:
                    if row.label.startswith(destination):
                        matches.setdefault(row, (area, source))
    return matches


if __name__ == "__main__":
    # A direct run reads as a broken command: the module prints nothing and exits 0.
    raise SystemExit(
        "archive_routes.py is a module, not a command. Its routes reach the case through "
        "find_sources.py or source_followups.py."
    )
