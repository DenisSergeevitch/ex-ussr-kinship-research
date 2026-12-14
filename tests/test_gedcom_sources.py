"""Synthetic cases: source discovery is not evidence or tree mutation."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "gedcom_sources.py"

GED551 = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Person /One/
1 FAMC @F1@
1 FAMC @FMISSING@
1 BIRT
2 DATE 1900
2 SOUR @S1@
3 PAGE л. 12
2 NOTE See https://example.test/scan?i=75
3 CONC 7&frame=2
3 CONT Фонд 12, оп. 3, д. 4
0 @I2@ INDI
1 NAME Private /Other/
1 NOTE https://private.test/should-not-be-emitted
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
1 MARR
2 SOUR @S2@
3 PAGE sheet 5
0 @S1@ SOUR
1 TITL Birth register
1 NOTE @N1@
0 @N1@ NOTE shared source note
1 OBJE @M1@
0 @M1@ OBJE
1 FILE /private/archive.jpg
2 _URL https://example.test/media?x=1&i=757
0 @S2@ SOUR
1 TITL Family record
1 NOTE @N2@
0 @N2@ NOTE chain
1 NOTE @N2@
1 NOTE @N404@
0 TRLR
"""

GED7 = """0 HEAD
1 GEDC
2 VERS 7.0.0
0 @I1@ INDI
1 BIRT
2 SOUR @S1@
3 PAGE image 8
2 SNOTE @N1@
0 @S1@ SOUR
1 TITL Historic record
1 _LINK https://example.test/ark?i=7&foo=2
0 @N1@ SNOTE
1 CONT See https://example.test/notes?id=8
0 TRLR
"""


class GedcomSourcesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tree = Path(self.tmp.name) / "input.ged"

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.tree), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_compact_preserves_all_fields_and_scope(self):
        for tree in (GED551, GED7):
            self.tree.write_text(tree, encoding="utf-8")
            for scope in (("--person", "@I1@"), ("--all",)):
                with self.subTest(scope=scope, header=tree[:35]):
                    normal = self.run_script(*scope)
                    compact = self.run_script(*scope, "--compact")
                    self.assertEqual(normal.returncode, 0, normal.stderr)
                    self.assertEqual(compact.returncode, 0, compact.stderr)
                    data = json.loads(normal.stdout)
                    self.assertEqual(normal.stdout, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
                    self.assertEqual(json.loads(compact.stdout), data)
                    self.assertLess(len(compact.stdout), len(normal.stdout))
                    self.assertEqual(compact.stdout.count("\n"), 1)
        self.assertEqual(self.run_script("--compact").returncode, 2)
        self.assertEqual(self.run_script("--person", "@I1@", "--compact", "--review").returncode, 2)

    def test_selected_person_and_linked_family_preserve_source_context(self):
        self.tree.write_text(GED551, encoding="utf-8")
        before = self.tree.read_bytes()
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(self.tree.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.tree.parent.iterdir()), ["input.ged"])
        self.assertEqual(data["selection"]["linked_families"], ["@F1@"])
        self.assertEqual({x["value"] for x in data["findings"] if x["kind"] == "url"},
                         {"https://example.test/scan?i=757&frame=2", "https://example.test/media?x=1&i=757"})
        self.assertNotIn("should-not-be-emitted", result.stdout)
        birth = next(x for x in data["findings"] if x["kind"] == "url" and "/scan?" in x["value"])
        self.assertEqual([x["tag"] for x in birth["path"]], ["INDI", "BIRT", "NOTE"])
        media = next(x for x in data["findings"] if x["kind"] == "file")
        self.assertEqual([x["tag"] for x in media["path"]], ["INDI", "BIRT", "SOUR", "SOUR", "NOTE", "NOTE", "OBJE", "OBJE", "FILE"])
        family_citation = next(x for x in data["findings"] if x["kind"] == "citation" and x["value"] == "sheet 5")
        self.assertEqual(family_citation["owner"]["selection"], "linked-family")
        self.assertEqual(family_citation["owner"]["members"][1]["xref"], "@I1@")
        self.assertEqual({x["kind"] for x in data["diagnostics"]},
                         {"unresolved_family", "unresolved_reference", "reference_cycle"})

    def test_gedcom7_shared_note_and_precise_urls(self):
        self.tree.write_text(GED7, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["input"]["version"], "7")
        self.assertEqual({x["value"] for x in data["findings"] if x["kind"] == "url"},
                         {"https://example.test/ark?i=7&foo=2", "https://example.test/notes?id=8"})
        self.assertEqual(next(x for x in data["findings"] if x["kind"] == "url" and "/notes?" in x["value"])["path"][-1]["xref"], "@N1@")

    def test_shared_note_preserves_local_index_and_family_source(self):
        tree = GED7.replace("1 BIRT\n", "1 FAMC @F1@\n1 BIRT\n")
        tree = tree.replace("1 CONT See https://example.test/notes?id=8", "1 CONT Local index: sources/maternal-index.txt")
        tree = tree.replace("0 TRLR", "0 @F1@ FAM\n1 CHIL @I1@\n1 MARR\n2 SOUR @S2@\n0 @S2@ SOUR\n1 OBJE @M1@\n0 @M1@ OBJE\n1 FILE sources/marriage.txt\n0 TRLR")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        note = next(x for x in data["findings"] if x["kind"] == "note" and "maternal-index.txt" in x["value"])
        self.assertEqual(note["owner"]["xref"], "@I1@")
        self.assertEqual(note["path"][-1]["xref"], "@N1@")
        media = next(x for x in data["findings"] if x["kind"] == "file" and x["value"] == "sources/marriage.txt")
        self.assertEqual(media["owner"]["xref"], "@F1@")

    def test_conc_recovery_preserves_unicode_and_hashes_original(self):
        import hashlib
        encoded = GED551.encode("utf-8").replace("Birth register".encode(), b"\xd0\n2 CONC \x90")
        self.tree.write_bytes(encoded)
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["input"]["sha256"], hashlib.sha256(encoded).hexdigest())
        self.assertTrue(data["input"]["recovered_conc_lines"])
        self.assertTrue(any(x["kind"] == "citation" and x["value"] == "А" for x in data["findings"]))
        self.assertEqual(self.tree.read_bytes(), encoded)

    def test_requires_explicit_scope_and_reports_ambiguous_xrefs(self):
        self.tree.write_text(GED551, encoding="utf-8")
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertNotEqual(self.run_script("--person", "@S1@").returncode, 0)
        self.assertNotEqual(self.run_script("--family", "@MISSING@").returncode, 0)
        data = json.loads(self.run_script("--family", "@F1@").stdout)
        self.assertEqual({x["owner"]["xref"] for x in data["findings"]}, {"@F1@"})
        data = json.loads(self.run_script("--all").stdout)
        self.assertIn("https://private.test/should-not-be-emitted", {x["value"] for x in data["findings"] if x["kind"] == "url"})

    def test_explicit_scope_cannot_be_broadened_by_all(self):
        self.tree.write_text(GED551, encoding="utf-8")
        for selector, xref in (("--person", "@I1@"), ("--family", "@F1@")):
            with self.subTest(selector=selector):
                result = self.run_script(selector, xref, "--all")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("--all", result.stderr)

    def test_refuses_linked_input_without_exposing_the_target(self):
        source = self.tree.with_name("other.ged")
        source.write_text(GED551, encoding="utf-8")
        try:
            self.tree.symlink_to(source)
        except OSError:
            self.skipTest("symlinks unavailable")
        result = self.run_script("--all")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("regular file", result.stderr)

    def test_errors_do_not_echo_private_fragments_or_emit_partial_results(self):
        for contents in (GED551 + "0 @I1@ INDI\n", GED551.replace("1 CHAR UTF-8", "1 CHAR ANSEL"),
                         GED551 + "private confidential line\n"):
            self.tree.write_text(contents, encoding="utf-8")
            result = self.run_script("--person", "@I1@")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("private confidential", result.stderr)

    def test_suppresses_common_secrets_in_urls_and_source_text(self):
        tree = GED551.replace("1 TITL Birth register", "1 TITL Фонд 2 password=unguessable https://example.test/record?access_token=secretvalue")
        tree = tree.replace("2 _URL https://example.test/media?x=1&i=757", "2 _URL https://user:pass@example.test/media")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("unguessable", "secretvalue", "user:pass"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(any(x.get("redacted") for x in data["findings"]))
        self.assertIn("https://example.test/scan?i=757&frame=2",
                      {x["value"] for x in data["findings"] if x["kind"] == "url"})

    def test_suppresses_secrets_in_malformed_family_pointers_and_metadata(self):
        tree = GED551.replace("1 FAMC @FMISSING@", "1 FAMC https://user:pass@example.test/family?token=leaksecret")
        tree = tree.replace("1 HUSB @I2@", "1 HUSB https://example.test/person?password=membersecret")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("user:pass", "leaksecret", "membersecret"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(next(x for x in data["diagnostics"] if x["kind"] == "unresolved_family")["pointer"],
                         "[REDACTED_SENSITIVE_URL]")
        member = next(x for x in data["findings"] if x["owner"]["type"] == "FAM")["owner"]["members"][0]
        self.assertEqual(member["xref"], "[REDACTED_SENSITIVE_URL]")

    def test_same_document_link_keeps_each_owner_and_frame(self):
        tree = GED551.replace("2 SOUR @S2@", "2 SOUR @S1@\n3 PAGE other event\n2 SOUR @S2@")
        tree = tree.replace("1 TITL Birth register", "1 TITL Birth register\n1 _URL https://example.test/book?i=757\n1 _URL https://example.test/book?i=758")
        tree = tree.replace("0 TRLR", "0 @S99@ SOUR\n1 TITL unconnected\n0 TRLR")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        urls = [x for x in data["findings"] if x["kind"] == "url" and "/book?" in x["value"]]
        self.assertEqual(len(urls), 4)
        self.assertEqual({x["value"] for x in urls}, {"https://example.test/book?i=757", "https://example.test/book?i=758"})
        self.assertEqual({x["owner"]["xref"] for x in urls}, {"@I1@", "@F1@"})
        self.assertEqual(data["untraversed_shared_records"], [{"xref": "@S99@", "type": "SOUR",
                                                             "line": tree.splitlines().index("0 @S99@ SOUR") + 1}])

    def test_quoted_secrets_bearer_and_camelcase_query_parameters(self):
        tree = GED7.replace("1 NAME", "1 NAME")
        tree = tree.replace("1 BIRT", '1 NOTE Password="synthetic word 123" refresh_token=Foo Authorization: Bearer B4r\n1 BIRT')
        tree = tree.replace("1 _LINK https://example.test/ark?i=7&foo=2",
                            "1 _LINK https://example.test/ark?refreshToken=RefreshValue\n"
                            "1 _LINK https://example.test/ark?authToken=AuthValue\n"
                            "1 _LINK https://example.test/ark?idToken=IdValue")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("synthetic", "word 123", "Foo", "B4r", "RefreshValue", "AuthValue", "IdValue"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(any(d["kind"] == "redacted_value" for d in data["diagnostics"]))

    def test_secret_parts_of_query_names_never_reach_output(self):
        sensitive = ["secret_key", "access_key", "aws_access_key_id", "password_hash",
                     "refreshToken", "authToken", "idToken", "map_key", "client-code"]
        urls = " ".join(f"https://example.test/record?{key}=DUMMY{i}" for i, key in enumerate(sensitive))
        safe = "https://example.test/record?i=757&frame=3"
        tree = GED7.replace("1 BIRT", f"1 NOTE {urls} {safe}\n1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for i in range(len(sensitive)):
            self.assertNotIn(f"DUMMY{i}", result.stdout)
            self.assertNotIn(f"DUMMY{i}", result.stderr)
        data = json.loads(result.stdout)
        found = [x["value"] for x in data["findings"] if x["kind"] == "url"]
        self.assertIn(safe, found)
        self.assertFalse(any("DUMMY" in url for url in found))
        self.assertTrue(any(d["kind"] == "redacted_value" for d in data["diagnostics"]))

    def test_numeric_archive_code_preserves_full_locator_and_encoded_forms(self):
        safe = ["https://example.test/record?archive_code=3&i=572&view=1",
                "https://example.test/record?ARCHIVE_CODE=0003&frame=009#view=1",
                "https://example.test/record?archive%5Fcode=%33&i=007",
                "https://example.test/record?archive_code=3&archive_code=04&i=572"]
        tree = GED7.replace("1 BIRT", "".join("1 NOTE " + url + "\n" for url in safe) + "1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        found = {x["value"] for x in json.loads(result.stdout)["findings"] if x["kind"] == "url"}
        self.assertTrue(set(safe) <= found)

    def test_ambiguous_codes_and_any_mixed_credentials_remain_redacted(self):
        blocked = ["https://example.test/r?code=CODEVAL&i=572",
                   "https://example.test/r?key=KEYVAL&i=572",
                   "https://example.test/r?record_code=RECORDVAL&i=572",
                   "https://example.test/r?archive_code=ALPHAVAL&i=572",
                   "https://example.test/r?archive_code=%D9%A3&i=572",
                   "https://example.test/r?archive_code=1234567890123&i=572",
                   "https://example.test/r?archive_code=3&archive_code=BADVAL&i=572",
                   "https://example.test/r?archive_code=3&token=TOKENVAL&i=572",
                   "https://example.test/r?archive_code=3&i=572&authCode=AUTHCODEVAL",
                   "https://example.test/r?archive_code=3&i=572&accessCode=ACCESSCODEVAL",
                   "https://example.test/r?archive_code=3&i=572&%2574oken=ENCODEDVAL",
                   "https://example.test/r?archive_code=3&i=572&return=https%3A%2F%2Fexample.test%2F%3Ftoken%3DNESTEDVAL",
                   "https://example.test/r?archive_code=3&i=572#/viewer?code=FRAGMENTVAL",
                   "https://example.test/r?archive_code=3&i=572&sid=SIDVAL",
                   "https://example.test/r?archive_code=3#signature=SIGVAL",
                   "https://user:PASSVAL@example.test/r?archive_code=3&i=572"]
        tree = GED7.replace("1 BIRT", "".join("1 NOTE " + url + "\n" for url in blocked) + "1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for marker in ("CODEVAL", "KEYVAL", "RECORDVAL", "ALPHAVAL", "BADVAL", "TOKENVAL", "SIGVAL", "PASSVAL",
                       "AUTHCODEVAL", "ACCESSCODEVAL", "ENCODEDVAL", "NESTEDVAL", "FRAGMENTVAL", "SIDVAL"):
            self.assertNotIn(marker, result.stdout)
            self.assertNotIn(marker, result.stderr)
        data = json.loads(result.stdout)
        found = {x["value"] for x in data["findings"] if x["kind"] == "url"}
        self.assertTrue(set(blocked).isdisjoint(found))
        self.assertEqual(sum(d["kind"] == "redacted_value" for d in data["diagnostics"]), len(blocked))

    def test_quoted_query_values_never_escape_url_redaction(self):
        notes = ['1 NOTE https://example.test/r?archive_code=3&i=572&token="TOKENQUOTED"',
                 '1 NOTE https://example.test/r?archive_code=3&i=572&sig="SIGQUOTED"',
                 '1 NOTE https://example.test/r?archive_code=3&i=572&authCode="AUTHQUOTED"',
                 '1 NOTE https://example.test/r?archive_code=3&i=572&unknown="UNKNOWNQUOTED"',
                 '1 NOTE https://example.test/r?archive_code=3&i=572&unknown="UNCLOSEDQUOTED']
        tree = GED7.replace("1 BIRT", "\n".join(notes) + "\n1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("TOKENQUOTED", "SIGQUOTED", "AUTHQUOTED", "UNKNOWNQUOTED", "UNCLOSEDQUOTED"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(sum(d["kind"] == "redacted_value" for d in data["diagnostics"]), len(notes))

    def test_password_containing_url_and_basic_auth_do_not_reappear(self):
        tree = GED7.replace("1 BIRT", '1 NOTE password="https://example.test/SECRET_PATH" Authorization: Basic DUMMY\n1 BIRT')
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("SECRET_PATH", "DUMMY", "https://example.test/SECRET_PATH"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(any(d["kind"] == "redacted_value" for d in data["diagnostics"]))
        self.assertNotIn("https://example.test/SECRET_PATH",
                         [x["value"] for x in data["findings"] if x["kind"] == "url"])

    def test_password_url_with_secondary_secret_never_leaks(self):
        notes = ["1 NOTE password=https://example.test/a?archive_code=3&i=572;sig=LEAKSEMICOLON",
                 "1 NOTE password=https://example.test/a?archive_code=3&i=572,token=LEAKCOMMA"]
        self.tree.write_text(GED7.replace("1 BIRT", "\n".join(notes) + "\n1 BIRT"), encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("LEAKSEMICOLON", "LEAKCOMMA"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        self.assertGreaterEqual(sum(d["kind"] == "redacted_value" for d in json.loads(result.stdout)["diagnostics"]), 2)

    def test_incomplete_quoted_url_and_auth_codes_do_not_leak(self):
        notes = ['1 NOTE https://example.test/a?archive_code=3&i=572&sig="LEAKTRAIL\\',
                 '1 NOTE https://example.test/a?archive_code=3&i=572&sig ="LEAKSPACE"',
                 '1 NOTE https://example.test/a?i=572&authCode=LEAKAUTH',
                 '1 NOTE https://example.test/a?i=572&accessCode=LEAKACCESS']
        self.tree.write_text(GED7.replace("1 BIRT", "\n".join(notes) + "\n1 BIRT"), encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("LEAKTRAIL", "LEAKSPACE", "LEAKAUTH", "LEAKACCESS"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertGreaterEqual(sum(d["kind"] == "redacted_value" for d in data["diagnostics"]), 4)
        self.assertIn("https://example.test/ark?i=7&foo=2",
                      [x["value"] for x in data["findings"] if x["kind"] == "url"])

    def test_session_query_and_separated_secret_key_assignment(self):
        tree = GED7.replace("1 BIRT", "1 NOTE secret_key=TXTSECRET session_id=PLAINTEXTSESSION https://example.test/?session_id=SESSIONSECRET\n1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("TXTSECRET", result.stdout)
        self.assertNotIn("SESSIONSECRET", result.stdout)
        self.assertNotIn("PLAINTEXTSESSION", result.stdout)
        self.assertNotIn("TXTSECRET", result.stderr)
        self.assertNotIn("SESSIONSECRET", result.stderr)
        data = json.loads(result.stdout)
        self.assertIn("https://example.test/ark?i=7&foo=2",
                      [x["value"] for x in data["findings"] if x["kind"] == "url"])

    def test_auth_cont_and_unclosed_password_quote_never_expose_url(self):
        tree = GED7.replace("1 BIRT", '1 NOTE Authorization: Basic\n2 CONT DUMMY\n'
                            '1 NOTE password="abc https://example.test/SECRET_PATH def\n'
                            '2 CONT MORESECRET\n1 BIRT')
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        for secret in ("DUMMY", "SECRET_PATH", "MORESECRET"):
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        data = json.loads(result.stdout)
        self.assertIn("https://example.test/ark?i=7&foo=2",
                      [x["value"] for x in data["findings"] if x["kind"] == "url"])
        self.assertTrue(any(d["kind"] == "redacted_value" for d in data["diagnostics"]))

    def test_event_famc_and_qualifiers_without_reciprocal_child(self):
        tree = GED7.replace("2 DATE", "2 DATE")
        tree = tree.replace("1 BIRT\n", "1 BIRT\n2 FAMC @F2@\n3 STAT DISPROVEN\n3 PEDI ADOPTED\n")
        tree = tree.replace("0 TRLR", "0 @F2@ FAM\n1 HUSB @S1@\n1 CHIL @MISSING@\n1 SOUR @S1@\n0 TRLR")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["selection"]["linked_families"], ["@F2@"])
        self.assertTrue(any(x["owner"]["xref"] == "@F2@" and x["value"] == "Historic record" for x in data["findings"]))
        qualifiers = {(d.get("qualifier"), d.get("value")) for d in data["diagnostics"] if d["kind"] == "family_link_qualifier"}
        self.assertEqual(qualifiers, {("STAT", "DISPROVEN"), ("PEDI", "ADOPTED")})
        self.assertEqual(len([d for d in data["diagnostics"] if d["kind"] == "unresolved_family_member"]), 2)

    def test_archive_source_text_and_media_translation_context(self):
        tree = GED7.replace("1 TITL Historic record", "1 TITL Historic record\n1 AUTH Archivist\n1 PUBL 1902\n1 DATA\n2 TEXT Original description\n1 REPO @R1@\n1 OBJE @M1@")
        tree = tree.replace("0 TRLR", "0 @R1@ REPO\n1 NAME The historical archive\n0 @M1@ OBJE\n1 FILE image.jpg\n2 TRAN\n3 FILE translation.txt\n3 LANG ru\n0 TRLR")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        findings = data["findings"]
        values = {x["value"] for x in findings}
        self.assertTrue({"Archivist", "1902", "Original description", "The historical archive", "translation.txt", "ru"} <= values)
        translation = next(x for x in findings if x["value"] == "translation.txt")
        self.assertEqual([x["tag"] for x in translation["path"]][-4:], ["OBJE", "FILE", "TRAN", "FILE"])
        self.assertFalse(any(x["path"][-1]["tag"] == "NAME" and x["owner"]["type"] == "INDI"
                             and not any(p["tag"] == "REPO" for p in x["path"]) for x in findings))

    def test_other_extension_target_is_not_traversed(self):
        tree = GED7.replace("1 BIRT", "1 _CREATOR @U1@\n1 BIRT")
        tree = tree.replace("0 TRLR", "0 @U1@ SUBM\n1 NOTE unrelated private record\n0 TRLR")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("unrelated private record", result.stdout)
        data = json.loads(result.stdout)
        self.assertTrue(any(x["kind"] == "untraversed_pointer_target" and x["target_type"] == "SUBM" for x in data["diagnostics"]))

    def test_review_round_trips_the_scoped_inventory(self):
        for tree, scope in [(GED551, ["--person", "@I1@"]), (GED7, ["--all"]),
                            (GED551, ["--family", "@F1@"]),
                            (GED551, ["--person", "@I1@", "--person", "@I2@"])]:
            with self.subTest(scope=scope):
                self.tree.write_text(tree, encoding="utf-8")
                normal = self.run_script(*scope)
                review = self.run_script("--review", *scope)
                self.assertEqual(normal.returncode, 0, normal.stderr)
                self.assertEqual(review.returncode, 0, review.stderr)
                expected = json.loads(normal.stdout)
                rows = [json.loads(s) for s in review.stdout.splitlines()]
                header = rows.pop(0)
                self.assertEqual(header["path_columns"], ["tag", "line", "xref?"])
                self.assertEqual(header["counts"], {k: len(expected[k]) for k in
                                 ("diagnostics", "findings", "contexts", "untraversed_shared_records")})
                actual = {"input": header["input"], "selection": header["selection"],
                          "limitations": rows.pop()["limitations"], "findings": [],
                          "diagnostics": [], "contexts": {}, "untraversed_shared_records": []}
                for _ in expected["diagnostics"]:
                    actual["diagnostics"].append(rows.pop(0)["diagnostic"])
                seen = set()
                owner = None
                for row in rows:
                    if "owner" in row:
                        owner = row["owner"]
                        self.assertNotIn(owner["line"], seen)
                        seen.add(owner["line"])
                    elif "finding" in row:
                        item = row["finding"]
                        self.assertEqual(item["owner"], owner["xref"])
                        item["path"] = [dict(zip(("tag", "line", "xref"), part)) for part in item["path"]]
                        actual["findings"].append(dict(item, owner=owner))
                    elif "context_id" in row:
                        actual["contexts"][row["context_id"]] = row["context"]
                    else:
                        actual["untraversed_shared_records"].append(row["untraversed_shared_record"])
                self.assertEqual(actual, expected)
                self.assertLess(len(review.stdout), len(normal.stdout))
                self.assertEqual(self.tree.read_text(encoding="utf-8"), tree)
                self.assertEqual(list(self.tree.parent.iterdir()), [self.tree])

    def test_review_keeps_scope_redactions_and_qualifiers(self):
        self.tree.write_text(GED551.replace("1 FAMC @F1@", "1 FAMC @F1@\n2 PEDI adopted\n"
                                             "1 NOTE https://example.test/x?token=hidden-value"), encoding="utf-8")
        for args in [(), ("--person", "@I1@", "--all"), ("--person", "@MISSING@")]:
            failed = self.run_script("--review", *args)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(failed.stdout, "")
        result = self.run_script("--review", "--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("hidden-value", result.stdout)
        self.assertNotIn("private.test", result.stdout)
        self.assertIn("adopted", result.stdout)
        self.assertIn("redacted_value", result.stdout)
        self.assertIn("i=757&frame=2", result.stdout)

    def test_many_links_share_single_context_without_quadratic_output(self):
        links = " ".join(f"https://example.test/book?i={i}" for i in range(80))
        tree = GED7.replace("1 BIRT", "1 NOTE " + ("x" * 4000) + " " + links + "\n1 BIRT")
        self.tree.write_text(tree, encoding="utf-8")
        result = self.run_script("--person", "@I1@")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        matches = [x for x in data["findings"] if x["kind"] == "url" and "/book?" in x["value"]]
        self.assertEqual(len(matches), 80)
        self.assertEqual(len({x["context_id"] for x in matches}), 1)
        context = data["contexts"][matches[0]["context_id"]]
        self.assertTrue(all(x["value"] in context for x in matches))
        self.assertLess(len(result.stdout), 100000)

    def test_utf8_output_even_with_cp1252_environment(self):
        self.tree.write_text(GED7.replace("1 BIRT", "1 NOTE Пример кириллицы\n1 BIRT"), encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        command = [sys.executable, str(SCRIPT), str(self.tree), "--person", "@I1@"]
        result = subprocess.run(command, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertIn("Пример кириллицы", result.stdout.decode("utf-8"))
        absent = self.tree.parent / "несуществующий.ged"
        failed = subprocess.run([sys.executable, str(SCRIPT), str(absent), "--all"], capture_output=True, env=env)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("несуществующий.ged", failed.stderr.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
