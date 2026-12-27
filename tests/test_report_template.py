"""Regression checks for standalone family reports."""

from __future__ import annotations

import base64
import hashlib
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

    def test_viewer_script_hash_matches_csp(self):
        script = re.search(r'<script id="family-explorer">(.*?)</script>', TEMPLATE, re.S)
        self.assertIsNotNone(script)
        digest = base64.b64encode(hashlib.sha256(script.group(1).encode()).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", TEMPLATE)

    def test_sidebar_selection_and_profile_history(self):
        for marker in (
            ".explorer .node.selected::before",
            'data-history-back="&lt;Back&gt;"',
            'data-history-forward="&lt;Forward →&gt;"',
            "function focusPerson(",
            'profile(relative,"push")',
            'drawer.addEventListener("close"',
            "const footer = content.length",
            "drawer-body",
            ".drawer .profile-history",
            "profile-history button:disabled",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, TEMPLATE)

    def test_generation_tree_layout_and_shared_ruler(self):
        for marker in (
            "function treeCaptionFont(",
            "function positionTreeRuler(",
            "const shared = {y: level => topPad + (level-low)*rowStep};",
            'stage.classList.toggle("tree-with-ruler",treeMode);',
            "treeRulerEl.hidden = !treeMode;",
            'return lo === hi ? [String(lo)] : [String(lo),String(hi)];',
            ".explorer .stage.tree-with-ruler .viewport { left:36px; }",
            ".generation-ruler .tick { position:absolute; right:20%; transform:translateY(-50%) scaleX(.88); transform-origin:100% 50%;",
            ".generation-ruler .years { display:flex; flex-direction:column; align-items:center;",
            "function yearSpanParts(",
            "yearSpanParts(allNodes.filter(p => p.level === level))",
            ".generation-ruler {",
            ".explorer .plane.tree .caption { background:transparent; box-shadow:none; }",
            ".explorer .plane.tree .node.selected .caption { background:#fff; box-shadow:0 2px 14px #1826401f; }",
            ".explorer .plane.tree .caption bdi { overflow-wrap:normal; word-break:normal; hyphens:manual; }",
            'treeFontSize+"px"',
            "const gapX = trees.length > 1 && cols > 1 ? 48*zoom : 0;",
            "const gapY = trees.length > 1 && rows > 1 ? 40*zoom : 0;",
            "Math.max(240*zoom,(w*zoom - gapX*Math.max(0,cols-1))/cols)",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, TEMPLATE)

    def test_zoom_locked_inside_view_and_tools_clear_of_scrollbars(self):
        for marker in (
            "Keep zoom inside the graphical view; only explicit links leave it for the report.",
            "e.preventDefault();\n    if ((zoom <= 1 && e.deltaY > 0) || (zoom >= 8 && e.deltaY < 0)) return;",
            ".tools { position:absolute; inset:auto 28px 26px auto; gap:0; padding:0; z-index:8; }",
            ".in-places .tools { bottom:40px; inset-inline-end:28px; z-index:8; gap:1px; }",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, TEMPLATE)
