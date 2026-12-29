"""Locator extraction from GEDCOM fields: call numbers, ambiguity and redaction, offline."""
import unittest

from scripts import citation_leads as leads


def item(value, tag="PAGE", redacted=False, source_line=None, event=None):
    path = [{"tag": "INDI", "line": 1, "xref": "@I1@"}]
    if event:
        path.append({"tag": event, "line": 5})
    if source_line:
        path.append({"tag": "SOUR", "line": source_line})
    path.append({"tag": tag, "line": 10})
    entry = {"kind": "citation", "owner": {"xref": "@I1@", "type": "INDI"}, "path": path, "value": value}
    if redacted:
        entry["redacted"] = True
    return entry


EVENTS = {"5": {"DATE": "1905", "PLAC": "Київ", "TYPE": "BAPM", "NOTE": "not copied"}}
POINTERS = {7: "@S1@"}


class Extract(unittest.TestCase):
    def test_call_number_keeps_the_archive_prefix(self):
        for value, reference in (
            ("ЦДІАК України м. Київ ф. 123 оп. 5", "ЦДІАК ф. 123 оп. 5"),
            ("РГИА 134/3/1789", "РГИА 134/3/1789"),
            ("ДАЖО ф. 178 / оп. 40 / спр. 12", "ДАЖО ф. 178 оп. 40"),
            ("РГИА ф. 1290/оп. 6/д. 336", "РГИА ф. 1290 оп. 6"),
            ("ДАЖО ф. 178 / оп. / спр. 12", "ДАЖО ф. 178"),
        ):
            with self.subTest(value=value):
                lead = leads.extract(item(value), {}, {})
                self.assertEqual(lead["reference"], reference)
                self.assertFalse(lead["ambiguous"])

    def test_date_is_not_a_call_number(self):
        for value in ("12/3/1905", "1905/12/3"):
            with self.subTest(value=value):
                self.assertIsNone(leads.extract(item(value, tag="NOTE"), {}, {}))
                lead = leads.extract(item(value), {}, {})
                self.assertEqual(lead["locator"], value)
                self.assertEqual(lead["reference"], "")

    def test_url_is_removed_from_the_locator(self):
        lead = leads.extract(item("https://example.org/scan ф. 20 оп. 1"), {}, {})
        self.assertNotIn("example.org", lead["locator"])

    def test_no_reference_without_an_archive_prefix(self):
        lead = leads.extract(item("ф. 20 оп. 1"), {}, {})
        self.assertEqual(lead["reference"], "")

    def test_redacted_fields_are_skipped(self):
        self.assertIsNone(leads.extract(item("ф. 20", redacted=True), {}, {}))
        self.assertIsNone(leads.extract(item("ф. 20 [REDACTED"), {}, {}))

    def test_uncertain_or_multiple_call_numbers_are_ambiguous(self):
        for value in ("РГИА ф. 20 или ф. 21", "РГИА ф. 20, ф. 21", "РГИА 134/3/1789?"):
            with self.subTest(value=value):
                lead = leads.extract(item(value), {}, {})
                self.assertTrue(lead["ambiguous"])
                self.assertEqual(lead["reference"], "")

    def test_page_only_reference_keeps_the_original_field(self):
        lead = leads.extract(item("с. 45"), {}, {})
        self.assertEqual(lead["locator"], "с. 45")
        self.assertEqual(lead["origin"]["field"], "PAGE")
        self.assertEqual(lead["reference"], "")

    def test_other_tags_and_notes_without_a_call_number_are_skipped(self):
        self.assertIsNone(leads.extract(item("ф. 20", tag="OCCU"), {}, {}))
        self.assertIsNone(leads.extract(item("заметка", tag="NOTE"), {}, {}))

    def test_event_and_source_are_traced_into_the_origin(self):
        lead = leads.extract(item("ф. 20", source_line=7, event="BAPM"), EVENTS, POINTERS)
        origin = lead["origin"]
        self.assertEqual(origin["event"], "BAPM")
        self.assertEqual(origin["event_line"], 5)
        self.assertEqual(origin["citation_line"], 7)
        self.assertEqual(origin["source"], "@S1@")
        self.assertEqual(origin["event_details"], {"DATE": "1905", "PLAC": "Київ", "TYPE": "BAPM"})
        self.assertEqual(origin["lines"], [1, 5, 7, 10])
        self.assertEqual(lead["place"], "Київ")


class ScopedKeys(unittest.TestCase):
    def test_same_field_in_two_exports_gets_the_same_key(self):
        def key(line, pointer):
            field = item("ф. 20", source_line=line)
            lead = leads.extract(field, {}, {line: pointer})
            leads.scoped_keys([lead], [field])
            return lead["key"]

        original = key(7, "@S1@")
        self.assertEqual(original, key(9, "@S1@"))
        self.assertNotEqual(original, key(7, "@S2@"))

    def test_different_owners_do_not_share_a_key(self):
        a = [{"locator": "ф. 20", "origin": {"owner": "@I1@"}}]
        b = [{"locator": "ф. 20", "origin": {"owner": "@I2@"}}]
        leads.scoped_keys(a, [])
        leads.scoped_keys(b, [])
        self.assertNotEqual(a[0]["key"], b[0]["key"])


if __name__ == "__main__":
    unittest.main()
