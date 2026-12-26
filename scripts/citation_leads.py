"""Select archival text from an already scoped, private GEDCOM inventory."""
import re

EVENTS = {"BIRT", "BAPM", "CHR", "MARR", "DEAT", "BURI", "CENS", "RESI", "EVEN", "IMMI", "EMIG"}
FIELDS = {"PAGE", "TITL", "TEXT", "NOTE", "SNOTE", "SOUR", "CALN", "_ARCHIVE", "_FOND", "_OPIS", "_DELO"}
CODE = r"(?:[^\W\d_]-)?\d+[^\W\d_]?"
# Require actual locator syntax. A bare year, surname, REFN or DGS number is not a call number.
FOND = re.compile(r"\b(?:ф\.|фонд[ауі]?\b|fonds?\b)\s*№?\s*" + CODE + r"\b", re.I)
TRIPLE = re.compile(r"(?<![\w/])" + CODE + r"/\d+\w?/\d+\w?\b", re.I)
UNCERTAIN = re.compile(r"\?|\b(?:или|либо|або|ці|возможно|предположительно|or|possibly)\b", re.I)
URL = re.compile(r"\b(?:https?|ftp)://\S+", re.I)


def extract(item, events):
    path = item["path"]
    if not path or item["kind"] not in {"citation", "source_context", "note", "archive_text"}:
        return None
    tag = path[-1]["tag"]
    if tag not in FIELDS or item.get("redacted") or "[REDACTED" in item["value"]:
        return None
    value = URL.sub(" ", item["value"]).strip()
    if not value:
        return None
    flat = " ".join(value.split())
    fond = FOND.search(flat)
    triple = TRIPLE.search(flat)
    if triple and re.fullmatch(r"(?:\d{1,2}/\d{1,2}/\d{4}|\d{4}/\d{1,2}/\d{1,2})", triple[0]):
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
    sources = [p["xref"] for p in path if p["tag"] == "SOUR" and p.get("xref")]
    if sources:
        origin["source"] = sources[-1]
    if event and str(event["line"]) in events:
        origin["event_details"] = {k: v for k, v in events[str(event["line"])].items()
                                   if k in {"DATE", "PLAC", "TYPE"} and isinstance(v, str)}
    ambiguous = bool(UNCERTAIN.search(flat) or len(FOND.findall(flat)) > 1 or len(TRIPLE.findall(flat)) > 1)
    reference = ""
    if not ambiguous and (triple or fond):
        start = (fond or triple).start()
        match = re.search(r"\b([^\W\d_]{3,12})[\s,:]*$", flat[:start])
        if match and sum(c.isupper() for c in match[1]) >= 2:
            reference = flat[match.start():]
    return {"locator": value, "origin": origin, "ambiguous": ambiguous, "reference": reference}
