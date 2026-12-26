"""Select archival text from an already scoped, private GEDCOM inventory."""
import re

if __package__:
    from .gedcom_sources import EVENTS
    from .research_common import fingerprint
else:
    from gedcom_sources import EVENTS
    from research_common import fingerprint

FIELDS = {"PAGE", "TITL", "TEXT", "NOTE", "SNOTE", "SOUR", "CALN", "_ARCHIVE", "_FOND", "_OPIS", "_DELO"}
CODE = r"(?:[^\W\d_]-)?\d+[^\W\d_]?"
# Require actual locator syntax. A bare year, surname, REFN or DGS number is not a call number.
FOND = re.compile(r"\b(?:ф(?:\.|\b)|фонд[ауі]?\b|fonds?\b)\s*№?\s*" + CODE + r"\b", re.I)
TRIPLE = re.compile(r"(?<!\w)" + CODE + r"/\d+\w?/\d+\w?\b", re.I)
UNCERTAIN = re.compile(r"\?|\b(?:или|либо|або|ці|возможно|предположительно|альбо|ймовірно|імовірно|магчыма|"
                       r"можливо|чи|помилков\w*|ошибочн\w*|неверн\w*|спростовано|опровергнуто|incorrect|rejected|"
                       r"неразборчиво|нерозбірливо|or|possibly|tentative|unclear|illegible|probably)\b", re.I)
URL = re.compile(r"\b(?:https?|ftp)://\S+", re.I)


ARCHIVE = re.compile(r"\b((?:да|га|цд|рг|цг|ца|нар|н[иг]а|niab)[^\W\d_]{0,10})[\s,.:;/]*$", re.I)
KYIV = re.compile(r"\b(ЦДІАК)\b[\s.,:;]*(?:України\b)?[\s.,:;]*(?:м\.?\s+Київ\b)?", re.I)
OPIS = re.compile(r"(?:\bв?оп(?:\.|\b)|\bопись\b|\bопис\b|(?<=\d)/)\s*№?\s*(\d+\w?)", re.I)


def register_reference(text):
    """Distinguish archive/fond/inventory/file from fond/inventory/file."""
    text = KYIV.sub(r"\1 ", text.strip()).replace(":", " ")
    text = re.sub(r"\s*/\s*", "/", text)
    return re.sub(r"^([^\W\d_]{3,12})/(?=(?:[^\W\d_]-)?\d)", r"\1 ", text)


def region(text):
    match = re.search(r"\b(смоленск|саратов|свердлов|екатеринбург|вологд|владимир|волгоград)", text, re.I)
    if not match:
        return ""
    stem = match[1].casefold()
    return "свердлов" if stem == "екатеринбург" else stem


def compatible(label, reference, place=""):
    """Do not prioritize a finding aid explicitly limited to another inventory."""
    requested, listed = OPIS.search(reference), OPIS.search(label)
    if re.match(r"^(ГАСО|ГАВО)\b", reference, re.I):
        area = region(reference) or region(place)
        if area and area not in label.casefold():
            return False
        if not FOND.search(label) and not (area and "архив" in label.casefold()):
            return False
    return (not (requested and listed)
            or requested[1].casefold().lstrip("0") == listed[1].casefold().lstrip("0"))


def extract(item, events, pointers):
    path = item["path"]
    if not path or item["kind"] not in {"citation", "source_context", "note", "archive_text"}:
        return None
    tag = path[-1]["tag"]
    if tag not in FIELDS or item.get("redacted") or "[REDACTED" in item["value"]:
        return None
    value = URL.sub(" ", item["value"]).strip()
    if not value:
        return None
    flat = KYIV.sub(r"\1 ", " ".join(value.split()))
    flat = re.sub(r"\s*/\s*", "/", flat)
    fond = FOND.search(flat)
    triple = TRIPLE.search(flat)
    if triple and re.fullmatch(r"(?:\d{1,2}/\d{1,2}/(?:\d{2}|\d{4})|\d{4}/\d{1,2}/\d{1,2})", triple[0]):
        prefix = ARCHIVE.search(flat[:triple.start()])
        if not prefix or not re.fullmatch(r"(?i)(?:н[иг]аб(?:гр)?|niab(?:gr)?|[гд]а[а-яіїє]{1,5}о|цдіак|ргиа)", prefix[1]):
            triple = None
    # Keep page-only references and titles attached to the original source path.
    # Never construct a new call number by concatenating neighboring clauses.
    if not (fond or triple or tag in {"PAGE", "TITL", "CALN"} or tag.startswith("_")):
        return None
    event = next((p for p in path if p["tag"] in EVENTS), None)
    origin = {"owner": item["owner"]["xref"], "type": item["owner"]["type"],
              "field": tag, "lines": [p["line"] for p in path]}
    if event:
        origin["event"] = event["tag"]
        origin["event_line"] = event["line"]
    source = next((p for p in path if p["tag"] == "SOUR"), None)
    if source:
        origin["citation_line"] = source["line"]
        if source["line"] in pointers:
            origin["source"] = pointers[source["line"]]
    if event and str(event["line"]) in events:
        origin["event_details"] = {k: v for k, v in events[str(event["line"])].items()
                                   if k in {"DATE", "PLAC", "TYPE"} and isinstance(v, str)}
    mixed = fond and triple and not fond.start() <= triple.start() < fond.end()
    ambiguous = bool(UNCERTAIN.search(flat) or mixed or len(FOND.findall(flat)) > 1 or len(TRIPLE.findall(flat)) > 1)
    reference = ""
    if not ambiguous and (triple or fond):
        start = (fond or triple).start()
        match = ARCHIVE.search(flat[:start])
        if match and len(match[1]) >= 3:
            # Keep prose and unrelated later references out of the matcher.
            if fond:
                number = re.search(CODE + r"$", fond[0])[0]
                opis = re.match(r"[\s.,;:]*(?:в?оп(?:\.|\b)|опись\b|опис\b|/)\s*№?\s*(\d+\w?)",
                                flat[fond.end():], re.I)
                reference = match[1] + " ф. " + number + (" оп. " + opis[1] if opis else "")
            else:
                reference = match[1] + " " + triple[0]
    return {"locator": value, "origin": origin, "ambiguous": ambiguous, "reference": reference}


def scoped_keys(leads, findings):
    """Use line numbers only to group fields within this snapshot.

    Compare the same owner, event occurrence and source use across exports.
    Keep the source identity and locator fields even in older inventories.
    """
    uses, events, identities = {}, {}, {}
    for item in findings:
        source = next((p for p in item["path"] if p["tag"] == "SOUR"), None)
        if source and item["kind"] in {"citation", "url", "file", "reference"}:
            identities.setdefault(source["line"], set()).add((item["path"][-1]["tag"], item["value"]))
    signatures = {line: fingerprint(sorted(values)) for line, values in identities.items()}
    for lead in leads:
        origin = lead["origin"]
        group = (origin["owner"], origin.get("event"), origin.get("event_line"), origin.get("citation_line"))
        uses.setdefault(group, []).append(lead)
    occurrences = {}
    for group, fields in uses.items():
        owner, tag, event_line, citation_line = group
        positions = events.setdefault((owner, tag), {})
        event = positions.setdefault(event_line, len(positions))
        source = fields[0]["origin"].get("source")
        identity = fingerprint([owner, tag, event, source, signatures.get(citation_line)])
        instance = occurrences.get(identity, 0)
        occurrences[identity] = instance + 1
        for lead in fields:
            lead["key"] = fingerprint([identity, instance, lead["locator"]])
