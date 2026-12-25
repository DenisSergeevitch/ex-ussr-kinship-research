"""Поиск по машинному распознаванию: нормализация, форматы страниц, ранжирование."""

from __future__ import annotations

import contextlib
import argparse
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.htr_search import (
    default_edits,
    is_latin_term,
    main,
    normalize,
    normalize_latin,
    parse_terms,
    read_lines,
    search_page,
    searchable,
    stem,
    substring_distance,
)

PAGE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15">
  <Page imageFilename="0007.jpg" imageWidth="100" imageHeight="100">
    <TextRegion id="r1">
      <TextLine id="l1"><TextEquiv><Unicode>Мѣщанинъ Иванъ Пе-</Unicode></TextEquiv></TextLine>
      <TextLine id="l2"><TextEquiv><Unicode>тровъ Сидорчукъ</Unicode></TextEquiv></TextLine>
      <TextEquiv><Unicode>Мѣщанинъ Иванъ Петровъ Сидорчукъ</Unicode></TextEquiv>
    </TextRegion>
  </Page>
</PcGts>
"""

ALTO_XML = """<?xml version="1.0" encoding="UTF-8"?>
<alto xmlns="http://www.loc.gov/standards/alto/ns-v4#"><Layout><Page><PrintSpace>
  <TextBlock><TextLine><String CONTENT="Сынъ"/><String CONTENT="Ѳеодоръ"/></TextLine></TextBlock>
