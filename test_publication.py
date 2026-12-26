"""Release wiring: the live browser player and Lit must share one moving source."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/pimentelaj/canal-mix/main/tv.m3u"


class PublicationTests(unittest.TestCase):
    def test_refresh_watches_the_wepa_menu(self):
        job = (ROOT / ".github/workflows/refresh.yml").read_text(encoding="utf-8")
        for name in (
            "wepa.py",
            "test_wepa.py",
            "test_publication.py",
            "world.py",
            "test_countries.py",
            "stations.json",
        ):
            self.assertIn("      - " + name + "\n", job)
        self.assertIn("cron: '43 9 * * *'", job)
        self.assertIn("python3 -B mix.py", job)
        self.assertIn("node --test test_teams.cjs", job)
        self.assertIn("      - test_teams.cjs\n", job)
        self.assertIn("      - docs/index.html\n", job)

    def test_player_uses_the_live_playlist_not_a_frozen_copy(self):
        page = ROOT / "docs/index.html"
        self.assertTrue(page.is_file(), "Public WEPA player absent")
        html = page.read_text(encoding="utf-8")
        self.assertIn(f'id="playlist" href="{RAW}"', html)
        self.assertIn("fetch(", html)
        self.assertNotIn("#EXTM3U\\n#EXTINF:", html)
        self.assertNotIn("PC preview", html)
        self.assertNotIn("file:///", html)
        self.assertFalse(list(page.parent.rglob("*.m3u")))
        guides = re.findall(r"github.com/pimentelaj/canal-mix/blob/main/([A-Z]+\.md)", html)
        self.assertLessEqual({"WATCH.md", "CINEMA.md", "GUIDE.md", "TEAMS.md", "GAMES.md"}, set(guides))
