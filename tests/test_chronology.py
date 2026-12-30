"""Проверки дат на вымышленных записях без доступа к архивам."""

from __future__ import annotations

import unittest
from datetime import date

from scripts.chronology import Limits, Span, chronology, date_form, parse_estimate


def person(pid, birth="", death=""):
    return {"person_id": pid, "birth_estimate": birth, "death_estimate": death}


def link(nature="biological", kind="parent-of", status="single-source"):
    return {"relationship_id": "R1", "person_a_id": "A", "relationship_type": kind,
            "person_b_id": "B", "biological_legal_household": nature, "status": status}


class DateTests(unittest.TestCase):
    def test_day_precision(self):
        day = date(1895, 4, 17)
        for raw in ("1895-04-17", "17.04.1895"):
            self.assertEqual(parse_estimate(raw), Span(day, day))

    def test_inclusive_calendar_limits(self):
        self.assertEqual(parse_estimate("1895"), Span(date(1895, 1, 1), date(1895, 12, 31)))
        self.assertEqual(parse_estimate("1900-02").last, date(1900, 2, 28))
        self.assertEqual(parse_estimate("2000-02").last, date(2000, 2, 29))
        for dash in "-–—":
            self.assertEqual(parse_estimate("1890 " + dash + " 1895"),
                             Span(date(1890, 1, 1), date(1895, 12, 31)))

    def test_open_year_bounds(self):
        for value in ("до 1895", "Before 1895"):
            self.assertEqual(parse_estimate(value), Span(last=date(1894, 12, 31)))
        for value in ("после 1895", "AFTER 1895"):
            self.assertEqual(parse_estimate(value), Span(first=date(1896, 1, 1)))

    def test_invalid_input_does_not_fall_back_to_a_year(self):
        for raw in ("1900-02-29", "0000", "1895-00", "1895-13", "1895-1890", "after 9999",
                    "до 0001", "1895-04-31", "1895-04-17?", "после 0000", "01.01.0000"):
            with self.subTest(raw=raw):
                self.assertEqual(parse_estimate(raw), Span())

    def test_no_inference_from_notes_or_calendar_styles(self):
        for raw in ("", "около 1895", "about 1895", "about 1881 (age 43 in 1924)",
                    "1980 или 1984 (погребение?)", "01.01.1910 ст. ст.", "1910-01-14 NS",
                    "1/14 января 1910", "крещён 02.01.1900"):
            with self.subTest(raw=raw):
                self.assertEqual(parse_estimate(raw), Span())


