"""Offline search coverage and evidence boundaries for the local catalogue."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import find_sources as finder


class FindSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = (finder.REFERENCES / "seed-sources.md").read_text(encoding="utf-8")
        cls.routes = (finder.REFERENCES / "regional-source-routes.md").read_text(encoding="utf-8")
        cls.rows = list(finder.catalogue(cls.catalogue))

    def run_cli(self, *args, status=0):
        with tempfile.TemporaryDirectory() as case:
            cmd = [sys.executable, "-I", str(Path(finder.__file__).resolve()), *args]
            result = subprocess.run(cmd, cwd=case, capture_output=True)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertFalse(list(Path(case).iterdir()))
            return result.stdout.decode("utf-8").splitlines()

    def test_indexed_and_shared_routes_keep_all_locator_lines(self):
        for region, expected, other in (
            ("belarus", ["Janka", "Zhnivo", "СОДД", "Shappoff"], "UaRoots"),
            ("ukraine", ["Duck Inspector", "UaRoots", "ЦДІАК", "ДАДнО"], "Janka"),
        ):
            with self.subTest(region=region):
                _, *lines = self.run_cli("--region", region, "--record", "parish", "--year", "1888")
                short = "\n".join(lines)
                for label in expected + ["FamilySearch", "Geneteka", "Яндекс"]:
                    self.assertIn(label, short)
                self.assertNotIn(other, short)
                ids = {int(line.split(":")[0]) for line in lines}
                labels = finder.regional_labels(self.routes, region)
                self.assertEqual(ids, {r.line for r in self.rows if r.label in labels})
                self.assertEqual(len(lines), len(ids))

    def test_combined_shortlist_and_selected_details(self):
        args = ["--region", "belarus", "--region", "ukraine"]
        lines = self.run_cli(*args)[1:]
        labels = set.union(*(finder.regional_labels(self.routes, r) for r in finder.REGIONS))
        self.assertCountEqual([line.split("|")[1].strip() for line in lines], labels)
        numbers = [line.split(":")[0] for line in lines if "Janka" in line or "UaRoots" in line]
        self.assertEqual(len(numbers), 2)
        details = self.run_cli("--lines", *numbers, numbers[0])[1:]
        self.assertEqual(details, [n + ": " + self.catalogue.splitlines()[int(n) - 1] for n in numbers])
        quarantine = next(i for i, line in enumerate(self.catalogue.splitlines(), 1)
                          if line.startswith("| B/Q"))
        for bad in ([str(quarantine)], ["0"], ["--region", "belarus"]):
            self.assertEqual(self.run_cli("--lines", *numbers, *bad, status=2), [])

    def test_literal_search_beyond_routes_preserves_full_rows(self):
        lines = self.run_cli("--region", "belarus", "--full", "ниаб", "1781")[1:]
        actual = [line.split(": ", 1)[1] for line in lines]
        self.assertTrue(any("Могилёвская" in line for line in actual))
        self.assertCountEqual(actual, [row.raw for row in self.rows
                                       if "ниаб" in row.raw.casefold() and "1781" in row.raw])
        self.assertEqual(len(self.run_cli("no-such-source[.*]")), 1)

    def test_quarantine_including_mixed_classes_is_never_returned(self):
        text = "| A/B | ok | url | note |\n| B/Q | risk | url | note |\n| Q | risk | url | note |"
        rows = list(finder.catalogue(text))
        self.assertEqual([r.label for r in rows], ["ok"])
        self.assertFalse(finder.search(rows, ["risk"]))
        with self.assertRaises(ValueError):
            finder.search(rows, [], labels={"ok", "risk"})
        with self.assertRaises(ValueError):
            finder.regional_labels(self.routes.split("## Cross-regional")[0], "ukraine")

    def test_year_and_record_hints_only_reorder(self):
        text = """| A | НИАБ, ф. 1781 | url | Verified 1897 г. |
