"""Схемы родства: нумерация Ахнентафеля, порядок родителей, приватность и корректность SVG."""

from __future__ import annotations

import contextlib
import csv
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.kinship_charts import (
    CHARTS,
    ahnentafel,
    clean_label,
    compact_date,
    descendant_tree,
    guess_sex,
    legend_width,
    localize_date,
    load_family,
    main,
    parse_args,
    wrap_lines,
)

PEOPLE = [
    ("P-1", "Тестов Иван Петрович (пользователь)", "living", "", ""),
    ("P-2", "Тестов Пётр Сидорович", "deceased", "12.03.1950 (по свидетельству)", "2001"),
    ("P-3", "Тестова Анна Ивановна", "deceased", "1952", ""),
    ("P-4", "Тестов Сидор Лукич — кандидат", "deceased-presumed", "~1920", ""),
    ("P-5", "Мария <Пример>", "deceased", "", "1990"),
    ("P-6", "Тестова Ольга Петровна", "living", "1975", ""),
    ("P-7", "Тестов Лука", "deceased", "", ""),
]
RELATIONS = [
    ("R-1", "P-3", "parent-of", "P-1", "single-source"),   # мать указана первой
    ("R-2", "P-2", "parent-of", "P-1", "corroborated"),
    ("R-3", "P-2", "spouse-of", "P-3", "single-source"),
    ("R-4", "P-4", "parent-of", "P-2", "hypothesis"),
    ("R-5", "P-5", "parent-of", "P-2", "contradicted"),    # не рисуется
    ("R-6", "P-2", "parent-of", "P-6", "single-source"),
    ("R-7", "P-7", "parent-of", "P-4", "hypothesis"),
]


