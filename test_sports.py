"""Tests for the sports labels in Lit."""

import unittest

from sports import section


class SportsTests(unittest.TestCase):
    def test_group_channels_by_sport_without_implying_live_games(self):

        self.assertEqual(section("NFLChannel.us@SD"), "NFL")
        self.assertEqual(section("30AGolfKingdom.us@SD"), "GOLF")
        self.assertEqual(section("CBSSportsGolazoNetwork.us@SD"), "Soccer")
        self.assertEqual(section("UEFAHighlights.us"), "Soccer")
        self.assertEqual(section("CBSSportsHQ.us@SD"), "News & analysis")
        self.assertEqual(section("TVSBoxing.us@SD"), "Combat")
        self.assertEqual(section("TVSBowlingNetwork.us@SD"), "Bowling")
        self.assertEqual(section("LacrosseTV.us@SD"), "Lacrosse")
        self.assertEqual(section("30ADarcizzleOffshore.us@SD"), "Outdoors")
        self.assertEqual(section("RaceCentral.us"), "Racing")
        self.assertEqual(section("Unknown.us@HD"), "Mixed events")

    def test_sports_split_keeps_the_total_and_the_single_feed(self):
        import mix

        rows = [
            {
                "id": key,
                "country": "US",
                "name": title,
                "group": "sports",
                "duration": -1,
                "via": "publisher",
                "evidence": "https://example.org/guide",
                "url": "https://media.example.org/" + key.split(".")[0] + ".m3u8",
            }
            for key, title in [
                ("NFLChannel.us@SD", "Football highlights"),
                ("30AGolfKingdom.us@SD", "Golf Kingdom"),
                ("Mixed.us", "Mixed"),
            ]
        ]
        text, guide = mix.render(rows, {"US": "United States"})
        parsed = mix.parse_m3u(text)
        self.assertEqual(
            {r["group-title"] for r in parsed.values()},
            {"NFL", "GOLF", "Mixed events"},
        )
        self.assertEqual(len(parsed), 3)
        self.assertIn("**Sports:** 3", guide)
        self.assertIn("TEAMS.md", guide)
        self.assertIn("GAMES.md", guide)
        count = mix.quality_gate(text, None, {"sports": 3})
        self.assertEqual(count["sports"], 3)
        with self.assertRaises(ValueError):
            mix.quality_gate(text, None, {"sports": 4})

    def test_lit_shows_only_real_groups_without_the_sports_prefix(self):
        import mix
        from test_wepa import item

        feeds = [
            item("CBSSportsGolazoNetwork.us", "Soccer feed", "sports", "US"),
            item("NFLChannel.us@SD", "NFL Channel - News & Replays", "sports", "US"),
            item("30AGolfKingdom.us", "30A Golf Kingdom", "sports", "US"),
            item("Local.us", "Local TV", "country", "US"),
        ]
        text, guide = mix.render(feeds, {"US": "United States"})
        items = list(mix.parse_m3u(text).values())
        groups = [row["group-title"] for row in items]
        self.assertEqual(groups, ["NFL", "GOLF", "Soccer", "04 United States"])
        self.assertEqual(items[0]["tvg-name"], "NFL Channel - News & Replays")
        self.assertNotIn("NBA", groups)
        self.assertNotIn("MLB", groups)
        self.assertEqual(mix.quality_gate(text, None, {"sports": 3})["sports"], 3)
        self.assertIn("## NFL (1)", guide)
