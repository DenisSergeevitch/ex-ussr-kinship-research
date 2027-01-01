"""Check public forum navigation without contacting a forum."""

import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "references"
GUIDE = "regional-forums.md"


class RegionalForumsTest(unittest.TestCase):
    def test_directory_has_distinct_public_entry_points(self):
        guide = (REFS / GUIDE).read_text(encoding="utf-8")
        rows = [line for line in guide.splitlines() if line.startswith("| [")]
        hosts = set()
        for row in rows:
            with self.subTest(row=row):
                name, scope, check = (cell.strip() for cell in row.strip("|").split("|"))
                self.assertTrue(scope and check)
                link = re.fullmatch(r"\[[^\]]+\]\(([^)]+)\)", name)
                self.assertIsNotNone(link)
                url = urlsplit(link.group(1))
                self.assertEqual(url.scheme, "https")
                self.assertTrue(url.hostname)
                self.assertFalse(url.username or url.password or url.query or url.fragment)
                host = re.sub(r"^www\.", "", url.hostname)
                self.assertNotIn(host, hosts)
                hosts.add(host)
        self.assertGreaterEqual(len(hosts), 23)
        self.assertTrue({"forum.vgd.ru", "predistoria.ru", "forum.genealodzy.pl"} <= hosts)

    def test_routing_and_local_references(self):
        self.assertIn(GUIDE, (ROOT / "SKILL.md").read_text(encoding="utf-8"))
        for source in ("source-strategy.md", "seed-sources.md"):
            self.assertIn(f"]({GUIDE})", (REFS / source).read_text(encoding="utf-8"))
        guide = (REFS / GUIDE).read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+\.md)\)", guide):
            self.assertTrue((REFS / target).is_file(), target)