</PrintSpace></Page></Layout></alto>
"""


class Normalization(unittest.TestCase):
    def test_folds_prereform_ukrainian_and_latin_lookalikes(self):
        self.assertEqual(normalize("Ѳеодоръ"), "феодор")
        self.assertEqual(normalize("Мѣщанинъ"), "мещанин")
        self.assertEqual(normalize("Гончарук-Лисенко"), "гончаруклисенко")
        self.assertEqual(normalize("Сидорчукова Ганна Їжакова"), "сидорчуковаганнаижакова")
        self.assertEqual(normalize("Iванъ"), "иван")  # латинская I вместо кириллической
        self.assertEqual(normalize("Сидоровскій"), normalize("Сидоровский"))

    def test_stem_removes_adjective_surname_endings(self):
        self.assertEqual(stem(normalize("Сидоровская")), "сидоровск")
        self.assertEqual(stem(normalize("Сидоровскаго")), "сидоровск")
        self.assertEqual(stem(normalize("Сидоровська")), "сидоровск")
        self.assertEqual(stem(normalize("Петрова")), "петров")
        self.assertEqual(stem(normalize("Хая")), "хая")

    def test_default_edits_are_strict_for_short_stems(self):
        self.assertEqual(default_edits("хана"), 0)
        self.assertEqual(default_edits("петров"), 1)
        self.assertEqual(default_edits("сидорчук"), 2)

    def test_substring_distance(self):
        self.assertEqual(substring_distance("петров", "иванпетровсидорчук"), 0)
        self.assertEqual(substring_distance("сидорчук", "иванпетровсидарчук"), 1)
        self.assertEqual(substring_distance("", "что угодно"), 0)


class Formats(unittest.TestCase):
    def write(self, tmp: str, name: str, text: str) -> Path:
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_page_xml_reads_lines_not_region_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            lines = read_lines(self.write(tmp, "0007.xml", PAGE_XML), ["text"])
        self.assertEqual(lines, [["Мѣщанинъ Иванъ Пе-"], ["тровъ Сидорчукъ"]])

    def test_alto(self):
        with tempfile.TemporaryDirectory() as tmp:
            lines = read_lines(self.write(tmp, "p1.xml", ALTO_XML), ["text"])
        self.assertEqual(lines, [["Сынъ Ѳеодоръ"]])

    def test_json_with_several_reading_variants(self):
        data = [{"text": "Ивань Петрав", "alt": "Иванъ Петровъ"}, {"text": ""}, "Сидорчукъ"]
        with tempfile.TemporaryDirectory() as tmp:
            lines = read_lines(self.write(tmp, "p.json", json.dumps(data, ensure_ascii=False)), ["text", "alt"])
        self.assertEqual(lines, [["Ивань Петрав", "Иванъ Петровъ"], ["Сидорчукъ"]])

    def test_xml_with_doctype_is_rejected(self):
        hostile = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><PcGts/>'
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ET.ParseError):
                read_lines(self.write(tmp, "bad.xml", hostile), ["text"])

    def test_utf16_xml_doctype_is_rejected_before_entity_expansion(self):
        hostile = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE PcGts [<!ENTITY a "Петров">]><PcGts><Page><TextLine><TextEquiv><Unicode>&a;</Unicode></TextEquiv></TextLine></Page></PcGts>'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.xml"
            path.write_bytes(hostile.encode("utf-16"))
            with self.assertRaisesRegex(ET.ParseError, "DOCTYPE/ENTITY"):
                read_lines(path, ["text"])

    def test_json_wrong_shapes_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for data in [None, 17, "Петров", {"lines": "Петров"}, [17],
                         {"pages": []}, [{"text": ["Петров"]}], [{"other": "Петров"}]]:
                with self.subTest(data=data):
                    path = self.write(tmp, "bad.json", json.dumps(data, ensure_ascii=False))
                    with self.assertRaises(ValueError):
                        read_lines(path, ["text"])
            self.assertEqual(read_lines(self.write(tmp, "empty.json", '["", {"text": ""}]'), ["text"]), [])

    def test_page_xml_keeps_alternate_line_readings(self):
        xml = PAGE_XML.replace('<Unicode>Мѣщанинъ Иванъ Пе-</Unicode></TextEquiv>',
                               '<Unicode>Мѣщанинъ Иванъ Пе-</Unicode></TextEquiv><TextEquiv><Unicode>Сынъ Пе-</Unicode></TextEquiv>')
        with tempfile.TemporaryDirectory() as tmp:
            lines = read_lines(self.write(tmp, "alternates.xml", xml), ["text"])
        self.assertEqual(lines[0], ["Мѣщанинъ Иванъ Пе-", "Сынъ Пе-"])

    def test_xml_does_not_combine_multiple_pages(self):
        xml = '<alto><Layout><Page/><Page/></Layout></alto>'
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "одну страницу"):
                read_lines(self.write(tmp, "pages.xml", xml), ["text"])

    def test_txt_accepts_a_page_terminator_but_not_multiple_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, "page.txt", "Cedarville\nMaplebrook\n\f\n")
            self.assertEqual(read_lines(path, ["text"]), [["Cedarville"], ["Maplebrook"]])
            for content in ("Cedarville\n\fMaplebrook\n\f", "\fMaplebrook", "Cedarville\f\f"):
                with self.subTest(content=content), self.assertRaisesRegex(ValueError, "одну страницу"):
                    read_lines(self.write(tmp, "pages.txt", content), ["text"])


class Search(unittest.TestCase):
    def test_hyphenated_name_is_joined_across_lines(self):
        texts = [n for n, _ in searchable([["Иванъ Пе-"], ["тровъ"]])]
        self.assertIn("иванпе" + "тров", texts)

    def test_soft_and_double_hyphens_join_lines(self):
        for hyphen in ("\u00ad", "⸗"):
            with self.subTest(hyphen=f"U+{ord(hyphen):04X}"):
                result = search_page("p1", [[f"Сидор{hyphen}"], ["чукъ"]], parse_terms(["Сидорчук"]), 0)
                self.assertIn("Сидорчук", result.terms)
                result = search_page("p2", [[f"Joh. Schön{hyphen}"], ["feld"]], parse_terms(["Schönfeld"]), 0)
                self.assertIn("Schönfeld", result.terms)

    def test_alto_soft_hyphen_element_joins_lines(self):
        xml = ALTO_XML.replace(
            '<String CONTENT="Ѳеодоръ"/></TextLine>',
            '<String CONTENT="Сидор"/><HYP CONTENT="&#xAD;"/></TextLine>'
            '<TextLine><String CONTENT="чукъ"/></TextLine>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p1.xml"
            path.write_text(xml, encoding="utf-8")
            lines = read_lines(path, ["text"])
        result = search_page("p1", lines, parse_terms(["Сидорчук"]), 0)
        self.assertIn("Сидорчук", result.terms)

    def test_hyphenated_reading_can_join_an_alternate_next_line(self):
        terms = parse_terms(["Сидорчук"])
        result = search_page("p1", [["Сидор-"], ["тьк", "чук"]], terms, 0)
        self.assertIn("Сидорчук", result.terms)

    def test_terms_with_variants_and_ranking(self):
        terms = parse_terms(["Сидорчук|Сидорчик", "Петров", "Марфа"])
        full = search_page("a", [["Мѣщанинъ Иванъ Пе-"], ["тровъ Сидарчукъ"]], terms, None)
        partial = search_page("b", [["Марѳа Кузьмина"]], terms, None)
        self.assertEqual(set(full.terms), {"Сидорчук", "Петров"})
        self.assertEqual(full.terms["Сидорчук"][0], 1)
        self.assertGreater(full.score, partial.score)

    def test_short_terms_are_rejected(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_terms(["Ия"])

    def test_duplicate_labels_or_normalized_terms_are_rejected(self):
        for values in [["Петров", "Петровъ"], ["Иван|Пётр", "Иван|Егор"]]:
            with self.subTest(values=values), self.assertRaises(argparse.ArgumentTypeError):
                parse_terms(values)

    def test_cli_reports_pages_without_text_and_min_terms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "0001.txt").write_text("Сынъ Петръ\nотецъ Иванъ Сидорчукъ\n", encoding="utf-8")
            (root / "0002.txt").write_text("Дочь Марія\n", encoding="utf-8")
            (root / "0003.txt").write_text("", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main([str(root), "--term", "Сидорчук", "--term", "Петр", "--min-terms", "2", "--json"])
            result = json.loads(out.getvalue())
        self.assertEqual(result["pages_total"], 3)
        self.assertEqual(result["pages_without_text"], [str(root / "0003.txt")])
        self.assertEqual([m["page"] for m in result["matches"]], ["0001"])

    def test_multi_term_page_hit_preserves_separate_matching_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "0001.txt"
            page.write_text("Акт 1: отец Илья.\nАкт 2: мать Анна.\nАкт 3: деревня Лесная.\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(page), "--term", "Илья", "--term", "Анна", "--term", "Лесная",
                               "--min-terms", "3", "--max-edits", "0", "--json"])
            result = json.loads(out.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual(result["pages_matched"], 1)
        terms = result["matches"][0]["terms"]
        self.assertIn("Акт 1", terms["Илья"]["line"])
        self.assertIn("Акт 2", terms["Анна"]["line"])
        self.assertIn("Акт 3", terms["Лесная"]["line"])

    def test_cli_reports_partial_failure_and_preserves_valid_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.txt"
            good.write_text("Петров", encoding="utf-8")
            (root / "bad.json").write_text('{"lines": 17}', encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(root), str(root / "missing.txt"), "--term", "Петров", "--json"])
            result = json.loads(out.getvalue())
        self.assertEqual(status, 1)
        self.assertEqual(result["pages_with_text"], 1)
        self.assertEqual(len(result["pages_failed"]), 1)
        self.assertEqual(len(result["input_errors"]), 1)
        self.assertEqual(result["matches"][0]["source_file"], str(good))

    def test_cli_reports_directory_without_recognized_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.txt"
            good.write_text("Петров", encoding="utf-8")
            scans = root / "scans"
            scans.mkdir()
            (scans / "page.jpg").touch()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(root), str(scans), "--term", "Петров", "--json"])
            result = json.loads(out.getvalue())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main([str(scans), "--term", "Петров", "--json"])
        self.assertEqual(exc.exception.code, 2)
        self.assertEqual(status, 1)
        self.assertEqual(result["pages_total"], 1)
        self.assertEqual(result["matches"][0]["source_file"], str(good))
        self.assertEqual(len(result["input_errors"]), 1)
        self.assertIn(str(scans), result["input_errors"][0])

    def test_cli_rejects_unpaired_surrogates_and_keeps_other_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "good.txt").write_text("Петров", encoding="utf-8")
            for name, data in [("string.json", {"lines": ["Петров" + chr(0xd800)]}),
                               ("field.json", {"lines": [{"text": "Петров" + chr(0xd800)}]})]:
                (root / name).write_text(json.dumps(data), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(root), "--term", "Петров", "--json"])
            out.getvalue().encode("utf-8")
            result = json.loads(out.getvalue())
        self.assertEqual(status, 1)
        self.assertEqual(result["pages_with_text"], 1)
        self.assertEqual(len(result["pages_failed"]), 2)
        self.assertEqual(result["pages_matched"], 1)

    def test_cli_deduplicates_files_and_distinguishes_matching_basenames(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name in ["a", "b"]:
                folder = Path(tmp) / name
                folder.mkdir()
                path = folder / "0001.txt"
                path.write_text("Петров", encoding="utf-8")
                paths.append(path)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(paths[0].parent), str(paths[0]), str(paths[1]), "--term", "Петров", "--top", "1", "--json"])
            result = json.loads(out.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual(result["pages_total"], 2)
        self.assertEqual(set(result["files_with_text"]), set(map(str, paths)))
        self.assertEqual(result["pages_matched"], 2)
        self.assertEqual(result["matches_shown"], 1)

    def test_latin_terms_keep_all_letters(self):
        self.assertEqual(normalize_latin("Wiese"), "wiese")
        self.assertEqual(normalize_latin("Józef Wiśniewski"), "jozefwisniewski")
        self.assertEqual(normalize_latin("Grzegorz Małecki, Strauß"), "grzegorzmaleckistrauss")
        self.assertTrue(is_latin_term("Wiese"))
        self.assertTrue(is_latin_term("Kowalewski"))
        self.assertFalse(is_latin_term("Визе"))
        terms = parse_terms(["Wiese", "Grzegorz", "Schwarz"])
        self.assertEqual([t.latin_patterns for t in terms], [["wiese"], ["grzegorz"], ["schwarz"]])
        self.assertEqual([t.patterns for t in terms], [[], [], []])

    def test_latin_term_finds_latin_record_without_false_positive(self):
        terms = parse_terms(["Wiese", "Rosenstein"])
        hit = search_page("1", [["Johann Wiese und Maria geb. Rosenstein"]], terms, None)
        self.assertEqual(set(hit.terms), {"Wiese", "Rosenstein"})
        self.assertEqual(hit.terms["Wiese"][0], 0)
        miss = search_page("2", [["Getauft: Anna, Tochter des Peter Ziegel und Maria"]], terms, None)
        self.assertEqual(miss.terms, {})

    def test_latin_term_tolerates_ocr_errors_and_polish_adjective_endings(self):
        terms = parse_terms(["Rosenstein", "Wiśniewski"])
        hit = search_page("1", [["Maria geb. Rosenstain"], ["Józefa Wisniewska"]], terms, None)
        self.assertEqual(hit.terms["Rosenstein"][0], 1)
        self.assertEqual(hit.terms["Wiśniewski"][0], 0)

    def test_mixed_variants_search_both_scripts(self):
        terms = parse_terms(["Визе|Wiese"])
        self.assertEqual(terms[0].patterns, ["визе"])
        self.assertEqual(terms[0].latin_patterns, ["wiese"])
        self.assertTrue(search_page("1", [["Иоганнъ Визе"]], terms, None).terms)
        self.assertTrue(search_page("2", [["Johann Wiese"]], terms, None).terms)

    def test_cyrillic_term_still_reads_latin_homoglyphs(self):
        terms = parse_terms(["Петров"])
        self.assertTrue(search_page("1", [["Пeтpoв"]], terms, None).terms)

    def test_latin_normalization_does_not_join_around_other_letters(self):
        terms = parse_terms(["Wiese"])
        for raw in ("Wie Москва se", "WieМоскваse"):
            with self.subTest(raw=raw):
                self.assertEqual(search_page("p", [[raw]], terms, 0).terms, {})
                self.assertEqual(search_page("p", [[raw]], terms, None).terms, {})
        self.assertEqual(search_page("p", [["Wie Москва-"], ["se"]], terms, 0).terms, {})
        self.assertNotEqual(normalize_latin("Đore"), normalize_latin("ore"))
        self.assertEqual(search_page("p", [["ore"]], parse_terms(["Đore"]), 0).terms, {})

    def test_compatibility_and_decomposed_latin_terms_match(self):
        for query in ("Ｗｉｅｓｅ", "𝑾𝒊𝒆𝒔𝒆", "Wiese"):
            with self.subTest(query=query):
                term = parse_terms([query])[0]
                self.assertEqual(term.latin_patterns, ["wiese"])
                self.assertEqual(search_page("p", [["Wiese"]], [term], 0).terms[query][0], 0)
        query = "Wis\u0301niewski"
        terms = parse_terms([query])
        self.assertEqual(search_page("p", [["Wiśniewski"]], terms, 0).terms[query][0], 0)

    def test_latin_majority_cyrillic_confusables_keep_existing_path(self):
        term = parse_terms(["Пeтpob"])[0]
        self.assertEqual(term.patterns, ["петров"])
        self.assertEqual(term.latin_patterns, [])
        self.assertEqual(search_page("p", [["Петров"]], [term], 0).terms[term.label][0], 0)

    def test_cli_latin_json_keeps_raw_evidence_and_effective_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = "Johann Wiese und Maria"
            (root / "hit.txt").write_text(raw, encoding="utf-8")
            (root / "miss.txt").write_text("Wie Москва se", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(root), "--term", "Ｗｉｅｓｅ", "--max-edits", "0", "--json"])
            result = json.loads(out.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual(result["pages_matched"], 1)
        self.assertEqual(result["terms"][0]["latin_patterns"], ["wiese"])
        self.assertEqual(result["terms"][0]["edit_limits"], {"wiese": 0})
        self.assertEqual(result["matches"][0]["terms"]["Ｗｉｅｓｅ"], {"edits": 0, "line": raw})

    def run_known(self, root, *flags):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = main([str(root), "--term", "Сидорчук", *flags])
        return status, out.getvalue()

    def test_known_page_accepts_equivalent_input_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "p1.txt").write_text("Иванъ Сидорчукъ", encoding="utf-8")
            status, raw = self.run_known(root, "--known-page", str(root) + "/./p1.txt", "--json")
        self.assertEqual(status, 0)
        known = json.loads(raw)["known_pages"]
        self.assertEqual(known["found"], 1)
        self.assertEqual(known["not_in_input"], [])

    def test_known_pages_separate_search_misses_from_recognition_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, text in {"p1": "Иванъ Сидорчукъ", "p2": "Сидорчукъ Петръ", "p3": "Сндрчнх", "p4": ""}.items():
                (root / f"{name}.txt").write_text(text, encoding="utf-8")
            labels = ["p1", "p2.txt", str(root / "p1.txt"), "p3", "p4", "p9"]
            flags = [part for label in labels for part in ("--known-page", label)]
            status, raw = self.run_known(root, *flags, "--top", "1", "--json")
            text_status, text = self.run_known(root, *flags, "--top", "1")
        known = json.loads(raw)["known_pages"]
        self.assertEqual((status, text_status), (0, 0))
        self.assertEqual((known["found"], known["searchable"]), (2, 3))
        self.assertEqual([len(known["shown"]), len(known["below_top"])], [1, 1])
        self.assertEqual([Path(x).stem for x in known["missed"]], ["p3"])
        self.assertEqual([Path(x).stem for x in known["no_text"]], ["p4"])
        self.assertEqual(known["not_in_input"], ["p9"])
        self.assertIn("найдено 2 из 3", text)

    def test_known_page_control_without_searchable_pages_is_not_zero_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "p1.txt").write_text("Иванъ", encoding="utf-8")
            _, text = self.run_known(root, "--known-page", "p7")
            _, plain = self.run_known(root, "--json")
        self.assertIn("Контроль не состоялся", text)
        self.assertNotIn("known_pages", json.loads(plain))

    def test_known_page_with_same_name_in_two_folders_needs_a_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("a", "b"):
                (root / folder).mkdir()
                (root / folder / "p1.txt").write_text("Сидорчукъ", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main([str(root / "a"), str(root / "b"), "--term", "Сидорчук", "--json",
                      "--known-page", "p1", "--known-page", str(root / "b" / "p1.txt")])
        known = json.loads(out.getvalue())["known_pages"]
        self.assertEqual(known["ambiguous"], ["p1"])
        self.assertEqual((known["found"], known["searchable"]), (1, 1))

    def test_compare_images_equal_totals_do_not_imply_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scans = root / "scans"
            scans.mkdir()
            for name in ("001.JPG", "002.tif", "003.png", "004.jpeg", "005.tiff"):
                (scans / name).touch()  # No image decoder or valid pixels needed.
            (root / "001.txt").write_text("Сидорчукъ", encoding="utf-8")
            (root / "002.txt").write_text("   ", encoding="utf-8")
            (root / "003.json").write_text("{", encoding="utf-8")
            (root / "004.txt").write_text("Іван", encoding="utf-8")
            (root / "5.txt").write_text("Сидорчукъ", encoding="utf-8")
            status, raw = self.run_known(root, "--compare-images", str(scans), "--known-page",
                                         "001", "--top", "0", "--json")
            output = json.loads(raw)
            report = output["image_comparison"]
            self.assertEqual(status, 1)
            self.assertEqual((report["images"], output["pages_total"]), (5, 5))
            self.assertEqual(report["with_text"], [str(scans / "001.JPG"), str(scans / "004.jpeg")])
            self.assertEqual(report["missing"], [str(scans / "005.tiff")])
            self.assertEqual(report["empty"], [str(scans / "002.tif")])
            self.assertEqual(report["failed"], [str(scans / "003.png")])
            self.assertEqual(report["unpaired_text"], [str(root / "5.txt")])
            self.assertEqual(output["known_pages"]["below_top"], [str(root / "001.txt")])
            self.assertEqual(output["pages_matched"], 2)

    def test_compare_images_requires_unique_stems_on_both_sides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a.jpg", "a.png", "b.jpg", "C.jpg", "other.pdf"):
                (root / name).touch()
            for name in ("a.txt", "b.txt", "c.txt"):
                (root / name).write_text("Сидорчук", encoding="utf-8")
            (root / "b.json").write_text("[]", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "ignored.jpg").touch()
            status, raw = self.run_known(root, "--compare-images", str(root), "--json")
            report = json.loads(raw)["image_comparison"]
            self.assertEqual(status, 0)
            self.assertEqual(report["images"], 4)
            self.assertEqual(report["with_text"], [])
            self.assertEqual(report["missing"], [str(root / "C.jpg")])
            self.assertEqual(report["unpaired_text"], [str(root / "c.txt")])
            self.assertEqual([(len(g["images"]), len(g["texts"])) for g in report["ambiguous"]],
                             [(2, 1), (1, 2)])
            _, plain = self.run_known(root, "--json")
            self.assertNotIn("image_comparison", json.loads(plain))

    def test_declared_image_can_contradict_matching_filenames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("001.jpg", "002.WEBP", "0007.webp"):
                (root / name).touch()
            (root / "001.xml").write_text(PAGE_XML, encoding="utf-8")
            (root / "0007.xml").write_text(PAGE_XML, encoding="utf-8")
            alto = ALTO_XML.replace("<Layout>", "<Description><sourceImageInformation>"
                                    r"<fileName>C:\book\003.tif</fileName>"
                                    "</sourceImageInformation></Description><Layout>")
            (root / "002.xml").write_text(alto, encoding="utf-8")
            status, raw = self.run_known(root, "--compare-images", str(root), "--json")
            result = json.loads(raw)
            report = result.pop("image_comparison")
            self.assertEqual(status, 0)
            self.assertEqual(report["images"], 3)
            self.assertEqual(report["with_text"], [str(root / "0007.webp")])
            self.assertEqual([item["declared"] for item in report["conflicts"]],
                             [["0007.jpg"], ["003.tif"]])
            _, plain = self.run_known(root, "--json")
            self.assertEqual(result, json.loads(plain))

    def test_compare_images_empty_text_folder_and_invalid_image_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scan.jpg").touch()
            (root / "empty").mkdir()
            status, text = self.run_known(root, "--compare-images", str(root))
            self.assertEqual(status, 1)
            self.assertIn("нет файла 1", text)
            status, raw = self.run_known(root, "--compare-images", str(root), "--json")
            output = json.loads(raw)
            self.assertEqual(status, 1)
            self.assertEqual(len(output["input_errors"]), 1)
            self.assertEqual(output["image_comparison"]["missing"], [str(root / "scan.jpg")])
            for name in ("empty", "absent", "scan.jpg"):
                with self.subTest(name=name), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        self.run_known(root, "--compare-images", str(root / name))
                    self.assertEqual(raised.exception.code, 2)

    def test_cli_rejects_invalid_numeric_options(self):
        for flags in [["--top", "-1"], ["--min-terms", "0"], ["--min-terms", "2"], ["--max-edits", "-1"]]:
            with self.subTest(flags=flags), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    main(["unused.txt", "--term", "Петров", *flags])
                self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
