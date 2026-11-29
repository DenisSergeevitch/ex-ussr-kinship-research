#!/usr/bin/env python3
"""Рисует стандартные схемы родства в SVG по реестрам дела.

Схемы: родословная схема предков в альбомной и портретной ориентации
(pedigree chart, нумерация Ахнентафеля: отец = 2n, мать = 2n + 1), веерная
схема (fan chart), «песочные часы» (hourglass chart) и схема потомков
(descendancy chart, список с отступами). Люди берутся из
`person-register.csv`, связи `parent-of` и `spouse-of` — из
`relationship-register.csv`.

Цвет и линия показывают силу связи с ребёнком: corroborated и
strongly-corroborated, single-source, hypothesis/unresolved (пунктир).
Связи `contradicted` не рисуются. Для лиц с `living_status`, не
начинающимся с `deceased`, годы жизни не выводятся.

В реестре нет пола, а Ахнентафелю он нужен: пол угадывается по русскому
отчеству в `preferred_label` (…вич / …вна, …оглы / …кызы) и уточняется
ключами --male и --female. Если пары родителей не удалось упорядочить,
скрипт предупреждает и ставит их в порядке `person_id`. Даты берутся из
свободного текста реестра: первая дата вместе с уточнением («до», «около»)
и альтернативой через «или» / «/» («1980 или 1984» → «1980/1984»); при
`--lang ru` даты вида 1940-04-16 выводятся как 16.04.1940.

Схемы пишутся файлами `<имя>.svg` в --out (по умолчанию `<дело>/charts`);
их можно встроить в report.html как <img> или вставить SVG целиком.
"""

from __future__ import annotations

import argparse
import html
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

