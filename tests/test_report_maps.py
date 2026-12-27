"""Coordinates and download boundaries for the offline Places tab."""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import report_maps as maps


def event(n, lon="24.14", lat="49.82", public=False):
    marker = ' data-map="public"' if public else ""
    return (
        f'<tr id="event-{n}" data-person="a" data-lon="{lon}" data-lat="{lat}"{marker}>'
        f'<td>1900</td><td>Entry <span class="place"><bdi>Place {n}</bdi></span></td></tr>'
    )


def report(*rows):
    return (
        '<html lang="uk"><a id="a" class="person-card subject">Person</a><table>'
        + "".join(rows)
        + "</table>"
        + maps.START
        + "stale location"
        + maps.END
        + "</html>"
    )


class Places(unittest.TestCase):
    def test_distinct_neighbours_same_place_and_unresolved(self):
        events = maps.Events()
        events.feed(
            report(
                event(1, public=True),
                event(2, lon="24.1400", public=True),
                event(3, "24.12", "49.84", True),
                event(4, lon=""),
                event(5, lat="91"),
            )
        )
        self.assertEqual(len(events.points), 2)
        self.assertEqual(events.skipped, 2)
        self.assertEqual(events.points[(24.14, 49.82)].names, {"place 1", "place 2"})
        views = list(maps.views(events.points, True))
        self.assertEqual([scope for scope, *_ in views], ["all", "local", "area", "local", "area"])
        for _, point, camera, public in views:
            self.assertTrue(public)
            if point:
                self.assertEqual(maps.center_of(point, camera), (maps.W / 2, maps.H / 2))

    def test_unmarked_repeat_and_mixed_overview_are_local(self):
        events = maps.Events()
        events.feed(report(event(1, public=True), event(2), event(3, "30.74", "46.49", True)))
        for flag, expected in ((True, [False, False, False, True, True]), (False, [False] * 5)):
            self.assertEqual([v[-1] for v in maps.views(events.points, flag)], expected)

    def test_private_or_already_covered_points_never_contact_a_provider(self):
        with tempfile.TemporaryDirectory() as d, patch.object(maps, "PublicArchive") as provider:
            tiles = maps.Tiles(Path(d) / "missing")
            self.assertIsNone(tiles.tile(12, 1, 2, False))
            tiles.readers = [Mock()]
            with patch.object(maps, "decode_tile", return_value={"earth": {}}):
                self.assertIn("earth", tiles.tile(12, 1, 2, True))
            provider.assert_not_called()

    def test_redaction_drops_old_images_and_preserves_surrounding_html(self):
        source = report(event(1, lon=""))
        with tempfile.TemporaryDirectory() as d, patch.object(maps, "PublicArchive") as provider:
            result, summary = maps.render(source, Path(d) / "missing", True)
            provider.assert_not_called()
        self.assertEqual(summary["images"], 0)
        self.assertEqual(summary["unlocated"], 1)
        self.assertEqual(result, source.replace("stale location", "\n"))
        with self.assertRaises(ValueError):
            maps.split_report(result + maps.START)

    def test_antimeridian_overview_uses_short_arc(self):
        points = [(179.9, 65), (-179.9, 65)]
        camera = maps.fit(points)
        self.assertGreater(camera[1], 6)
        for pos in points:
            self.assertTrue(maps.inside(maps.center_of(maps.Place(pos, set(), False), camera)))

    def test_catalogue_and_partial_download_are_bounded(self):
        source = maps.PublicArchive()
        source.opener = Mock()
        catalog = io.BytesIO(
            json.dumps(
                [
                    {"key": "20250101.pmtiles", "version": "4.15.0"},
                    {"key": "20250103.pmtiles", "version": "5.0.0"},
                    {"key": "20250102.pmtiles", "version": "4.15.1"},
                    {"key": "https://other.invalid/names", "version": "4.15.1"},
                ]
            ).encode()
        )
        partial = io.BytesIO(b"abcd")
        partial.status = 206
        partial.headers = {"Content-Range": "bytes 8-11/99"}
        whole = io.BytesIO(b"unwanted")
        whole.status = 200
        whole.headers = {}
        source.opener.open.side_effect = [catalog, partial, whole]
        source.url = source.latest()
        self.assertEqual(source.url, maps.BUILDS + "20250102.pmtiles")
        self.assertEqual(source.block(8, 4), b"abcd")
        req = source.opener.open.call_args[0][0]
        self.assertEqual(req.full_url, source.url)
        self.assertEqual(req.get_header("Range"), "bytes=8-11")
        self.assertIsNone(req.data)
        with self.assertRaises(ValueError):
            source.block(8, 4)
        self.assertTrue(whole.closed)

    def test_ambiguous_alternate_name_returns_candidates_only(self):
        with tempfile.TemporaryDirectory() as d:
            country = Path(d) / "XX.zip"
            with zipfile.ZipFile(country, "w") as archive:
                archive.writestr(
                    "XX.txt",
                    "".join(
                        f"{n}\tTown {n}\tTown {n}\tСтара назва\t49\t24\tP\tPPL\tXX\t\t01\t0{n}\n"
                        for n in (1, 2)
                    ),
                )
            hits = maps.settlements(country, ["стара назва"])
        self.assertEqual([h["geoname"] for h in hits["стара назва"]], [1, 2])
