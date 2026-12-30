#!/usr/bin/env python3
"""Optional SVG ancestor, fan, hourglass and descendancy layouts from case registers.

Parent branches are neutral: parent-of does not establish sex, father/mother
roles or biological parentage. Relationship nature and evidence status come
from the register. Ancestor layouts omit expansion with more than two parents
rather than choosing a pair; visible notes preserve this and other limits.
Dates retain their recorded qualifications and are hidden for living/unknown
people. Names remain in these private case outputs; sharing is a separate action.
No third-party application, model or network service is required.
"""

from __future__ import annotations

import argparse
import html
import math
import os
import re
import sys
import urllib.parse
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

if __package__:
    from .audit_evidence import duplicate_ids, read_csv, skipped_relationship_types
    from .research_common import outside_skill, SourceError, checked_directory, check_private_output, private_bytes
    from .chronology import parse_estimate
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder.
    from audit_evidence import duplicate_ids, read_csv, skipped_relationship_types
    from research_common import outside_skill, SourceError, checked_directory, check_private_output, private_bytes
    from chronology import parse_estimate

MAX_GENERATIONS = 12
CHARTS = ("pedigree-landscape", "pedigree-portrait", "fan", "hourglass", "descendancy")

STRENGTH = {
    "strongly-corroborated": "corroborated",
    "corroborated": "corroborated",
    "single-source": "single-source",
    "hypothesis": "hypothesis",
    "unresolved": "hypothesis",
    "": "hypothesis",
}
EXCLUDED = {"contradicted"}

STYLE = {  # stroke, fill
    "corroborated": ("#285d39", "#eaf2e9"),
    "single-source": ("#344f70", "#eaf0f7"),
    "hypothesis": ("#725011", "#faf0d9"),
    "root": ("#242323", "#ffffff"),
}
LEGEND = {
    "ru": {
        "corroborated": "подтверждено", "single-source": "один источник", "hypothesis": "гипотеза",
        "generation": "ПОКОЛЕНИЕ", "ancestors": "ПРЕДКИ ↑", "descendants": "ПОТОМКИ ↓",
        "paternal": "← ветвь родителя", "maternal": "ветвь родителя →",
        "pedigree-landscape": "Родословная (альбомная)", "pedigree-portrait": "Родословная (портретная)",
        "fan": "Веерная диаграмма", "hourglass": "Песочные часы", "descendancy": "Дерево потомков",
        "unknown-nature": "характер связи неизвестен",
        "neutral": "Порядок ветвей нейтральный; parent-of не устанавливает пол или биологическое родство.",
        "missing-person": "{rid}: отсутствующий участник {a} / {b}; связь не показана",
        "conflict": "{a} → {b}: есть противоречащая строка; связь показана как спорная",
        "many-parents": "{pid}: больше двух родителей parent-of; расширение этой ветви не показано",
        "cycle": "{a} → {b}: цикл parent-of; ребро не показано",
        "repeat": "{pid}: повторно встречен среди потомков; показан один раз",
        "empty": "в relationship-register.csv нет ни одной рисуемой связи parent-of: "
                 "схемы покажут только корень; заполните реестр связей",
        "isolated": "{pid}: нет связей parent-of в relationship-register.csv; на схемах будет один человек",
        "skipped": "в реестре связей есть строки, которые схемы не рисуют ({kinds}); они не попадут ни на одну схему",
        "other-types": "другое",
    },
    "en": {
        "corroborated": "corroborated", "single-source": "single source", "hypothesis": "hypothesis",
        "generation": "GENERATION", "ancestors": "ANCESTORS ↑", "descendants": "DESCENDANTS ↓",
        "paternal": "← parent branch", "maternal": "parent branch →",
        "pedigree-landscape": "Pedigree chart (landscape)", "pedigree-portrait": "Pedigree chart (portrait)",
        "fan": "Fan chart", "hourglass": "Hourglass chart", "descendancy": "Descendancy chart",
        "unknown-nature": "nature unknown",
        "neutral": "Neutral branch order. A parent-of link does not establish sex or biological parentage.",
        "missing-person": "{rid}: missing person in {a} / {b}. Link omitted.",
        "conflict": "{a} → {b}: records conflict. The link is shown as disputed.",
        "many-parents": "{pid}: more than two parent-of links. This branch is not expanded.",
        "cycle": "{a} → {b}: parent-of cycle. Link omitted.",
        "repeat": "{pid}: repeated descendant shown once.",
        "empty": "No drawable parent-of links in relationship-register.csv. Only the root is shown. "
                 "Fill in the relationship register.",
        "isolated": "{pid}: no parent-of links in relationship-register.csv. Only this person is shown.",
        "skipped": "The relationship register holds links the charts do not draw ({kinds}). They appear on no chart.",
        "other-types": "other",
    },
}
FONT = "system-ui,-apple-system,'Segoe UI','Noto Sans',Arial,sans-serif"