def write_case(directory: Path) -> None:
    with (directory / "person-register.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["person_id", "preferred_label", "living_status", "birth_estimate", "death_estimate"])
        writer.writerows(PEOPLE)
    with (directory / "relationship-register.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["relationship_id", "person_a_id", "relationship_type", "person_b_id", "status"])
        writer.writerows(RELATIONS)


class KinshipCharts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.case = Path(self.tmp.name)
        write_case(self.case)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sex_from_patronymic(self):
        self.assertEqual(guess_sex("Тестов Пётр Сидорович"), "m")
        self.assertEqual(guess_sex("Тестова Анна Ивановна"), "f")
        self.assertEqual(guess_sex("Мамедов Али Гасан оглы"), "m")
        self.assertEqual(guess_sex("Тестов Лука"), "")
        self.assertEqual(guess_sex("Тестов Сидор Лукич"), "m")
        self.assertEqual(guess_sex("Рабинович Рахиль Моисеевна"), "f")  # фамилия на -вич у женщины
        self.assertEqual(guess_sex("Рабинович Иосиф Моисеевич"), "m")
        self.assertEqual(guess_sex("Иванова (урожд. Рабинович) Анна"), "")

    def test_ahnentafel_orders_father_before_mother_and_drops_contradicted(self):
        family, _ = load_family(self.case, set(), set())
        nodes = ahnentafel(family, "P-1", 5)
        self.assertEqual(nodes[2], ("P-2", "corroborated"))
        self.assertEqual(nodes[3], ("P-3", "single-source"))
        self.assertEqual(nodes[4], ("P-4", "hypothesis"))
        self.assertNotIn(5, nodes)  # contradicted parent-of R-5
        self.assertEqual(nodes[8][0], "P-7")

    def test_unknown_sex_of_single_parent_warns_and_override_silences(self):
        family, _ = load_family(self.case, set(), set())
        ahnentafel(family, "P-1", 5)
        self.assertTrue(any("P-7" in w for w in family.warnings))
        family, _ = load_family(self.case, {"P-7"}, set())
        ahnentafel(family, "P-1", 5)
        self.assertFalse(any("P-7" in w for w in family.warnings))

    def test_generation_limit(self):
        family, _ = load_family(self.case, set(), set())
        self.assertEqual(set(ahnentafel(family, "P-1", 2)), {1, 2, 3})

    def test_dates_compacted_and_hidden_for_living(self):
        self.assertEqual(compact_date("12.03.1950 (по свидетельству)"), "12.03.1950")
        self.assertEqual(compact_date("р. ~1884–1885 (27 лет)"), "~1884–1885")
        self.assertEqual(compact_date("1955? (год захоронения)"), "1955?")
        self.assertEqual(compact_date("1884-1885"), "1884-1885")
        self.assertEqual(compact_date("1926-04-29 (со слов)"), "1926-04-29")
        self.assertEqual(compact_date("до 1900 (по ревизии)"), "до 1900")
        self.assertEqual(compact_date("около 1862"), "около 1862")
        self.assertEqual(compact_date("№ 12345"), "")
        family, _ = load_family(self.case, set(), set())
        self.assertEqual(family.people["P-2"].years, "12.03.1950 – 2001")
        self.assertEqual(family.people["P-1"].years, "")
        self.assertEqual(family.people["P-6"].years, "")
        self.assertEqual(family.people["P-1"].label, "Тестов Иван Петрович")
        self.assertEqual(family.people["P-4"].label, "Тестов Сидор Лукич")

    def test_labels_keep_maiden_names_and_mark_cuts(self):
        self.assertEqual(clean_label("Иванова (урожд. Петрова) Анна Ивановна (бабушка)"),
                         "Иванова (урожд. Петрова) Анна Ивановна")
        self.assertEqual(clean_label("Иван (Иоанн (Ваня)) Петров"), "Иван Петров")
        self.assertEqual(clean_label("(неизвестно)"), "(неизвестно)")
        lines = wrap_lines("Константинова-Щедрина Екатерина Александровна", 18, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith("…"))

    def test_duplicate_rows_and_same_sex_parents(self):
        with (self.case / "relationship-register.csv").open("a", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows([("R-8", "P-2", "parent-of", "P-1", "hypothesis"),
                                          ("R-9", "P-2", "parent-of", "P-5", "single-source"),
                                          ("R-10", "P-4", "parent-of", "P-5", "single-source")])
        family, _ = load_family(self.case, set(), set())
        self.assertEqual(family.parents["P-1"], [("P-3", "single-source"), ("P-2", "corroborated")])
        ahnentafel(family, "P-5", 3)  # оба родителя — мужчины по отчеству
        self.assertTrue(any("один пол" in w for w in family.warnings))

    def test_descendants_in_birth_order_unknown_last(self):
        family, _ = load_family(self.case, set(), set())
        rows = descendant_tree(family, "P-4", 5)
        # P-6 родилась в 1975; у P-1 года нет, поэтому он последний
        self.assertEqual([pid for _, pid, _ in rows], ["P-4", "P-2", "P-6", "P-1"])
        self.assertEqual([level for level, _, _ in rows], [0, 1, 2, 2])

    def test_all_charts_are_wellformed_svg_and_escape_text(self):
        out = self.case / "charts"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--case-dir", str(self.case), "--root", "P-1", "--descendancy-root", "P-7",
                         "--focus", "P-2", "--male", "P-7", "--href-template", "#{person_id}", "--out", str(out)])
        self.assertEqual(code, 0)
        for name in CHARTS:
            text = (out / f"{name}.svg").read_text(encoding="utf-8")
            ET.fromstring(text)
            self.assertNotIn("<Пример>", text)
        self.assertIn('href="#P-2"', (out / "pedigree-landscape.svg").read_text(encoding="utf-8"))

    def test_alternative_dates_and_russian_format(self):
        self.assertEqual(compact_date("1980 или 1984 (по двум реестрам)"), "1980/1984")
        self.assertEqual(compact_date("1980/1984"), "1980/1984")
        self.assertEqual(compact_date("1912 (по анкете); 1913"), "1912")
        self.assertEqual(localize_date("1940-04-16", "ru"), "16.04.1940")
        self.assertEqual(localize_date("1916-04?", "ru"), "04.1916?")
        self.assertEqual(localize_date("1884-1885", "ru"), "1884-1885")
        self.assertEqual(localize_date("1940-04-16", "en"), "1940-04-16")

    def test_labels_drop_lowercase_note_after_comma(self):
        self.assertEqual(clean_label("Тестова Анна Ивановна, жена Петра"), "Тестова Анна Ивановна")
        self.assertEqual(clean_label("Тестов Лука, Подгорное"), "Тестов Лука, Подгорное")
        self.assertEqual(clean_label("Тестова Анна, урожд. Петрова"), "Тестова Анна, урожд. Петрова")
        self.assertEqual(clean_label("Тестова (урожд. Петрова, в замужестве Сидорова)"),
                         "Тестова (урожд. Петрова, в замужестве Сидорова)")
        self.assertEqual(clean_label("Тестов (р. 1890, д. Подгорное)"), "Тестов")
        self.assertEqual(clean_label("Тестов Иван, мл."), "Тестов Иван, мл.")

    def test_empty_relationship_register_warns(self):
        with (self.case / "relationship-register.csv").open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerow(["relationship_id", "person_a_id", "relationship_type", "person_b_id", "status"])
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            main(["--case-dir", str(self.case), "--root", "P-1", "--out", str(self.case / "c")])
        self.assertIn("нет ни одной рисуемой связи parent-of", err.getvalue())
        write_case(self.case)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            main(["--case-dir", str(self.case), "--root", "P-5", "--out", str(self.case / "c")])
        self.assertIn("P-5: нет связей parent-of", err.getvalue())

    def test_legend_fits_single_person_charts(self):
        with (self.case / "relationship-register.csv").open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerow(["relationship_id", "person_a_id", "relationship_type", "person_b_id", "status"])
        out = self.case / "solo"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            main(["--case-dir", str(self.case), "--root", "P-1", "--out", str(out)])
        for name in CHARTS:
            root = ET.fromstring((out / f"{name}.svg").read_text(encoding="utf-8"))
            width = float(root.get("viewBox").split()[2])
            right = max(float(r.get("x")) + float(r.get("width")) for r in root.iter("{http://www.w3.org/2000/svg}rect"))
            self.assertLessEqual(right, width, name)
            self.assertGreaterEqual(width, legend_width("ru"), name)

    def test_bad_arguments(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parse_args(["--case-dir", ".", "--root", "P-1", "--charts", "tree"])
            for extra in (["--generations", "1"], ["--generations", "40"], ["--charts", ","],
                          ["--href-template", "#{id}"]):
                with self.assertRaises(SystemExit):
                    parse_args(["--case-dir", ".", "--root", "P-1", *extra])
        with self.assertRaises(SystemExit):
            main(["--case-dir", str(self.case), "--root", "P-99", "--out", str(self.case / "x")])


if __name__ == "__main__":
    unittest.main()
