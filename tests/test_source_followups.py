"""Local examples use fictitious people and real catalogue labels, no network."""
import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import source_followups as sf


class Followups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        self.write("person-register", [dict(person_id="P-1", preferred_label="One", source_artifact_ids="A-1")])
        self.write("artifact-register", [
            dict(artifact_id="A-1", archival_reference="ДАЖО ф. 1", person_ids="P-1",
                 source_url_or_path="https://example.org/a;b ; scan.jpg"),
            dict(artifact_id="A-10", person_ids="P-10", source_url_or_path="other.jpg")])
        self.write("search-log", [])
        self.base = ["--case-dir", str(self.case), "--person", "P-1", "--year", "1833",
                     "--place", "Житомирський повіт", "--region", "ukraine"]
        self.marriage = ["--event", "marriage", "--artifact", "A-1", "--age", "24"]

    def write(self, name, rows, fields=None):
        file = name + ".csv"
        if not fields:
            with (Path(sf.__file__).parents[1] / "assets" / file).open(encoding="utf-8-sig") as src:
                fields = next(csv.reader(src))
        with (self.case / file).open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def invoke(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(sf.main(self.base + list(args)), code, err.getvalue())
        if code:
            self.assertEqual(out.getvalue(), "")
        else:
            return json.loads(out.getvalue())

    def test_archival_origins_and_reused_index(self):
        path = self.case / "lead.ged"
        ref = "ЦДІАК ф. 224 оп. 1 спр. 312"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 FAMS @F1@\n1 BIRT\n2 DATE 1792\n2 PLAC Джурин\n2 SOUR @S1@\n"
                        f"3 PAGE {ref}\n3 DATA\n4 TEXT {ref}\n3 NOTE {ref}\n"
                        "0 @I2@ INDI\n1 NOTE НИАБ ф. 12345\n"
                        "0 @F1@ FAM\n1 HUSB @I1@\n1 MARB\n2 DATE 1810\n2 SOUR @S1@\n"
                        f"0 @S1@ SOUR\n1 TITL {ref}\n0 TRLR\n", encoding="utf-8")
        args = ["--xref", "@I1@"]
        direct = self.invoke("--gedcom", str(path), *args)
        self.assertNotIn("12345", json.dumps(direct["archival_citations"]))
        birth, banns = direct["archival_citations"]
        self.assertEqual(len(birth["from"]), 4)
        self.assertTrue(all(o["source"] == "@S1@" for o in birth["from"]))
        self.assertEqual(birth["from"][0]["event_details"], {"DATE": "1792", "PLAC": "Джурин"})
        self.assertEqual(banns["from"][0]["owner"], "@F1@")
        self.assertEqual(banns["from"][0]["event"], "MARB")
        self.assertNotEqual(birth["marker"], banns["marker"])
        self.assertEqual(direct["routes"][0]["reason"], "gedcom")
        self.assertIn("224", direct["routes"][0]["label"])
        data = sf.gedcom_sources.inventory(path, ["@I1@"], [])
        saved = self.case / "index.json"
        saved.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(direct, self.invoke("--inventory", str(saved), *args))
        del data["selection"]["event_details"]
        saved.write_text(json.dumps(data), encoding="utf-8")
        self.write("search-log", [dict(search_id="S-1", target_person_ids="P-1",
                                       result_status="blocked", filters=birth["marker"])])
        old = self.invoke("--inventory", str(saved), *args)["archival_citations"]
        self.assertEqual([x["state"] for x in old], ["blocked", "no-linked-check"])

    def test_archive_ambiguity_and_numeric_dates(self):
        path = self.case / "notes.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n0 @I1@ INDI\n"
                        "1 NOTE дата 12/08/99\n1 NOTE НИАБ 2151/2/9\n"
                        "1 NOTE ЦДІАК: ф. 224 оп. 2 спр. 229\n"
                        "1 NOTE ймовірно ЦДІАК ф. 224\n1 NOTE НИАБ 2151/2/9 альбо ЦДІАК ф. 224\n"
                        "1 NOTE [tentative: НИАБ ф. 2151]\n0 TRLR\n", encoding="utf-8")
        data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        hits = data["archival_citations"]
        self.assertEqual(len(hits), 5)
        self.assertIn("2151/2/9", hits[0]["locator"])
        self.assertTrue(all(h["ambiguous"] and not h["archive_lines"] for h in hits[2:]))
        self.assertFalse(any("ф." in r["label"] or "фонд" in r["label"]
                             for r in data["routes"] if r["reason"] == "gedcom"))

    def test_marker_tracks_source_identity_across_reexports(self):
        path = self.case / "reexport.ged"

        def marker(xref="S1", number="2749", link="scan1", extra=""):
            path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                            f"0 @I2@ INDI\n{extra}0 @I1@ INDI\n1 CENS\n2 SOUR @{xref}@\n3 PAGE арк. 17\n"
                            f"0 @{xref}@ SOUR\n1 TITL ДАХмО ф. 226 оп. 79 спр. {number}\n"
                            f"1 NOTE https://example.org/{link}\n0 TRLR\n", encoding="utf-8")
            data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
            return next(c["marker"] for c in data["archival_citations"] if c["locator"] == "арк. 17")

        original = marker()
        self.assertEqual(original, marker(extra="1 NOTE unrelated line\n"))
        self.assertNotEqual(original, marker(xref="S2"))
        self.assertNotEqual(original, marker(number="2747"))
        self.assertNotEqual(original, marker(link="scan2"))

    def test_citation_variants_and_rejected_readings(self):
        path = self.case / "variants.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n0 @I1@ INDI\n"
                        "1 NOTE дахмо ф 226 оп 79 спр 2746\n1 NOTE ДАХмО 226 / 79 / 2747\n"
                        "1 NOTE ЦДІАК ф. 51 оп 30 спр. 19313\n1 NOTE ДАТА 12/08/99\n"
                        "1 NOTE помилкове посилання ЦДІАК ф. 51 оп 3\n"
                        "1 NOTE можливо ДАХмО ф. 226\n1 NOTE ДАХмО ф. 226 спр. 1 чи 2\n0 TRLR\n",
                        encoding="utf-8")
        data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        hits = data["archival_citations"]
        self.assertEqual(len(hits), 6)
        self.assertTrue(hits[0]["archive_lines"])
        self.assertEqual(hits[0]["archive_lines"], hits[1]["archive_lines"])
        self.assertFalse(any("ф. 51" in r["label"] for r in data["routes"] if r["reason"] == "gedcom"))
        self.assertTrue(all(h["ambiguous"] and not h["archive_lines"] for h in hits[3:]))

    def test_shared_archive_initials_with_place_context(self):
        for place, expected in (("Саратовская область", "Саратовской"), ("Екатеринбург", "Свердловской")):
            scope = {"place": place, "year": 1880, "record": "parish"}
            routes = list(sf.routes(scope, ["belarus"], place, [], set(), "ГАСО ф. 48", {}))
            selected = [r["label"] for r in routes if r["reason"] == "archive"]
            self.assertEqual(len(selected), 1)
            self.assertIn(expected, selected[0])

    def test_shared_archive_uses_its_own_citation_or_event_place(self):
        path = self.case / "places.ged"
        for suffix, expected in (("", "Саратовской"), (" Екатеринбург", "Свердловской")):
            with self.subTest(suffix=suffix):
                path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                                "0 @I1@ INDI\n1 FAMS @F1@\n0 @F1@ FAM\n1 HUSB @I1@\n"
                                "1 MARR\n2 PLAC Саратов\n2 SOUR @S1@\n"
                                f"3 PAGE ГАСО ф. 48 оп. 6 д. 1{suffix}\n"
                                "0 @S1@ SOUR\n0 TRLR\n", encoding="utf-8")
                data = self.invoke("--gedcom", str(path), "--xref", "@I1@", "--place", "Смоленск")
                citation, = data["archival_citations"]
                self.assertTrue(citation["verify_repository"])
                route, = [r for r in data["routes"] if r["line"] in citation["archive_lines"]]
                self.assertIn(expected, route["label"])

    def test_slash_between_archive_and_fond_is_not_an_inventory(self):
        for ref, fond, inventory in (("ЦДІАК/224/1/443", "224", "1"),
                                     ("ДАХмО / 226 / 79 / 2697а", "226", "79")):
            self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                                   archival_reference=ref)])
            route = self.invoke(*self.marriage)["routes"][0]
            self.assertEqual(route["reason"], "archive")
            self.assertIn("ф. " + fond, route["label"])
            self.assertIn("оп. " + inventory, route["label"])
        self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                               archival_reference="ЦДІАК/224/2/443")])
        routes = self.invoke(*self.marriage)["routes"]
        self.assertFalse(any("ф. 224, оп. 1" in r["label"] for r in routes if r["reason"] == "archive"))

    def test_scoped_family_link_with_multiple_contexts_and_inventory_reuse(self):
        path = self.case / "one.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 FAMS @F1@\n1 NOTE https://example.org/a;b\n"
                        "0 @I2@ INDI\n1 NOTE https://other.example/private\n"
                        "0 @F1@ FAM\n1 HUSB @I1@\n1 MARR\n2 SOUR @S1@\n"
                        "0 @S1@ SOUR\n1 NOTE https://example.org/a;b\n0 TRLR\n", encoding="utf-8")
        saved = self.case / "inventory.json"
        saved.write_text(json.dumps(sf.gedcom_sources.inventory(path, ["@I1@"], [])), encoding="utf-8")
        before = {p: p.read_bytes() for p in self.case.iterdir()}
        direct = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        cached = self.invoke("--inventory", str(saved), "--xref", "@I1@")
        self.assertEqual(direct, cached)
        self.assertEqual([x["locator"] for x in direct["citations"]], ["https://example.org/a;b", "scan.jpg"])
        origins = direct["citations"][0]["from"]
        self.assertEqual([x.get("owner") for x in origins], ["@I1@", "@F1@", None])
        self.invoke("--inventory", str(saved), "--xref", "@I2@", code=1)
        self.assertEqual(before, {p: p.read_bytes() for p in self.case.iterdir()})

    def test_separate_locator_columns_and_literal_paths(self):
        item = dict(artifact_id="A-1", person_ids="P-1", source_url="https://example.org",
                    local_path="photo; copy.jpg")
        self.write("artifact-register", [item], list(item))
        self.assertEqual([x["locator"] for x in self.invoke()["citations"]],
                         ["https://example.org", "photo; copy.jpg"])

    def test_untrusted_locators_never_probe_the_filesystem(self):
        with patch.object(Path, "is_file", side_effect=AssertionError("unexpected path probe")), \
             patch.object(Path, "stat", side_effect=AssertionError("unexpected stat")), \
             patch.object(Path, "open", side_effect=AssertionError("unexpected open")):
            for value in ("one; two.jpg", "../outside; copy.jpg", r"\\server.invalid\share\one; two.jpg"):
                self.assertEqual(list(sf.locators({"source_url_or_path": value})), [value])

    def test_revisit_scope_without_cross_person_or_domain_completion(self):
        token = self.invoke()["citations"][0]["marker"]
        rows = [dict(search_id="S1", target_person_ids="P-10", filters=token, result_status="found"),
                dict(search_id="S2", filters=token, result_status="not-found"),
                dict(search_id="S3", target_person_ids="P-1", source_or_domain="www.example.org",
                     filters=token + "x", result_status="not-found")]
        self.write("search-log", rows)
        result = self.invoke()
        self.assertEqual(result["unassigned"], ["S2"])
        self.assertEqual(result["citations"][0]["context"], ["S3"])
        self.assertEqual(result["citations"][0]["attempts"], [])
        rows.append(dict(search_id="S4", target_person_ids="P-1", filters=json.dumps({"followup": token}),
                         result_status="found", artifact_ids="A-10"))
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "review-attempt")
        rows[-1]["artifact_ids"] = "A-1"
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "inspect-find")
        self.assertEqual(self.invoke("--topic", "revision")["citations"][0]["attempts"], [])
        rows.append(dict(search_id="S5", target_person_ids="P-1", filters=token, result_status="blocked"))
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "review-history")

    def test_partial_is_distinct_from_a_completed_negative_search(self):
        key = self.invoke()["routes"][0]["marker"]
        for status, expected in (("partial", "partial"), ("no_results", "searched-scope-only"),
                                 ("not-found", "searched-scope-only"), ("custom", "review-attempt")):
            with self.subTest(status=status):
                self.write("search-log", [dict(search_id="S1", target_person_ids="P-1",
                                               filters=key, result_status=status)])
                self.assertEqual(self.invoke()["routes"][0]["state"], expected)

    def test_structured_markers_and_blockers(self):
        token = "followup=abc"
        self.assertFalse(sf.logged(json.dumps({"note": "old " + token + " ignored"}), token))
        self.assertTrue(sf.logged(json.dumps({"followups": [token]}), token))
        self.assertTrue(sf.logged("language=ru; " + token, token))
        key = self.invoke()["routes"][0]["marker"]
        self.write("search-log", [dict(search_id="S1", target_person_ids="P-1", filters=key,
                                       result_status="not-found", blocker="login")])
        row = self.invoke()["routes"][0]
        self.assertEqual((row["state"], row["attempts"]), ("blocked", ["S1"]))

    def test_parent_window_is_conditional_on_the_subjects_age(self):
        result = self.invoke(*self.marriage)
        steps = {step["key"]: step for step in result["questions"]}
        self.assertEqual(steps["birth"]["after_review"], ["identity"])
        self.assertIn("1808–1809", steps["birth"]["action"])
        self.assertNotIn("1808", str(self.invoke(*self.marriage[:-2])["questions"]))
        self.assertEqual(self.invoke()["questions"], [])
        for event, key in [("death", "succession"), ("birth", "parents"), ("household", "previous")]:
            result = self.invoke("--event", event, "--artifact", "A-1")
            seen = set()
            for step in result["questions"]:
                self.assertTrue(set(step["after_review"]) <= seen)
                self.assertNotIn(step["key"], seen)
                seen.add(step["key"])
            self.assertIn(key, seen)
        self.invoke("--event", "death", "--artifact", "A-10", code=1)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sf.main(self.base + self.marriage + ["--age", "-1"])

    def test_archive_acronyms_and_cross_region_deduplication(self):
        result = self.invoke(*self.marriage, "--region", "belarus")
        self.assertIn("ДАЖО", result["routes"][0]["label"])
        self.assertEqual(result["routes"][0]["grade"], "B")
        tokens = [r["marker"] for r in result["routes"]]
        self.assertEqual(len(set(tokens)), len(tokens))
        self.assertTrue(any("Janka" in r["label"] for r in result["routes"]))
        catalogue = list(sf.find_sources.catalogue((sf.find_sources.REFERENCES / "seed-sources.md")
                                                    .read_text(encoding="utf-8")))
        self.assertFalse(sf.archive_matches(catalogue, "Фонд 1 оп. 1"))
        for ref in ("НГАБ 2567", "НИАБ, ф. 2567"):
            self.assertIn("2567", sf.archive_matches(catalogue, ref)[0].label)

    def test_continued_urls_keep_physical_lines_and_logical_owner(self):
        path = self.case / "split.ged"
        path.write_text("0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 NOTE https://first.example\n"
                        "2 CONT https://archive.example/inventory/\n2 CONC sample/\n"
                        "2 CONT https://second.example\n0 TRLR\n", encoding="utf-8")
        rows = self.invoke("--gedcom", str(path), "--xref", "@I1@")["citations"]
        self.assertNotIn("url_lines", rows[0]["from"][0])
        self.assertEqual(rows[1]["locator"], "https://archive.example/inventory/sample/")
        self.assertEqual(rows[1]["from"][0], {"owner": "@I1@", "lines": [5, 6], "url_lines": [7, 8]})
        self.assertEqual(rows[2]["from"][0]["url_lines"], [9])

    def test_inventory_hosts_before_unrelated_fonds_for_minsk(self):
        self.write("artifact-register", [
            dict(artifact_id="A-1", person_ids="P-1", archival_reference="НИАБ ф. 999999",
                 source_url_or_path="https://inv.velikie.org/synthetic/ ; "
                                    "https://fond-vopis-sprava.com/synthetic/")])
        routes = self.invoke("--region", "belarus", "--record", "revision",
                             "--artifact", "A-1", "--event", "household")["routes"]
        self.assertIn("Минск", routes[0]["label"])
        self.assertEqual([r["reason"] for r in routes[:3]], ["archive", "cited-host", "cited-host"])
        self.assertEqual({sf.host(r["url"]) for r in routes[1:3]}, {"inv.velikie.org", "fond-vopis-sprava.com"})
        self.assertFalse(any("1781" in r["label"] for r in routes))

    def test_conflicting_local_refn_never_imports_another_persons_urls(self):
        self.write("person-register", [dict(person_id=i) for i in ("P-1", "P-10")])
        path = self.case / "other.ged"
        path.write_text("0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I10@ INDI\n1 REFN P-10\n1 NOTE https://wrong.example/\n0 TRLR\n", encoding="utf-8")
        self.invoke("--gedcom", str(path), "--xref", "@I10@", code=1)
        data = sf.gedcom_sources.inventory(path, ["@I10@"], [])
        cached = self.case / "person.json"
        cached.write_text(json.dumps(data), encoding="utf-8")
        args = ["--inventory", str(cached), "--xref", "@I10@"]
        self.invoke(*args, code=1)
        del data["selection"]["case_refn_hints"]
        cached.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("legacy_inventory_check_xref_manually", str(self.invoke(*args)["diagnostics"]))
        original = path.read_text(encoding="utf-8")
        for suffix in ("\n2 TYPE case", "\n2 TYPE CASE"):
            path.write_text(original.replace("P-10", "P-10" + suffix), encoding="utf-8")
            self.invoke("--gedcom", str(path), "--xref", "@I10@", code=1)
        for ref in ("", "1 REFN", "1 REFN P-10\n2 TYPE unrelated", "1 REFN P-11"):
            path.write_text(original.replace("1 REFN P-10", ref), encoding="utf-8")
            result = self.invoke("--gedcom", str(path), "--xref", "@I10@")
            self.assertIn("unverified_case_mapping_check_xref_manually", str(result["diagnostics"]))
