"""Консервативная проверка дат в реестрах лиц и родственных связей."""

from __future__ import annotations

import calendar
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import Iterable


@dataclass(frozen=True)
class Limits:
    """Пороги для ручной проверки. Они не определяют достоверность родства."""

    min_parent_age: int = 14
    max_parent_age: int = 70
    max_lifespan: int = 110
    max_posthumous_days: int = 366


@dataclass(frozen=True)
class Span:
    """Включительные границы. Неизвестный край нельзя подменять точной датой."""

    first: date | None = None
    last: date | None = None


UNKNOWN = Span()


def parse_estimate(value: str) -> Span:
    """Читаем поле целиком, чтобы не принять год опроса или погребения за год рождения."""
    value = value.strip().casefold()
    if not value:
        return UNKNOWN
    try:
        if match := re.fullmatch(r"([0-9]{4})-([0-9]{2})(?:-([0-9]{2}))?", value):
            year, month = int(match[1]), int(match[2])
            if match[3]:
                day = date(year, month, int(match[3]))
                return Span(day, day)
            return Span(date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1]))
        if match := re.fullmatch(r"([0-9]{2})\.([0-9]{2})\.([0-9]{4})", value):
            day = date(int(match[3]), int(match[2]), int(match[1]))
            return Span(day, day)
        if match := re.fullmatch(r"([0-9]{4})(?:\s*[-–—]\s*([0-9]{4}))?", value):
            start, end = int(match[1]), int(match[2] or match[1])
            if start <= end:
                return Span(date(start, 1, 1), date(end, 12, 31))
        if match := re.fullmatch(r"(до|before|после|after)\s+([0-9]{4})", value):
            year = int(match[2])
            if match[1] in {"до", "before"}:
                return Span(last=date(year - 1, 12, 31))
            if year:
                return Span(first=date(year + 1, 1, 1))
    except ValueError:
        # Некорректные даты и даты другого календаря требуют сверки с документом.
        return UNKNOWN

    # У «около 1895» нет заданной погрешности. Не изобретаем её и не извлекаем
    # отдельные числа из альтернативных дат, двойной датировки и пояснений.
    return UNKNOWN


def full_years(start: date, end: date) -> int:
    return end.year - start.year - ((end.month, end.day) < (start.month, start.day))


def check_lifetime(pid: str, birth: Span, death: Span, limits: Limits,
                   errors: list[str], warnings: list[str]) -> None:
    if birth.first and death.last and death.last < birth.first:
        errors.append(f"[CHR001] {pid}: смерть раньше рождения. Сверьте даты и личность по источникам.")
    elif birth.last and death.first and full_years(birth.last, death.first) > limits.max_lifespan:
        warnings.append(f"[CHR005] {pid}: продолжительность жизни больше {limits.max_lifespan} лет. "
                        "Проверьте, не объединены ли тёзки.")
    elif birth.last and death.first and death.first.year < birth.last.year:
        # Одного года рождения и смерти недостаточно, чтобы заподозрить ошибку.
        warnings.append(f"[CHR007] {pid}: возможна смерть до рождения. Уточните границы дат.")


def check_parent(label: str, parent: Span, death: Span, child: Span, limits: Limits,
                 errors: list[str], warnings: list[str]) -> None:
    # Минимальный возраст получается при самом позднем рождении родителя
    # и самом раннем рождении ребёнка. Для максимального берём обратную пару.
    if parent.first and child.last and parent.first.year >= child.last.year:
        errors.append(f"[CHR002] {label}: биологический родитель родился в год рождения ребёнка "
                      "или позже. Сверьте даты, направление связи и личности.")
    elif parent.first and child.last and full_years(parent.first, child.last) < limits.min_parent_age:
        warnings.append(f"[CHR003] {label}: возраст родителя меньше {limits.min_parent_age} лет. "
                        "Сверьте даты рождения.")
    elif parent.last and child.first and full_years(parent.last, child.first) > limits.max_parent_age:
        warnings.append(f"[CHR004] {label}: возраст родителя больше {limits.max_parent_age} лет. "
                        "Проверьте, не перепутаны ли поколения.")
    elif parent.last and child.first and parent.last.year >= child.first.year:
        warnings.append(f"[CHR007] {label}: возможен обратный порядок рождения. Уточните границы дат.")

    # Пол родителя из parent-of неизвестен. Короткий промежуток допустим,
    # а длительный служит поводом для сверки даже при неизвестном годе рождения родителя.
    if death.last and child.first and (child.first - death.last).days > limits.max_posthumous_days:
        warnings.append(f"[CHR006] {label}: между смертью родителя и рождением ребёнка "
                        f"больше {limits.max_posthumous_days} дней. Сверьте даты и характер связи.")


