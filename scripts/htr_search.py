#!/usr/bin/env python3
"""Нечёткий поиск имён по машинному распознаванию серии сканов.

Читает построчный результат распознавания рукописи или печати (PAGE XML,
ALTO, JSON или TXT по одному файлу на страницу) и ранжирует страницы по числу
найденных поисковых терминов. Каждый термин может иметь варианты через «|»:
`--term "Сидорчук|Сидорчик" --term "Марфа|Марѳа"`. Сравнение терпит ошибки
распознавания: учитываются дореформенные буквы, украинские формы, латинские
двойники кириллицы, перенос слова на следующую строку и окончания
прилагательных фамилий. Термин латиницей («Wiese», «Wiśniewski») сравнивается
с латинским видом строки (без диакритики), термин кириллицей — с кириллическим;
чтобы найти обе записи, дайте оба написания: `--term "Визе|Wiese"`.

Результат — список страниц для проверки по изображению, а не чтение записи.
Отсутствие совпадений не доказывает отсутствия записи: машинное
распознавание пропускает часть слов, особенно редкие фамилии.
Скрипт использует только стандартную библиотеку Python.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

SUFFIXES = {".xml", ".json", ".txt"}
# U+00AD is the soft hyphen that OCR often writes at a line end; ⸗ is the Fraktur double hyphen.
HYPHENS = ("-", "‐", "—", "–", "¬", "=", "⸗", "\u00ad")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
LATIN_HOMOGLYPHS = str.maketrans({
    "a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х", "y": "у",
    "k": "к", "m": "м", "t": "т", "h": "н", "b": "в", "i": "и", "u": "и", "n": "п",
})
FOLD = (("ѣ", "е"), ("і", "и"), ("ї", "и"), ("є", "е"), ("ѳ", "ф"), ("ё", "е"),
        ("й", "и"), ("ґ", "г"), ("ы", "и"), ("ъ", ""), ("ь", ""))
ADJ_ENDING = re.compile(r"(ск|цк)(ии|ая|ого|аго|ои|ою|ую|ие|их|ими|ому|ее|еи|а|и|е|о)$")
LATIN_FOLD = (("ł", "l"), ("ß", "ss"), ("æ", "ae"), ("ø", "o"), ("œ", "oe"))
LATIN_ADJ_ENDING = re.compile(r"(sk|ck|dzk)(iego|iej|iemu|ich|imi|im|ie|i|a|y|o)$")


def normalize(text: str) -> str:
    """Сводит написание к сравнимому виду: строчные, без ъ/ь, ѣ→е, і→и и т. п."""
    text = unicodedata.normalize("NFKC", text).lower().translate(LATIN_HOMOGLYPHS)
    for old, new in FOLD:
        text = text.replace(old, new)
    return re.sub(r"[^а-я]", "", text)


def normalize_latin(text: str) -> str:
    """Латинский вид для сравнения: строчные, без диакритики (ś→s, ü→u), ł→l, ß→ss."""
    text = unicodedata.normalize("NFKC", text).lower()
    for old, new in LATIN_FOLD:
        text = text.replace(old, new)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    # Keep other letters as boundaries: Wie Москва se must not become Wiese.
    # Non-decomposable Latin letters likewise remain distinct instead of disappearing.
    return "".join(c for c in text if c.isalpha())


def is_latin_term(text: str) -> bool:
    """Термин записан латиницей: латинских букв больше, чем кириллических.

    Смешанное кириллическое чтение только с известными латинскими двойниками
    сохраняет кириллический путь. Чисто латинский термин, например Wiese,
    использует латинский путь; совместимые формы Unicode учитываются до подсчёта.
    """
    text = unicodedata.normalize("NFKC", text).lower()
    latin_letters = []
    latin = cyrillic = 0
    for c in text:
        if c.isalpha():
            name = unicodedata.name(c, "")
            if name.startswith("LATIN"):
                latin += 1
                latin_letters.append(c)
            elif name.startswith("CYRILLIC"):
                cyrillic += 1
    if cyrillic and all(ord(c) in LATIN_HOMOGLYPHS for c in latin_letters):
        return False
    return latin > cyrillic


def stem(normalized: str) -> str:
    """Отбрасывает окончание прилагательной фамилии или одну конечную гласную."""
    stemmed = ADJ_ENDING.sub(r"\1", normalized)
    if stemmed == normalized and len(normalized) >= 6:
        stemmed = re.sub(r"[аеиоуя]$", "", normalized)
    return stemmed


def stem_latin(normalized: str) -> str:
    """Отбрасывает польское окончание прилагательной фамилии (-ski/-ska/-skiego…)."""
    return LATIN_ADJ_ENDING.sub(r"\1", normalized)


def default_edits(pattern: str) -> int:
    """Допуск правок: четырёхбуквенная основа — точно, длиннее — примерно 1 на 4 буквы."""
    return 0 if len(pattern) <= 4 else len(pattern) // 4


def substring_distance(pattern: str, text: str) -> int:
    """Наименьшее редакционное расстояние от pattern до любого фрагмента text."""
    if not pattern:
        return 0
    previous = [0] * (len(text) + 1)
    for i, pc in enumerate(pattern, 1):
        current = [i] + [0] * len(text)
        for j, tc in enumerate(text, 1):
            current[j] = min(previous[j - 1] + (pc != tc), previous[j] + 1, current[j - 1] + 1)
        previous = current
    return min(previous)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class NoDoctypeTreeBuilder(ET.TreeBuilder):
    def doctype(self, name, public_id, system_id):
        raise ET.ParseError("DOCTYPE/ENTITY в XML не поддерживаются")


def read_lines(path: Path, json_fields: list[str], *,
               conflicts: dict[str, list[str]] | None = None) -> list[list[str]]:
    """Возвращает строки страницы; у строки может быть несколько вариантов чтения."""
    suffix = path.suffix.lower()
    if suffix == ".txt":
        page, _, remainder = path.read_text(encoding="utf-8-sig").partition("\f")
        if "\f" in remainder or remainder.strip():
            raise ValueError("TXT-файл должен описывать ровно одну страницу")
        return [[line] for line in page.splitlines() if line.strip()]
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            if "lines" not in data:
                raise ValueError("JSON-страница должна содержать массив lines")
            data = data["lines"]
        if not isinstance(data, list):
            raise ValueError("JSON-строки должны быть массивом")
        lines = []
        # Escaped unpaired surrogates in JSON cannot be emitted as UTF-8 text.
        for item in data:
            if isinstance(item, str):
                item.encode("utf-8")
                variants = [item] if item.strip() else []
            elif isinstance(item, dict):
                if not any(key in item for key in json_fields):
                    raise ValueError("в JSON-строке нет указанных текстовых полей")
                variants = []
                for key in dict.fromkeys(json_fields):
                    value = item.get(key)
                    if value is None:
                        continue
                    if not isinstance(value, str):
                        raise ValueError(f"поле JSON-строки {key!r} должно быть текстом")
                    value.encode("utf-8")
                    if value.strip():
                        variants.append(value)
            else:
                raise ValueError("JSON-строка должна быть текстом или объектом")
            if variants:
                lines.append(variants)
        return lines
    if suffix != ".xml":
        raise ValueError("поддерживаются только .xml, .json и .txt")
    parser = ET.XMLParser(target=NoDoctypeTreeBuilder())
    root = ET.fromstring(path.read_bytes(), parser=parser)
    if _local(root.tag) not in {"PcGts", "alto"}:
        raise ValueError("ожидается PAGE XML или ALTO")
    pages = [element for element in root.iter() if _local(element.tag) == "Page"]
    if len(pages) != 1:
        raise ValueError("XML-файл должен описывать ровно одну страницу")
    if conflicts is not None:
        # PAGE and ALTO can contradict the local pairing. Never follow XML paths.
        names = [pages[0].get("imageFilename", "")]
        for parent in root.iter():
            if _local(parent.tag) == "sourceImageInformation":
                names.extend(child.text or "" for child in parent if _local(child.tag) == "fileName")
        basenames = {name.strip().replace("\\", "/").rsplit("/", 1)[-1] for name in names}
        different = sorted(name for name in basenames if name and Path(name).stem != path.stem)
        if different:
            conflicts[str(path)] = different
    lines = []
    for element in root.iter():
        name = _local(element.tag)
        if name == "TextLine":
            variants = []
            for child in element:
                if _local(child.tag) == "TextEquiv":
                    for unicode in child:
                        if _local(unicode.tag) == "Unicode" and unicode.text and unicode.text.strip():
                            variants.append(unicode.text)
            if not variants:  # ALTO: TextLine/String@CONTENT
                words = [s.get("CONTENT", "") for s in element if _local(s.tag) in {"String", "HYP"}]
                text = " ".join(w for w in words if w)
                if text.strip():
                    variants.append(text)
            if variants:
                lines.append(list(dict.fromkeys(variants)))
    return lines


def searchable(lines: list[list[str]], latin: bool = False) -> list[tuple[str, str]]:
    """Пары (нормализованный текст, исходная строка), включая склейку переноса.

    latin=True — латинский канал (для терминов латиницей), иначе кириллический.
    """
    norm = normalize_latin if latin else normalize
    out = []
    for variants in lines:
        for raw in variants:
            if raw:
                out.append((norm(raw), raw))
    for first_line, second_line in zip(lines, lines[1:]):
        for first in first_line:
            if first.rstrip().endswith(HYPHENS):
                for second in second_line:
                    if second:
                        out.append((norm(first) + norm(second), f"{first.strip()} | {second.strip()}"))
    return out


@dataclass
class Term:
    label: str
    patterns: list[str]
    latin_patterns: list[str] = field(default_factory=list)


@dataclass
class PageResult:
    page: str
    source_file: str = ""
    terms: dict[str, tuple[int, str]] = field(default_factory=dict)

    @property
    def score(self) -> tuple[int, int]:
        return (len(self.terms), -sum(d for d, _ in self.terms.values()))


def parse_terms(values: list[str]) -> list[Term]:
    terms = []
    labels = set()
    pattern_groups = set()
    for value in values:
        variants = [v.strip() for v in value.split("|") if v.strip()]
        cyrillic_variants = [v for v in variants if not is_latin_term(v)]
        latin_variants = [v for v in variants if is_latin_term(v)]
        patterns = sorted({stem(normalize(v)) for v in cyrillic_variants if len(normalize(v)) >= 3})
        latin_patterns = sorted({stem_latin(normalize_latin(v)) for v in latin_variants
                                 if len(normalize_latin(v)) >= 3})
        if not patterns and not latin_patterns:
            raise argparse.ArgumentTypeError(f"слишком короткий термин: {value!r}")
        group = (tuple(patterns), tuple(latin_patterns))
        if variants[0] in labels or group in pattern_groups:
            raise argparse.ArgumentTypeError(f"повтор поискового термина: {value!r}")
        labels.add(variants[0])
        pattern_groups.add(group)
        terms.append(Term(variants[0], patterns, latin_patterns))
    return terms


def search_page(page: str, lines: list[list[str]], terms: list[Term], max_edits: int | None) -> PageResult:
    result = PageResult(page)
    channels = {False: searchable(lines)}
    if any(term.latin_patterns for term in terms):
        channels[True] = searchable(lines, latin=True)
    for term in terms:
        best = None
        candidates = [(p, False) for p in term.patterns] + [(p, True) for p in term.latin_patterns]
        for pattern, latin in candidates:
            texts = channels[latin]
            limit = default_edits(pattern) if max_edits is None else max_edits
            for normalized, raw in texts:
                if len(pattern) > len(normalized) + limit:
                    continue
                if pattern in normalized:
                    distance = 0
                elif limit == 0:
                    continue
                else:
                    distance = substring_distance(pattern, normalized)
                if distance <= limit and (best is None or distance < best[0]):
                    best = (distance, raw)
                if best is not None and best[0] == 0:
                    break
            if best is not None and best[0] == 0:
                break
        if best is not None:
            result.terms[term.label] = best
    return result


def collect(paths: list[Path], *, report_empty: bool = False) -> tuple[list[Path], list[str]]:
    files = []
    errors = []
    empty_dirs = []
    seen = set()
    for path in paths:
        try:
            if path.is_dir():
                candidates = [p for p in sorted(path.iterdir()) if p.is_file() and p.suffix.lower() in SUFFIXES]
                if not candidates:
                    empty_dirs.append(path)
            elif path.is_file() and path.suffix.lower() in SUFFIXES:
                candidates = [path]
            else:
                errors.append(f"{path}: файл отсутствует или формат не поддерживается")
                continue
            for candidate in candidates:
                identity = candidate.resolve()
                if identity not in seen:
                    files.append(candidate)
                    seen.add(identity)
        except OSError as exc:
            errors.append(f"{path}: {exc}")
    if files or errors or report_empty:
        errors.extend(f"{path}: в папке нет файлов распознавания (.xml, .json, .txt)" for path in empty_dirs)
    return files, errors


def check_known(known: list[str], files: list[Path], hits: list[PageResult], top: int,
                readable: set[str]) -> dict:
    """Сверяет поиск со страницами, где искомое уже прочитано по изображению.

    Страницы без текста, с ошибкой чтения и вне входных данных считаются отдельно:
    они говорят об охвате распознавания, а не о чувствительности поиска.
    """
    result = {"shown": [], "below_top": [], "missed": [], "no_text": [], "not_in_input": [], "ambiguous": []}
    order = {r.source_file: i for i, r in enumerate(hits)}
    seen = set()
    for label in known:
        # Compare spellings of input paths without opening a supplied control label.
        target = Path(label).absolute()
        matching = [f for f in files if label in (f.name, f.stem) or target == f.absolute()]
        if len(matching) != 1:
            group = "ambiguous" if matching else "not_in_input"
            if label not in result[group]:
                result[group].append(label)
            continue
        source = str(matching[0])
        if source in seen:
            continue
        seen.add(source)
        if source not in readable:
            result["no_text"].append(source)
        elif source not in order:
            result["missed"].append(source)
        else:
            result["shown" if order[source] < top else "below_top"].append(source)
    result["found"] = len(result["shown"]) + len(result["below_top"])
    result["searchable"] = result["found"] + len(result["missed"])
    return result


def compare_images(directory: Path, files: list[Path], readable: set[str], empty: list[str],
                   conflicts: dict[str, list[str]]) -> dict:
    """Compare local filenames only. A matching stem does not verify the page."""
    images = defaultdict(list)
    texts = defaultdict(list)
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() in IMAGE_SUFFIXES and path.is_file():
            images[path.stem].append(str(path))
    if not images:
        raise ValueError(f"{directory}: нет изображений JPG, PNG, TIFF или WebP")
    for path in files:
        texts[path.stem].append(str(path))

    empty_files = set(empty)
    report = {"images": sum(map(len, images.values())), "with_text": [], "missing": [],
              "empty": [], "failed": [], "ambiguous": [], "unpaired_text": [], "conflicts": []}
    for stem, scans in images.items():
        sources = texts.get(stem, [])
        if not sources:
            report["missing"].extend(scans)
        elif len(scans) != 1 or len(sources) != 1:
            report["ambiguous"].append({"images": scans, "texts": sources})
        elif sources[0] in conflicts:
            report["conflicts"].append({"image": scans[0], "text": sources[0],
                                        "declared": conflicts[sources[0]]})
        elif sources[0] in readable:
            report["with_text"].append(scans[0])
        elif sources[0] in empty_files:
            report["empty"].append(scans[0])
        else:
            report["failed"].append(scans[0])
    report["unpaired_text"] = [str(path) for path in files if path.stem not in images]
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="+", type=Path, help="файлы или папки с распознанным текстом страниц")
    parser.add_argument("--term", action="append", required=True,
                        help="поисковый термин; варианты через «|». Повторяйте для нескольких людей или слов записи")
    parser.add_argument("--min-terms", type=int, default=1, help="сколько разных терминов должно совпасть на странице")
    parser.add_argument("--max-edits", type=int, help="допуск правок; по умолчанию 0 для основы до 4 букв, иначе длина // 4")
    parser.add_argument("--json-field", action="append", dest="json_fields",
                        help="поле строки в JSON (можно несколько); по умолчанию text")
    parser.add_argument("--top", type=int, default=50, help="сколько страниц показать")
    parser.add_argument("--compare-images", type=Path, metavar="DIR",
                        help="сверить имена текстов со сканами в одной папке без чтения изображений")
    parser.add_argument("--known-page", action="append", default=[], metavar="FILE",
                        help="страница, где искомое уже прочитано по изображению: путь к тексту, имя файла текста или имя без "
                             "расширения. Повторяйте; вывод покажет, сколько таких страниц поиск нашёл")
    parser.add_argument("--json", action="store_true", help="вывести результат в JSON")
    args = parser.parse_args(argv)
    try:
        terms = parse_terms(args.term)
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    if args.min_terms < 1 or args.min_terms > len(terms):
        parser.error("--min-terms должен быть от 1 до числа разных терминов")
    if args.max_edits is not None and args.max_edits < 0:
        parser.error("--max-edits должен быть неотрицательным")
    if args.top < 0:
        parser.error("--top должен быть неотрицательным")
    files, input_errors = collect(args.paths, report_empty=args.compare_images is not None)
    if not files and not input_errors:
        parser.error("не найдено файлов распознавания (.xml, .json, .txt)")
    results, empty, failed = [], [], []
    conflicts = {}
    for path in files:
        try:
            lines = read_lines(path, args.json_fields or ["text"],
                               conflicts=conflicts if args.compare_images is not None else None)
        except (ET.ParseError, ValueError, OSError) as exc:
            failed.append(f"{path}: {exc}")
            continue
        if not lines:
            empty.append(str(path))
            continue
        result = search_page(path.stem, lines, terms, args.max_edits)
        result.source_file = str(path)
        results.append(result)
    hits = [r for r in results if len(r.terms) >= args.min_terms]
    hits.sort(key=lambda r: r.score, reverse=True)
    summary = {
        "pages_total": len(files), "pages_with_text": len(results),
        "files_with_text": [r.source_file for r in results], "input_errors": input_errors,
        "pages_without_text": empty, "pages_failed": failed, "pages_matched": len(hits),
        "matches_shown": min(args.top, len(hits)), "min_terms": args.min_terms,
        "terms": [{"label": t.label, "patterns": t.patterns, "latin_patterns": t.latin_patterns,
                   "edit_limits": {p: default_edits(p) if args.max_edits is None else args.max_edits
                                   for p in t.patterns + t.latin_patterns}} for t in terms],
    }
    known = None
    readable = {r.source_file for r in results}
    if args.known_page:
        known = check_known(args.known_page, files, hits, args.top, readable)
        summary["known_pages"] = known
    if args.compare_images is not None:
        try:
            summary["image_comparison"] = compare_images(args.compare_images, files, readable, empty, conflicts)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    if args.json:
        summary["matches"] = [
            {"page": r.page, "source_file": r.source_file,
             "terms": {k: {"edits": d, "line": raw} for k, (d, raw) in r.terms.items()}}
            for r in hits[: args.top]
        ]
        json.dump(summary, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 1 if failed or input_errors else 0
    print(f"Страниц: {len(files)}, с текстом: {len(results)}, с совпадениями (≥{args.min_terms}): {len(hits)}")
    if args.compare_images is not None:
        report = summary["image_comparison"]
        print(f"Сверка имён: изображений {report['images']}, с одним читаемым текстом "
              f"{len(report['with_text'])}, нет файла {len(report['missing'])}, "
              f"пустых {len(report['empty'])}, ошибок {len(report['failed'])}, "
              f"неоднозначных групп {len(report['ambiguous'])}, "
              f"расхождений с XML {len(report['conflicts'])}, "
              f"текстовых файлов без изображения {len(report['unpaired_text'])}. Подробности: --json")
    if empty:
        print(f"Без распознанного текста ({len(empty)}): {', '.join(empty[:20])}{' …' if len(empty) > 20 else ''}")
    for line in input_errors + failed:
        print(f"Ошибка чтения: {line}")
    for r in hits[: args.top]:
        found = "; ".join(f"{k} [{d}] «{raw}»" for k, (d, raw) in r.terms.items())
        print(f"{r.source_file}\t{len(r.terms)}/{len(terms)}\t{found}")
    if known:
        if known["searchable"]:
            print(f"Контроль: найдено {known['found']} из {known['searchable']} известных страниц с текстом, "
                  f"показано {len(known['shown'])}")
        else:
            print("Контроль не состоялся: среди известных страниц нет ни одной с распознанным текстом")
        for key, label in (("missed", "Пропущены поиском"), ("below_top", "Найдены, но не показаны (--top)"),
                           ("no_text", "Без текста или с ошибкой чтения"), ("not_in_input", "Нет во входных данных"),
                           ("ambiguous", "Подходит несколько файлов, укажите путь")):
            if known[key]:
                print(f"  {label}: {', '.join(known[key])}")
    print("Найденные страницы проверьте по изображению. Отсутствие совпадений не доказывает отсутствия записи.")
    return 1 if failed or input_errors else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    sys.exit(main())
