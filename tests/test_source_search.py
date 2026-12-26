"""Synthetic source-search tests; no live accounts, network or private case data."""

from __future__ import annotations

import csv
import hashlib
import http.client
import io
import json
import os
import ssl
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import familysearch as fs
import gwar
import register_search
import research_common as common
from familysearch import compile_patterns


def sample_fragment():
    return {
        "url": "https://www.familysearch.org/en/search/record/results",
        "captured_at": "2026-10-26T12:00:00Z",
        "scope": {"dgs": "000000001", "description": "one relevant result"},
        "rows": [{"url": "https://www.familysearch.org/ark:/61903/1:1:TEST-ROW",
                  "name": "Иван Иванов",
                  "text": "Иван Иванов. Parent: Мария Петрова. Witness: Пётр Сидоров / Petr Sidorov.",
                  "people": [{"name": "Иван Иванов", "label": "Primary"},
                             {"name": "Мария Петрова", "label": "Parent"},
                             {"name": "Пётр Сидоров / Petr Sidorov", "label": "Witness"}]}]
    }


class FakeClient:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []

    def request(self, path, body=None, as_json=True):
        self.calls.append((path, body, as_json))
        return self.handler(path, body, as_json)


def hit(number):
    return {"_index": "gwar", "_type": "chelovek_donesenie", "_id": str(number),
            "_source": {"last_name": "Иванов", "first_name": "Пётр", "birth_place": "Условное село",
                        "documents_pages": {"pages_id": [1000 + number]}}}