@dataclass
class Person:
    pid: str
    label: str
    years: str


@dataclass
class Family:
    people: dict[str, Person]
    parents: dict[str, list[tuple[str, str]]] = field(default_factory=dict)   # child -> [(parent, strength)]
    children: dict[str, list[tuple[str, str]]] = field(default_factory=dict)  # parent -> [(child, strength)]
    spouses: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    nature: dict[tuple[str, str], list[str]] = field(default_factory=dict)
    spouse_nature: dict[tuple[str, str], list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    # For the person who builds the charts: printed, but not written into the SVGs given to the family.
    notices: list[str] = field(default_factory=list)
    lang: str = "ru"

    def warn(self, key: str, **fields: str) -> None:
        self.warnings.append(LEGEND[self.lang][key].format(**fields))


def clean_label(value: str) -> str:
    """Keep aliases and qualifications; changing presentation must not resolve identity."""
    return " ".join(value.split())


def year_span(row: dict[str, str], lang: str = "ru") -> str:
    if not (row.get("living_status") or "").strip().casefold().startswith("deceased"):
        return ""
    birth = " ".join(row.get("birth_estimate", "").split())
    death = " ".join(row.get("death_estimate", "").split())
    if birth and death:
        return f"{birth} – {death}"
    if birth:
        return f"{'р.' if lang == 'ru' else 'b.'} {birth}"
    return f"† {death}" if death else ""


def birth_key(person: Person, row_birth: str) -> tuple[date, str]:
    # Read the same date forms as the chronology check, then a bare three-digit year
    # as before; unread dates sort last.
    span = parse_estimate(row_birth)
    if span.first or span.last:
        return (span.first or span.last, person.pid)
    match = re.fullmatch(r"[0-9]{3}", row_birth.strip())
    return (date(int(match[0]), 1, 1) if match and int(match[0]) else date.max, person.pid)


RANK = {"corroborated": 3, "single-source": 2, "hypothesis": 1}


def add_edge(edges: list[tuple[str, str]], pid: str, strength: str) -> None:
    """Повторная строка той же связи не дублирует человека; остаётся более сильный статус."""
    for i, (other, other_strength) in enumerate(edges):
        if other == pid:
            if RANK[strength] > RANK[other_strength]:
                edges[i] = (pid, strength)
            return
    edges.append((pid, strength))


def relation_key(row):
    kind = row["relationship_type"]
    pair = (row["person_a_id"], row["person_b_id"])
    return ("spouse-of", *sorted(pair)) if kind in ("spouse", "spouse-of") else (kind, *pair)


# Any other value may be another word for the same tie, so it does not separate two rows.
NOT_BY_BIRTH = {"adoptive", "legal", "step", "foster", "guardian", "household"}


def separate_natures(first: str, second: str) -> bool:
    """Whether one row speaks about descent by birth and the other certainly about a different tie."""
    first, second = first.strip().casefold(), second.strip().casefold()
    return first == "biological" and second in NOT_BY_BIRTH or second == "biological" and first in NOT_BY_BIRTH


def load_family(case_dir: Path, lang: str = "ru") -> tuple[Family, dict[str, str]]:
    people_rows, errors = read_csv(case_dir / "person-register.csv", {"person_id", "preferred_label"})
    rel_rows, rel_errors = read_csv(case_dir / "relationship-register.csv",
                                    {"person_a_id", "relationship_type", "person_b_id", "status"})
    errors += rel_errors
    repeated = duplicate_ids(people_rows, "person_id")
    if repeated:
        errors.append("Повторные person_id: " + ", ".join(repeated))
    if errors:
        raise SystemExit("\n".join(errors))
    people, births = {}, {}
    for row in people_rows:
        pid = row["person_id"]
        label = clean_label(row["preferred_label"])
        people[pid] = Person(pid, label or pid, year_span(row, lang))
        births[pid] = row.get("birth_estimate", "")
    family = Family(people, lang=lang)
    contradicted: dict[tuple, list[str]] = {}
    for row in rel_rows:
        if row["status"].casefold() in EXCLUDED:
            contradicted.setdefault(relation_key(row), []).append(row.get("biological_legal_household") or "")
    for row in rel_rows:
        a, b, kind, status = row["person_a_id"], row["person_b_id"], row["relationship_type"], row["status"].casefold()
        if status in EXCLUDED:
            continue
        if a not in people or b not in people:
            family.warn("missing-person", rid=row.get("relationship_id", ""), a=a, b=b)
            continue
        nature = row.get("biological_legal_household") or ""
        strength = STRENGTH.get(status, "hypothesis")
        rejections = contradicted.get(relation_key(row), ())
        if rejections and (kind != "parent-of" or not all(separate_natures(nature, r) for r in rejections)):
            strength = "hypothesis"
            family.warn("conflict", a=a, b=b)
        if kind == "parent-of":
            if nature and nature not in family.nature.setdefault((a, b), []):
                family.nature[a, b].append(nature)
            add_edge(family.parents.setdefault(b, []), a, strength)
            add_edge(family.children.setdefault(a, []), b, strength)
        elif kind in ("spouse-of", "spouse"):
            if nature and nature not in family.spouse_nature.setdefault((a, b), []):
                family.spouse_nature[a, b].append(nature)
            add_edge(family.spouses.setdefault(a, []), b, strength)
            add_edge(family.spouses.setdefault(b, []), a, strength)
    skipped = skipped_relationship_types(
        (row for row in rel_rows if row["status"].casefold() not in EXCLUDED
         and row["person_a_id"] in people and row["person_b_id"] in people), LEGEND[lang]["other-types"])
    if skipped:
        family.notices.append(LEGEND[lang]["skipped"].format(kinds=skipped))
    for kids in family.children.values():
        kids.sort(key=lambda item: birth_key(people[item[0]], births[item[0]]))
    return family, births


def ancestor_slots(family: Family, root: str, generations: int) -> dict[int, tuple[str, str]]:
    """Internal layout slots, without assigning father/mother or Ahnentafel roles."""
    result = {1: (root, "root")}
    queue = [1]
    while queue:
        n = queue.pop(0)
        if n.bit_length() >= generations:
            continue
        pid = result[n][0]
        parents = family.parents.get(pid, [])
        if len(parents) > 2:
            family.warn("many-parents", pid=pid)
            continue
        ordered = sorted(parents)
        for slot, item in zip((2 * n, 2 * n + 1), ordered):
            ancestors = {result[k][0] for k in _slot_path(n)}
            if item[0] in ancestors:
                family.warn("cycle", a=pid, b=item[0])
                continue
            result[slot] = item
            queue.append(slot)
    return result


def _slot_path(n: int):
    while n:
        yield n
        n //= 2


def edge_note(family: Family, parent: str, child: str) -> str:
    return "parent-of: " + ("; ".join(family.nature.get((parent, child), [])) or LEGEND[family.lang]["unknown-nature"])


# ------------------------------------------------------------------ drawing helpers
def esc(value: str) -> str:
    value = "".join(c if c in "\t\n\r" or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF else "�"
                    for c in value)
    return html.escape(value, quote=True)


def clip(text: str, width: int) -> str:
    return text if len(text) <= width else text[: max(1, width - 1)] + "…"


def wrap_lines(text: str, width: int, max_lines: int) -> list[str]:
    """Перенос в max_lines строк; если не помещается, последняя строка кончается «…»."""
    lines = wrap(text, width)
    if len(lines) <= max_lines:
        return [clip(line, width) for line in lines]
    return lines[: max_lines - 1] + [clip(" ".join(lines[max_lines - 1:]), width)]


def wrap(text: str, width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


class Svg:
    def __init__(self, width: float, height: float, chart: str, lang: str):
        self.parts = [(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
                       f'lang="{lang}" role="img" style="width:100%;height:auto;font-family:{FONT}">'
                       f'<title>{esc(LEGEND[lang][chart])}</title>')]

    def add(self, fragment: str) -> None:
        self.parts.append(fragment)

    def text(self) -> str:
        return "\n".join(self.parts + ["</svg>"])


def link(fragment: str, pid: str, href_template: str | None) -> str:
    if not href_template:
        return fragment
    href = href_template.replace("{person_id}", urllib.parse.quote(pid, safe=""))
    if any(ord(c) < 32 or ord(c) == 127 for c in href) or urllib.parse.urlsplit(href).scheme.casefold() not in ("", "http", "https"):
        raise ValueError("Недопустимая ссылка: используйте относительный путь, якорь или http(s)")
    return f'<a href="{esc(href)}">{fragment}</a>'


def person_box(person: Person, strength: str, x: float, y: float, w: float, h: float,
               number: int | None, width_chars: int, max_lines: int, size: float,
               href_template: str | None, note: str = "") -> str:
    stroke, fill = STYLE[strength]
    parts = [(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="{fill}" '
              f'stroke="{stroke}" stroke-width="{2 if strength == "root" else 1.2}"{dash(strength)}/>'),
             f'<rect x="{x:.1f}" y="{y:.1f}" width="4" height="{h:.1f}" fill="{stroke}"/>']
    baseline = y + size + 4
    for line in wrap_lines(person.label, width_chars, max_lines):
        parts.append(f'<text x="{x + 10:.1f}" y="{baseline:.1f}" font-size="{size}" font-weight="600" '
                     f'fill="#242323">{esc(line)}</text>')
        baseline += size + 2
    if person.years:
        parts.append(f'<text x="{x + 10:.1f}" y="{baseline + 1:.1f}" font-size="{size - 1.5}" '
                     f'fill="#625d5a"><title>{esc(person.years)}</title>{esc(clip(person.years, int(width_chars * 1.35)))}</text>')
        baseline += size + 2
    if note:
        parts.append(f'<text x="{x + 10:.1f}" y="{baseline + 3:.1f}" font-size="8.5" fill="#625d5a">'
                     f'<title>{esc(note)}</title>{esc(clip(note, width_chars + 5))}</text>')
    if number is not None:
        parts.append(f'<text x="{x + w - 6:.1f}" y="{y + 13:.1f}" font-size="9.5" text-anchor="end" '
                     f'fill="#8a8480">{number}</text>')
    return link(f'<g>{"".join(parts)}</g>', person.pid, href_template)


def legend_width(lang: str) -> float:
    """Ширина строки легенды — по той же формуле шага, что и в legend()."""
    return sum(34 + len(LEGEND[lang][key]) * 7 for key in ("corroborated", "single-source", "hypothesis"))


def legend(x: float, y: float, lang: str) -> str:
    parts, cursor = [], x
    for key in ("corroborated", "single-source", "hypothesis"):
        stroke, fill = STYLE[key]
        label = LEGEND[lang][key]
        parts.append(f'<rect x="{cursor:.1f}" y="{y:.1f}" width="14" height="14" rx="2" fill="{fill}" stroke="{stroke}"{dash(key)}/>'
                     f'<text x="{cursor + 20:.1f}" y="{y + 11.5:.1f}" font-size="12" fill="#625d5a">{esc(label)}</text>')
        cursor += 34 + len(label) * 7
    return "".join(parts)


def dash(strength: str) -> str:
    return ' stroke-dasharray="4 3"' if strength == "hypothesis" else ""


def leaf_positions(nodes: dict[int, tuple[str, str]], step: float) -> dict[int, float]:
    """Позиция каждого номера вдоль оси «поперёк поколений»: листья подряд, внутренние — по центру родителей."""
    pos: dict[int, float] = {}
    counter = [0]

    def place(n: int) -> None:
        kids = [k for k in (2 * n, 2 * n + 1) if k in nodes]
        for k in kids:
            place(k)
        if kids:
            pos[n] = sum(pos[k] for k in kids) / len(kids)
        else:
            pos[n] = counter[0] * step
            counter[0] += 1

    place(1)
    return pos


# ------------------------------------------------------------------ charts
def pedigree_landscape(family: Family, nodes: dict[int, tuple[str, str]], args) -> str:
    bw, bh, col, row, top = 168, 80, 192, 94, 40
    pos = leaf_positions(nodes, row)
    generations = max(n.bit_length() for n in nodes)
    width = max((generations - 1) * col + bw + 20, 10 + legend_width(args.lang))
    height = max(pos.values()) + row + top + 40
    svg = Svg(width, height, "pedigree-landscape", args.lang)
    for g in range(1, generations + 1):
        svg.add(f'<text x="{10 + (g - 1) * col}" y="20" font-size="11" fill="#8a8480" '
                f'letter-spacing=".08em">{LEGEND[args.lang]["generation"]} {g}</text>')
    for n, (_, strength) in nodes.items():
        if n == 1:
            continue
        c = n // 2
        x1, y1 = 10 + (c.bit_length() - 1) * col + bw, top + pos[c] + bh / 2
        x2, y2 = 10 + (n.bit_length() - 1) * col, top + pos[n] + bh / 2
        xm = (x1 + x2) / 2
        svg.add(f'<path d="M{x1:.1f},{y1:.1f} H{xm:.1f} V{y2:.1f} H{x2:.1f}" fill="none" '
                f'stroke="#b9b1ab" stroke-width="1.2"{dash(strength)}/>')
    for n, (pid, strength) in nodes.items():
        svg.add(person_box(family.people[pid], strength, 10 + (n.bit_length() - 1) * col, top + pos[n],
                           bw, bh, None, 19, 2, 12, args.href_template,
                           edge_note(family, pid, nodes[n // 2][0]) if n != 1 else ""))
    svg.add(legend(10, height - 22, args.lang))
    return svg.text()


def pedigree_portrait(family: Family, nodes: dict[int, tuple[str, str]], args) -> str:
    bw, bh, col, row, left = 132, 94, 142, 124, 20
    pos = leaf_positions(nodes, col)
    generations = max(n.bit_length() for n in nodes)
    width = max(max(pos.values()) + col + 2 * left, left + legend_width(args.lang))
    height = generations * row + 70

    def y_of(n: int) -> float:
        return 20 + (generations - n.bit_length()) * row

    svg = Svg(width, height, "pedigree-portrait", args.lang)
    for n, (_, strength) in nodes.items():
        if n == 1:
            continue
        c = n // 2
        x1, y1 = left + pos[c] + bw / 2, y_of(c)
        x2, y2 = left + pos[n] + bw / 2, y_of(n) + bh
        ym = (y1 + y2) / 2
        svg.add(f'<path d="M{x1:.1f},{y1:.1f} V{ym:.1f} H{x2:.1f} V{y2:.1f}" fill="none" '
                f'stroke="#b9b1ab" stroke-width="1.2"{dash(strength)}/>')
    for n, (pid, strength) in nodes.items():
        svg.add(person_box(family.people[pid], strength, left + pos[n], y_of(n), bw, bh, None, 15, 3, 11,
                           args.href_template, edge_note(family, pid, nodes[n // 2][0]) if n != 1 else ""))
    svg.add(legend(left, height - 22, args.lang))
    return svg.text()


def fan(family: Family, nodes: dict[int, tuple[str, str]], args) -> str:
    generations = max(2, max(n.bit_length() for n in nodes))
    r0, ring = 92, 96
    rmax = r0 + (generations - 1) * ring
    width, height = max(2 * rmax + 40, legend_width(args.lang) + 40), rmax + 100
    cx, cy = width / 2, rmax + 20

    def point(r: float, a: float) -> tuple[float, float]:
        return cx + r * math.cos(math.radians(a)), cy - r * math.sin(math.radians(a))

    def sector(r1: float, r2: float, a0: float, a1: float) -> str:
        x1, y1 = point(r2, a0)
        x2, y2 = point(r2, a1)
        x3, y3 = point(r1, a1)
        x4, y4 = point(r1, a0)
        return (f"M{x1:.1f},{y1:.1f} A{r2},{r2} 0 0 1 {x2:.1f},{y2:.1f} "
                f"L{x3:.1f},{y3:.1f} A{r1},{r1} 0 0 0 {x4:.1f},{y4:.1f} Z")

    svg = Svg(width, height, "fan", args.lang)
    for g in range(2, generations + 1):
        slots = 2 ** (g - 1)
        r1, r2 = r0 + (g - 2) * ring, r0 + (g - 1) * ring
        for i in range(slots):
            n = slots + i
            a0 = 180 - i * 180 / slots
            a1 = a0 - 180 / slots
            if n not in nodes:
                if slots <= 32:
                    svg.add(f'<path d="{sector(r1, r2, a0, a1)}" fill="#f6f3f0" stroke="#d5cfca" stroke-width=".8"/>')
                continue
            pid, strength = nodes[n]
            stroke, fill = STYLE[strength]
            person = family.people[pid]
            parts = [f'<path d="{sector(r1, r2, a0, a1)}" fill="{fill}" stroke="{stroke}" stroke-width="1"{dash(strength)}/>']
            am, rm = (a0 + a1) / 2, (r1 + r2) / 2
            span = math.radians(abs(a0 - a1)) * rm
            if g <= 3:
                rotation, width_chars, size = 90 - am, (18 if g == 2 else 14), 12
            else:
                rotation, width_chars = (-am if am <= 90 else 180 - am), 13
                size = 10.5 if span > 30 else 9
            lines = wrap_lines(person.label, width_chars, 2) + ([clip(person.years, width_chars + 4)] if person.years else [])
            note = edge_note(family, pid, nodes[n // 2][0])
            parts.append(f'<title>{esc(person.label)}; {esc(person.years)}; {esc(note)}</title>')
            lines.append(clip(note, width_chars + 4))
            x, y = point(rm, am)
            parts.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({rotation:.1f})">')
            for j, line in enumerate(lines):
                dy = (j - (len(lines) - 1) / 2) * (size + 2)
                is_years = bool(person.years) and j == len(lines) - 1
                parts.append(f'<text y="{dy + size / 3:.1f}" font-size="{size}" '
                             f'font-weight="{400 if is_years else 600}" text-anchor="middle" '
                             f'fill="{"#625d5a" if is_years else "#242323"}">{esc(line)}</text>')
            parts.append("</g>")
            svg.add(link("".join(parts), pid, args.href_template))
    x1, y1 = point(r0, 180)
    x2, y2 = point(r0, 0)
    svg.add(f'<path d="M{x1:.1f},{y1:.1f} A{r0},{r0} 0 0 1 {x2:.1f},{y2:.1f} Z" fill="#ffffff" '
            f'stroke="#242323" stroke-width="1.6"/>')
    root = family.people[nodes[1][0]]
    for j, line in enumerate(wrap_lines(root.label, 14, 3)):
        svg.add(f'<text x="{cx:.1f}" y="{cy - 46 + j * 17:.1f}" font-size="14" font-weight="700" '
                f'text-anchor="middle" fill="#242323">{esc(line)}</text>')
    svg.add(f'<text x="{cx - rmax + 10:.1f}" y="{cy + 22:.1f}" font-size="12" fill="#8a8480">'
            f'{esc(LEGEND[args.lang]["paternal"])}</text>')
    svg.add(f'<text x="{cx + rmax - 10:.1f}" y="{cy + 22:.1f}" font-size="12" text-anchor="end" '
            f'fill="#8a8480">{esc(LEGEND[args.lang]["maternal"])}</text>')
    svg.add(legend(cx - legend_width(args.lang) / 2, cy + 60, args.lang))
    return svg.text()


def descendant_tree(family: Family, root: str, generations: int) -> list[tuple[int, str, str]]:
    """Обход потомков в глубину: (уровень, person_id, сила связи с родителем)."""
    rows: list[tuple[int, str, str]] = []
    seen: set[str] = set()

    def walk(pid: str, level: int, strength: str) -> None:
        if pid in seen:
            family.warn("repeat", pid=pid)
            return
        seen.add(pid)
        rows.append((level, pid, strength))
        if level + 1 >= generations:
            return
        for child, child_strength in family.children.get(pid, []):
            walk(child, level + 1, child_strength)

    walk(root, 0, "root")
    return rows


def spouse_note(family: Family, pid: str, lang: str) -> str:
    names = []
    for s, strength in family.spouses.get(pid, []):
        nature = "; ".join(dict.fromkeys(family.spouse_nature.get((pid, s), []) + family.spouse_nature.get((s, pid), [])))
        names.append(f"[{LEGEND[lang][strength]}] {family.people[s].label}" + (f" ({nature})" if nature else ""))
    return ("  ⚭ " + "; ".join(names)) if names else ""


def descendancy(family: Family, root: str, args) -> str:
    rows = descendant_tree(family, root, args.generations)
    indent, row_h, box_h, box_w, left, top = 46, 94, 82, 560, 20, 20
    depth = max(level for level, _, _ in rows)
    width = max(left + depth * indent + box_w + 20, left + legend_width(args.lang))
    height = top + len(rows) * row_h + 50
    svg = Svg(width, height, "descendancy", args.lang)
    last_at: dict[int, float] = {}
    for i, (level, _, strength) in enumerate(rows):
        y = top + i * row_h
        if level > 0:
            px = left + (level - 1) * indent + 14
            svg.add(f'<path d="M{px},{last_at[level - 1] + box_h} V{y + box_h / 2} H{left + level * indent}" '
                    f'fill="none" stroke="#b9b1ab" stroke-width="1.2"{dash(strength)}/>')
        last_at[level] = y
        for deeper in [k for k in last_at if k > level]:
            del last_at[deeper]
    for i, (level, pid, strength) in enumerate(rows):
        person = family.people[pid]
        stroke, fill = STYLE[strength]
        x, y = left + level * indent, top + i * row_h
        note = spouse_note(family, pid, args.lang)
        parts = [(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="3" fill="{fill}" stroke="{stroke}" '
                  f'stroke-width="{2 if strength == "root" else 1.1}"{dash(strength)}/>'),
                 f'<rect x="{x}" y="{y}" width="4" height="{box_h}" fill="{stroke}"/>',
                 f'<text x="{x + 12}" y="{y + 15}" font-size="12.5" font-weight="600" fill="#242323">{esc(clip(person.label, 65))}</text>']
        if person.years:
            parts.append(f'<text x="{x + 12}" y="{y + 30}" font-size="11" fill="#625d5a"><title>{esc(person.years)}</title>{esc(clip(person.years, 80))}</text>')
        if level:
            parent = next(rows[k][1] for k in range(i - 1, -1, -1) if rows[k][0] == level - 1)
            parts.append(f'<text x="{x + 12}" y="{y + 47}" font-size="10" fill="#625d5a">{esc(clip(edge_note(family, parent, pid), 90))}</text>')
        if note:
            parts.append(f'<text x="{x + 12}" y="{y + 65}" font-size="10" fill="#812f34"><title>{esc(note)}</title>{esc(clip(note, 90))}</text>')
        svg.add(link(f'<g>{"".join(parts)}</g>', pid, args.href_template))
    svg.add(legend(left, height - 22, args.lang))
    return svg.text()


def hourglass(family: Family, focus: str, args) -> str:
    """Предки фокуса — портретной родословной вверх, его потомки — деревом вниз."""
    bw, bh, col, row = 150, 84, 162, 112
    up = ancestor_slots(family, focus, args.generations)
    up_pos = leaf_positions(up, col)
    up_gens = max(n.bit_length() for n in up)

    down = descendant_tree(family, focus, args.generations)
    parent_of: dict[int, int] = {}
    stack: list[int] = []
    for i, (level, _, _) in enumerate(down):
        del stack[level:]
        if level:
            parent_of[i] = stack[-1]
        stack.append(i)
    kids: dict[int, list[int]] = {}
    for i, p in parent_of.items():
        kids.setdefault(p, []).append(i)
    down_pos: dict[int, float] = {}
    counter = [0]

    def place(i: int) -> None:
        for k in kids.get(i, []):
            place(k)
        if kids.get(i):
            down_pos[i] = sum(down_pos[k] for k in kids[i]) / len(kids[i])
        else:
            down_pos[i] = counter[0] * col
            counter[0] += 1

    place(0)
    shift_up = max(0.0, down_pos[0] - up_pos[1])
    shift_down = max(0.0, up_pos[1] - down_pos[0])
    xs_up = {n: x + shift_up + 110 for n, x in up_pos.items()}
    xs_down = {i: x + shift_down + 110 for i, x in down_pos.items()}
    down_levels = max(level for level, _, _ in down)
    width = max(max(list(xs_up.values()) + list(xs_down.values())) + bw + 20, 110 + legend_width(args.lang))
    height = (up_gens + down_levels) * row + 70

    def y_up(n: int) -> float:
        return 20 + (up_gens - n.bit_length()) * row

    def y_down(level: int) -> float:
        return 20 + (up_gens - 1 + level) * row

    svg = Svg(width, height, "hourglass", args.lang)
    for n, (_, strength) in up.items():
        if n == 1:
            continue
        c = n // 2
        x1, y1 = xs_up[c] + bw / 2, y_up(c)
        x2, y2 = xs_up[n] + bw / 2, y_up(n) + bh
        ym = (y1 + y2) / 2
        svg.add(f'<path d="M{x1:.1f},{y1:.1f} V{ym:.1f} H{x2:.1f} V{y2:.1f}" fill="none" stroke="#b9b1ab" '
                f'stroke-width="1.2"{dash(strength)}/>')
    for i, p in parent_of.items():
        level, _, strength = down[i]
        x1, y1 = xs_down[p] + bw / 2, y_down(down[p][0]) + bh
        x2, y2 = xs_down[i] + bw / 2, y_down(level)
        ym = (y1 + y2) / 2
        svg.add(f'<path d="M{x1:.1f},{y1:.1f} V{ym:.1f} H{x2:.1f} V{y2:.1f}" fill="none" stroke="#b9b1ab" '
                f'stroke-width="1.2"{dash(strength)}/>')
    for n, (pid, strength) in up.items():
        if n != 1:
            svg.add(person_box(family.people[pid], strength, xs_up[n], y_up(n), bw, bh, None, 18, 2, 11.5,
                               args.href_template, edge_note(family, pid, up[n // 2][0])))
    for i, (level, pid, strength) in enumerate(down):
        x, y = xs_down[i], y_down(level)
        if i == 0:
            svg.add(f'<rect x="{x - 6:.1f}" y="{y - 6:.1f}" width="{bw + 12}" height="{bh + 12}" rx="6" '
                    f'fill="none" stroke="#812f34" stroke-width="2"/>')
        note = edge_note(family, down[parent_of[i]][1], pid) if i in parent_of else ""
        svg.add(person_box(family.people[pid], strength, x, y, bw, bh, None, 18, 2, 11.5, args.href_template, note))
    if up_gens > 1:
        svg.add(f'<text x="10" y="{y_up(2) + bh / 2:.1f}" font-size="11" fill="#8a8480" letter-spacing=".08em">'
                f'{esc(LEGEND[args.lang]["ancestors"])}</text>')
    if down_levels:
        svg.add(f'<text x="10" y="{y_down(1) + bh / 2:.1f}" font-size="11" fill="#8a8480" '
                f'letter-spacing=".08em">{esc(LEGEND[args.lang]["descendants"])}</text>')
    svg.add(legend(110, height - 22, args.lang))
    return svg.text()


def with_notes(svg: str, warnings: list[str], lang: str) -> str:
    """Keep qualifications visible in each standalone SVG, not only on stderr."""
    match = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    width, height = map(int, match.groups())
    message = LEGEND[lang]["neutral"]
    lines = [line for note in [message, *warnings] for line in wrap(note, max(30, width // 7 - 4))]
    new_height = height + 20 + 16 * len(lines)
    svg = svg[:match.start()] + f'viewBox="0 0 {width} {new_height}"' + svg[match.end():]
    notes = [f'<text x="10" y="{height + 16 * (i + 1)}" font-size="11" fill="#625d5a">{esc(line)}</text>'
             for i, line in enumerate(lines)]
    return svg.replace("</svg>", "\n".join(notes) + "\n</svg>")


# ------------------------------------------------------------------ CLI
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case-dir", required=True, type=Path, help="Директория дела")
    parser.add_argument("--root", required=True, help="person_id выбранного человека")
    parser.add_argument("--charts", default="all",
                        help=f"Через запятую: {', '.join(CHARTS)} или all (по умолчанию)")
    parser.add_argument("--generations", type=int, default=7, help="Сколько поколений рисовать (по умолчанию 7)")
    parser.add_argument("--focus", help="person_id центра «песочных часов» (по умолчанию --root)")
    parser.add_argument("--descendancy-root", help="person_id предка для схемы потомков (по умолчанию --root)")
    parser.add_argument("--href-template", help="Ссылка с карточки, например '#{person_id}'")
    parser.add_argument("--lang", choices=sorted(LEGEND), default="ru", help="Язык подписей (ru по умолчанию)")
    parser.add_argument("--out", type=Path, help="Куда писать SVG (по умолчанию <дело>/charts)")
    parser.add_argument("--overwrite", action="store_true", help="Явно заменить существующие SVG в выбранной папке")
    args = parser.parse_args(argv)
    if not 2 <= args.generations <= MAX_GENERATIONS:
        parser.error(f"--generations должно быть от 2 до {MAX_GENERATIONS}")
    if args.href_template:
        try:
            sample = args.href_template.replace("{person_id}", "P-0001")
            if "{" in sample or "}" in sample:
                raise ValueError("неизвестная подстановка")
            link("", "P-0001", args.href_template)
        except ValueError:
            parser.error("--href-template: только {person_id}, относительный путь/якорь или http(s)")
    wanted = CHARTS if args.charts == "all" else tuple(c.strip() for c in args.charts.split(",") if c.strip())
    if not wanted:
        parser.error("--charts: не выбрано ни одной схемы")
    unknown = [c for c in wanted if c not in CHARTS]
    if unknown:
        parser.error(f"неизвестные схемы: {', '.join(unknown)}")
    args.charts = wanted
    return args


def build(args: argparse.Namespace) -> tuple[dict[str, str], list[str]]:
    args.case_dir = outside_skill(args.case_dir)
    family, _ = load_family(args.case_dir, args.lang)
    for pid in filter(None, (args.root, args.focus, args.descendancy_root)):
        if pid not in family.people:
            raise SystemExit(f"{pid}: нет в person-register.csv")
    if not family.parents:
        family.warn("empty")
    else:
        chosen = [args.root] if {"pedigree-landscape", "pedigree-portrait", "fan"} & set(args.charts) else []
        chosen += [args.focus or args.root] if "hourglass" in args.charts else []
        chosen += [args.descendancy_root or args.root] if "descendancy" in args.charts else []
        for pid in dict.fromkeys(chosen):
            if pid not in family.parents and pid not in family.children:
                family.warn("isolated", pid=pid)
    nodes = ancestor_slots(family, args.root, args.generations) if set(args.charts) & {"pedigree-landscape", "pedigree-portrait", "fan"} else {}
    out: dict[str, str] = {}
    for chart in args.charts:
        if chart == "pedigree-landscape":
            out[chart] = pedigree_landscape(family, nodes, args)
        elif chart == "pedigree-portrait":
            out[chart] = pedigree_portrait(family, nodes, args)
        elif chart == "fan":
            out[chart] = fan(family, nodes, args)
        elif chart == "hourglass":
            out[chart] = hourglass(family, args.focus or args.root, args)
        elif chart == "descendancy":
            out[chart] = descendancy(family, args.descendancy_root or args.root, args)
    warnings = list(dict.fromkeys(family.warnings))
    return {name: with_notes(svg, warnings, args.lang) for name, svg in out.items()}, warnings + family.notices


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    requested_case = Path(args.case_dir).expanduser().absolute()
    try:
        charts, warnings = build(args)
        requested = args.out or args.case_dir / "charts"
        outside_skill(requested)
        with checked_directory(requested, case_roots=(requested_case, args.case_dir), create=True) as (out_dir, descriptor):
            paths = {name: out_dir / f"{name}.svg" for name in charts}
            for path in paths.values():
                outside_skill(path)
                check_private_output(path.name if descriptor is not None else path,
                                     dir_fd=descriptor, overwrite=args.overwrite)
            for name, path in paths.items():
                private_bytes(path.name if descriptor is not None else path, charts[name].encode("utf-8"),
                              dir_fd=descriptor, overwrite=args.overwrite)
                print(path)
    except (SourceError, OSError, ValueError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    for warning in warnings:
        print(f"предупреждение: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    raise SystemExit(main())
