"""Offline contract for the local, schedule-only companion."""

import json
import unittest
from datetime import date
from importlib.util import find_spec


class PcTests(unittest.TestCase):
    def test_local_calendar_accepts_only_the_known_roster_and_current_slate(self):
        self.assertIsNotNone(find_spec("localtv"), "Local game listings missing")
        import localtv

        teams = {"football/nfl": {"28"}, "soccer/eng.1": {"359"}}
        routes = localtv.paths(teams, date(2026, 12, 26))
        self.assertIn("/listings/football/nfl/scoreboard?dates=20261226&limit=100", routes)
        self.assertIn("/listings/football/nfl/scoreboard?dates=20261225&limit=100", routes)
        self.assertIn("/listings/soccer/eng.1/teams/359/schedule?fixture=true", routes)
        self.assertNotIn("/listings/football/nfl/teams/359/schedule", routes)
        self.assertNotIn("/listings/football/nfl/scoreboard?dates=20251226&limit=100", routes)
        self.assertNotIn("/tv.m3u", routes)
        self.assertEqual(len(routes), 6)
        self.assertTrue(
            all(url.startswith("https://site.api.espn.com/apis/site/v2/sports/") for url in routes.values())
        )

    def test_reader_does_not_accept_incomplete_or_misidentified_public_data(self):
        self.assertIsNotNone(find_spec("localtv"), "Local game listings missing")
        import localtv

        board = {"leagues": [{"slug": "nfl"}], "events": []}
        url = (
            "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=20261226&limit=100"
        )
        data = localtv.checked(url, lambda x: json.dumps(board).encode())
        self.assertEqual(json.loads(data), board)
        for bad in [b"{}", b"<html>", b'{"leagues":[{"slug":"nhl"}],"events":[]}']:
            with self.assertRaises(ValueError):
                localtv.checked(url, lambda x, payload=bad: payload)

    def test_project_opens_from_its_own_playlist_without_a_personal_file(self):
        from pathlib import Path

        import localtv

        root = Path(__file__).resolve().parent
        self.assertTrue(hasattr(localtv, "project_page"), "No standalone PC launch path")
        html = localtv.project_page(root).decode("utf-8")
        self.assertEqual(html.count('id="localLineup"'), 1)
        self.assertIn('id="calendar"', html)
        self.assertTrue(
            'id="stationSites"' in html[: html.find('<script id="player">')],
            "Missing offline station sites",
        )
        self.assertEqual(
            html.count("#EXTINF:"),
            (root / "tv.m3u").read_text(encoding="utf-8").count("#EXTINF:")
            + (root / "docs/index.html").read_text(encoding="utf-8").count("#EXTINF:"),
        )
        roster = localtv.Listings(html.encode()).roster
        self.assertGreaterEqual(len(roster), 20)
        self.assertIn("soccer/chi.1", roster)
        self.assertIn("soccer/ecu.1", roster)
        self.assertGreaterEqual(sum(map(len, roster.values())), 443)