# Показываем только запись, целиком собранную из цифр, знаков и слов о дате.
# Любой другой текст может назвать человека или место: его считаем, но не показываем.
_WORDS = "|".join((
    "около ок до после не позже ранее раньше между или год года году нач начало кон конец сер середина примерно "
    "about abt circa ca before bef after aft between bet and or early late est cal "
    "янв января январь фев февр февраля февраль мар марта март апр апреля апрель мая май июн июня июнь июл июля июль "
    "авг августа август сен сент сентября сентябрь окт октября октябрь ноя нояб ноября ноябрь дек декабря декабрь "
    "jan january feb february mar march apr april may jun june jul july aug august sep sept september "
    "oct october nov november dec december"
).split())
DATE_FORM = re.compile(
    rf"(?:9+(?!9)(?:-?(?:е|х|s)\b|\s?(?:гг?|вв?)\b)?|\b(?:{_WORDS})\b"
    r"|\b(?:ст\.\s?ст|н\.\s?ст|с\.\s?ст)\b|\b[сc]\b\.?(?=\s?9)|\bи\b(?=\s?9)"
    r"|\b[ivx]+\b(?=\s?вв?\b|\.\s?9)|\bвв?\b|[\s.,;:/()\[\]?~≈<>+\-–—])*"
)
WITH_NOTE = "<дата с примечанием>"


def date_form(value: str) -> str:
    """Вид записи: цифры заменены на 9, посторонний текст скрыт."""
    form = re.sub(r"\s+", " ", re.sub(r"\d", "9", value.strip().casefold()))
    dated = re.search(r"9|\b[ivx]+ ?вв?\b", form)
    return form if dated and len(form) <= 40 and DATE_FORM.fullmatch(form) else WITH_NOTE


def chronology(persons: list[dict[str, str]], relationships: Iterable[dict[str, str]],
               limits: Limits, errors: list[str], warnings: list[str]) -> dict[str, object]:
    """Добавляет замечания к общей проверке. В вывод попадают только коды записей."""
    counts = Counter(row.get("person_id") for row in persons)
    dates: dict[str, tuple[Span, Span]] = {}
    skipped_dates = 0
    unparsed_forms: Counter[str] = Counter()
    for row in persons:
        pid = row.get("person_id")
        # Повторы уже диагностированы при проверке реестра. Не выбираем одну из записей.
        if not pid or counts[pid] != 1:
            continue
        born, died = row.get("birth_estimate", ""), row.get("death_estimate", "")
        birth, death = parse_estimate(born), parse_estimate(died)
        skipped_dates += int(bool(born) and birth == UNKNOWN) + int(bool(died) and death == UNKNOWN)
        for value, span in ((born, birth), (died, death)):
            if value and span == UNKNOWN:
                unparsed_forms[date_form(value)] += 1
        dates[pid] = birth, death
        check_lifetime(pid, birth, death, limits, errors, warnings)

    biological_links = other_links = 0
    for row in relationships:
        if row.get("relationship_type") != "parent-of" or row.get("status", "").casefold() == "contradicted":
            continue
        if row.get("biological_legal_household", "").casefold() != "biological":
            other_links += 1
            continue
        a, b = row.get("person_a_id"), row.get("person_b_id")
        if a not in dates or b not in dates or a == b:
            continue
        biological_links += 1
        label = f"{row.get('relationship_id') or '<без ID>'} ({a} → {b})"
        birth, death = dates[a]
        check_parent(label, birth, death, dates[b][0], limits, errors, warnings)

    # Формы, которые проверка не читает: по ним видно, какие даты стоит привести к понятному виду.
    return {
        "biological_links": biological_links,
        "unchecked_parent_links": other_links,
        "skipped_estimates": skipped_dates,
        "unparsed_date_forms": dict(unparsed_forms.most_common(10)),
    }
