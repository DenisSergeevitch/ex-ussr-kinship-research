"""Real catalogue entries and synthetic search questions, offline."""
import unittest

from scripts import find_sources as find, source_followups as follow


class ArchiveRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(find.catalogue((find.REFERENCES / "seed-sources.md").read_text(encoding="utf-8")))

    def test_qualified_places_in_both_shortlists(self):
        for region, place, year, record, expected, aid in (
            ("belarus", "Мсціслаўскі павет", 1858, "revision", "Национальный исторический", "2151/2"),
            ("belarus", "Быховский уезд", 1911, "parish", "Национальный исторический", "2301/12"),
            ("belarus", "Райская церковь Бельского уезда Гродненской губернии", 1884, "parish",
             "Archiwum Państwowe", "123195"),
            ("ukraine", "Овруцького повіту", 1869, "parish", "ДАЖО", "page=109"),
            ("ukraine", "Підкрижне Новомосковського повіту", 1875, "parish", "ДАДнО", "page=569"),
            ("ukraine", "Бабайківка Новомосковського повіту", 1918, "parish", "ДАДнО", "page=547"),
            ("ukraine", "Бабайківська сільська рада Царичанського району", 1929, "civil",
             "ДАДнО", "page=26"),
        ):
            with self.subTest(place=place):
                scope = {"year": year, "record": record}
                top = find.suggestions(self.rows, [place], record, year, set())[0]
                first = next(follow.routes(scope, [region], place, [], set(), "", {}))
                self.assertTrue(top.label.startswith(expected), top)
                self.assertEqual(first["label"], top.label)
                self.assertEqual(first["reason"], "jurisdiction")
                self.assertIn(aid, first["finding_aid"])

    def test_do_not_guess_by_name_or_across_periods(self):
        for text, year, kind in (("Могилівський повіт Подільської губернії", 1875, "parish"),
                                 ("Бабайківка", 1876, "parish"),
                                 ("Мстиславский уезд", 1933, "parish"),
                                 ("Житомирський повіт", 1869, "civil")):
            self.assertFalse(find.jurisdiction_matches(self.rows, text, year, kind))

    def test_direct_and_inventory_boundaries(self):
        self.assertIs(follow.archive_matches, find.archive_matches)
        self.assertFalse(find.archive_matches(self.rows, "ф. 224 оп. 1"))
        for ref, exact in (("ЦДІАК: ф. 224 оп. 1 спр. 312", True),
                           ("ЦДІАК 224/2/312", False), ("ЦДІАК ф. 2240", False)):
            matches = find.archive_matches(self.rows, ref)
            self.assertEqual(any("ф. 224," in r.label for r in matches), exact)
        self.assertEqual(find.archive_matches(self.rows, "НИАБ в Гродно ф. 1")[0].label, "НИАБ в г. Гродно")

    def test_table_matches_live_catalogue(self):
        lines = (find.REFERENCES / "jurisdictions.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual(len(lines), len(set(lines)))
        for line in lines:
            _, _, start, end, kinds, _, label, url = line.split("\t")
            self.assertTrue(any(row.label.startswith(label) for row in self.rows), label)
            self.assertTrue(url.startswith("https://"))
            self.assertTrue(set(kinds.split()) <= find.HINTS.keys())
            self.assertLessEqual(int(start), int(end))
