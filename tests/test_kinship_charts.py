"""Схемы родства: нумерация Ахнентафеля, порядок родителей, приватность и корректность SVG."""

from __future__ import annotations

import contextlib
import csv
import io
import os
import stat
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import research_common as common

from scripts.kinship_charts import (
    CHARTS, ancestor_slots, clean_label, descendant_tree, load_family, main, edge_note,
    parse_args, year_span, build, wrap_lines, spouse_note,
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

    def run_chart(self, *extra):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(["--case-dir", str(self.case), "--root", "P-1", *extra])

    def add_relation(self, row):
        with (self.case / "relationship-register.csv").open("a", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerow(row)

    def test_parent_slots_are_neutral_and_contradicted_rows_are_omitted(self):
        family, _ = load_family(self.case)
        nodes = ancestor_slots(family, "P-1", 5)
        self.assertEqual(nodes[2], ("P-2", "corroborated"))
        self.assertEqual(nodes[3], ("P-3", "single-source"))
        self.assertNotIn("P-5", [pid for pid, _ in nodes.values()])
        self.assertEqual(set(ancestor_slots(family, "P-1", 2)), {1, 2, 3})
        self.assertFalse(hasattr(family.people["P-2"], "sex"))

    def test_links_the_charts_do_not_draw_are_named_once(self):
        self.add_relation(("R-8", "P-1", "sibling-of", "P-6", "single-source"))
        self.add_relation(("R-9", "P-1", "sibling-of", "P-7", "single-source"))
        self.add_relation(("R-10", "P-5", "associate-of", "P-7", "contradicted"))
        self.add_relation(("R-11", "P-1", "associate-of", "P-404", "hypothesis"))
        self.add_relation(("R-12", "P-1", "брат Ивана Тестова", "P-7", "hypothesis"))
        self.add_relation(("R-13", "P-1", "ivan-testov", "P-7", "hypothesis"))
        family, _ = load_family(self.case)
        # Contradicted rows and rows with an unknown person are left out before this count.
        self.assertEqual(len(family.notices), 1)
        self.assertIn("(sibling-of: 2, другое: 2)", family.notices[0])

        printed = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(printed):
            self.assertEqual(main(["--case-dir", str(self.case), "--root", "P-1"]), 0)
        self.assertIn("sibling-of: 2", printed.getvalue())
        self.assertNotIn("Тестова", printed.getvalue())
        self.assertNotIn("ivan-testov", printed.getvalue())
        for chart in (self.case / "charts").glob("*.svg"):
            self.assertNotIn("sibling-of", chart.read_text(encoding="utf-8"), chart.name)

    def test_more_than_two_parents_omit_only_affected_expansion(self):
        self.add_relation(("R-8", "P-6", "parent-of", "P-1", "hypothesis"))
        family, _ = load_family(self.case)
        self.assertEqual(ancestor_slots(family, "P-1", 5), {1: ("P-1", "root")})
        self.assertEqual(self.run_chart("--charts", "pedigree-landscape"), 0)
        text = (self.case / "charts/pedigree-landscape.svg").read_text(encoding="utf-8")
        self.assertIn("больше двух родителей", text)
        self.assertNotIn("линия отца", text)

    def test_cycles_are_omitted_and_visibly_qualified(self):
        self.add_relation(("R-8", "P-1", "parent-of", "P-7", "single-source"))
        self.assertEqual(self.run_chart("--generations", "7", "--charts", "pedigree-landscape"), 0)
        text = (self.case / "charts/pedigree-landscape.svg").read_text(encoding="utf-8")
        self.assertIn("цикл parent-of", text)

    def test_selected_language_covers_chart_titles_and_evidence_warnings(self):
        self.add_relation(("R-8", "P-2", "parent-of", "P-1", "contradicted"))
        for lang, title, warning in (("en", "Fan chart", "records conflict"),
                                     ("ru", "Веерная диаграмма", "противоречащая строка")):
            with self.subTest(lang=lang):
                self.assertEqual(self.run_chart("--charts", "fan", "--lang", lang, "--overwrite"), 0)
                root = ET.parse(self.case / "charts/fan.svg").getroot()
                self.assertEqual(root.get("lang"), lang)
                self.assertEqual(root.findtext("{http://www.w3.org/2000/svg}title"), title)
                self.assertIn(warning, " ".join(root.itertext()))

    def test_aliases_and_date_qualifications_are_not_silently_resolved(self):
        self.assertEqual(clean_label("Иван (Иоанн) — кандидат"), "Иван (Иоанн) — кандидат")
        self.assertEqual(year_span({"living_status": "deceased", "death_estimate": "1980 или 1984 (погребение?)"}),
                         "† 1980 или 1984 (погребение?)")
        self.assertEqual(year_span({"living_status": "unknown", "birth_estimate": "1950"}), "")
        family, _ = load_family(self.case)
        self.assertIn("(по свидетельству)", family.people["P-2"].years)
        self.assertEqual(family.people["P-1"].years, "")
        self.assertEqual(family.people["P-6"].years, "")
        self.assertTrue(wrap_lines("ОченьДлинноеИмяБезПробелов", 8, 2)[0].endswith("…"))

    def test_spouse_hypothesis_remains_labeled_and_nature_is_retained(self):
        self.add_relation(("R-8", "P-1", "spouse-of", "P-6", "hypothesis"))
        family, _ = load_family(self.case)
        self.assertIn("[гипотеза]", spouse_note(family, "P-1", "ru"))
        path = self.case / "relationship-register.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        fields = [*rows[0], "biological_legal_household"]
        for row in rows:
            row["biological_legal_household"] = "legal" if row["relationship_id"] == "R-2" else ""
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
        self.assertEqual(self.run_chart("--charts", "pedigree-landscape,descendancy"), 0)
        self.assertIn("parent-of: legal", (self.case / "charts/pedigree-landscape.svg").read_text(encoding="utf-8"))
        self.assertIn("[гипотеза]", (self.case / "charts/descendancy.svg").read_text(encoding="utf-8"))

    def test_contradictory_duplicate_is_not_promoted_to_strongest_edge(self):
        self.add_relation(("R-8", "P-2", "parent-of", "P-1", "contradicted"))
        family, _ = load_family(self.case)
        self.assertIn(("P-2", "hypothesis"), family.parents["P-1"])
        self.assertTrue(any("противоречащая" in w for w in family.warnings))

    def test_parent_nature_exception_does_not_hide_spouse_conflict(self):
        path = self.case / "relationship-register.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows([
                ("relationship_id", "person_a_id", "relationship_type", "person_b_id", "status",
                 "biological_legal_household"),
                ("R-1", "P-2", "spouse-of", "P-3", "corroborated", "legal"),
                ("R-2", "P-3", "spouse", "P-2", "contradicted", "biological"),
            ])
        family, _ = load_family(self.case)
        self.assertIn(("P-3", "hypothesis"), family.spouses["P-2"])

    def test_rejected_nature_does_not_weaken_another_established_nature(self):
        path = self.case / "relationship-register.csv"
        original = path.read_text(encoding="utf-8")
        cases = (  # установленная строка, опровергнутая строка, ожидаемая прочность, есть ли противоречие
            ("biological", "adoptive", "corroborated", False),
            ("legal", "biological", "corroborated", False),
            ("biological", "step", "corroborated", False),
            ("biological", "biological", "hypothesis", True),
            ("Biological", " biological ", "hypothesis", True),
            ("biological", "", "hypothesis", True),
            ("", "adoptive", "hypothesis", True),
            ("biological-or-legal-as-recorded", "legal", "hypothesis", True),
            ("adoptive", "legal", "hypothesis", True),
            ("adoptive", "усыновление", "hypothesis", True),
        )
        for held, rejected, strength, conflict in cases:
            with self.subTest(held=held, rejected=rejected):
                rows = list(csv.DictReader(io.StringIO(original)))
                fields = [*rows[0], "biological_legal_household"]
                for row in rows:
                    row["biological_legal_household"] = held if row["relationship_id"] == "R-2" else ""
                rows.append(dict(zip(fields, ("R-8", "P-2", "parent-of", "P-1", "contradicted", rejected))))
                with path.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
                family, _ = load_family(self.case)
                self.assertIn(("P-2", strength), family.parents["P-1"])
                self.assertIn(("P-1", strength), family.children["P-2"])
                self.assertEqual(any("противоречащая" in w for w in family.warnings), conflict)

    def test_natures_do_not_cross_relationship_kinds_or_drop_alternatives(self):
        path = self.case / "relationship-register.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        fields = [*rows[0], "biological_legal_household"]
        for row in rows:
            row["biological_legal_household"] = "legal" if row["relationship_id"] == "R-2" else ""
        rows.extend([dict(zip(fields, ("R-8", "P-2", "parent-of", "P-1", "hypothesis", "household"))),
                     dict(zip(fields, ("R-9", "P-2", "spouse-of", "P-1", "hypothesis", "spouse annotation")))])
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
        family, _ = load_family(self.case)
        note = edge_note(family, "P-2", "P-1")
        self.assertIn("legal", note); self.assertIn("household", note)
        self.assertNotIn("spouse annotation", note)

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits")
    def test_new_chart_outputs_are_private_without_chmod_existing_directories(self):
        self.assertEqual(self.run_chart("--charts", "fan"), 0)
        self.assertEqual(stat.S_IMODE((self.case / "charts").stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.case / "charts/fan.svg").stat().st_mode), 0o600)
        existing = self.case / "existing"; existing.mkdir(mode=0o755)
        before = stat.S_IMODE(existing.stat().st_mode)
        self.assertEqual(self.run_chart("--charts", "fan", "--out", str(existing)), 0)
        self.assertEqual(stat.S_IMODE(existing.stat().st_mode), before)
        (existing / "fan.svg").chmod(0o644)
        self.assertEqual(self.run_chart("--charts", "fan", "--out", str(existing), "--overwrite"), 0)
        self.assertEqual(stat.S_IMODE((existing / "fan.svg").stat().st_mode), 0o600)

    def test_explicit_trusted_custom_output_remains_supported(self):
        with tempfile.TemporaryDirectory() as folder:
            custom = Path(folder) / "exports" / "nested"
            self.assertEqual(self.run_chart("--charts", "fan", "--out", str(custom)), 0)
            self.assertTrue((custom / "fan.svg").is_file())
            self.assertEqual(self.run_chart("--charts", "fan", "--out", str(custom), "--overwrite"), 0)

    def test_portable_fallback_keeps_normal_new_and_overwrite_outputs(self):
        with patch.object(common.os, "supports_dir_fd", set()):
            self.assertEqual(self.run_chart("--charts", "fan"), 0)
            self.assertEqual(self.run_chart("--charts", "fan", "--overwrite"), 0)
        self.assertTrue((self.case / "charts/fan.svg").is_file())

    def test_directory_link_and_reparse_metadata_are_rejected_before_output(self):
        linked = SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)
        with patch.object(Path, "lstat", return_value=linked), self.assertRaises(ValueError):
            with common.checked_directory(self.case / "charts", case_roots=(self.case.resolve(),), create=True):
                self.fail("link metadata must be rejected before opening the directory")
        self.assertTrue(common.is_link_stat(SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)))

    def test_exclusive_create_preserves_a_file_after_a_stale_preflight(self):
        with common.checked_directory(self.case / "ordinary", case_roots=(self.case.resolve(),), create=True) as (directory, descriptor):
            path = directory / "fan.svg"
            path.write_bytes(b"preserve")
            with patch.object(common, "check_private_output", return_value=None), self.assertRaises(FileExistsError):
                common.private_bytes(path.name if descriptor is not None else path, b"new", dir_fd=descriptor)
            self.assertEqual(path.read_bytes(), b"preserve")

    def test_descendants_keep_birth_order_for_known_years(self):
        family, _ = load_family(self.case)
        self.assertEqual([pid for _, pid, _ in descendant_tree(family, "P-4", 5)], ["P-4", "P-2", "P-6", "P-1"])

    def test_children_order_reads_every_documented_date_form(self):
        with (self.case / "person-register.csv").open("a", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows([
                ("P-8", "Child ISO", "deceased", "1890", ""),
                ("P-9", "Child day-month-year", "deceased", "17.04.1885", ""),
                ("P-10", "Child range", "deceased", "1880–1882", ""),
                ("P-11", "Child before", "deceased", "до 1879", ""),
                ("P-12", "Child three-digit year", "deceased", "988", ""),
                ("P-13", "Invalid month", "deceased", "1800-13", ""),
                ("P-14", "Invalid year", "deceased", "0000", ""),
                ("P-15", "Invalid short year", "deceased", "000", ""),
            ])
        with (self.case / "relationship-register.csv").open("a", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows([(f"R-{n}", "P-7", "parent-of", f"P-{n}", "single-source")
                                          for n in (8, 9, 10, 11, 12, 13, 14, 15)])
        family, _ = load_family(self.case)
        children = [pid for pid, _ in family.children["P-7"]]
        self.assertEqual(children, ["P-12", "P-11", "P-10", "P-9", "P-8", "P-13", "P-14", "P-15", "P-4"])

    def test_all_charts_parse_and_escape_names_and_person_links(self):
        path = self.case / "person-register.csv"
        text = path.read_text(encoding="utf-8"); text = text.replace("Тестов Пётр Сидорович", "Имя <script> & пример")
        path.write_text(text, encoding="utf-8")
        self.assertEqual(self.run_chart("--href-template", "#{person_id}", "--focus", "P-2", "--descendancy-root", "P-7"), 0)
        for name in CHARTS:
            text = (self.case / f"charts/{name}.svg").read_text(encoding="utf-8")
            root = ET.fromstring(text)
            self.assertFalse(list(root.iter("{http://www.w3.org/2000/svg}script")))
            self.assertIn("&lt;script&gt;", text)
            self.assertIn("parent-of", text)
        self.assertIn('href="#P-2"', (self.case / "charts/pedigree-landscape.svg").read_text(encoding="utf-8"))

    def test_active_links_and_non_person_substitutions_are_rejected(self):
        for href in ("javascript:alert(1)", "data:text/html,test", "#{person_id.__class__}", "#{other}", "https://example.org/\n{person_id}"):
            with self.subTest(href=href), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse_args(["--case-dir", str(self.case), "--root", "P-1", "--href-template", href])

    def test_existing_output_is_preserved_without_explicit_overwrite(self):
        self.assertEqual(self.run_chart("--charts", "fan"), 0)
        path = self.case / "charts/fan.svg"; before = path.read_bytes()
        self.assertEqual(self.run_chart("--charts", "fan"), 1)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.run_chart("--charts", "fan", "--overwrite"), 0)

    def test_symlink_and_skill_checkout_outputs_are_rejected(self):
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual(self.run_chart("--charts", "fan", "--out", str(repo / "private-chart")), 1)
        self.assertFalse((repo / "private-chart").exists())
        out = self.case / "out"; out.mkdir()
        target = self.case / "preserve.svg"; target.write_text("preserve", encoding="utf-8")
        try:
            (out / "fan.svg").symlink_to(target)
        except (OSError, NotImplementedError) as exc:  # Windows без прав на символические ссылки
            if os.name != "nt":
                raise
            self.skipTest(f"символические ссылки недоступны: {exc}")
        self.assertEqual(self.run_chart("--charts", "fan", "--out", str(out), "--overwrite"), 1)
        self.assertEqual(target.read_text(encoding="utf-8"), "preserve")

    def test_missing_people_warn_and_duplicate_ids_do_not_merge_identity(self):
        self.add_relation(("R-8", "P-MISSING", "parent-of", "P-1", "single-source"))
        family, _ = load_family(self.case)
        self.assertTrue(any("отсутствующий участник" in w for w in family.warnings))
        with (self.case / "person-register.csv").open("a", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerow(PEOPLE[0])
        with self.assertRaises(SystemExit):
            load_family(self.case)

    def test_bad_arguments_and_removed_inference_flags(self):
        for extra in (["--generations", "1"], ["--charts", "tree"], ["--male", "P-2"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse_args(["--case-dir", str(self.case), "--root", "P-1", *extra])


if __name__ == "__main__":
    unittest.main()