class ChronologyTests(unittest.TestCase):
    def check(self, people, links=(), errors=(), warnings=(), **thresholds):
        failures, notices = [], []
        stats = chronology(people, links, Limits(**thresholds), failures, notices)
        self.assertEqual([s.split()[0] for s in failures], [f"[{c}]" for c in errors], failures)
        self.assertEqual([s.split()[0] for s in notices], [f"[{c}]" for c in warnings], notices)
        return stats

    def test_unread_dates_are_grouped_by_form_without_showing_the_date(self):
        stats = self.check([
            person("A", "около 1895"),
            person("B", "около 1900", "ок. 1950"),
            person("C", "1895-04-17", "17.04.1950"),
        ])
        self.assertEqual(stats["skipped_estimates"], 3)
        self.assertEqual(stats["unparsed_date_forms"], {"около 9999": 2, "ок. 9999": 1})

    def test_free_text_in_a_date_field_is_counted_but_never_shown(self):
        stats = self.check([
            person("A", "1895 (по записи Тестова, с. Примерное)"),
            person("B", "1901, see Testov", "около 1950"),
        ])
        self.assertEqual(stats["unparsed_date_forms"], {"<дата с примечанием>": 2, "около 9999": 1})

    def test_only_dates_and_date_words_are_shown(self):
        for value, form in (
            ("Около 1895", "около 9999"), ("17 апреля 1895", "99 апреля 9999"), ("апр. 1895", "апр. 9999"),
            ("1890-е", "9999-е"), ("1890s", "9999s"), ("XII.1895", "xii.9999"), ("кон. XIX в.", "кон. xix в."),
            ("01.02.1890 ст. ст.", "99.99.9999 ст. ст."), ("с 1890 и 1895 гг.", "с 9999 и 9999 гг."),
        ):
            with self.subTest(value):
                self.assertEqual(date_form(value), form)
        for value in ("ⒾⓋⒶⓃ 1895", "И. С. Г.", "1895 с. Н", "1895 И. С.", "V. I. 1895 Testov", "Иван, 1895",
                      "мая", "1" * 200, "1" * 39 + "!", "unknown"):
            with self.subTest(value):
                self.assertEqual(date_form(value), "<дата с примечанием>")

    def test_normal_family(self):
        self.check([person("A", "1875", "1940"), person("B", "1905", "1990")], [link()])

    def test_death_before_birth_and_reversed_parent(self):
        self.check([person("A", "1928"), person("B", "1908-03-12", "1888")],
                   [link()], errors=["CHR001", "CHR002"])

    def test_same_year_different_meanings(self):
        self.check([person("A", "1908", "1908")])
        self.check([person("A", "1908-01"), person("B", "1908-12")], [link()], errors=["CHR002"])

    def test_completed_age_and_custom_limits(self):
        for birthday, expected in (("1914-03-01", []), ("1914-02-28", ["CHR003"]),
                                   ("1971-02-28", []), ("1971-03-01", ["CHR004"])):
            with self.subTest(birthday=birthday):
                self.check([person("A", "1900-03-01"), person("B", birthday)], [link()], warnings=expected)
        self.check([person("A", "1900"), person("B", "1916")], [link()],
                   min_parent_age=17, warnings=["CHR003"])
        self.check([person("A", "1900"), person("B", "1980")], [link()], max_parent_age=80)

    def test_lifespan_uses_smallest_possible_age(self):
        self.check([person("A", "1800", "1911")])
        self.check([person("A", "1800", "1912")], warnings=["CHR005"])
        self.check([person("A", "1800", "1912")], max_lifespan=112)

    def test_posthumous_birth(self):
        for child, expected in (("1900-09", []), ("1901-01-02", []), ("1901-01-03", ["CHR006"])):
            with self.subTest(child=child):
                self.check([person("A", death="1900-01-01"), person("B", child)], [link()], warnings=expected)
        self.check([person("A", death="1900"), person("B", "1902")], [link()], max_posthumous_days=300,
                   warnings=["CHR006"])

    def test_only_explicit_biological_parenthood(self):
        people = [person("A", "1928"), person("B", "1908")]
        for nature in ("legal", "adoptive", "guardian", "household", "step", "",
                       "biological-or-legal-as-recorded", "unknown"):
            with self.subTest(nature=nature):
                stats = self.check(people, [link(nature)])
                self.assertEqual((stats["biological_links"], stats["unchecked_parent_links"]), (0, 1))
        for kind in ("spouse-of", "sibling-of", "child-of", "guardian-of"):
            stats = self.check(people, [link(kind=kind), link("legal", kind=kind)])
            self.assertEqual(stats["unchecked_parent_links"], 0)
        for status in ("contradicted", "Contradicted"):
            stats = self.check(people, [link(status=status), link("legal", status=status)])
            self.assertEqual((stats["biological_links"], stats["unchecked_parent_links"]), (0, 0))

    def test_legacy_missing_or_ambiguous_ids(self):
        self.check([{"person_id": "A"}, {"person_id": "B"}], [link()])
        self.check([person("A", "1928")], [link()])
        self.check([person("A", "1928"), person("A", "1870"), person("B", "1908")], [link()])
        self.check([person("A", "1928"), person("B", "1908")],
                   [{"person_a_id": "A", "person_b_id": "B", "relationship_id": "R1"}])

    def test_within_year_order(self):
        self.check([person("A", "1900-08", "1900-07")], errors=["CHR001"])
        self.check([person("A", "1900-08", "01.08.1900")])

    def test_disjoint_and_overlapping_ranges(self):
        self.check([person("A", "1880–1885"), person("B", "1870–1875")],
                   [link()], errors=["CHR002"])
        self.check([person("A", "1860–1885"), person("B", "1880–1900")],
                   [link()], warnings=["CHR007"])
        self.check([person("A", "1890–1895", "1892–1899")], warnings=["CHR007"])
        self.check([person("A", "после 1900", "до 1900")], errors=["CHR001"])
        self.check([person("A", "after 1920"), person("B", "before 1900")],
                   [link()], errors=["CHR002"])

    def test_ambiguous_text_never_becomes_a_bound(self):
        stats = self.check([person("A", "около 1920", "1890"), person("B", "1889 или 1899")], [link()])
        self.assertEqual(stats["skipped_estimates"], 2)
