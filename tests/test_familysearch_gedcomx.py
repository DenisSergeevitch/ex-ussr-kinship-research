"""FamilySearch records saved as GedcomX JSON: identifiers, roles and facts as observed."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "gedcomx"
sys.path.insert(0, str(SCRIPTS))

import familysearch_browser as browser  # noqa: E402
import familysearch_gedcomx as gedcomx  # noqa: E402
import register_search  # noqa: E402
import research_common as common  # noqa: E402
from familysearch import compile_patterns  # noqa: E402

SITE = "https://www.familysearch.org/ark:/61903/"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        # Assertions quote English messages; pin the language whatever the locale.
        language = patch.dict(os.environ, {"KINSHIP_LANG": "en"})
        language.start()
        self.addCleanup(language.stop)

    def write(self, name, content):
        path = self.folder / name
        path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return path

    def analyze(self, *paths, surnames=(), beacons=(), captured_at=None):
        files = [path if isinstance(path, Path) else FIXTURES / path for path in paths]
        return gedcomx.gedcomx_import(files, compile_patterns(surnames=list(surnames), beacons=list(beacons)), captured_at)


class Identifiers(Folder):
    def test_missing_local_ids_stay_local_without_colliding_or_inventing_relationships(self):
        document = fixture("no-identifiers.json")
        del document["persons"][0]["id"]
        document["persons"][1]["id"] = "observed-1"
        document["relationships"] = []
        path = self.write("local.json", document)
        [candidate] = self.analyze(path)["candidates"]
        people = candidate["record"]["persons"]
        self.assertTrue(people["observed-1-local"]["local_id"])
        self.assertFalse(people["observed-1"]["local_id"])
        document["relationships"] = [{"type": "http://gedcomx.org/Couple", "person1": {"resource": "#observed-1-local"},
                                      "person2": {"resource": "#observed-1"}}]
        with self.assertRaises(common.SourceError):
            self.analyze(self.write("unresolved.json", document))

    def test_source_description_and_fallback_record_conflicts_are_not_silently_discarded(self):
        document = fixture("christening.json")
        document["links"] = {"self": {"href": SITE + "1:2:TEST-OTHER"}}
        with self.assertRaises(common.SourceError):
            self.analyze(self.write("conflict.json", document))
        del document["links"]
        document["fields"] = [{"type": "http://familysearch.org/types/fields/Unrelated", "values": [
            {"text": json.dumps({"IMAGE_ARK": SITE + "3:1:TEST-OTHER"})}]},
            {"type": "http://familysearch.org/types/fields/ExtData", "values": [
                {"text": '{"nested":' * 1500 + '{}' + '}' * 1500}]}]
        [candidate] = self.analyze(self.write("not-extdata.json", document))["candidates"]
        self.assertEqual(candidate["record"]["image_arks"], ["3:1:TEST-IMG1"])

    def test_person_record_and_image_identifiers_stay_distinct(self):
        [candidate] = self.analyze("christening.json", captured_at="2026-12-05T10:00:00Z")["candidates"]
        record = candidate["record"]
        self.assertEqual(candidate["rid"], "TEST-P001")  # The principal's own record ARK, as in browser-import.
        self.assertEqual(record["identifier_kind"], "record-ark")
        self.assertEqual(record["record_ark"], "1:2:TEST-R001")
        self.assertEqual({pid: person["ark"] for pid, person in record["persons"].items()},
                         {"p_1": "TEST-P001", "p_2": "TEST-P002", "p_3": "TEST-P003"})
        # The image link is kept without its query.
        self.assertEqual([location["image_url"] for location in candidate["locations"]], [SITE + "3:1:TEST-IMG1"])
        self.assertEqual(candidate["locations"][0]["page_url"], SITE + "1:1:TEST-P001")
        self.assertEqual(record["captured_at"], "2026-12-05T10:00:00Z")

    def test_missing_identifiers_use_a_local_id(self):
        result = self.analyze("no-identifiers.json")
        [candidate] = result["candidates"]
        record = candidate["record"]
        self.assertTrue(candidate["rid"].startswith("gedcomx-file:"))
        self.assertEqual(record["identifier_kind"], "local-gedcomx-file")
        self.assertEqual((record["record_ark"], record["image_arks"]), ("", []))
        self.assertEqual({person["ark"] for person in record["persons"].values()}, {""})
        self.assertEqual(candidate["locations"], [{"page_url": "", "image_url": "", "scope": {}}])
        self.assertEqual(result["registry"][0]["url"], "")

    def test_record_ark_without_a_principal_ark(self):
        document = fixture("christening.json")
        del document["persons"][0]["identifiers"]
        [candidate] = self.analyze(self.write("record.json", document))["candidates"]
        self.assertEqual(candidate["rid"], "1:2:TEST-R001")
        self.assertEqual(candidate["record"]["identifier_kind"], "whole-record-ark")
        self.assertEqual(candidate["record"]["persons"]["p_1"]["ark"], "")
        self.assertEqual(candidate["record"]["persons"]["p_2"]["ark"], "TEST-P002")

    def test_familysearch_links_and_ext_data_when_source_descriptions_lack_them(self):
        document = fixture("christening.json")
        del document["sourceDescriptions"]
        document["links"] = {"self": {"href": SITE + "1:2:TEST-R001"}}
        document["fields"] = [{"type": "http://familysearch.org/types/fields/ExtData", "values": [
            {"text": json.dumps({"IMAGE_ARK": "https://familysearch.org/ark:/61903/3:1:TEST-IMG1"})},
            {"text": "{not json"}, {"text": "1"}]}]
        [candidate] = self.analyze(self.write("record.json", document))["candidates"]
        self.assertEqual(candidate["record"]["record_ark"], "1:2:TEST-R001")
        self.assertEqual(candidate["record"]["image_arks"], ["3:1:TEST-IMG1"])
        self.assertEqual(candidate["record"]["citation"], "")

    def test_record_citation_before_person_citations(self):
        # FamilySearch also describes each person of a record, with a citation of their own.
        document = fixture("christening.json")
        document["sourceDescriptions"].insert(0, {"id": "sd_p_2", "resourceType": "http://gedcomx.org/Person",
                                                  "about": SITE + "1:1:TEST-P002",
                                                  "citations": [{"value": "Entry for Иван Примеров"}]})
        [candidate] = self.analyze(self.write("record.json", document))["candidates"]
        self.assertIn("12 Mar 1850", candidate["record"]["citation"])
        self.assertEqual(candidate["record"]["record_ark"], "1:2:TEST-R001")

    def test_several_people_on_one_image_stay_in_their_own_records(self):
        result = self.analyze("christening.json", "marriage.json", surnames=["Примеров"])
        first, second = result["candidates"]
        self.assertEqual((first["record"]["record_ark"], second["record"]["record_ark"]), ("1:2:TEST-R001", "1:2:TEST-R002"))
        self.assertEqual(first["locations"][0]["image_url"], second["locations"][0]["image_url"])
        # The namesakes in the two records keep their own ARKs.
        arks = {(match["rid"], match["name"]): match["ark"] for match in result["hits"]["Примеров"]}
        self.assertEqual(arks, {("TEST-P001", "Анна Примерова"): "TEST-P001", ("TEST-P001", "Иван Примеров"): "TEST-P002",
                                ("TEST-P011", "Анна Примерова"): "TEST-P012", ("TEST-P011", "Иван Примеров"): "TEST-P013"})
        self.assertEqual((result["coverage"]["observed_rows"], result["coverage"]["matched_rows"]), (2, 2))
        self.assertFalse(result["coverage"]["complete"])


class RolesAndFacts(Folder):
    def test_relationship_references_resolve_only_explicit_local_or_person_ark_links(self):
        document = fixture("christening.json")
        document["relationships"][0]["person1"] = {"resource": SITE + "1:1:TEST-P002"}
        result = self.analyze(self.write("uri-reference.json", document))
        self.assertEqual(result["candidates"][0]["record"]["relationships"][0]["person1"], "p_2")
        for resource in ("##p_2", "p_2"):
            document["relationships"][0]["person1"] = {"resource": resource}
            with self.subTest(resource=resource), self.assertRaises(common.SourceError):
                self.analyze(self.write("ambiguous-reference.json", document))

    def test_roles_and_facts_as_indexed(self):
        record = self.analyze("christening.json")["candidates"][0]["record"]
        child, father = record["persons"]["p_1"], record["persons"]["p_2"]
        self.assertTrue(child["principal"])
        self.assertFalse(father["principal"])
        self.assertEqual((child["gender"], father["gender"]), ("Female", "Male"))
        self.assertEqual(child["facts"], [{"type": "Christening", "date": "12 Mar 1850", "place": "Exampleton, Example Uyezd"}])
        self.assertEqual(father["facts"], [])
        self.assertEqual(record["relationships"], [
            {"type": "ParentChild", "person1": "p_2", "person2": "p_1", "facts": []},
            {"type": "ParentChild", "person1": "p_3", "person2": "p_1", "facts": []},
            {"type": "Couple", "person1": "p_2", "person2": "p_3", "facts": []}])
        self.assertIn("12 Mar 1850", record["citation"])
        self.assertEqual(record["collection"], "Example Parish Registers, 1800-1900 (synthetic)")

    def test_marriage_date_stays_on_the_couple(self):
        record = self.analyze("marriage.json")["candidates"][0]["record"]
        self.assertEqual([person["facts"] for person in record["persons"].values()], [[], [], []])
        couple = record["relationships"][0]
        self.assertEqual((couple["type"], couple["person1"], couple["person2"]), ("Couple", "p_1", "p_2"))
        self.assertEqual(couple["facts"], [{"type": "Marriage", "date": "3 Feb 1870", "place": "Exampleton, Example Uyezd"}])

    def test_beacons_see_dates_places_and_the_citation(self):
        result = self.analyze("christening.json", "marriage.json", beacons=["Feb 1870"])
        self.assertEqual([candidate["rid"] for candidate in result["candidates"]], ["TEST-P011"])
        self.assertEqual(result["hits"]["Feb 1870"][0]["pid"], None)
        self.assertEqual(len(result["registry"]), 2)  # Every record read is listed, matched or not.

    def test_same_record_twice_counts_once_and_a_changed_copy_is_refused(self):
        self.assertEqual(self.analyze("christening.json", "christening.json")["coverage"]["observed_rows"], 1)
        changed = fixture("christening.json")
        changed["persons"][1]["names"][0]["nameForms"][0]["fullText"] = "Иоанн Примеров"
        with self.assertRaises(common.SourceError) as caught:
            self.analyze("christening.json", self.write("changed.json", changed))
        self.assertIn("another saved version of record TEST-P001 differs", str(caught.exception))


class Errors(Folder):
    def test_every_bad_file_is_reported_with_its_place(self):
        tree = fixture("christening.json")
        tree["persons"][1]["identifiers"]["http://gedcomx.org/Persistent"] = [SITE + "4:1:TEST-TREE"]
        dangling = fixture("christening.json")
        dangling["relationships"][0]["person1"] = {"resource": "#p_9"}
        two_records = fixture("christening.json")
        two_records["sourceDescriptions"].append({"about": SITE + "1:2:TEST-R002"})
        search = {"entries": [{"content": {"gedcomx": fixture("christening.json")}}]}
        repeated = fixture("christening.json")
        repeated["persons"][2]["id"] = "p_2"
        paths = [self.write(name, document) for name, document in (
            ("tree.json", tree), ("dangling.json", dangling), ("two.json", two_records), ("search.json", search),
            ("empty.json", {"persons": []}), ("list.json", []), ("repeated.json", repeated))]
        with self.assertRaises(common.SourceError) as caught:
            self.analyze("christening.json", *paths)
        message = str(caught.exception)
        self.assertIn("problems in the GedcomX files: 7", message)
        self.assertIn(f"{paths[0]}: persons[1].identifiers: ", message)
        self.assertIn("is a Family Tree person, not an indexed record", message)
        self.assertIn(f"{paths[1]}: relationships[0]: person1 does not name a person of this record", message)
        self.assertIn(f"{paths[2]}: several record links (1:2:…) in one file", message)
        self.assertIn(f"{paths[3]}: this is a list of search results", message)
        self.assertIn(f"{paths[4]}: a GedcomX record needs persons", message)
        self.assertIn(f"{paths[5]}: a GedcomX record must be a JSON object", message)
        self.assertIn(f"{paths[6]}: persons: the same id is used for two people", message)

    def test_captured_at_must_be_a_date_and_time(self):
        with self.assertRaises(common.SourceError):
            self.analyze("christening.json", captured_at="yesterday")

    def test_cli(self):
        env = {"KINSHIP_LANG": "en"}
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        command = [sys.executable, str(SCRIPTS / "familysearch.py"), "gedcomx-import", str(FIXTURES / "christening.json"),
                   "--surnames", "Образцов", "--captured-at", "2026-12-05T10:00:00Z"]
        result = subprocess.run(command, capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["transport"], "gedcomx")
        self.assertEqual(output["hits"]["Образцов"][0]["ark"], "TEST-P003")
        broken = self.write("broken.json", [])
        result = subprocess.run(command[:3] + [str(broken)], capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("problems in the GedcomX files: 1", result.stderr)

    def test_cli_output_cannot_replace_the_saved_input_or_configuration(self):
        source = self.write("source.json", fixture("christening.json"))
        config = self.write("config.json", {"surnames": {"example": "Примеров"}})
        alias = source.with_name("source-alias.json")
        os.link(source, alias)
        before = {path: path.read_bytes() for path in (source, config, alias)}
        env = {"KINSHIP_LANG": "en"}
        if os.name == "nt" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        for output in (source, config, alias):
            command = [sys.executable, str(SCRIPTS / "familysearch.py"), "gedcomx-import", str(source),
                       "--config", str(config), "--out", str(output)]
            result = subprocess.run(command, capture_output=True, encoding="utf-8", env=env)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("output must not replace", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)


class Registration(Folder):
    def test_interrupted_registration_recovers_semantic_content_and_rejects_changed_snapshot(self):
        case = self.init_case()
        document = fixture("christening.json")
        path = self.write("input.json", document)
        self.register(case, self.analyze(path), "analysis.json")
        snapshot = next((case / "sources/familysearch").glob("*.json"))
        original_bytes = snapshot.read_bytes()

        def clear_registers():
            for name, key in (("artifact-register.csv", "artifact_id"), ("search-log.csv", "search_id")):
                fields, _ = register_search.read_register(case / name, key)
                register_search.save_register(case / name, fields, [])

        clear_registers()  # Source saved, CSV commit interrupted.
        path.write_text(json.dumps(document, indent=4), encoding="utf-8")
        restored = self.register(case, self.analyze(path), "reformatted.json")
        self.assertEqual(restored["artifact_ids"], ["A-0001"])
        self.assertEqual(snapshot.read_bytes(), original_bytes)
        self.assertEqual(self.rows(case)[0]["sha256"], hashlib.sha256(original_bytes).hexdigest())
        clear_registers()
        changed = json.loads(original_bytes)
        changed["record"]["raw"]["gedcomx"]["persons"][0]["names"][0]["nameForms"][0]["fullText"] = "Changed source content"
        snapshot.write_text(json.dumps(changed), encoding="utf-8")
        with self.assertRaises(common.SourceError):
            self.register(case, self.analyze(path), "retry.json")

    def test_source_payload_and_input_digest_survive_registration_without_formatting_duplicates(self):
        case = self.init_case()
        document = fixture("christening.json")
        document["attribution"] = {"changeMessage": "Synthetic source annotation"}
        path = self.write("observed.json", document)
        result = self.analyze(path)
        [candidate] = result["candidates"]
        self.assertEqual(candidate["record"]["raw"]["gedcomx"], document)
        self.assertEqual(candidate["record"]["input_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.register(case, result, "analysis.json")
        row = self.rows(case)[0]
        snapshot_path = case / row["access_notes"].partition("; snapshot=")[2].partition(";")[0]
        saved = json.loads(snapshot_path.read_text(encoding="utf-8"))["record"]
        self.assertEqual(saved["raw"]["gedcomx"], document)
        self.assertEqual(saved["input_sha256"], candidate["record"]["input_sha256"])
        path.write_text(json.dumps(document, indent=4), encoding="utf-8")
        self.assertEqual(self.register(case, self.analyze(path), "reformatted.json")["added_artifacts"], 0)
        document["attribution"]["changeMessage"] = "A changed source annotation"
        path = self.write("changed-metadata.json", document)
        self.assertEqual(self.register(case, self.analyze(path), "changed-analysis.json")["added_artifacts"], 1)

    def test_cross_references_skip_other_sources_and_conflicting_record_arks(self):
        item = next(register_search.fs_items(self.analyze("christening.json")))
        rows = [
            {"artifact_id": "A-foreign", "source_url_or_path": "https://example.invalid/item", "archival_reference":
             json.dumps({"RID": "TEST-P001", "record_ark": "1:2:TEST-R001"})},
            {"artifact_id": "A-conflict", "source_url_or_path": SITE + "1:1:TEST-P001", "archival_reference":
             json.dumps({"RID": "TEST-P001", "record_ark": "1:2:TEST-OTHER"})},
            {"artifact_id": "A-known", "source_url_or_path": SITE + "1:1:TEST-P002", "archival_reference":
             json.dumps({"RID": "TEST-P002"})},
        ]
        note = register_search.same_record_note("familysearch", rows, item)
        self.assertIn("A-known", note)
        self.assertNotIn("A-foreign", note)
        self.assertNotIn("A-conflict", note)
        document = fixture("christening.json")
        for person in document["persons"]:
            person["principal"] = False
        [item] = register_search.fs_items(self.analyze(self.write("no-principal.json", document)))
        self.assertEqual(item["source_url_or_path"], SITE + "1:2:TEST-R001")
        document["persons"][0]["principal"] = True
        document["persons"][1]["principal"] = True
        [item] = register_search.fs_items(self.analyze(self.write("two-principals.json", document)))
        self.assertEqual(item["source_url_or_path"], SITE + "1:2:TEST-R001")

    def init_case(self):
        case = self.folder / "case"
        initialized = subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(case),
                                      "--research-question", "Check a record"], capture_output=True, encoding="utf-8")
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        return case

    def register(self, case, result, name):
        path = self.write(name, result)
        return register_search.register(case, path, "goal")

    def rows(self, case):
        return register_search.read_register(case / "artifact-register.csv", "artifact_id")[1]

    def test_same_record_is_cross_referenced_and_independence_left_open(self):
        case = self.init_case()
        # A browser row for the father, saved before the whole record was read.
        fragment = {"url": "https://www.familysearch.org/en/search/record/results", "captured_at": "2026-12-04T10:00:00Z",
                    "scope": {"description": "test"}, "index_state": "indexed",
                    "rows": [{"url": SITE + "1:1:TEST-P002", "name": "Иван Примеров", "text": "Christening 1850"}]}
        browser_result = browser.browser_import([self.write("fragment.json", fragment)], [])
        self.assertEqual(self.register(case, browser_result, "a.json")["artifact_ids"], ["A-0001"])

        christening = self.analyze("christening.json", captured_at="2026-12-05T10:00:00Z")
        self.assertEqual(self.register(case, christening, "b.json")["artifact_ids"], ["A-0002"])
        self.assertEqual(self.register(case, christening, "b.json")["added_artifacts"], 0)
        marriage = self.analyze("marriage.json")  # Same image, another record.
        self.assertEqual(self.register(case, marriage, "c.json")["artifact_ids"], ["A-0003"])
        changed = fixture("christening.json")
        changed["persons"][1]["names"][0]["nameForms"][0]["fullText"] = "Иоанн Примеров"
        corrected = self.analyze(self.write("changed.json", changed))
        self.assertEqual(self.register(case, corrected, "d.json")["artifact_ids"], ["A-0004"])

        rows = {row["artifact_id"]: row for row in self.rows(case)}
        reference = json.loads(rows["A-0002"]["archival_reference"])
        self.assertEqual((reference["RID"], reference["record_ark"]), ("TEST-P001", "1:2:TEST-R001"))
        self.assertEqual(reference["locations"][0]["image_url"], SITE + "3:1:TEST-IMG1")
        self.assertEqual(rows["A-0002"]["source_url_or_path"], SITE + "1:1:TEST-P001")
        self.assertIn("Shared FamilySearch record/person locator with A-0001;", rows["A-0002"]["reliability_notes"])
        self.assertNotIn("Shared FamilySearch", rows["A-0003"]["reliability_notes"])
        self.assertIn("with A-0001, A-0002;", rows["A-0004"]["reliability_notes"])
        self.assertNotIn("record_ark", json.loads(rows["A-0001"]["archival_reference"]))
        self.assertEqual({row["independence_group"] for row in rows.values()}, {""})
        audit = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(case), "--json"],
                               capture_output=True, encoding="utf-8")
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)

    def test_references_written_by_hand_are_skipped(self):
        case = self.init_case()
        fields, rows = register_search.read_register(case / "artifact-register.csv", "artifact_id")
        for number, reference in enumerate(("Метрическая книга, л. 12", '["TEST-P001"]', '"TEST-P001"',
                                            '{"RID": ["TEST-P001"], "record_ark": null}'), 1):
            rows.append({**{field: "" for field in fields}, "artifact_id": f"A-000{number}", "archival_reference": reference})
        register_search.save_register(case / "artifact-register.csv", fields, rows)
        self.register(case, self.analyze("christening.json"), "a.json")
        row = self.rows(case)[-1]
        self.assertEqual(row["artifact_id"], "A-0005")
        self.assertNotIn("Shared FamilySearch", row["reliability_notes"])

    def test_record_without_identifiers_is_a_local_observation(self):
        case = self.init_case()
        self.register(case, self.analyze("no-identifiers.json"), "a.json")
        [row] = self.rows(case)
        reference = json.loads(row["archival_reference"])
        self.assertEqual(reference["RID"], "")
        self.assertTrue(reference["local_observation_id"].startswith("gedcomx-file:"))
        self.assertNotIn("record_ark", reference)
        self.assertTrue(row["source_url_or_path"].startswith("sources/familysearch/"))

    def test_record_ark_is_the_link_when_the_principal_has_none(self):
        case = self.init_case()
        document = fixture("christening.json")
        del document["persons"][0]["identifiers"]
        self.register(case, self.analyze(self.write("record.json", document)), "a.json")
        [row] = self.rows(case)
        self.assertEqual(row["source_url_or_path"], SITE + "1:2:TEST-R001")
        self.assertEqual(json.loads(row["archival_reference"])["RID"], "1:2:TEST-R001")


if __name__ == "__main__":
    unittest.main()
