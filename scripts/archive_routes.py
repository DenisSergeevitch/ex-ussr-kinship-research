"""Shared call-number and jurisdiction hints for the local catalogue."""
import re
from pathlib import Path


def normalize(text):
    return text.casefold().replace("ё", "е").replace("ї", "ї").replace("ѣ", "е").replace("ъ", "")


MINSK = "Национальный исторический архив Беларуси (Минск)"
GRODNO = "НИАБ в г. Гродно"
FOND = r"(?:[^\W\d_]-)?\d+\b(?!\s*[-–—]\s*\w|\s+(?:года|годов|року|років|гг?\.)\b)"
LABEL = r"\b(?:ф\.|фонд[ауі]?\b|fonds?\b)\s*№?\s*"
NUMBER = re.compile(LABEL + "(" + FOND + ")", re.I)
AFTER_CODE = re.compile(r"[\s,:/]*(?:" + LABEL + r")?(" + FOND + ")", re.I)
GRODNO_OFFICE = re.compile(r"^\s*[,(-]?\s*(?:(?:в|у|ў)\s+)?(?:г\.\s*)?(?:гродн[оеа]|гарадні|hrodna|grodno)\b", re.I)


def archive_matches(catalogue, reference):
    """Match archive codes at word boundaries, never a fond number alone."""
    if not reference:
        return []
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
        if not number and code != "НИАБ":
            continue
        if number:
            result.extend(r for r in hits if number[1].casefold() in
                          {v.casefold() for v in NUMBER.findall(r.label)})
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
        # Each group requires one alternative. No inference from a village name alone.
        if not all(any(token.startswith(tuple(group.split("|"))) for token in tokens)
                   for group in places.split()):
            continue
        selected.setdefault(area, []).append((int(level), destinations, source))
    matches = {}
    for area, candidates in selected.items():
        best = max(item[0] for item in candidates)
        for level, destinations, source in candidates:
            if level == best:
                for destination in destinations.split("|"):
                    for row in rows:
                        if row.label.startswith(destination):
                            matches.setdefault(row, (area, source))
    return matches
