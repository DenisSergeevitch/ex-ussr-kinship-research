#!/usr/bin/env python3
"""Find leads in the local source catalogue. No network or personal data needed."""

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .research_common import configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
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


def search(rows, terms, record=None, year=None, labels=None):
    labels = labels or set()
    if labels and not labels <= {row.label for row in rows}:
        raise ValueError("unresolved route labels. Check regional-source-routes.md and seed-sources.md")
    if terms:
        # Keep matches outside the curated routes, including successor archives.
        terms = [term.casefold() for term in terms]
        hits = [row for row in rows if all(term in row.raw.casefold() for term in terms)]
    else:
        hits = [row for row in rows if row.label in labels]
    return sorted(hits, key=lambda row: (row.label in labels, priority(row, record, year)), reverse=True)


def lookup(args):
    rows = list(catalogue((REFERENCES / "seed-sources.md").read_text(encoding="utf-8")))
    if args.lines:
        if args.terms or args.region or args.year or args.record:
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
    scope = "Catalogue text" if args.terms else ", ".join(args.region) + " + shared routes only"
    return scope, search(rows, args.terms, args.record, args.year, labels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*", help="literal substrings required in the same row, ignoring case")
    parser.add_argument("--region", choices=REGIONS, action="append",
                        help="repeat to combine regional and shared routes, or prioritize them in text searches")
    parser.add_argument("--record", choices=HINTS, help="rank keyword matches first")
    parser.add_argument("--year", type=int, help="prefer years in parentheses, years with a local suffix or a containing range in the title")
    parser.add_argument("--lines", type=int, nargs="+", help="read full rows by current shortlist line numbers")
    parser.add_argument("--full", action="store_true", help="include full catalogue rows with caveats and links")
    args = parser.parse_args()
    if not (args.lines or args.region or args.terms) or any(not term.strip() for term in args.terms):
        parser.error("supply line numbers, a region or nonempty search terms")
    if args.year is not None and not 1000 <= args.year <= 2999:
        parser.error("expected a four-digit year from 1000 to 2999")
    try:
        scope, hits = lookup(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{scope}: {len(hits)} leads (Q excluded). Record/year affect order only. "
          "Check full rows, verification notes and actual coverage. A miss cannot establish absence.")
    for row in hits:
        value = row.raw if args.full or args.lines else f"{row.grade} | {row.label} | {row.url}"
        print(f"{row.line}: {value}")


if __name__ == "__main__":
    configure_utf8_stdio()
    main()
