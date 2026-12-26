"""Offline checks for the companion schedule, separate from the M3U."""

import unittest
from datetime import date
from pathlib import Path


def fixture():
    return {
        "id": "101",
        "date": "2026-12-27T01:00Z",
        "links": [{"rel": ["summary"], "href": "https://www.espn.com/nfl/game/_/gameId/101/home-and-away"}],
        "competitions": [
            {
                "competitors": [
                    {"homeAway": "home", "team": {"displayName": "Home Club", "id": "7"}},
                    {"homeAway": "away", "team": {"displayName": "Visiting Club", "id": "8"}},
                ],
                "geoBroadcasts": [
                    {"region": "us", "type": {"shortName": "TV"}, "media": {"shortName": "NFL Net"}},
                    {"region": "us", "type": {"shortName": "TV"}, "media": {"shortName": "NFL Net"}},
                    {"region": "ca", "type": {"shortName": "TV"}, "media": {"shortName": "Canada Sports"}},
                ],
            }
        ],
    }


class GamesTests(unittest.TestCase):
    def test_team_matchups_use_eastern_date_and_actual_broadcaster(self):

        import games

        row = games.matchup(fixture(), date(2026, 12, 26))
        self.assertIn("8:00 PM", row)
        self.assertIn("Visiting Club at Home Club", row)
        self.assertIn("https://www.espn.com/nfl/game/_/gameId/101/home-and-away", row)
        self.assertEqual(row.count("NFL Network"), 1)
        self.assertNotIn("Canada Sports", row)
        self.assertNotIn("NFL Channel", row)
        self.assertIsNone(games.matchup(fixture(), date(2026, 12, 27)))

    def test_postponed_unknown_times_and_untrusted_links(self):
        import games

        event = fixture()
        day = date(2026, 12, 26)
        game = event["competitions"][0]
        game["timeValid"] = False
        game["geoBroadcasts"] = []
        event["links"][0]["href"] = "https://example.org/unknown"
        game["competitors"][0]["team"]["displayName"] = "Other|Club [TV]"
        text = games.matchup(event, day)
        self.assertNotIn("https://example.org", text)
        self.assertEqual(text.count("|"), 4)
        self.assertIn("TBD", text)
        self.assertIn("Check listings", text)
        game["status"] = {"type": {"name": "STATUS_POSTPONED"}}
        self.assertIn("Postponed", games.matchup(event, day))
        game["status"] = {"type": {"name": "STATUS_CANCELED"}}
        self.assertIn("Canceled", games.matchup(event, day))

    def test_three_eastern_days_per_league_and_no_fake_events(self):
        import games

        dates = []

        def schedule(league, day):
            dates.append((league, day))
            return [fixture()] * 2 if league == "NFL" and day == date(2026, 12, 26) else []

        board = games.board(date(2026, 12, 26), schedule)
        self.assertEqual(board.count("Visiting Club at Home Club"), 1)
        self.assertIn("TEAMS.md#nfl", board)
        self.assertIn("2026-12-28", board)
        self.assertIn("Eastern", board)
        for league in ["NFL", "NHL", "NBA", "MLB", "MLS", "WNBA", "Colombia"]:
            self.assertEqual(
                {d for lg, d in dates if lg == league}, {date(2026, 12, n) for n in (26, 27, 28)}
            )
        with self.assertRaises(ValueError):
            games.board(date(2026, 12, 26), lambda lg, d: [])

    def test_safe_schedule_fetch_and_prior_board_on_failure(self):
        import json
        import tempfile

        import games

        day = date(2026, 12, 26)
        with tempfile.TemporaryDirectory() as tmp:
            name = Path(tmp) / "GAMES.md"
            name.write_text("prior snapshot", encoding="utf-8")

            def cutoff(url):
                raise OSError("schedule unavailable")

            with self.assertRaises(OSError):
                games.update(name, day, cutoff)
            self.assertEqual(name.read_text(encoding="utf-8"), "prior snapshot")

            def read(url):
                self.assertTrue(url.startswith("https://site.api.espn.com/apis/site/v2/sports/"))
                self.assertIn("scoreboard?dates=2026122", url)
                slug = url.split("/scoreboard")[0].split("/")[-1]
                rows = [fixture()] if slug == "nfl" and "20261226" in url else []
                return json.dumps({"leagues": [{"slug": slug}], "events": rows}).encode()

            games.update(name, day, read)
            self.assertIn("Visiting Club at Home Club", name.read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                games.update(name, day, lambda u: b'{"leagues":[{"slug":"wrong"}],"events":[]}')
            self.assertIn("Visiting Club at Home Club", name.read_text(encoding="utf-8"))

    def test_calendar_uses_same_dates_and_only_display_fields(self):
        import json
        import tempfile

        import games

        def read(url):
            league = url.split("/scoreboard?")[0].split("/")[-1]
            event = fixture()
            event["competitions"][0]["id"] = event["id"]
            for i, side in enumerate(event["competitions"][0]["competitors"]):
                side["team"].update(id=str(i + 1), abbreviation="T" + str(i))
            event["competitions"][0]["status"] = {
                "type": {"state": "in", "completed": False, "name": "STATUS_IN_PROGRESS"}
            }
            events = [event] if league == "nfl" and "20261226" in url else []
            return json.dumps({"leagues": [{"slug": league}], "events": events}).encode()

        with tempfile.TemporaryDirectory() as td:
            board = Path(td) / "GAMES.md"
            games.update(board, date(2026, 12, 26), read)
            snapshot = board.with_name("fixtures.json")
            self.assertTrue(snapshot.exists(), "No fallback calendar for static browsers")
            prior = snapshot.read_bytes()
            data = json.loads(prior)
            self.assertEqual(data["first"], "20261226")
            self.assertEqual(data["last"], "20261228")
            self.assertEqual(len(data["games"]["football/nfl"]), 1)
            self.assertIn(b'"NFL Net"', prior)
            self.assertNotIn(b'"links"', prior)
            self.assertNotIn(b"STATUS_IN_PROGRESS", prior)
            self.assertNotIn(b'"Radio"', prior)
            with self.assertRaises(KeyError):
                games.update(board, date(2026, 12, 26), lambda _: b"{}")
            self.assertEqual(prior, snapshot.read_bytes())