class GwarTests(unittest.TestCase):
    def test_pow_cli_selects_card_index_and_default_all(self):
        cases = (
            (["--kind", "pows"], ["chelovek_plen"]),
            ([], ["chelovek_donesenie", "chelovek_gospital", "chelovek_nagrazhdenie", "chelovek_plen"]),
        )
        for flags, expected in cases:
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as tmp:
                client = FakeClient(lambda path, body, as_json:
                                    "public page" if not as_json else {"hits": {"total": 0, "hits": []}})
                with patch.object(gwar, "source_client", return_value=client):
                    result = gwar.main(["search", "--surname", "Условный", "--out", str(Path(tmp) / "gwar.json"), *flags])
                self.assertEqual(result, 0)
                self.assertEqual(client.calls[-1][1]["entities"], expected)

    def test_completed_cache_keeps_capture_time_without_new_requests(self):
        def handler(path, body, as_json):
            return "public page" if not as_json else {"hits": {"total": 1, "hits": [hit(1)]}}
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "gwar.json"
            first = gwar.collect(FakeClient(handler), {"last_name": "Иванов"}, list(gwar.KINDS.values()), 1, checkpoint)
            first["captured_at"] = "2000-01-01T00:00:00+00:00"
            common.save_json(checkpoint, first)
            def unexpected(*args):
                self.fail("A completed cache must not make a new source request")
            cached = gwar.collect(FakeClient(unexpected), {"last_name": "Иванов"}, list(gwar.KINDS.values()), 1, checkpoint)
            self.assertEqual(cached["captured_at"], first["captured_at"])
            self.assertEqual(cached["hits"], first["hits"])

    def test_limit_and_resume_preserve_all_entity_kinds_and_offsets(self):
        def handler(path, body, as_json):
            if not as_json:
                return "public page"
            start, size = body["from"], body["size"]
            return {"hits": {"total": {"value": 3, "relation": "eq"}, "hits": [hit(i) for i in range(start, min(3, start + size))]}}
        client = FakeClient(handler)
        entities = list(gwar.KINDS.values())
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "gwar.json"
            first = gwar.collect(client, {"birth_place": "Условное село"}, entities, 2, checkpoint)
            self.assertFalse(first["coverage"]["complete"])
            self.assertEqual(first["coverage"]["reason"], "limit-reached")
            second = gwar.collect(client, {"birth_place": "Условное село"}, entities, 3, checkpoint)
            self.assertTrue(second["coverage"]["complete"])
            self.assertEqual(len(second["hits"]), 3)
            self.assertEqual(client.calls[-1][1]["from"], 2)
            self.assertEqual(client.calls[-1][1]["entities"], entities)
            with self.assertRaises(common.SourceError):
                gwar.collect(client, {"birth_place": "Другая волость"}, entities, 3, checkpoint)

    def test_repeated_pages_and_access_failures_are_not_complete(self):
        client = FakeClient(lambda path, body, as_json: "page" if not as_json else {"hits": {"total": 3, "hits": [hit(0)]}})
        self.assertFalse(gwar.collect(client, {"last_name": "Иванов"}, list(gwar.KINDS.values()), 3)["coverage"]["complete"])
        def denied(*args):
            raise common.SourceError("limit", 429)
        blocked = gwar.collect(FakeClient(denied), {}, [], 3)
        self.assertEqual(blocked["blocked"]["status"], 429)

    def test_exit_codes_separate_complete_partial_and_failed_runs(self):
        def pages_of(total, fail_from=None):
            def handler(path, body, as_json):
                if not as_json:
                    return "public page"
                if fail_from is not None and body["from"] >= fail_from:
                    raise common.SourceError("Сетевая ошибка или ошибка TLS; проверьте доступ к источнику.")
                start = body["from"]
                return {"hits": {"total": total, "hits": [hit(i) for i in range(start, min(total, start + 2))]}}
            return handler
        def tls_failure(*args):
            raise common.SourceError("Сетевая ошибка или ошибка TLS; проверьте доступ к источнику.")
        cases = (("complete", pages_of(2), "5", 0), ("limit", pages_of(3), "2", 3),
                 ("later-page-failed", pages_of(4, fail_from=2), "5", 3), ("tls", tls_failure, "5", 1))
        for name, handler, limit, expected in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "gwar.json"
                with patch.object(gwar, "source_client", return_value=FakeClient(handler)), \
                        patch("sys.stderr", new_callable=io.StringIO) as stderr:
                    code = gwar.main(["search", "--surname", "Иванов", "--max-records", limit, "--out", str(out)])
                self.assertEqual(code, expected)
                self.assertTrue(out.exists())
                if expected == 1:
                    self.assertIn("TLS", stderr.getvalue())
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stderr", new_callable=io.StringIO):
            out = str(Path(tmp) / "pages.json")
            partial = FakeClient(lambda path, body, as_json: "page" if not as_json else {"hits": {"total": 2, "hits": [hit(1)]}})
            with patch.object(gwar, "source_client", return_value=partial):
                self.assertEqual(gwar.main(["page", "--pages", "1", "--out", out]), 3)
            with patch.object(gwar, "source_client", return_value=FakeClient(tls_failure)):
                self.assertEqual(gwar.main(["page", "--pages", "1", "--out", out]), 1)
        with self.assertRaises(SystemExit) as usage, patch("sys.stderr", new_callable=io.StringIO):
            gwar.main(["search"])
        self.assertEqual(usage.exception.code, 2)

    def test_scan_locator_and_scoped_certificates(self):
        parsed = gwar.parse_scan('<page image="folder/test.jpg"><s id="row" c="1,2,3,4"/></page>')
        self.assertEqual(parsed["zones"][0]["c"], "1,2,3,4")
        self.assertEqual(parsed["image_url"], "https://gwar.mil.ru/cdn/imagesfww/folder/test.jpg")
        self.assertEqual(gwar.source_client().base, gwar.BASE)

    def test_gwar_bundled_ca_fingerprints(self):
        # DER identifies each certificate independently of PEM line endings.
        expected = {
            "russian_trusted_root_ca.pem": "d26d2d0231b7c39f92cc738512ba54103519e4405d68b5bd703e9788ca8ecf31",
            "russian_trusted_sub_ca.pem": "2155785036c900dbb5f1bb2a1569c80c55595bd6bf94867a29bbddbc7d88a3f2",
        }
        for name, fingerprint in expected.items():
            with self.subTest(name=name):
                pem = (SCRIPTS / "ca" / name).read_text(encoding="ascii")
                self.assertEqual(pem.count("-----BEGIN"), 1)
                der = ssl.PEM_cert_to_DER_cert(pem)
                self.assertEqual(hashlib.sha256(der).hexdigest(), fingerprint)

    def test_places_group_spellings_by_volost_and_rank_by_target(self):
        def card(number, place, **fields):
            return {"_index": "gwar", "_type": "chelovek_donesenie", "_id": str(number),
                    "_source": {"birth_place": place, **fields}}
        state = {"query": {"last_name": "Иванов"}, "coverage": {"complete": True}, "hits": [
            card(1, "Условная губ., Северный уезд, селение Новоберезицы"),
            card(2, "Условная губ., Северный уезд, Заречная вол., д. Новобережка"),
            card(3, "Условная губ., Северный уезд, Заречная вол., с. Новобережка"),
            card(4, "с. Каменка", birth_place_gubernia="Условная губ.", birth_place_uezd="Северный уезд",
                 birth_place_volost="Заречная вол.")]}
        result = gwar.places([("first.json", state), ("copy.json", state)], "Новоберезицы")
        self.assertEqual(result["cards"], 4)
        self.assertTrue(result["coverage"]["complete"])
        volost = next(group for group in result["groups"] if group["volost"] == "Заречная вол.")
        self.assertEqual(volost["uezd"], "Северный уезд")
        first, last = volost["settlements"][0], volost["settlements"][-1]
        self.assertEqual(first["as_written"], "д. Новобережка")
        self.assertGreater(first["similarity"], last["similarity"])
        self.assertEqual(last["as_written"], "с. Каменка")
        self.assertEqual(gwar.place_key("с. Новобережка"), gwar.place_key("д. Новобережка"))

    def test_places_keep_incomplete_input_visible(self):
        state = {"query": {}, "coverage": {"complete": False}, "hits": [hit(1)]}
        result = gwar.places([("partial.json", state)])
        self.assertFalse(result["coverage"]["complete"])
        self.assertEqual(result["groups"][0]["settlements"][0]["as_written"], "Условное село")
        with self.assertRaises(common.SourceError):
            gwar.places([("other.json", {"rows": []})])


    def test_places_preserve_settlements_named_like_administrative_units(self):
        for name in ("Волково", "Губино", "с. Волково"):
            parts = gwar.place_parts({"birth_place": "Тестовая губ., Северный уезд, Заречная вол., " + name})
            self.assertEqual(parts["settlement"], name)
            self.assertEqual(parts["volost"], "Заречная вол.")
        self.assertEqual(gwar.similarity("Ая", "Уя"), 0.5)

    def test_places_keep_namespaces_and_reject_conflicting_snapshots(self):
        first, second = hit(1), hit(1)
        second["_type"] = "chelovek_gospital"
        state = {"hits": [first, second], "coverage": {"complete": True}}
        result = gwar.places([("a.json", state)])
        entry = result["groups"][0]["settlements"][0]
        self.assertEqual(result["cards"], 2)
        self.assertEqual(len(set(entry["card_keys"])), 2)
        changed = hit(1)
        changed["_source"]["birth_place"] = "Иное село"
        with self.assertRaises(common.SourceError):
            gwar.places([("a.json", state), ("b.json", {"hits": [changed], "coverage": {"complete": True}})])

    def test_places_reject_malformed_cards_and_nonboolean_coverage(self):
        for bad in (None, {}, {"_id": "1", "_source": []}):
            with self.assertRaises(common.SourceError):
                gwar.places([("bad.json", {"hits": [bad], "coverage": {"complete": True}})])
        result = gwar.places([("bad-coverage.json", {"hits": [], "coverage": {"complete": "false"}})])
        self.assertFalse(result["coverage"]["complete"])
        with self.assertRaises(common.SourceError):
            gwar.places([])

    def test_offline_comparisons_never_overwrite_an_input_or_contact_the_site(self):
        for command in ("places", "surnames"):
            with self.subTest(command=command), tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "source.json"
                common.save_json(source, {"source": "gwar", "hits": [hit(1)], "coverage": {"complete": True}})
                original = source.read_bytes()
                with patch.object(gwar, "source_client", side_effect=AssertionError("offline command")):
                    self.assertEqual(gwar.main([command, "--input", str(source), "--out", str(source)]), 1)
                    self.assertEqual(source.read_bytes(), original)
                    output = Path(tmp) / "out.json"
                    self.assertEqual(gwar.main([command, "--input", str(source), "--out", str(output)]), 0)
                    for alias_name in ("symlink.json", "hardlink.json"):
                        alias = Path(tmp) / alias_name
                        if alias_name == "symlink.json":
                            try:
                                alias.symlink_to(source)
                            except (OSError, NotImplementedError):  # Windows без прав на символические ссылки
                                if os.name != "nt":
                                    raise
                                continue
                        else:
                            os.link(source, alias)  # Path.hardlink_to — только с Python 3.10
                        self.assertEqual(gwar.main([command, "--input", str(source), "--out", str(alias)]), 1)
                        self.assertTrue(alias.samefile(source))
                    self.assertEqual(source.read_bytes(), original)

    def test_surnames_rank_spellings_by_target_and_keep_card_context(self):
        def card(number, surname, given="", kind="chelovek_donesenie", **fields):
            return {"_index": "gwar", "_type": kind, "_id": str(number),
                    "_source": {"last_name": surname, "first_name": given, **fields}}
        complete = {"coverage": {"complete": True}, "hits": [
            card(1, "Тестенко", "Иван", middle_name="Первый", birth_place="Условное село"),
            card(1, "Тестенко", "Пётр", kind="chelovek_gospital", birth_place_volost="Условная волость"),
            card(2, "Тэстенко", "Пётр"), card(3, "Дестенко"), card(4, "Условный"), card(5, "")]}
        partial = {"coverage": {"complete": False}, "hits": [{**card(2, "Тэстенко", "Пётр"), "_score": 4}]}
        result = gwar.surnames([("volost.json", complete), ("person.json", partial)], "Тестенко")
        order = [item["as_written"] for item in result["surnames"]]
        self.assertEqual(order, ["Тестенко", "Тэстенко", "Дестенко", "Условный", ""])
        first = result["surnames"][0]
        self.assertEqual(first["cards"], 2)
        contexts = {row["card_key"]: row for row in first["card_context"]}
        self.assertEqual(contexts, {
            "gwar|chelovek_donesenie|1": {"card_id": "1", "card_key": "gwar|chelovek_donesenie|1",
                                         "first_name": "Иван", "middle_name": "Первый", "birth_place": "Условное село"},
            "gwar|chelovek_gospital|1": {"card_id": "1", "card_key": "gwar|chelovek_gospital|1",
                                        "first_name": "Пётр", "birth_place_volost": "Условная волость"},
        })
        self.assertEqual(result["surnames"][1]["cards"], 1)
        self.assertEqual(result["surnames"][1]["similarity"], 1.0)
        self.assertGreater(result["surnames"][2]["similarity"], result["surnames"][3]["similarity"])
        self.assertFalse(result["coverage"]["complete"])
        self.assertEqual(result["coverage"]["scope"], "surname-spellings-in-saved-cards-not-kinship")
        with self.assertRaises(common.SourceError):
            gwar.surnames([("other.json", {"rows": []})])

    def test_surnames_cli_writes_partial_result_and_returns_three(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "partial.json"
            output = Path(tmp) / "out.json"
            common.save_json(source, {"source": "gwar", "hits": [hit(1)], "coverage": {"complete": False}})
            with patch.object(gwar, "source_client", side_effect=AssertionError("offline command")):
                self.assertEqual(gwar.main(["surnames", "--input", str(source), "--out", str(output)]),3)
            result = common.read_json(output)
            self.assertFalse(result["coverage"]["complete"])
            self.assertEqual(result["cards"], 1)

    def test_documents_cli_queries_documents_builder_and_registers(self):
        doc_hit = {
            "_index": "gwar_document_2023_08_16",
            "_type": "document",
            "_id": "51538784",
            "_source": {
                "document_name": "Реляция о бое 2-й Гренадерской дивизии под Тарнавкой 24-27 августа 1914 года",
                "document_type": "Реляции",
                "document_number": None,
                "document_author": "2-я гренадерская дивизия",
                "archive": "Российский Государственный Военно-исторический архив",
                "fund_num": "2325",
                "inventory_num": "2",
                "deal_num": "334",
                "document_date": "1914-08-27",
                "document_date_from": "1914-08-27",
                "document_date_to": "1914-08-27",
            },
        }
        client = FakeClient(lambda path, body, as_json:
                            "public page" if not as_json else {"hits": {"total": 1, "hits": [doc_hit]}})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "docs.json"
            with patch.object(gwar, "source_client", return_value=client) as make_client:
                code = gwar.main([
                    "documents", "--query", "Реляция о бое 2-й Гренадерской дивизии под Тарнавкой",
                    "--fond", "2325", "--opis", "2", "--delo", "334", "--out", str(out),
                ])
            self.assertEqual(code, 0)
            make_client.assert_called_with("/documents/")
            self.assertEqual(client.calls[0], ("/documents/", None, False))
            path, body, _ = client.calls[-1]
            self.assertEqual(path, "/gt_data/?builder=Documents")
            self.assertEqual(body["builderType"], "Documents")
            self.assertEqual(body["indices"], ["gwar_document"])
            self.assertEqual(body["entities"], ["document"])
            self.assertEqual(body["queryFields"], {
                "document_name": "Реляция о бое 2-й Гренадерской дивизии под Тарнавкой",
                "fund": "2325", "opis": "2", "box": "334",
            })
            saved = common.read_json(out)
            self.assertEqual(saved["builder"], "Documents")
            item, = register_search.gwar_items(saved)
            self.assertEqual(item["source_title"],
                             "GWAR — Реляция о бое 2-й Гренадерской дивизии под Тарнавкой 24-27 августа 1914 года")
            self.assertEqual(item["source_url_or_path"], "https://gwar.mil.ru/documents/view/?id=51538784")
            self.assertEqual(item["repository_or_archive"],
                             "GWAR; Российский Государственный Военно-исторический архив")
            self.assertEqual(item["record_date"], "1914-08-27")
            self.assertIn("2325", item["archival_reference"])
            self.assertIn("334", item["archival_reference"])
            self.assertIn("Реляции", item["archival_reference"])
            with self.assertRaises(common.SourceError):
                gwar.places([(str(out), saved)])
            with self.assertRaises(common.SourceError):
                gwar.surnames([(str(out), saved)])
            stripped = {key: value for key, value in saved.items() if key != "builder"}
            with self.assertRaises(common.SourceError):
                gwar.places([(str(out), stripped)])
            missing_parent = Path(tmp) / "no-parent"
            with patch.object(gwar, "source_client", side_effect=AssertionError("must fail before client")), \
                    patch("sys.stderr", new_callable=io.StringIO):
                self.assertEqual(gwar.main(["documents", "--out", str(missing_parent / "empty.json")]), 1)
            self.assertFalse(missing_parent.exists())

            alias_out = Path(tmp) / "docs-alias.json"
            with patch.object(gwar, "source_client", return_value=client):
                self.assertEqual(gwar.main(["documents", "--text", "Условный приказ", "--out", str(alias_out)]), 0)
            self.assertEqual(client.calls[-1][1]["queryFields"], {"document_name": "Условный приказ"})

            fallback_doc = {
                "_index": "gwar_document_2023_08_16", "_type": "document", "_id": "doc-77002",
                "_source": {
                    "document_date": None,
                    "document_date_from": "1916-01-10",
                    "document_date_to": "1916-01-20",
                    "fund_num": "716",
                },
            }
            fb_item, = register_search.gwar_items({"hits": [fallback_doc], "captured_at": "2026-12-08T00:00:00+00:00"})
            self.assertEqual(fb_item["source_title"], "GWAR — doc-77002")
            self.assertEqual(fb_item["source_url_or_path"], "https://gwar.mil.ru/documents/")
            self.assertEqual(fb_item["repository_or_archive"], "GWAR; архив оригинала уточнить")
            self.assertEqual(fb_item["record_date"], "1916-01-10..1916-01-20")
            self.assertIn("716", fb_item["archival_reference"])

            case_dir = Path(tmp) / "case"
            subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(case_dir),
                            "--research-question", "Найти документ условного полка"], check=True, capture_output=True)
            reg = register_search.register(case_dir, out, "Проверить документы полка")
            self.assertEqual(reg["added_artifacts"], 1)
            self.assertEqual((reg["claims_created"], reg["persons_created"], reg["relationships_created"]), (0, 0, 0))
            self.assertEqual(register_search.register(case_dir, out, "Повторный импорт")["added_artifacts"], 0)
            with (case_dir / "artifact-register.csv").open(encoding="utf-8-sig") as handle:
                artifact, = list(csv.DictReader(handle))
            self.assertEqual((artifact["originality"], artifact["directness"], artifact["status"]),
                             ("index", "lead-only", "lead-only"))
            with (case_dir / "claims-register.csv").open(encoding="utf-8-sig") as handle:
                self.assertEqual(list(csv.DictReader(handle)), [])
            audit = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"),
                                    "--case-dir", str(case_dir), "--verify-local-files"],
                                   capture_output=True, encoding="utf-8")
            self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)

    def test_blank_query_values_are_rejected_before_any_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            for argv in (["documents", "--query", "  ", "--out", str(Path(tmp) / "docs.json")],
                         ["documents", "--query", " ", "--fond", "\t", "--out", str(Path(tmp) / "docs.json")],
                         ["search", "--surname", " ", "--out", str(Path(tmp) / "people.json")]):
                with patch.object(gwar, "source_client", side_effect=AssertionError("must fail before client")), \
                        patch("sys.stderr", new_callable=io.StringIO):
                    self.assertEqual(gwar.main(argv), 1, argv)
        client = FakeClient(lambda path, body, as_json:
                            "public page" if not as_json else {"hits": {"total": 0, "hits": []}})
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(gwar, "source_client", return_value=client):
                self.assertEqual(gwar.main(["documents", "--query", "  Условный приказ ", "--fond", " ",
                                            "--out", str(Path(tmp) / "docs.json")]), 0)
            self.assertEqual(client.calls[-1][1]["queryFields"], {"document_name": "Условный приказ"})

    def test_reindexed_document_reuses_artifact_only_for_same_content(self):
        def doc(index, name="Условный приказ по полку"):
            return {"_index": index, "_type": "document", "_id": "990001",
                    "_source": {"document_name": name, "fund_num": "9999", "deal_num": "1"}}

        def capture(path, hit):
            common.save_json(path, {"source": "gwar", "builder": "Documents", "captured_at": "2026-12-10T00:00:00+00:00",
                                    "hits": [hit], "coverage": {"complete": True}, "query": {"fund": "9999"}})

        with tempfile.TemporaryDirectory() as tmp:
            case_dir = Path(tmp) / "case"
            subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(case_dir),
                            "--research-question", "Найти условный приказ"], check=True, capture_output=True)
            first, moved, edited = (Path(tmp) / name for name in ("a.json", "b.json", "c.json"))
            capture(first, doc("gwar_document_2023_08_16"))
            capture(moved, doc("gwar_document_2027_01_05"))
            capture(edited, doc("gwar_document_2027_01_05", "Условный приказ по полку, исправленный"))
            original = register_search.register(case_dir, first, "Первый импорт")
            self.assertEqual(original["added_artifacts"], 1)
            again = register_search.register(case_dir, moved, "После переиндексации")
            self.assertEqual((again["added_artifacts"], again["artifact_ids"]), (0, original["artifact_ids"]))
            with (case_dir / "artifact-register.csv").open(encoding="utf-8-sig") as handle:
                reused, = list(csv.DictReader(handle))
            self.assertIn("reindexed_as=gwar_document_2027_01_05|document|990001", reused["access_notes"])
            (case_dir / reused["access_notes"].split("snapshot=")[1].split(";")[0]).unlink()
            rerun = register_search.register(case_dir, moved, "Повтор по ключу")
            self.assertEqual((rerun["added_artifacts"], rerun["artifact_ids"]), (0, original["artifact_ids"]))
            changed = register_search.register(case_dir, edited, "Изменённое описание")
            self.assertEqual(changed["added_artifacts"], 1)
            with (case_dir / "artifact-register.csv").open(encoding="utf-8-sig") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)

    def test_reindexed_document_lookup_rejects_unsafe_or_ambiguous_snapshots(self):
        def hit(index):
            return {"_index": index, "_type": "document", "_id": "990002",
                    "_source": {"document_name": "Условная ведомость", "fund_num": "9998"}}

        def capture(path, value):
            common.save_json(path, {"source": "gwar", "builder": "Documents", "captured_at": "2026-12-10T00:00:00+00:00",
                                    "hits": [value], "coverage": {"complete": True}, "query": {"fund": "9998"}})

        def rows(case_dir):
            with (case_dir / "artifact-register.csv").open(encoding="utf-8-sig") as handle:
                return list(csv.DictReader(handle))

        def rewrite(case_dir, rows_):
            with (case_dir / "artifact-register.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows_[0]))
                writer.writeheader()
                writer.writerows(rows_)

        with tempfile.TemporaryDirectory() as tmp:
            first, second, third = (Path(tmp) / name for name in ("a.json", "b.json", "c.json"))
            capture(first, hit("gwar_document_2023_08_16"))
            capture(second, hit("gwar_document_2025_02_01"))
            capture(third, hit("gwar_document_2027_01_05"))
            for label, tamper in (("outside", "outside"), ("edited", "edited"), ("different_record", "different_record"), ("ambiguous", None)):
                case_dir = Path(tmp) / label
                subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(case_dir),
                                "--research-question", "Найти условную ведомость"], check=True, capture_output=True)
                register_search.register(case_dir, first, "Первый импорт")
                if tamper == "outside":
                    row, = rows(case_dir)
                    stored = row["access_notes"].split("snapshot=")[1].split(";")[0]
                    copy = Path(tmp) / f"{label}-outside.json"
                    copy.write_bytes((case_dir / stored).read_bytes())
                    row["access_notes"] = row["access_notes"].replace("snapshot=" + stored, "snapshot=../" + copy.name)
                    rewrite(case_dir, [row])
                elif tamper == "edited":
                    row, = rows(case_dir)
                    stored = case_dir / row["access_notes"].split("snapshot=")[1].split(";")[0]
                    stored.write_text(stored.read_text(encoding="utf-8") + "\n", encoding="utf-8")
                elif tamper == "different_record":
                    row, = rows(case_dir)
                    stored = case_dir / row["access_notes"].split("snapshot=")[1].split(";")[0]
                    snapshot = common.read_json(stored)
                    earlier = snapshot["record"]
                    earlier["_id"] = "990003"
                    snapshot["source_record_id"] = gwar.hit_key(earlier)
                    common.save_json(stored, snapshot)
                    row["sha256"] = register_search.sha256_file(stored)
                    rewrite(case_dir, [row])
                else:
                    # Two earlier artifacts of one document, as registered before this check existed.
                    with patch.object(register_search, "previous_gwar_document", return_value=[]):
                        register_search.register(case_dir, second, "Второй импорт без проверки")
                result = register_search.register(case_dir, third, "После переиндексации")
                self.assertEqual(result["added_artifacts"], 1, label)
                if tamper is None:
                    newest = rows(case_dir)[-1]
                    self.assertIn("A-0001, A-0002", newest["reliability_notes"])
                    self.assertIn("not merged automatically", newest["reliability_notes"])

    def test_blank_volost_and_legacy_checkpoint_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(gwar, "source_client", side_effect=AssertionError("must fail before client")), \
                    patch("sys.stderr", new_callable=io.StringIO):
                self.assertEqual(gwar.main(["volost", "--volost", " ", "--gubernia", "Условная",
                                            "--out", str(Path(tmp) / "v.json")]), 1)

        def handler(path, body, as_json):
            if not as_json:
                return "public page"
            start, size = body["from"], body["size"]
            hits = [{"_index": "gwar_document_2023_08_16", "_type": "document", "_id": str(i),
                     "_source": {"document_name": f"Приказ {i}"}} for i in range(start, min(2, start + size))]
            return {"hits": {"total": 2, "hits": hits}}

        client = FakeClient(handler)
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "docs.json"
            # A checkpoint started by an earlier version with the untrimmed value.
            gwar.collect(client, {"document_name": " Приказ "}, ["document"], 1, checkpoint, builder="Documents")
            with patch.object(gwar, "source_client", return_value=client):
                self.assertEqual(gwar.main(["documents", "--query", " Приказ ", "--max-records", "2",
                                            "--out", str(checkpoint)]), 0)
            saved = common.read_json(checkpoint)
            self.assertTrue(saved["coverage"]["complete"])
            self.assertEqual(saved["query"], {"document_name": " Приказ "})
            self.assertEqual(client.calls[-1][1]["queryFields"], {"document_name": " Приказ "})
            with patch.object(gwar, "source_client", return_value=client), \
                    patch("sys.stderr", new_callable=io.StringIO):
                self.assertEqual(gwar.main(["documents", "--query", "Другой", "--out", str(checkpoint)]), 1)

    def test_documents_checkpoint_resumes_and_rejects_builder_mismatch(self):
        def make_doc(number):
            return {"_index": "gwar_document_2023_08_16", "_type": "document", "_id": str(number),
                    "_source": {"document_name": f"Документ {number}", "fund_num": "2325"}}

        def handler(path, body, as_json):
            if not as_json:
                return "public page"
            start, size = body["from"], body["size"]
            return {"hits": {"total": 2, "hits": [make_doc(i) for i in range(start, min(2, start + size))]}}

        client = FakeClient(handler)
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "docs.json"
            first = gwar.collect(client, {"fund": "2325"}, ["document"], 1, checkpoint, builder="Documents")
            self.assertFalse(first["coverage"]["complete"])
            second = gwar.collect(client, {"fund": "2325"}, ["document"], 2, checkpoint, builder="Documents")
            self.assertTrue(second["coverage"]["complete"])
            self.assertEqual(len(second["hits"]), 2)
            with self.assertRaises(common.SourceError):
                gwar.collect(client, {"fund": "2325"}, ["document"], 2, checkpoint, builder="Heroes")


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.case = self.directory / "case"
        subprocess.run([sys.executable, str(SCRIPTS / "init_case.py"), "--case-dir", str(self.case),
                        "--research-question", "Кто родители условного человека?"], check=True, capture_output=True)

    def rows(self, name):
        with (self.case / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def result(self):
        source = self.directory / "fragment.json"
        common.save_json(source, sample_fragment())
        return fs.browser_import([source], compile_patterns(surnames=["Петрова"]))

    def test_end_to_end_preserves_evidence_boundary_and_is_idempotent(self):
        path = self.directory / "analysis.json"
        common.save_json(path, self.result())
        untouched = {name: (self.case / name).read_bytes() for name in ("claims-register.csv", "person-register.csv", "relationship-register.csv")}
        first = register_search.register(self.case, path, "Найти родителей")
        second = register_search.register(self.case, path, "Найти родителей")
        self.assertEqual(first["added_artifacts"], 1)
        self.assertEqual(second["added_artifacts"], 0)
        self.assertFalse(second["added_search_log"])
        artifact = self.rows("artifact-register.csv")[0]
        self.assertEqual(artifact["originality"], "index")
        self.assertEqual(artifact["directness"], "lead-only")
        self.assertEqual(artifact["independence_group"], "")
        self.assertEqual(artifact["person_ids"], "")
        self.assertIn("DGS", artifact["archival_reference"].upper())
        snapshot = next((self.case / "sources" / "familysearch").glob("*.json"))
        self.assertEqual(hashlib.sha256(snapshot.read_bytes()).hexdigest(), artifact["sha256"])
        for name, content in untouched.items():
            self.assertEqual((self.case / name).read_bytes(), content)
        audit = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(self.case), "--json"], capture_output=True, encoding="utf-8")
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
        self.assertIn("independence_group", audit.stdout)

    def test_preserves_manual_evaluation_and_source_revisions(self):
        path = self.directory / "analysis.json"
        result = self.result()
        common.save_json(path, result)
        register_search.register(self.case, path, "goal")
        fields, rows = register_search.read_register(self.case / "artifact-register.csv", "artifact_id")
        rows[0]["independence_group"] = "ORIGINAL-ACT-1"
        register_search.save_register(self.case / "artifact-register.csv", fields, rows)
        register_search.register(self.case, path, "goal")
        self.assertEqual(self.rows("artifact-register.csv")[0]["independence_group"], "ORIGINAL-ACT-1")
        result["candidates"][0]["record"]["persons"]["observed-1"]["name"] = "Исправленное имя"
        common.save_json(path, result)
        self.assertEqual(register_search.register(self.case, path, "goal")["added_artifacts"], 1)
        self.assertEqual(len(self.rows("artifact-register.csv")), 2)

    def test_partial_empty_result_is_not_negative_evidence(self):
        result = self.result()
        result["candidates"] = []
        result["coverage"]["complete"] = False
        path = self.directory / "partial.json"
        common.save_json(path, result)
        report = register_search.register(self.case, path, "goal")
        self.assertEqual(report["result_status"], "partial")
        self.assertEqual(self.rows("artifact-register.csv"), [])
        self.assertEqual(self.rows("search-log.csv")[0]["result_status"], "partial")

    def manual_input(self, **changes):
        data = {"source": "manual", "source_or_domain": "archive.org", "query": {"surname": "Иванов", "place": "Условный уезд"},
                "coverage": {"complete": True},
                "items": [{"id": "https://archive.org/details/directory-1900#page=12", "source_title": "Адрес-календарь 1900, с. 12",
                           "source_url_or_path": "https://archive.org/details/directory-1900", "names_as_written": "Иванов Пётр, мещанин",
                           "snapshot": {"line": "Иванов Пётр, мещанин, Садовая, 5"}},
                          {"id": "directory-1900:p13:l4", "source_title": "Адрес-календарь 1900, с. 13",
                           "source_url_or_path": "https://archive.org/details/directory-1900", "names_as_written": "Иванова Анна",
                           "language_script": "ru, кириллица"}]}
        data.update(changes)
        return data

    def register_manual(self, data, name="manual.json"):
        path = self.directory / name
        common.save_json(path, data)
        return register_search.register(self.case, path, "Найти адреса")

    def test_manual_source_registers_leads_and_is_idempotent(self):
        untouched = {name: (self.case / name).read_bytes() for name in ("claims-register.csv", "person-register.csv", "relationship-register.csv")}
        data = self.manual_input()
        first = self.register_manual(data)
        second = self.register_manual(data)
        self.assertEqual(first["added_artifacts"], 2)
        self.assertEqual(first["artifact_ids"], ["A-0001", "A-0002"])
        self.assertEqual(second["added_artifacts"], 0)
        self.assertFalse(second["added_search_log"])
        artifacts = self.rows("artifact-register.csv")
        self.assertEqual(len(artifacts), 2)
        for artifact in artifacts:
            self.assertEqual(artifact["status"], "lead-only")
            self.assertEqual(artifact["directness"], "lead-only")
            self.assertTrue(artifact["source_url_or_path"].startswith("https://archive.org/"))
            self.assertTrue(artifact["names_as_written"])
            self.assertEqual(artifact["repository_or_archive"], "уточнить по источнику")
        self.assertEqual(artifacts[1]["language_script"], "ru, кириллица")
        snapshots = sorted((self.case / "sources" / "manual").glob("*.json"))
        self.assertEqual(len(snapshots), 2)
        saved = json.loads(snapshots[0].read_text(encoding="utf-8"))
        self.assertIn(saved["record"]["id"], {item["id"] for item in data["items"]})
        logs = self.rows("search-log.csv")
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["source_or_domain"], "archive.org")
        self.assertEqual(logs[0]["result_status"], "found")
        self.assertEqual(logs[0]["artifact_ids"], "A-0001;A-0002")
        for name, content in untouched.items():
            self.assertEqual((self.case / name).read_bytes(), content)

    def test_register_adapts_to_split_locator_columns(self):
        """Дело может хранить ссылку и локальную копию в двух колонках.

        Локальная доработка реестра (source_url + local_path) не должна
        ломать запись после обновления навыка.
        """
        register_path = self.case / "artifact-register.csv"
        header = register_path.read_text(encoding="utf-8").splitlines(keepends=True)
        header[0] = header[0].replace("source_url_or_path", "source_url,local_path")
        register_path.write_text("".join(header), encoding="utf-8")
        copy = self.case / "sources" / "extract.txt"
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text("Иванов Пётр, мещанин\n", encoding="utf-8")
        data = self.manual_input(items=[
            {"id": "page-1", "source_title": "Выписка", "source_url": "https://example.org/book",
             "local_path": "sources/extract.txt", "names_as_written": "Иванов Пётр",
             "independence_group": "book-1900", "snapshot": {"line": "Иванов Пётр"}},
            {"id": "page-2", "source_title": "Заметка без ссылки",
             "names_as_written": "Иванова Анна", "snapshot": {"line": "Иванова Анна"}}])
        report = self.register_manual(data)
        self.assertEqual(report["added_artifacts"], 2)
        artifact = self.rows("artifact-register.csv")[0]
        self.assertEqual(artifact["source_url"], "https://example.org/book")
        self.assertEqual(artifact["local_path"], "sources/extract.txt")
        self.assertEqual(artifact["independence_group"], "book-1900")
        self.assertEqual(artifact["sha256"], hashlib.sha256(copy.read_bytes()).hexdigest())
        self.assertNotIn("source_url_or_path", artifact)
        note = self.rows("artifact-register.csv")[1]
        self.assertEqual(note["source_url"], "")
        self.assertFalse(Path(note["local_path"]).is_absolute())
        self.assertEqual(Path(note["local_path"]).parent, Path("sources", "manual"))
        self.assertEqual(note["sha256"], hashlib.sha256((self.case / note["local_path"]).read_bytes()).hexdigest())
        self.assertIn(f"snapshot={note['local_path']}; sha256_of={note['local_path']}", note["access_notes"])
        self.assertEqual(self.register_manual(data)["added_artifacts"], 0)
        audit = subprocess.run([sys.executable, str(SCRIPTS / "audit_evidence.py"),
                                "--case-dir", str(self.case), "--json"], capture_output=True, encoding="utf-8")
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)

    def test_next_id_keeps_case_number_width(self):
        rows = [{"artifact_id": "A-001"}, {"artifact_id": "A-242"}]
        self.assertEqual(register_search.next_id(rows, "artifact_id", "A-"), "A-243")
        self.assertEqual(register_search.next_id([], "artifact_id", "A-"), "A-0001")
        self.assertEqual(register_search.next_id([{"artifact_id": "A-999"}], "artifact_id", "A-"), "A-1000")
        self.assertEqual(register_search.next_id([{"search_id": "S-009"}], "search_id", "S-"), "S-010")

    def test_split_register_classifies_combined_local_path_and_streams_hash(self):
        register = self.case / "artifact-register.csv"
        register.write_text(register.read_text(encoding="utf-8").replace("source_url_or_path", "source_url,local_path"), encoding="utf-8")
        copy = self.case / "extract.txt"
        content = b"synthetic local source\n" * 100
        copy.write_bytes(content)
        original_read = Path.read_bytes

        def bounded_read(path):
            if path == copy:
                self.fail("Local source copies must be hashed without an unbounded read_bytes")
            return original_read(path)

        item = {"id": "local", "source_title": "Synthetic extract", "source_url_or_path": "extract.txt"}
        with patch.object(Path, "read_bytes", bounded_read):
            self.register_manual(self.manual_input(items=[item]))
        row = self.rows("artifact-register.csv")[0]
        self.assertEqual(row["source_url"], "")
        self.assertEqual(row["local_path"], "extract.txt")
        self.assertEqual(row["sha256"], hashlib.sha256(content).hexdigest())
        self.assertEqual(row["directness"], "lead-only")

    def test_missing_local_copy_keeps_unknown_hash_without_parent_guess(self):
        register = self.case / "artifact-register.csv"
        register.write_text(register.read_text(encoding="utf-8").replace("source_url_or_path", "source_url,local_path"), encoding="utf-8")
        (self.case.parent / "missing.txt").write_text("unrelated parent file", encoding="utf-8")
        item = {"id": "missing", "source_title": "Unavailable copy", "source_url": "https://example.org/book",
                "local_path": "missing.txt"}
        self.register_manual(self.manual_input(items=[item]))
        row = self.rows("artifact-register.csv")[0]
        self.assertEqual(row["local_path"], "missing.txt")
        self.assertEqual(row["sha256"], "")
        self.assertIn("local_copy_hash=unavailable", row["access_notes"])
        self.assertTrue(list((self.case / "sources" / "manual").glob("*.json")))
        self.assertEqual(self.register_manual(self.manual_input(items=[item]))["added_artifacts"], 0)

    def test_single_column_url_keeps_snapshot_hash(self):
        copy = self.case / "extract.txt"
        copy.write_text("different from the snapshot", encoding="utf-8")
        item = {"id": "url", "source_title": "Source URL", "source_url_or_path": "https://example.org/book",
                "local_path": "extract.txt"}
        self.register_manual(self.manual_input(items=[item]))
        row = self.rows("artifact-register.csv")[0]
        snapshot = next((self.case / "sources" / "manual").glob("*.json"))
        self.assertEqual(row["source_url_or_path"], item["source_url_or_path"])
        self.assertEqual(row["sha256"], hashlib.sha256(snapshot.read_bytes()).hexdigest())
        self.assertIn("sha256_of=snapshot", row["access_notes"])

    def test_single_column_local_path_hashes_the_recorded_copy(self):
        copy = self.case / "scan:page.txt"
        copy.write_bytes(b"synthetic copy")
        for i, locator in enumerate((copy.name, str(copy))):
            with self.subTest(locator=locator):
                item = {"id": f"local-{i}", "source_title": "Local source", "source_url_or_path": locator}
                self.register_manual(self.manual_input(items=[item]))
                row = self.rows("artifact-register.csv")[-1]
                self.assertEqual(row["source_url_or_path"], locator)
                self.assertEqual(row["sha256"], hashlib.sha256(copy.read_bytes()).hexdigest())

    def test_combined_locator_keeps_windows_and_colon_paths_local(self):
        for locator in (r"C:\scans\page.jpg", "C:/scans/page.jpg", "scan:page.jpg"):
            with self.subTest(locator=locator):
                values = register_search.locator_values({"source_url_or_path": locator},
                                                         Path("snapshot.json"), ("source_url", "local_path"))
                self.assertEqual(values, {"source_url": "", "local_path": locator})
        self.assertTrue(register_search.is_url_locator("https://example.org/scan"))
        explicit = register_search.locator_values({"source_url": "urn:synthetic:source"},
                                                  Path("snapshot.json"), ("source_url", "local_path"))
        self.assertEqual(explicit, {"source_url": "urn:synthetic:source", "local_path": ""})

    def test_explicit_source_url_remains_authoritative_for_hash(self):
        item = {"id": "explicit", "source_title": "Explicit URI", "source_url": "urn:synthetic:source"}
        self.register_manual(self.manual_input(items=[item]))
        row = self.rows("artifact-register.csv")[0]
        snapshot = next((self.case / "sources" / "manual").glob("*.json"))
        self.assertEqual(row["source_url_or_path"], item["source_url"])
        self.assertEqual(row["sha256"], hashlib.sha256(snapshot.read_bytes()).hexdigest())

    def test_unresolved_home_keeps_local_copy_hash_unknown(self):
        with patch.object(Path, "expanduser", side_effect=RuntimeError("unresolved home")):
            self.assertEqual(register_search.local_copy_hash(self.case, "~unavailable/scan.jpg"), "")

    def test_manual_sources_with_same_local_record_id_stay_separate(self):
        item = {"id": "page-1", "source_title": "Локальная заметка", "snapshot": {"line": "Условный текст"}}
        self.register_manual(self.manual_input(source_or_domain="Источник A", items=[item]))
        second = self.register_manual(self.manual_input(source_or_domain="Источник B", items=[item]), "other.json")
        self.assertEqual(second["added_artifacts"], 1)
        self.assertEqual(len(self.rows("artifact-register.csv")), 2)
        snapshots = [json.loads(path.read_text(encoding="utf-8")) for path in (self.case / "sources" / "manual").glob("*.json")]
        self.assertEqual({item["record"]["source_or_domain"] for item in snapshots}, {"Источник A", "Источник B"})

    def test_manual_unknown_coverage_stays_partial_and_originality_unknown(self):
        data = self.manual_input()
        del data["coverage"]
        result = self.register_manual(data)
        self.assertEqual(result["result_status"], "partial")
        for artifact in self.rows("artifact-register.csv"):
            self.assertEqual(artifact["originality"], "unknown")
            self.assertEqual(artifact["source_type"], "unknown")
            self.assertNotIn("установлен", artifact["provenance_level"])
            self.assertEqual(artifact["independence_group"], "")
        empty = self.register_manual({**data, "items": []}, "unknown-empty.json")
        self.assertEqual(empty["result_status"], "partial")

    def test_manual_source_empty_items_is_not_found(self):
        report = self.register_manual(self.manual_input(items=[]))
        self.assertEqual(report["result_status"], "not-found")
        self.assertEqual(self.rows("artifact-register.csv"), [])
        report = self.register_manual(self.manual_input(items=[], coverage={"complete": False}), "partial.json")
        self.assertEqual(report["result_status"], "partial")
        self.assertEqual([row["result_status"] for row in self.rows("search-log.csv")], ["not-found", "partial"])

    def test_manual_source_rejects_bad_input(self):
        item = self.manual_input()["items"][0]
        def without(key):
            data = self.manual_input()
            del data[key]
            return data
        cases = {
            "no domain": without("source_or_domain"),
            "no items": without("items"),
            "items not a list": self.manual_input(items={"id": "x"}),
            "no id": self.manual_input(items=[{k: v for k, v in item.items() if k != "id"}]),
            "unknown key": self.manual_input(items=[{**item, "foo": "bar"}]),
            "no title": self.manual_input(items=[{k: v for k, v in item.items() if k != "source_title"}]),
            "snapshot not dict": self.manual_input(items=[{**item, "snapshot": "text"}]),
        }
        for label, data in cases.items():
            with self.subTest(label), self.assertRaises(common.SourceError):
                self.register_manual(data, "bad.json")
        self.assertEqual(self.rows("artifact-register.csv"), [])
        self.assertEqual(self.rows("search-log.csv"), [])

    def test_malformed_search_output_fails_without_traceback(self):
        person = {"name": "Анна", "principal": True}
        def fs_input(candidate):
            return {"source": "familysearch", "coverage": {"complete": True}, "candidates": [candidate]}
        def fs_record(**changes):
            return fs_input({"rid": "R1", "record": {"persons": {"p1": person}, **changes}})
        cases = {
            "top-level array": [{"source": "gwar", "hits": []}],
            "candidate not object": fs_input("x"),
            "candidate without rid": fs_input({"record": {"persons": {"p1": person}}}),
            "rid not text": fs_input({"rid": ["R1"], "record": {"persons": {"p1": person}}}),
            "person not object": fs_record(persons={"p1": "Анна"}),
            "persons value list": fs_record(persons={"p1": ["Анна"]}),
            "ark not text": fs_record(persons={"p1": {**person, "ark": 5}}),
            "names not list": fs_record(persons={"p1": {**person, "names": "Анна"}}),
            "browser_url not text": fs_record(browser_url=5),
            "locations not list": fs_input({"rid": "R1", "record": {"persons": {"p1": person}}, "locations": "x"}),
            "hit not object": {"source": "gwar", "coverage": {"complete": True}, "hits": ["x"]},
            "hit without _id": {"source": "gwar", "coverage": {"complete": True}, "hits": [{"_source": {}}]},
            "gwar captured_at not text": {"source": "gwar", "coverage": {"complete": True}, "captured_at": 5,
                                          "hits": [{"_id": "1", "_source": {}}]},
        }
        for label, data in cases.items():
            with self.subTest(label):
                path = self.directory / "bad.json"
                common.save_json(path, data)
                proc = subprocess.run([sys.executable, str(SCRIPTS / "register_search.py"), "--case-dir", str(self.case),
                                       "--input", str(path), "--research-goal", "goal"], capture_output=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 1)
                self.assertTrue(proc.stderr.startswith("Ошибка: "), proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(self.rows("artifact-register.csv"), [])
        self.assertEqual(self.rows("search-log.csv"), [])

    def test_snapshot_locator_is_relative_and_verified_by_audit(self):
        result = self.result()
        result["candidates"][0]["record"]["browser_url"] = ""
        result["candidates"][0]["record"]["persons"] = {"p1": {"name": "Анна Петрова", "principal": True}}
        path = self.directory / "analysis.json"
        common.save_json(path, result)
        register_search.register(self.case, path, "goal")
        row = self.rows("artifact-register.csv")[0]
        locator = row["source_url_or_path"]
        self.assertFalse(Path(locator).is_absolute())
        self.assertEqual(Path(locator).parent, Path("sources", "familysearch"))
        self.assertNotIn("\\", locator)  # прямые слеши на любой ОС: дело переносимо
        self.assertIn(f"snapshot={locator}; sha256_of={locator}", row["access_notes"])
        audit_cmd = [sys.executable, str(SCRIPTS / "audit_evidence.py"), "--case-dir", str(self.case),
                     "--json", "--verify-local-files"]
        audit = subprocess.run(audit_cmd, capture_output=True, encoding="utf-8", cwd=self.directory)
        self.assertEqual(json.loads(audit.stdout)["summary"]["local_files"]["matched"], 1, audit.stdout)
        (self.case / locator).write_text("{}\n", encoding="utf-8")
        audit = subprocess.run(audit_cmd, capture_output=True, encoding="utf-8", cwd=self.directory)
        self.assertEqual(json.loads(audit.stdout)["summary"]["local_files"]["mismatched"], 1, audit.stdout)

    def test_manual_source_changed_snapshot_for_same_id_is_rejected(self):
        self.register_manual(self.manual_input())
        snapshot = next((self.case / "sources" / "manual").glob("*.json"))
        saved = json.loads(snapshot.read_text(encoding="utf-8"))
        saved["record"]["snapshot"] = {"line": "подменённая строка"}
        snapshot.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        fields, rows = register_search.read_register(self.case / "artifact-register.csv", "artifact_id")
        register_search.save_register(self.case / "artifact-register.csv", fields, [])
        with self.assertRaises(common.SourceError) as caught:
            self.register_manual(self.manual_input(), "again.json")
        self.assertIn("не соответствует", str(caught.exception))

    def test_gwar_import_and_restart_between_register_writes(self):
        path = self.directory / "gwar.json"
        common.save_json(path, {"source": "gwar", "hits": [hit(1), hit(2)], "query": {"birth_place": "Условное село"},
                                "coverage": {"complete": True}, "captured_at": common.timestamp()})
        original_save = register_search.save_register
        def fail_log(path, fields, rows):
            if path.name == "search-log.csv":
                raise OSError("simulated interruption")
            original_save(path, fields, rows)
        with patch.object(register_search, "save_register", side_effect=fail_log):
            with self.assertRaises(OSError):
                register_search.register(self.case, path, "goal")
        report = register_search.register(self.case, path, "goal")
        self.assertEqual(report["added_artifacts"], 0)
        self.assertEqual(len(self.rows("artifact-register.csv")), 2)
        self.assertEqual(len(self.rows("search-log.csv")), 1)
        self.assertEqual(self.rows("artifact-register.csv")[0]["source_url_or_path"],
                         "https://gwar.mil.ru/heroes/chelovek_donesenie1/")

    def test_gwar_card_locators_keep_unknown_routes_in_snapshot(self):
        for kind, identifier, suffix in (
            ("chelovek_donesenie", "12", "chelovek_donesenie12/"),
            ("chelovek_gospital", "34", "chelovek_gospital34/"),
            ("chelovek_plen", "78", "chelovek_plen78/"),
            ("unknown", "56", ""),
            ("chelovek_donesenie", "1/../../elsewhere", ""),
            ("chelovek_gospital", "１２", ""),
        ):
            with self.subTest(kind=kind, identifier=identifier):
                record = {**hit(1), "_type": kind, "_id": identifier}
                item, = register_search.gwar_items({"hits": [record]})
                self.assertEqual(item["source_url_or_path"], "https://gwar.mil.ru/heroes/" + suffix)
                self.assertEqual(item["snapshot"], record)

    def test_gwar_import_keeps_volost_uezd_and_gubernia(self):
        path = self.directory / "gwar.json"
        record = hit(1)
        record["_source"].update({"birth_place": None, "birth_place_volost": "Условная вол.",
                                  "birth_place_uezd": "Условный у.", "birth_place_gubernia": "Условная губ."})
        common.save_json(path, {"source": "gwar", "hits": [record], "coverage": {"complete": True},
                                "query": {"last_name": "Иванов"}})
        register_search.register(self.case, path, "goal")
        self.assertEqual(self.rows("artifact-register.csv")[0]["place_as_written"],
                         "Условная вол., Условный у., Условная губ.")

    def test_gwar_search_score_changes_do_not_duplicate_source_cards(self):
        path = self.directory / "gwar.json"
        record = {**hit(1), "_score": 150.0}
        data = {"source": "gwar", "hits": [record], "coverage": {"complete": True}, "query": {"birth_place": "Условное село"}}
        common.save_json(path, data)
        register_search.register(self.case, path, "goal")
        fields, rows = register_search.read_register(self.case / "artifact-register.csv", "artifact_id")
        rows[0]["independence_group"] = "REVIEWED-DOCUMENT"
        register_search.save_register(self.case / "artifact-register.csv", fields, rows)
        record["_score"] = 95.0
        data["query"] = {"last_name": "Иванов"}
        common.save_json(path, data)
        second = register_search.register(self.case, path, "goal")
        self.assertEqual(second["added_artifacts"], 0)
        self.assertTrue(second["added_search_log"])
        self.assertEqual(len(self.rows("artifact-register.csv")), 1)
        self.assertEqual(self.rows("artifact-register.csv")[0]["independence_group"], "REVIEWED-DOCUMENT")
        record["_source"]["first_name"] = "Исправленное имя"
        common.save_json(path, data)
        self.assertEqual(register_search.register(self.case, path, "goal")["added_artifacts"], 1)

    def test_browser_index_text_uses_same_registers_without_inventing_parent_role(self):
        page = self.directory / "browser.json"
        snapshot = {"url": "https://www.familysearch.org/en/search/record/results?q.surname=test",
                    "scope": {"description": "one observed result", "page": 1},
                    "rows": [{"name": "Иван Иванов", "url": "https://www.familysearch.org/ark:/61903/1:1:TEST-ROW",
                              "text": "Иван Иванов. Parents: Мария Петрова, Пётр Иванов"}]}
        common.save_json(page, snapshot)
        result = fs.browser_import([page, page], compile_patterns(surnames=["Петрова"]))
        self.assertEqual(len(result["candidates"]), 1)
        self.assertIsNone(result["hits"]["Петрова"][0]["pid"])
        self.assertIsNone(result["hits"]["Петрова"][0]["principal"])
        self.assertFalse(result["coverage"]["complete"])
        record = result["candidates"][0]["record"]
        self.assertNotIn("rels", record)
        self.assertIn("Мария Петрова", record["browser_text"])
        self.assertNotIn("facts", record["persons"]["principal"])
        output = self.directory / "browser-analysis.json"
        common.save_json(output, result)
        report = register_search.register(self.case, output, "Найти родителей")
        self.assertEqual(report["added_artifacts"], 1)
        self.assertEqual(report["result_status"], "partial")
        self.assertEqual(self.rows("claims-register.csv"), [])

    def test_browser_import_rejects_foreign_urls_and_conflicting_rows(self):
        page = self.directory / "browser.json"
        snapshot = {"url": "https://www.familysearch.org/en/search/record/results", "scope": {},
                    "rows": [{"name": "Иван Иванов", "url": "https://other.invalid/ark:/61903/1:1:TEST", "text": "Иван Иванов"}]}
        common.save_json(page, snapshot)
        with self.assertRaises(common.SourceError):
            fs.browser_import([page], [])
        snapshot["rows"][0]["url"] = "https://www.familysearch.org/ark:/61903/1:1:TEST"
        snapshot["rows"].append({**snapshot["rows"][0], "text": "Исправленная строка"})
        common.save_json(page, snapshot)
        with self.assertRaises(common.SourceError):
            fs.browser_import([page], [])

class HttpAndCliTests(unittest.TestCase):
    def test_cyrillic_search_and_page_context_reach_source_unchanged(self):
        # Live GWAR returned a false empty result until the source's UTF-8 JSON
        # representation and /heroes/ page context were preserved in the port.
        client = common.SourceClient(gwar.BASE, interval=0, referer=gwar.BASE + "/heroes/")
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, *args):
                return b'{"hits":{"total":0,"hits":[]}}'
        with patch.object(client.opener, "open", return_value=Response()) as opened:
            client.request("/gt_data/?builder=Heroes", {"queryFields": {"last_name": "Иванов"}})
            request = opened.call_args.args[0]
            self.assertIn("Иванов".encode("utf-8"), request.data)
            self.assertEqual(request.get_header("Referer"), gwar.BASE + "/heroes/")

    def test_html_challenge_is_access_failure_even_with_http_200(self):
        client = common.SourceClient(gwar.BASE, interval=0)
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, *args):
                return b'<html><div class="smartcaptcha">human verification</div></html>'
        with patch.object(client.opener, "open", return_value=Response()) as opened:
            with self.assertRaises(common.SourceError) as caught:
                client.request("/test")
            self.assertEqual(caught.exception.status, 403)
            self.assertEqual(opened.call_count, 1)

    def test_rate_limit_and_access_denials_are_not_retried_or_echoed(self):
        client = common.SourceClient(gwar.BASE, interval=0)
        for status in (401, 403, 429):
            error = urllib.error.HTTPError(gwar.BASE, status, "synthetic-secret", {}, None)
            with patch.object(client.opener, "open", side_effect=error) as opened:
                with self.assertRaises(common.SourceError) as caught:
                    client.request("/test")
                self.assertEqual(opened.call_count, 1)
                self.assertNotIn("synthetic-secret", str(caught.exception))

    def test_error_responses_are_closed(self):
        class CloseError(io.BytesIO):
            def close(self):
                super().close()
                raise OSError("close failed")

        client = common.SourceClient(gwar.BASE, interval=0)
        for body_type in (io.BytesIO, CloseError):
            with self.subTest(body=body_type.__name__):
                body = body_type(b"error page")
                error = urllib.error.HTTPError(gwar.BASE, 404, "missing", {}, body)
                with patch.object(client.opener, "open", side_effect=error):
                    with self.assertRaises(common.SourceError) as caught:
                        client.request("/test")
                self.assertEqual(caught.exception.status, 404)
                self.assertTrue(body.closed)

    def test_transport_failures_give_clear_errors(self):
        class Response:
            def __init__(self, data=b"{}", error=None):
                self.data, self.error, self.sizes = data, error, []
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, size=-1):
                self.sizes.append(size)
                if self.error:
                    raise self.error
                return self.data if size < 0 else self.data[:size]
        def call(side_effect):
            client = common.SourceClient(gwar.BASE, interval=0)
            with patch.object(client.opener, "open", side_effect=side_effect) as opened, \
                    patch.object(common.time, "sleep") as slept:
                try:
                    return client.request("/test"), opened.call_count, slept
                except common.SourceError as exc:
                    return exc, opened.call_count, slept
        for error in (http.client.IncompleteRead(b"{", 10), ConnectionResetError()):
            with self.subTest(error=type(error).__name__):
                result, calls, _ = call(lambda *args, **kwargs: Response(error=error))
                self.assertIsInstance(result, common.SourceError)
                self.assertEqual(calls, 3)
        flaky = iter([Response(error=http.client.IncompleteRead(b"{", 10)), Response(b'{"ok": 1}')])
        self.assertEqual(call(lambda *args, **kwargs: next(flaky))[:2], ({"ok": 1}, 2))
        result, calls, _ = call(lambda *args, **kwargs: Response(b'{"a": "\xff"}'))
        self.assertIn("UTF-8", str(result))
        self.assertEqual(calls, 1)
        for error in (ssl.SSLCertVerificationError(1, "certificate verify failed"),
                      urllib.error.URLError(ssl.SSLCertVerificationError(1, "certificate verify failed"))):
            result, calls, _ = call(error)
            self.assertIn("Сертификат TLS", str(result))
            self.assertEqual(calls, 1)
        big = Response(b'"' + b"a" * common.MAX_RESPONSE_BYTES + b'"')
        result, calls, _ = call(lambda *args, **kwargs: big)
        self.assertIn("МБ", str(result))
        self.assertEqual(big.sizes, [common.MAX_RESPONSE_BYTES + 1])

    def test_truncated_declared_body_is_not_accepted_as_valid_json(self):
        class Socket:
            def __init__(self, payload):
                self.payload = payload

            def makefile(self, mode):
                return io.BytesIO(self.payload)

        def response(body, length):
            raw = b"HTTP/1.1 200 OK\r\nContent-Length: " + str(length).encode("ascii") + b"\r\n\r\n" + body
            result = http.client.HTTPResponse(Socket(raw))
            result.begin()
            return result

        client = common.SourceClient(gwar.BASE, interval=0)
        with patch.object(client.opener, "open", side_effect=lambda *a, **k: response(b"{}", 10)) as opened, \
                patch.object(common.time, "sleep"):
            with self.assertRaises(common.SourceError):
                client.request("/test")
        self.assertEqual(opened.call_count, 3)

        with patch.object(client.opener, "open", side_effect=[response(b"{}", 10), response(b'{"ok": 1}', 9)]) as opened, \
                patch.object(common.time, "sleep"):
            self.assertEqual(client.request("/test"), {"ok": 1})
        self.assertEqual(opened.call_count, 2)

    def test_empty_http_200_json_response_retries_while_non_json_stops(self):
        class Response:
            def __init__(self, data, status=200):
                self.data = data
                self.status = status
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, *args):
                return self.data

        client = common.SourceClient(gwar.BASE, interval=0)
        with patch.object(client.opener, "open", side_effect=lambda *a, **k: Response(b"  \n")) as opened, \
                patch.object(common.time, "sleep"):
            with self.assertRaises(common.SourceError) as caught:
                client.request("/test")
        self.assertEqual(opened.call_count, 3)
        self.assertTrue(caught.exception.retryable)

        with patch.object(client.opener, "open", side_effect=[Response(b""), Response(b'{"ok": 1}')]) as opened, \
                patch.object(common.time, "sleep"):
            self.assertEqual(client.request("/test"), {"ok": 1})
        self.assertEqual(opened.call_count, 2)

        with patch.object(client.opener, "open", return_value=Response(b"", status=204)) as opened, \
                patch.object(common.time, "sleep"), self.assertRaises(common.SourceError):
            client.request("/test")
        self.assertEqual(opened.call_count, 1)

        with patch.object(client.opener, "open", side_effect=lambda *a, **k: Response(b"plain text error")) as opened, \
                patch.object(common.time, "sleep"):
            with self.assertRaises(common.SourceError) as caught:
                client.request("/test")
        self.assertEqual(opened.call_count, 1)
        self.assertFalse(caught.exception.retryable)

        with patch.object(client.opener, "open", side_effect=lambda *a, **k: Response(b"")) as opened, \
                patch.object(common.time, "sleep"):
            self.assertEqual(client.request("/test", as_json=False), "")
        self.assertEqual(opened.call_count, 1)

        for payload in (b"<html>login</html>", b'<div class="smartcaptcha"></div>'):
            with patch.object(client.opener, "open", side_effect=lambda *a, p=payload, **k: Response(p)) as opened, \
                    patch.object(common.time, "sleep"):
                with self.assertRaises(common.SourceError) as caught:
                    client.request("/test")
            self.assertEqual(opened.call_count, 1)
            self.assertEqual(caught.exception.status, 403)
            self.assertFalse(caught.exception.retryable)

    def test_short_retry_after_waits_once_and_long_or_429_stops(self):
        def busy(seconds, status=503):
            return urllib.error.HTTPError(gwar.BASE, status, "busy", {"Retry-After": seconds}, None)
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, *args):
                return b'{"ok": 1}'
        client = common.SourceClient(gwar.BASE, interval=0)
        with patch.object(client.opener, "open", side_effect=[busy("5"), Response()]) as opened, \
                patch.object(common.time, "sleep") as slept:
            self.assertEqual(client.request("/test"), {"ok": 1})
        self.assertEqual(opened.call_count, 2)
        self.assertIn(unittest.mock.call(5), slept.call_args_list)
        for side_effect, calls in (([busy("5"), busy("5")], 2), ([busy("600")], 1),
                                   ([busy("Wed, 21 Oct 2026 07:28:00 GMT")], 1), ([busy("5", 429)], 1)):
            with self.subTest(side_effect=side_effect), patch.object(client.opener, "open", side_effect=side_effect) as opened, \
                    patch.object(common.time, "sleep"):
                with self.assertRaises(common.SourceError):
                    client.request("/test")
                self.assertEqual(opened.call_count, calls)

    def test_cross_origin_redirect_never_forwards_session(self):
        request = urllib.request.Request(gwar.BASE + "/test", headers={"Cookie": "public-session=synthetic"})
        with self.assertRaises(common.SourceError):
            common.SameOriginRedirect().redirect_request(request, None, 302, "redirect", {}, "https://other.invalid/test")

    def test_command_help_is_available(self):
        for script in ("familysearch.py", "gwar.py", "register_search.py"):
            for flags in ([], ["-I"]):
                result = subprocess.run([sys.executable, *flags, str(SCRIPTS / script), "--help"], capture_output=True, encoding="utf-8")
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_outputs_cannot_be_inside_skill(self):
        for path in (SCRIPTS / "private.json", SCRIPTS.parent):
            with self.assertRaises(common.SourceError):
                common.outside_skill(path)

    def test_state_lock_excludes_another_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lock"
            with common.state_lock(path):
                with self.assertRaises(common.SourceError):
                    with common.state_lock(path):
                        self.fail("concurrent writer")
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
