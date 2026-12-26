#!/usr/bin/env python3
"""Find leads in the local source catalogue. No network or personal data needed."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .archive_routes import archive_matches, jurisdiction_matches
    from .research_common import configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from archive_routes import archive_matches, jurisdiction_matches
    from research_common import configure_utf8_stdio

REFERENCES = Path(__file__).resolve().parents[1] / "references"
REGIONS = {"belarus": "Historical Belarus", "ukraine": "Historical Ukraine"}
HINTS = {
    "parish": ("parish", "church book", "метрик", "метрич", "приход", "параф", "исповед"),
    "revision": ("revision", "ревиз", "ревіз"),
    "census": ("census", "перепис"),
    "civil": ("civil registration", "civil record", "загс", "рацс", "гражданского состояния"),
}
YEAR = re.compile(r"(?<!\d)([12]\d{3})(?:\s*[-–—]\s*([12]\d{3})(?!\d)|(?=\s+(?:г\.|год|р\.|рок)))")


class Row(NamedTuple):
    line: int
    grade: str
    label: str
    url: str
    raw: str


def regional_labels(text, region):
    labels = set()
    blocks = re.split(r"(?m)(?=^## )", text)
    for heading in (REGIONS[region] + ":", "Cross-regional routes"):
        block = next((b for b in blocks if b.startswith("## " + heading)), "")
        names = re.findall(r"(?m)^\|[^|\n]+\| *`([^`\n]+)` *\|", block)
        if not names:
            raise ValueError(f"missing regional routes for {heading}")
        labels.update(names)
    return labels


def catalogue(text):
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            continue
        fields = [part.strip() for part in line.split("|", 4)]
        if len(fields) == 5 and set(fields[1].split("/")) <= {"A", "B", "C"}:
            yield Row(number, fields[1], fields[2], fields[3], line)


def priority(row, record, year):
    """Rank textual hints only. Publication dates can differ from record dates."""
    match = any(word in row.raw.casefold() for word in HINTS.get(record, ()))
    dated = year is not None and (
        f"({year})" in row.label or
        any(int(first) <= year <= int(last or first) for first, last in YEAR.findall(row.label.casefold()))
    )
    return match, dated


def check_labels(rows, labels):
    if labels and not labels <= {row.label for row in rows}:
        raise ValueError("unresolved route labels. Check regional-source-routes.md and seed-sources.md")


def search(rows, terms, record=None, year=None, labels=None):
    labels = labels or set()
    check_labels(rows, labels)
    if terms:
        # Keep matches outside the curated routes, including successor archives.
        terms = [term.casefold() for term in terms]
        hits = [row for row in rows if all(term in row.raw.casefold() for term in terms)]
    else:
        hits = [row for row in rows if row.label in labels]
    return sorted(hits, key=lambda row: (row.label in labels, priority(row, record, year)), reverse=True)


# Limited subject vocabulary for finding aids, separate from literal search.
STEMS = tuple(tuple(group.split()) for group in (
    "рукопис handwritten",
    "метрик метрич метрыч metryk",
    "лютеран лютэран lutheran luterā",
    "ранен поранен паранен wounded",
    "погибш загибл загінул",
    "еврей єврей яўрэй jewish",
    "перепись переписи переписн перапіс census",
    "прізвищ фамили прозвішч surname",
    "газетир газетір",
    "газет періодик периодик newspaper",
    "сповідальн исповедн исповедальн",
    "опек опік guardianship",
    "підкине підкину підкид подкид foundling",
    "таблиц табліц table",
    "переселен resettl",
    "розшифров расшифров транскрипц transcript",
    "волонтер volunteer",
    "копии копий копія копії копій copies",
    "приход параф parish parafi",
    "ревиз ревіз рэвіз revision",
    "купец купц купеч merchant",
    "эваку еваку evacu",
    "партизан партызан partisan",
    "подполь підпіл",
    "советск радянськ савецк soviet",
    "военноплен військовополон ваеннапалон пленн полонен",
    "лагер табор",
    "шталаг шталаґ stalag",
    "захорон похован пахаван burial grave",
    "медальон медальйон",
    "наград награжд нагород узнагарод award",
    "отряд загін атрад detachment",
    "моряк флот navy naval sailor",
    "картотек",
    "ветеран veteran",
    "репресс репрес рэпрэс repression",
    "георгиев георгіїв",
    "генеалогічн генеалогическ генеалагічн genealogical",
    "потер втрат casualt losses",
))
PLACES = tuple(tuple(group.split()) for group in (
    "беларус белорус білорус belarus",
    "украин україн украін ukrain",
    "росси росій расій russia",
    "ленинград ленінград leningrad",
    "томск томськ tomsk",
    "москв москов moscow",
    "мурман murmansk",
    "саратов saratov",
    "норвег норвез norway norwegian",
    "харьков харків kharkiv kharkov",
    "могилев магілеў могильов mogilev mahilio",
    "минск мінск minsk",
    "гродн гродзен гарадзен grodn hrodn",
    "полтав палтаў poltav",
    "волын волин volyn volhyn",
    "шаргород sharhorod shargorod",
    "киев київ києв kyiv kiev",
    "львів львов lviv lwów lwow",
    "джурин dzhuryn dzhurin",
    "ямпольск ямпільськ yampil",
    "винниц вінниц вінниччин vinnyts",
    "казахстан қазақстан kazakhstan",
    "латви латві latvia latvij",
    "курск курськ kursk",
    "одесс одеса одеси одесі одеськ odesa odessa",
    "подолия подолии поділл подільськ podoli",
    "литва литвы литве литов litwa lithuan",
    "вильнюс вільнюс vilnius wilno wilnie wilna вильно вильна",
    "узбек ўзбек uzbek",
    "ташкент тошкент toshkent tashkent",
    "тульск тула тулы туле тулу tula",
    "днепропетров дніпропетров dnipropetrov",
    "воронеж воронез voronezh",
))
PLACE_KEYS = {group[0] for group in PLACES} | {"рига"}
COUNTRY_HINTS = {"вильнюс": "литва", "ташкент": "узбек"}
VOCABULARY = STEMS + PLACES
IGNORE = set("для или как где ищу найти искать про год года книги книг кнігі предка архив архивов "
             "область области області губернии губерния без под году какой the for and records during name unknown".split())


def concepts(text):
    text = text.casefold().replace("ё", "е")
    # Keep an explicit fond number as a clue. A bare number might be a year,
    # inventory, file or folio. The same fond number can recur in other archives.
    fond_pattern = (r"\b(?:фонд[ауі]?|ф\.|fonds?)\s*№?\s*((?:[^\W\d_]-)?\d+)\b"
                    r"(?!\s*[-–—]\s*\d|-\w|\s+(?:года|годов|року|років)\b|\s+гг?\.)")
    fonds = re.findall(fond_pattern, text)
    if fonds:
        text = re.sub(fond_pattern, " ", text)
    # Match inventory inflections without counting описание / описання.
    text = re.sub(r"\b(?:опис(?:ь|и|ей|ью|ям|ями|ях|у|ів|ом|ам|ами|ах)?|inventor(?:y|ies))\b", "описи", text)
    text = re.sub(r"\b(?:r[iī]gas?|риг[аеуи]|ригой|рижск\w*)\b", "рига", text)
    text = re.sub(r"\bпамятн\w* книж(?:к\w*|ек)\b", "памятныекнижки", text)
    # Distinguish the governorate from the town of Подольск near Moscow.
    text = re.sub(r"\bподольск\w*\s+губерни\w*", "подолия", text)
    text = re.sub(r"\b(?:parish|baptism(?:al)?) (?:registers?|records?|books?)\b", "метрики приход", text)
    text = re.sub(r"\b(?:пропа(?:л[аи]?|вш\w*) без вести|без вести пропавш\w*|missing in action|зник\w* безвісти)\b",
                  "пропавшие", text)
    text = re.sub(r"\b(?:перв\w* миров\w*|перш\w* світов\w*|world war (?:i|one|1)|wwi|ww1)\b", "пмв", text)
    text = re.sub(r"\b(?:prisoners? of war|pows?|плен[ауе]?)\b", "военнопленные", text)
    text = re.sub(r"\bcamps?\b", "лагеря", text)
    # Match common place forms such as Новомосковского / Новомосковский
    # and Бабайковке / Бабайковка without changing the displayed spelling.
    text = re.sub(r"(?<=\w)(ск|ськ)(?:ий|ій|ого|ому|ом|им|ая|ой|ую|а|ої)\b", r"\1", text)
    text = re.sub(r"(?<=\w)(овк|івк)(?:а|и|е|у|ой|ою)\b", r"\1", text)
    words = set(re.findall(r"[^\W\d_]{3,}", text))
    topics = {next((group[0] for group in VOCABULARY if word.startswith(group)), word) for word in words}
    return topics | {"fond:" + number for number in fonds}


def visible_text(body):
    """Keep link captions without treating shared file names as place names."""
    body = re.sub(r"\]\([^)]*\)", "]", body)
    return re.sub(r"https?://\S+|\S+\.md\b", "", body)


def suggestions(rows, terms, record, year, labels):
    """Rank overlapping topics and places, including leads outside the selected regions."""
    check_labels(rows, labels)
    wanted = concepts(" ".join(terms)) - IGNORE
    # Also look for country-level finding aids. A hit does not establish local coverage.
    wanted.update(country for city, country in COUNTRY_HINTS.items() if city in wanted)
    if not wanted:
        raise ValueError("supply a topic or place of at least three letters, or a labeled fond number")

    hits = []
    counts = Counter()
    for row in rows:
        title = wanted & concepts(row.label)
        body = visible_text(row.raw.split("|", 4)[-1])
        matched = title | (wanted & concepts(body))
        if matched:
            hits.append((row, matched, len(title)))
            counts.update(matched)

    def score(hit):
        row, matched, title_hits = hit
        # Give place names a boost without letting a broad country outweigh
        # a much more specific record type (e.g. lists of wounded soldiers).
        rarity = -min(counts[word] if word in PLACE_KEYS else 2 * counts[word] for word in matched)
        return len(matched), rarity, row.label in labels, title_hits, priority(row, record, year)

    topic = [hit[0] for hit in sorted(hits, key=score, reverse=True)]
    text = " ".join(terms)
    direct = archive_matches(rows, text)
    area = jurisdiction_matches(rows, text, year, record)
    return list(dict.fromkeys(direct + list(area) + topic))


def lookup(args):
    rows = list(catalogue((REFERENCES / "seed-sources.md").read_text(encoding="utf-8")))
    if args.lines:
        if args.terms or args.region or args.year or args.record or args.suggest:
            raise ValueError("use --lines alone with line numbers from the current shortlist")
        by_line = {r.line: r for r in rows}
        if not set(args.lines) <= by_line.keys():
            raise ValueError("unavailable line. Refresh the shortlist and check labels")
        return "Selected rows", [by_line[n] for n in dict.fromkeys(args.lines)]
    labels = set()
    if args.region:
        routes = (REFERENCES / "regional-source-routes.md").read_text(encoding="utf-8")
        for region in args.region:
            labels.update(regional_labels(routes, region))
    if args.suggest:
        hits = suggestions(rows, args.terms, args.record, args.year, labels)
        limit = args.limit or 10
        shown = hits[:limit]
        direct = archive_matches(shown, " ".join(args.terms))
        areas = jurisdiction_matches(shown, " ".join(args.terms), args.year, args.record)
        hints = [f"{row.line} archive" if row in direct else f"{row.line} {areas[row][0]}"
                 for row in shown if row in direct or row in areas]
        note = ". Check jurisdiction leads " + ", ".join(hints) if hints else ""
        return f"Topic suggestions (partial matches, {len(hits)} candidates before limit){note}", shown
    scope = "Catalogue text" if args.terms else ", ".join(args.region) + " + shared routes only"
    return scope, search(rows, args.terms, args.record, args.year, labels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suggest", action="store_true", help="rank partial topic/place matches with selected word variants")
    parser.add_argument("--limit", type=int, help="maximum suggestions to show (default 10)")
    parser.add_argument("terms", nargs="*", help="by default, literal substrings required in the same row, ignoring case")
    parser.add_argument("--region", choices=REGIONS, action="append",
                        help="repeat to combine regional and shared routes, or prioritize them in text searches")
    parser.add_argument("--record", choices=HINTS, help="rank keyword matches first")
    parser.add_argument("--year", type=int, help="prefer years in parentheses, years with a local suffix or a containing range in the title")
    parser.add_argument("--lines", type=int, nargs="+", help="read full rows by current shortlist line numbers")
    parser.add_argument("--full", action="store_true", help="include full catalogue rows with caveats and links")
    args = parser.parse_args()
    if args.limit is not None and (not args.suggest or args.limit < 1):
        parser.error("--limit requires --suggest and a positive number")
    if not (args.lines or args.region or args.terms) or any(not term.strip() for term in args.terms):
        parser.error("supply line numbers, a region or nonempty search terms")
    if args.year is not None and not 1000 <= args.year <= 2999:
        parser.error("expected a four-digit year from 1000 to 2999")
    try:
        scope, hits = lookup(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{scope}: {len(hits)} leads (Q excluded). Check dates and jurisdiction. "
          "Check full rows, verification notes and actual coverage. A miss cannot establish absence.")
    for row in hits:
        value = row.raw if args.full or args.lines else f"{row.grade} | {row.label} | {row.url}"
        print(f"{row.line}: {value}")


if __name__ == "__main__":
    configure_utf8_stdio()
    main()
