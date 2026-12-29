"""Regression checks for standalone family reports."""

import re
import unittest
from pathlib import Path


TEMPLATE = (Path(__file__).resolve().parents[1] / "assets" / "report.template.html").read_text(encoding="utf-8")


class ReportTemplateFeatures(unittest.TestCase):
    def test_long_status_cannot_squeeze_years_into_another_column(self):
        for selector, expected in (
            ("person-card", "grid-template-columns:minmax(0,1fr)"),
            ("person-years", "grid-column:1/-1"),
            ("person-status", "grid-column:1/-1"),
        ):
            with self.subTest(selector=selector):
                rule = re.search(r"^\." + selector + r"\s*\{([^}]+)\}", TEMPLATE, re.M)
                self.assertIsNotNone(rule)
                declarations = re.sub(r"\s+", "", rule.group(1)).split(";")
                self.assertIn(expected, declarations)
                self.assertIn("min-width:0", declarations)

    def test_report_images_stay_offline(self):
        policy = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', TEMPLATE)
        self.assertIsNotNone(policy)
        self.assertIn("img-src file: data:", [rule.strip() for rule in policy.group(1).split(";")])

    def test_sidebar_history_labels_and_reset(self):
        for label in ("back", "forward"):
            self.assertRegex(TEMPLATE, rf'data-history-{label}="[^&<>"]+"')
            self.assertIn("labels.history" + label.title(), TEMPLATE)
        close = TEMPLATE.split('drawer.addEventListener("close"', 1)[1].split("});", 1)[0]
        self.assertIn("profileHistory = []", close)
        self.assertIn("setActive(null)", close)
        self.assertIn("profileHistory.slice(0, profileIndex + 1)", TEMPLATE)

    def test_generation_ruler_uses_only_explicit_birth_years(self):
        span = TEMPLATE.split("function yearSpanParts(", 1)[1].split("\n  }", 1)[0]
        self.assertIn("p.born", span)
        self.assertIn('return ["?"]', span)
        self.assertNotRegex(span, r"(?<!\.)\.(?:name|years|died|events)\b")
        self.assertIn("yearSpanParts(allNodes.filter(p => p.level === level))", TEMPLATE)
        self.assertIn("labels.birthYears", TEMPLATE)

    def test_wheel_zoom_keeps_focus_until_pointer_leaves_stage(self):
        wheel = TEMPLATE.split('stage.addEventListener("wheel"', 1)[1].split("passive:false", 1)[0]
        self.assertIn("e.preventDefault()", wheel)
        self.assertIn("changeZoom(", wheel)
        self.assertNotIn("zoom <= 1 && e.deltaY > 0", wheel)
        self.assertNotIn("zoom >= 8 && e.deltaY < 0", wheel)
        guard = wheel.split("e.preventDefault()", 1)[0]
        for condition in ("e.ctrlKey", "e.metaKey", "e.shiftKey",
                          'mode === "places" && !viewport.contains(e.target)'):
            with self.subTest(condition=condition):
                self.assertIn("return;", guard.split(condition, 1)[1])
        self.assertIn("overscroll-behavior:contain", TEMPLATE)
        zoom = TEMPLATE.split("function changeZoom(", 1)[1].split("\n  }", 1)[0]
        self.assertIn("if (factor && next === zoom) return;", zoom)

    def test_mouse_pan_chains_to_page_at_diagram_edge(self):
        down = TEMPLATE.split("viewport.onpointerdown = e =>", 1)[1].split("};", 1)[0]
        self.assertIn("drag = [e.clientX,e.clientY]", down)
        move = TEMPLATE.split("viewport.onpointermove = e =>", 1)[1].split("viewport.onlostpointercapture", 1)[0]
        self.assertIn("const restY = (beforeTop - dy) - viewport.scrollTop", move)
        self.assertIn("if (zoom === 1 && restY) window.scrollBy(0, restY);", move)
