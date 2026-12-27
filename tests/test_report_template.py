"""Static checks for the extended HTML report template and its viewer."""

from __future__ import annotations

import base64
import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "assets" / "report.template.html").read_text(encoding="utf-8")
SCRIPT = re.search(r'<script id="family-explorer">(.*?)</script>', TEMPLATE, re.S)


class ReportTemplateFeatures(unittest.TestCase):
    def test_viewer_script_hash_matches_csp(self):
        self.assertIsNotNone(SCRIPT)
        digest = base64.b64encode(hashlib.sha256(SCRIPT.group(1).encode()).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", TEMPLATE)
        self.assertIn("img-src file: data: https://a.tile.openstreetmap.fr;", TEMPLATE)

    def test_explorer_has_forest_wheel_and_basemap_switch(self):
        script = SCRIPT.group(1)
        for marker in (
            "const roots = people.filter(p => p.card.classList.contains(\"subject\") && !p.via);",
            "function forestFamily(",
            'viewport.addEventListener("wheel"',
            "function zoomAt(",
            "basemapSwitch",
            "https://a.tile.openstreetmap.fr/osmfr/",
            "osm-attribution",
            "function ensureTiles()",
            "tilesUpdate = ensureTiles",
            'viewport.addEventListener("scroll"',
        ):
            self.assertIn(marker, script)
        self.assertNotIn("count<120", script)

    def test_template_css_avoids_squeezed_text_and_special_subject_box(self):
        for marker in (
            ".person-card { min-width:0; overflow-wrap:anywhere; display:grid; grid-template-columns:minmax(0,1fr);",
            "white-space:pre-line;",
            "th,td { min-width:7em;",
            ".basemap-switch {",
            ".node.central .caption bdi { font-size:var(--type,15px);",
            "background-image:var(--local-basemap-portrait",
        ):
            self.assertIn(marker, TEMPLATE)
        self.assertNotIn("font-size:clamp(22px,2.6vw,40px)", TEMPLATE)

    def test_markup_guidance_describes_forest_and_map_switch(self):
        for phrase in (
            "For several settlements with independent same-surname branches, use a forest:",
            "one .person-card.subject root per settlement",
            "Labels in .person-name use two lines",
            "data-basemap-osm",
            "optional OpenStreetMap",
        ):
            self.assertIn(phrase, TEMPLATE)


if __name__ == "__main__":
    unittest.main()