if __package__:
    from .audit_evidence import read_csv
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` omits the script folder.
    from audit_evidence import read_csv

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
    "ru": {"corroborated": "подтверждено", "single-source": "один источник", "hypothesis": "гипотеза",
           "generation": "ПОКОЛЕНИЕ", "ancestors": "ПРЕДКИ ↑", "descendants": "ПОТОМКИ ↓",
           "paternal": "← линия отца", "maternal": "линия матери →"},
    "en": {"corroborated": "corroborated", "single-source": "single source", "hypothesis": "hypothesis",
           "generation": "GENERATION", "ancestors": "ANCESTORS ↑", "descendants": "DESCENDANTS ↓",
           "paternal": "← father's line", "maternal": "mother's line →"},
}
FONT = "system-ui,-apple-system,'Segoe UI','Noto Sans',Arial,sans-serif"


@dataclass
class Person:
    pid: str
    label: str
    years: str
    sex: str = ""  # "m", "f" or ""


@dataclass
class Family:
    people: dict[str, Person]
    parents: dict[str, list[tuple[str, str]]] = field(default_factory=dict)   # child -> [(parent, strength)]
    children: dict[str, list[tuple[str, str]]] = field(default_factory=dict)  # parent -> [(child, strength)]
    spouses: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


KEEP_IN_PARENS = re.compile(r"^(урож|ур\.|в девичестве|née|nee|geb\.)", re.IGNORECASE)
KEEP_AFTER_COMMA = re.compile(r"^(мл\.|ст\.|младш|старш)", re.IGNORECASE)


def top_level_note(value: str) -> int | None:
    """Позиция запятой вне скобок, за которой идёт пояснение со строчной буквы."""
    depth = 0
    for i, char in enumerate(value):
        depth += (char == "(") - (char == ")")
        if char == "," and depth == 0:
            rest = value[i + 1:].lstrip()
            if rest[:1].islower() and not (KEEP_IN_PARENS.match(rest) or KEEP_AFTER_COMMA.match(rest)):
                return i
    return None


def clean_label(value: str) -> str:
    """Убирает служебные пояснения: «Иван Петров (дед) — кандидат» → «Иван Петров».

    Скобки с девичьей фамилией («(урожд. Петрова)») сохраняются; текст после
    « — » считается пояснением, как в реестрах дела, как и текст после запятой,
    если он начинается со строчной буквы («Анна Ивановна, жена Петра»).
    """
    value = original = re.split(r"\s+[—–]\s+", value, maxsplit=1)[0]
    cut = top_level_note(value)
    if cut is not None:
        value = value[:cut]
    previous = None
    while previous != value:  # вложенные скобки снимаются изнутри наружу
        previous = value
        value = re.sub(r"\s*\(([^()]*)\)",
                       lambda m: m.group(0) if KEEP_IN_PARENS.match(m.group(1).strip()) else "", value)
    return re.sub(r"\s{2,}", " ", value).strip() or original.strip()


FEMALE_ENDINGS = ("вна", "чна", "кызы", "гызы", "qizi", "kyzy")
MALE_ENDINGS = ("ич", "оглы", "улы", "uly", "ogly")


def guess_sex(label: str) -> str:
    """Пол по отчеству. Женские окончания ищутся первыми во всех словах:
    фамилия на «-вич» (Рабинович) одинакова у мужчин и женщин. Мужские —
    со второго слова (метки «Фамилия Имя Отчество»); при порядке «Имя Фамилия»
    без отчества уточняйте --male/--female."""
    words = re.findall(r"[^\W\d_]+", re.sub(r"\([^)]*\)", " ", label).lower())  # без «(урожд. …)»
    if any(w.endswith(FEMALE_ENDINGS) for w in words):
        return "f"
    if any(w.endswith(MALE_ENDINGS) for w in words[1:]):  # отчество не бывает первым словом
        return "m"
    return ""


DATE = re.compile(
    r"(?:\b(?:до|после|около|ок\.|не ранее|не позднее|before|after|about|c\.)\s+)?[~≈]?"
    r"(?<!\d)(?:\d{1,2}\.\d{1,2}\.\d{4}|\d{4}\s*[–-]\s*\d{4}|\d{4}-\d{2}(?:-\d{2})?|\d{4})(?!\d)\??",
    re.IGNORECASE,
)


ALTERNATIVE = re.compile(r"\s*(?:или|or|/)\s*", re.IGNORECASE)


def compact_date(value: str) -> str:
    """Первая дата из свободного текста реестра с уточнением точности:
    «10.01.1919 (по УПК)» → «10.01.1919», «до 1900» → «до 1900».
    Альтернатива сразу после неё сохраняется: «1980 или 1984 (…)» → «1980/1984»."""
    found = []
    pos = 0
    while (match := DATE.search(value, pos)) is not None:
        found.append(re.sub(r"\s*([–-])\s*(?=\d{4})", r"\1", match.group(0)))
        pos = match.end()
        joint = ALTERNATIVE.match(value, pos)
        if not joint or not DATE.match(value, joint.end()):
            break
        pos = joint.end()
    return "/".join(found)


def localize_date(value: str, lang: str) -> str:
    """ISO-даты реестра в привычный вид для русских подписей: 1940-04-16 → 16.04.1940."""
    if lang != "ru":
        return value
    value = re.sub(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", r"\3.\2.\1", value)
    return re.sub(r"(?<![\d.])(\d{4})-(\d{2})(?![\d.])", r"\2.\1", value)


def year_span(row: dict[str, str], lang: str = "ru") -> str:
    if not (row.get("living_status") or "").lower().startswith("deceased"):
        return ""
    birth = localize_date(compact_date(row.get("birth_estimate", "")), lang)
    death = localize_date(compact_date(row.get("death_estimate", "")), lang)
    if birth and death:
        return f"{birth} – {death}"
    if birth:
        return f"р. {birth}"
    return f"† {death}" if death else ""


def birth_key(person: Person, row_birth: str) -> tuple[int, str]:
    match = re.search(r"(1[5-9]\d\d|20\d\d)", row_birth)
    return (int(match.group(1)) if match else 9999, person.pid)


RANK = {"corroborated": 3, "single-source": 2, "hypothesis": 1}


def add_edge(edges: list[tuple[str, str]], pid: str, strength: str) -> None:
    """Повторная строка той же связи не дублирует человека; остаётся более сильный статус."""
    for i, (other, other_strength) in enumerate(edges):
        if other == pid:
            if RANK[strength] > RANK[other_strength]:
                edges[i] = (pid, strength)
            return
    edges.append((pid, strength))


def load_family(case_dir: Path, male: set[str], female: set[str],
                lang: str = "ru") -> tuple[Family, dict[str, str]]:
    people_rows, errors = read_csv(case_dir / "person-register.csv", {"person_id", "preferred_label"})
    rel_rows, rel_errors = read_csv(case_dir / "relationship-register.csv",
                                    {"person_a_id", "relationship_type", "person_b_id", "status"})
    errors += rel_errors
    if errors:
        raise SystemExit("\n".join(errors))
    people, births = {}, {}
    for row in people_rows:
        pid = row["person_id"]
        label = clean_label(row["preferred_label"])
        sex = "m" if pid in male else "f" if pid in female else guess_sex(label)
        people[pid] = Person(pid, label, year_span(row, lang), sex)
        births[pid] = row.get("birth_estimate", "")
    family = Family(people)
    for row in rel_rows:
        a, b, kind, status = row["person_a_id"], row["person_b_id"], row["relationship_type"], row["status"]
        if status in EXCLUDED or a not in people or b not in people:
            continue
        strength = STRENGTH.get(status, "hypothesis")
        if kind == "parent-of":
            add_edge(family.parents.setdefault(b, []), a, strength)
            add_edge(family.children.setdefault(a, []), b, strength)
        elif kind in ("spouse-of", "spouse"):
            family.spouses.setdefault(a, []).append(b)
            family.spouses.setdefault(b, []).append(a)
    for kids in family.children.values():
        kids.sort(key=lambda item: birth_key(people[item[0]], births[item[0]]))
    return family, births


def ahnentafel(family: Family, root: str, generations: int) -> dict[int, tuple[str, str]]:
    """Номер Ахнентафеля -> (person_id, сила связи с ребёнком). Корень — 1."""
    result = {1: (root, "root")}
    queue = [1]
    while queue:
        n = queue.pop(0)
        if n.bit_length() >= generations:
            continue
        pid = result[n][0]
        parents = family.parents.get(pid, [])[:2]
        if len(family.parents.get(pid, [])) > 2:
            family.warnings.append(f"{pid}: больше двух родителей parent-of; взяты первые два")
        ordered = order_parents(family, pid, parents)
        for slot, item in zip((2 * n, 2 * n + 1), ordered):
            if item is not None:
                result[slot] = item
                queue.append(slot)
    return result


def order_parents(family: Family, child: str, parents: list[tuple[str, str]]) -> list[tuple[str, str] | None]:
    if not parents:
        return []
    sexes = [family.people[p].sex for p, _ in parents]
    if len(parents) == 1:
        if sexes[0] == "f":
            return [None, parents[0]]
        if sexes[0] == "":
            family.warnings.append(f"{child}: пол единственного родителя {parents[0][0]} не определён; "
                                   "показан на месте отца (--male/--female)")
        return [parents[0], None]
    if sexes[0] == sexes[1] != "":
        family.warnings.append(f"{child}: у обоих родителей {parents[0][0]}, {parents[1][0]} определён один пол; "
                               "проверьте --male/--female")
    if sexes[0] == "f" or sexes[1] == "m":
        return [parents[1], parents[0]]
    if sexes[0] == "m" or sexes[1] == "f":
        return [parents[0], parents[1]]
    pair = sorted(parents)
    family.warnings.append(f"{child}: пол родителей {pair[0][0]}, {pair[1][0]} не определён; "
                           "порядок по person_id (--male/--female)")
    return pair


# ------------------------------------------------------------------ drawing helpers
def esc(value: str) -> str:
    return html.escape(value, quote=True)


def clip(text: str, width: int) -> str:
    return text if len(text) <= width else text[: max(1, width - 1)] + "…"


def wrap_lines(text: str, width: int, max_lines: int) -> list[str]:
    """Перенос в max_lines строк; если не помещается, последняя строка кончается «…»."""
    lines = wrap(text, width)
    if len(lines) <= max_lines:
        return lines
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
    def __init__(self, width: float, height: float, title: str):
        self.parts = [(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
                       f'role="img" style="width:100%;height:auto;font-family:{FONT}"><title>{esc(title)}</title>')]

    def add(self, fragment: str) -> None:
        self.parts.append(fragment)

    def text(self) -> str:
        return "\n".join(self.parts + ["</svg>"])


def link(fragment: str, pid: str, href_template: str | None) -> str:
    if not href_template:
        return fragment
    return f'<a href="{esc(href_template.format(person_id=pid))}">{fragment}</a>'


def person_box(person: Person, strength: str, x: float, y: float, w: float, h: float,
               number: int | None, width_chars: int, max_lines: int, size: float,
               href_template: str | None) -> str:
    stroke, fill = STYLE[strength]
    parts = [(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="{fill}" '
              f'stroke="{stroke}" stroke-width="{2 if strength == "root" else 1.2}"/>'),
             f'<rect x="{x:.1f}" y="{y:.1f}" width="4" height="{h:.1f}" fill="{stroke}"/>']
    baseline = y + size + 4
    for line in wrap_lines(person.label, width_chars, max_lines):
        parts.append(f'<text x="{x + 10:.1f}" y="{baseline:.1f}" font-size="{size}" font-weight="600" '
                     f'fill="#242323">{esc(line)}</text>')
        baseline += size + 2
    if person.years:
        parts.append(f'<text x="{x + 10:.1f}" y="{baseline + 1:.1f}" font-size="{size - 1.5}" '
                     f'fill="#625d5a">{esc(clip(person.years, int(width_chars * 1.35)))}</text>')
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
        parts.append(f'<rect x="{cursor:.1f}" y="{y:.1f}" width="14" height="14" rx="2" fill="{fill}" stroke="{stroke}"/>'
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
    bw, bh, col, row, top = 168, 50, 192, 62, 40
    pos = leaf_positions(nodes, row)
    generations = max(n.bit_length() for n in nodes)
    width = max((generations - 1) * col + bw + 20, 10 + legend_width(args.lang))
    height = max(pos.values()) + row + top + 40
    svg = Svg(width, height, "Pedigree chart (landscape)")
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
                           bw, bh, n, 19, 2, 12, args.href_template))
    svg.add(legend(10, height - 22, args.lang))
    return svg.text()


def pedigree_portrait(family: Family, nodes: dict[int, tuple[str, str]], args) -> str:
    bw, bh, col, row, left = 132, 66, 142, 96, 20
    pos = leaf_positions(nodes, col)
    generations = max(n.bit_length() for n in nodes)
    width = max(max(pos.values()) + col + 2 * left, left + legend_width(args.lang))
    height = generations * row + 70

    def y_of(n: int) -> float:
        return 20 + (generations - n.bit_length()) * row

    svg = Svg(width, height, "Pedigree chart (portrait)")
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
        svg.add(person_box(family.people[pid], strength, left + pos[n], y_of(n), bw, bh, n, 15, 3, 11,
                           args.href_template))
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

    svg = Svg(width, height, "Fan chart")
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
            parts = [f'<path d="{sector(r1, r2, a0, a1)}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>']
            am, rm = (a0 + a1) / 2, (r1 + r2) / 2
            span = math.radians(abs(a0 - a1)) * rm
            if g <= 3:
                rotation, width_chars, size = 90 - am, (18 if g == 2 else 14), 12
            else:
                rotation, width_chars = (-am if am <= 90 else 180 - am), 13
                size = 10.5 if span > 30 else 9
            lines = wrap_lines(person.label, width_chars, 3) + ([person.years] if person.years else [])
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
            family.warnings.append(f"{pid}: повторно встречен среди потомков; показан один раз")
            return
        seen.add(pid)
        rows.append((level, pid, strength))
        if level + 1 >= generations:
            return
        for child, child_strength in family.children.get(pid, []):
            walk(child, level + 1, child_strength)

    walk(root, 0, "root")
    return rows


def spouse_note(family: Family, pid: str) -> str:
    names = [family.people[s].label for s in family.spouses.get(pid, [])]
    return ("  ⚭ " + "; ".join(names)) if names else ""


def descendancy(family: Family, root: str, args) -> str:
    rows = descendant_tree(family, root, args.generations)
    indent, row_h, box_h, box_w, left, top = 46, 44, 36, 560, 20, 20
    depth = max(level for level, _, _ in rows)
    width = max(left + depth * indent + box_w + 20, left + legend_width(args.lang))
    height = top + len(rows) * row_h + 50
    svg = Svg(width, height, "Descendancy chart")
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
        note = spouse_note(family, pid)
        parts = [(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="3" fill="{fill}" stroke="{stroke}" '
                  f'stroke-width="{2 if strength == "root" else 1.1}"/>'),
                 f'<rect x="{x}" y="{y}" width="4" height="{box_h}" fill="{stroke}"/>',
                 f'<text x="{x + 12}" y="{y + 15}" font-size="12.5" font-weight="600" fill="#242323">{esc(person.label)}'
                 + (f'<tspan font-weight="400" fill="#812f34">{esc(note)}</tspan>' if note else "") + "</text>"]
        if person.years:
            parts.append(f'<text x="{x + 12}" y="{y + 30}" font-size="11" fill="#625d5a">{esc(person.years)}</text>')
        svg.add(link(f'<g>{"".join(parts)}</g>', pid, args.href_template))
    svg.add(legend(left, height - 22, args.lang))
    return svg.text()


def hourglass(family: Family, focus: str, args) -> str:
    """Предки фокуса — портретной родословной вверх, его потомки — деревом вниз."""
    bw, bh, col, row = 150, 56, 162, 84
    up = ahnentafel(family, focus, args.generations)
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

    svg = Svg(width, height, "Hourglass chart")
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
                               args.href_template))
    for i, (level, pid, strength) in enumerate(down):
        x, y = xs_down[i], y_down(level)
        if i == 0:
            svg.add(f'<rect x="{x - 6:.1f}" y="{y - 6:.1f}" width="{bw + 12}" height="{bh + 12}" rx="6" '
                    f'fill="none" stroke="#812f34" stroke-width="2"/>')
        svg.add(person_box(family.people[pid], strength, x, y, bw, bh, None, 18, 2, 11.5, args.href_template))
    if up_gens > 1:
        svg.add(f'<text x="10" y="{y_up(2) + bh / 2:.1f}" font-size="11" fill="#8a8480" letter-spacing=".08em">'
                f'{esc(LEGEND[args.lang]["ancestors"])}</text>')
    if down_levels:
        svg.add(f'<text x="10" y="{y_down(1) + bh / 2:.1f}" font-size="11" fill="#8a8480" '
                f'letter-spacing=".08em">{esc(LEGEND[args.lang]["descendants"])}</text>')
    svg.add(legend(110, height - 22, args.lang))
    return svg.text()


# ------------------------------------------------------------------ CLI
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case-dir", required=True, type=Path, help="Директория дела")
    parser.add_argument("--root", required=True, help="person_id корня: для схем предков — № 1")
    parser.add_argument("--charts", default="all",
                        help=f"Через запятую: {', '.join(CHARTS)} или all (по умолчанию)")
    parser.add_argument("--generations", type=int, default=7, help="Сколько поколений рисовать (по умолчанию 7)")
    parser.add_argument("--focus", help="person_id центра «песочных часов» (по умолчанию --root)")
    parser.add_argument("--descendancy-root", help="person_id предка для схемы потомков (по умолчанию --root)")
    parser.add_argument("--male", default="", help="person_id мужчин через запятую, если отчество не помогает")
    parser.add_argument("--female", default="", help="person_id женщин через запятую")
    parser.add_argument("--href-template", help="Ссылка с карточки, например '#{person_id}'")
    parser.add_argument("--lang", choices=sorted(LEGEND), default="ru", help="Язык подписей (ru по умолчанию)")
    parser.add_argument("--out", type=Path, help="Куда писать SVG (по умолчанию <дело>/charts)")
    args = parser.parse_args(argv)
    if not 2 <= args.generations <= MAX_GENERATIONS:
        parser.error(f"--generations должно быть от 2 до {MAX_GENERATIONS}")
    if args.href_template:
        try:
            args.href_template.format(person_id="P-0001")
        except (KeyError, IndexError, ValueError, AttributeError):
            parser.error("--href-template может содержать только подстановку {person_id}")
    wanted = CHARTS if args.charts == "all" else tuple(c.strip() for c in args.charts.split(",") if c.strip())
    if not wanted:
        parser.error("--charts: не выбрано ни одной схемы")
    unknown = [c for c in wanted if c not in CHARTS]
    if unknown:
        parser.error(f"неизвестные схемы: {', '.join(unknown)}")
    args.charts = wanted
    return args


def id_set(value: str) -> set[str]:
    return {v.strip() for v in value.split(",") if v.strip()}


def build(args: argparse.Namespace) -> tuple[dict[str, str], list[str]]:
    family, _ = load_family(args.case_dir, id_set(args.male), id_set(args.female), args.lang)
    for pid in filter(None, (args.root, args.focus, args.descendancy_root)):
        if pid not in family.people:
            raise SystemExit(f"{pid}: нет в person-register.csv")
    if not family.parents:
        family.warnings.append("в relationship-register.csv нет ни одной рисуемой связи parent-of: "
                               "схемы покажут только корень; заполните реестр связей")
    else:
        chosen = [args.root] if {"pedigree-landscape", "pedigree-portrait", "fan"} & set(args.charts) else []
        chosen += [args.focus or args.root] if "hourglass" in args.charts else []
        chosen += [args.descendancy_root or args.root] if "descendancy" in args.charts else []
        for pid in dict.fromkeys(chosen):
            if pid not in family.parents and pid not in family.children:
                family.warnings.append(f"{pid}: нет связей parent-of в relationship-register.csv; "
                                       "на схемах будет один человек")
    nodes = ahnentafel(family, args.root, args.generations)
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
    return out, list(dict.fromkeys(family.warnings))


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    charts, warnings = build(args)
    out_dir = args.out or args.case_dir / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, svg in charts.items():
        path = out_dir / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(path)
    for warning in warnings:
        print(f"предупреждение: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    raise SystemExit(main())