| A | Census 1897 г. | url | other |
| B | Фонд | url | Ревізії |
| B | Ревизии 1780–1782 | url | note |"""
        rows = list(finder.catalogue(text))
        self.assertEqual(finder.search(rows, ["url"], "revision", 1781),
                         [rows[3], rows[2], rows[0], rows[1]])
        self.assertEqual(finder.search(rows, ["url"], year=1897)[0], rows[1])
        self.assertFalse(finder.priority(rows[0], None, 1781)[1])
        self.assertTrue(finder.priority(rows[3], None, 1782)[1])
        self.assertFalse(finder.priority(rows[3], None, 1783)[1])
        publication = rows[0]._replace(label="Справочная книга (1913)")
        self.assertTrue(finder.priority(publication, None, 1913)[1])
        self.assertFalse(finder.priority(publication, None, 1914)[1])

    def test_local_handwriting_route(self):
        for region in ("ukraine", "belarus"):
            labels = finder.regional_labels(self.routes, region)
            for query in ("рукописи фамилия", "рукописные метрики фамилии", "пошук прізвищ у рукописних метриках",
                          "handwritten parish registers surname"):
                with self.subTest(region=region, query=query):
                    hits = finder.suggestions(self.rows, [query], None, None, labels)
                    self.assertTrue(any("deephoard.org" in row.url and row.label in labels
                                        for row in hits[:3]), [r.label for r in hits[:3]])

    def test_suggest_ranks_topics_and_places_without_changing_literal_lookup(self):
        examples = [
            ("Россия метрики Воронеж", None, "tilda.ws/russia_am"),
            ("Россия метрики Тула", None, "tilda.ws/russia_nya"),
            ("WorldCat библиотеки", None, "search.worldcat.org"),
            ("ревизские сказки купцов Москвы", None, "svrt.ru/naydenov/"),
            ("региональные генеалогические общества", None, "r-g-f.ru/contact"),
            ("метрычныя кнігі Магілёў", "belarus", "tilda.ws/belarus"),
            ("метричні книги Дніпропетровська область", "ukraine", "tilda.ws/ukraine"),
            ("Бабайківка парафія", "ukraine", "otkudarodom.ua"),
            ("архив Мурманска", None, "aisdafmo.gov-murman.ru"),
            ("партизани України", "ukraine", "memory-book.ua"),
            ("prisoner of war camps Belarus", "belarus", "Lager%20Belarus_ru.pdf"),
            ("ветеран Бессмертный полк", None, "polkrf.ru"),
            ("награды партизан", "belarus", "nagrady-partizan"),
            ("солдатский медальон", None, "imena-iz-soldatskih-medalonov"),
            ("військовополонені в Норвегії", None, "krigsgraver.no"),
            ("WWI losses", None, "1914.svrt.ru"),
            ("георгиевский кавалер", None, "1914-4.htm"),
            ("из Ленинграда эвакуировали в Томск", None, "tomica.ru/evacuated"),
            ("из Ленинграда эвакуировали в Томск", None, "evacuation.spbarchives.ru"),
            ("Село Бабайковка Новомосковского уезда", "ukraine", "otkudarodom.ua"),
            ("военные моряки описи флота", None, "rgavmf.ru"),
            ("партизанское движение награждение отряда", None, "nagrady-partizan"),
            ("картотека эвакуированных", None, "evacuation.spbarchives.ru"),
            ("эвакуированные Саратов", None, "forum.vgd.ru"),
        ]
        for query, region, expected in examples:
            with self.subTest(query=query, expected=expected):
                labels = finder.regional_labels(self.routes, region) if region else set()
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(expected in row.url for row in hits[:5]))
        self.assertFalse(finder.search(self.rows, ["из Ленинграда эвакуировали в Томск"]))

    def test_suggestions_for_mixed_languages_and_destinations(self):
        examples = [
            ("метрычныя кнігі Гродзенскай губерні", "niab-grodno.by"),
            ("перапіс насельніцтва Беларусі", "metrics.tilda.ws/perepis1897"),
            ("Lithuanian Jewish records", "litvaksig.org"),
            ("погибшие красноармейцы", "obd-memorial.ru"),
            ("латвийские церковные книги", "raduraksti.arhivi.lv"),
            ("шлюб на Полтавщині", "e-resource.poltava.archives.gov.ua"),
            ("Lutheran baptism registers in Riga", "raduraksti.arhivi.lv"),
            ("про купцов в памятных книжках Томска", "nlr.ru/elibrarypro/memo/RA5888/"),
            ("картки поранених у російській армії", "gwar.mil.ru"),
            ("Evacuation to Tashkent", "evacuation.archive.uz"),
            ("metryki parafii w Wilnie", "epaveldas.lt"),
            ("Купечество в Одессе", "archive.od.gov.ua"),
            ("парафії Поділля", "dahmo.gov.ua"),
            ("Підпілля та партизани", "memory-book.ua"),
            ("ревизии Курской губернии", "archive.rkursk.ru"),
            ("revision lists Minsk", "niab.by"),
            ("Soviet POWs in German captivity", "stsg.de"),
            ("Hungarian POW in Soviet custody", "mnl.gov.hu"),
        ]
        for query, domain in examples:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, set())
                self.assertTrue(any(domain in r.url for r in hits[:3]), hits[:3])
        self.assertFalse(finder.concepts("Подольск") & finder.concepts("Поділля"))
        self.assertEqual(finder.concepts("перапіс"), finder.concepts("census"))
        self.assertFalse(finder.concepts("перапіс") & finder.concepts("переписка"))

    def test_ukrainian_routes_by_question_without_provider_names(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        cases = [
            ("переселенці прізвище", "https://koreni.org.ua/"),
            ("пошук прізвища в українських таблицях", "https://koreni.org.ua/"),
            ("Волинь нагородження селян", "442.uagenealogy.com"),
            ("ЦДІАК ф. 442", "442.uagenealogy.com"),
            ("історія села Київщина", "mistok.wiki"),
            ("Podolia Sharhorod", "sharhoroots.koreni.org.ua"),
            ("волонтерські копії справ Україна", "sites.google.com/view/covidscansharing"),
            ("Ukrainian machine transcriptions", "nyshporka.online/supriaha"),
            ("Голубівка Бердичівський повіт", "nyshporka.online/supriaha"),
            ("Голинчинцы", "sharhoroots.koreni.org.ua"),
            ("ф. Р-6478", "https://koreni.org.ua/"),
        ]
        for query, url in cases:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(url in row.url and row.label in labels for row in hits[:5]),
                                [row.label for row in hits[:5]])

    def test_household_case_and_press_routes(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        for query, site in [
            ("Джурин Ямпольский уезд Подолия ревизские сказки", "davio.gov.ua"),
            ("Подолия исповедные росписи", "davio.gov.ua"),
            ("Киевская губерния подкидыши опека", "archium.cdiak.archives.gov.ua"),
            ("Kyiv guardianship", "ck.archives.gov.ua"),
            ("другий шлюб зникнення першої дружини", "archium.cdiak.archives.gov.ua"),
            ("киевские газеты 1906", "commons.wikimedia.org"),
            ("газети Києва 1906", "commons.wikimedia.org"),
            ("Рада Київ 1906", "Category:Rada,_1906"),
            ("Львів періодика", "libraria.ua"),
            ("Поділля Ямпільський повіт ревізькі казки", "ДАХмО/226/79"),
            ("Kyiv newspapers", "libraria.ua"),
        ]:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(site in row.url and row.label in labels for row in hits[:3]),
                                [row.label for row in hits[:3]])

    def test_press_search_preserves_gazetteers_and_separates_guardianship(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        for word in ("газетир", "газетир містечок"):
            hits = finder.suggestions(self.rows, [word], None, None, labels)
            self.assertIn("jewishgen.org", hits[0].url)
        self.assertFalse(finder.concepts("газетир") & finder.concepts("газеты"))
        self.assertFalse(finder.concepts("Guardian newspaper") & finder.concepts("опіка"))
        self.assertEqual(finder.concepts("Києва"), finder.concepts("Київ"))

    def test_explicit_fond_numbers_are_not_dates_or_global_ids(self):
        rows = list(finder.catalogue(
            "| A | Перший фонд 1924 | url | Опис 1 |\n"
            "| A | Інший | url | Ф. № 1924 |\n"
            "| B | Series | url | 1924 г., фонд 19240 |\n"
            "| B | Даты | url | Описание фонда 1924–1925 годов |\n"
            "| B | Дати | url | Матеріали фонду 1924 року |\n"
            "| B | Справи | url | Ф. 1924-а |\n"
            "| A | Other | url | [ref](fonds-1924.md) |\n"
        ))
        for term in ("ф.1924", "фонду 1924", "fond 1924"):
            self.assertEqual(finder.suggestions(rows, [term], None, None, set()), rows[:2])
        self.assertEqual(finder.suggestions(rows, ["Інший fond 1924"], None, None, set()), rows[1::-1])
        self.assertEqual(finder.search(rows, ["1924"]), rows)
        with self.assertRaises(ValueError):
            finder.suggestions(rows, ["1924"], None, None, set())

    def test_keep_fond_prefix_and_original_script(self):
        self.assertEqual(finder.concepts("ф. Р-5372"), finder.concepts("фонду № р-5372"))
        for other in ("ф. 5372", "ф. И-5372", "ф. P-5372"):
            self.assertFalse(finder.concepts("ф. Р-5372") & finder.concepts(other))

    def test_inventory_inflections_are_not_descriptions(self):
        for word in ("опис", "опись", "описей", "описів", "описами", "inventories"):
            self.assertEqual(finder.concepts(word), finder.concepts("описи"))
        self.assertFalse(finder.concepts("описание описання") & finder.concepts("опис"))

    def test_specific_records_can_outrank_broad_geography(self):
        rows = list(finder.catalogue(
            "| A | Birth records | url | Россия |\n"
            "| A | Parish books | url | Россия |\n"
            "| B | Census | url | Россия |\n"
            "| B | Casualties | url | Списки раненых |\n"
        ))
        hits = finder.suggestions(rows, ["wounded soldiers Russia"], None, None, set())
        self.assertEqual(hits[0], rows[-1])

    def test_missing_in_action_is_a_phrase_and_not_a_conflict(self):
        for term in ("зник безвісти", "пропал без вести", "без вести пропавшие", "missing in action"):
            hits = finder.suggestions(self.rows, [term], None, None, set())
            urls = [row.url for row in hits[:5]]
            for site in ("obd-memorial.ru", "pamyat-naroda.ru", "1914.svrt.ru"):
                self.assertTrue(any(site in url for url in urls), (term, urls))
        hits = finder.suggestions(self.rows, ["пропала без вести в Первую мировую"], None, None, set())
        self.assertIn("1914.svrt.ru", hits[0].url)

    def test_suggestions_match_captions_but_not_shared_reference_paths(self):
        rows = list(finder.catalogue(
            "| B | Some region | url | See [route](regions-uzbekistan.md) and `other-uzbekistan.md` |\n"
            "| A | Index | url | [Узбекистан](regions.md) |\n"
        ))
        self.assertEqual(finder.suggestions(rows, ["Uzbekistan"], None, None, set()), rows[1:])
        self.assertEqual(finder.search(rows, ["uzbekistan"]), rows[:1])

    def test_suggestions_distinguish_partial_matches_and_expand_original_rows(self):
        args = ["--suggest", "пленные", "Норвегия", "--limit", "2"]
        header, *hits = self.run_cli(*args)
        self.assertIn("partial matches", header)
        self.assertEqual(len(hits), 2)
        self.assertIn("krigsgraver.no", hits[0])
        ids = [line.split(":")[0] for line in hits]
        self.assertEqual(self.run_cli(*args, "--full")[1:], self.run_cli("--lines", *ids)[1:])
        self.assertEqual(len(self.run_cli("--suggest", "unmatchedtopichere")), 1)

    def test_suggestions_ignore_urls_and_quarantine(self):
        text = ("| B | Index | https://example.org/stalag | See https://example.org/stalag |\n"
                "| B/Q | Stalag | link | note |\n| Q | POW | link | note |\n"
                "| A | Шталаг | link | note |\n| B | Power | link | note |")
        rows = list(finder.catalogue(text))
        hits = finder.suggestions(rows, ["stalag POW POW"], None, None, set())
        self.assertEqual([r.label for r in hits], ["Шталаг"])
        with self.assertRaises(ValueError):
            finder.suggestions(rows, ["stalag"], None, None, {"Stalag"})

    def test_bad_arguments_do_not_dump_the_catalogue(self):
        for args in ([], [" "], ["--region", "unknown"], ["Janka", "--year", "18"],
                     ["Janka", "--limit", "2"], ["--suggest", "parish", "--limit", "0"],
                     ["--suggest", "--lines", "16"], ["--suggest", "1941"], ["--suggest", "--region", "ukraine"]):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args, status=2), [])


if __name__ == "__main__":
    unittest.main()
