"""Tests for the sports labels in Lit."""

import unittest

from sports import section


class SportsTests(unittest.TestCase):
    def test_group_channels_by_sport_without_implying_live_games(self):

        self.assertEqual(section("NFLChannel.us@SD"), "03.01 Sports - NFL coverage")
        self.assertEqual(section("30AGolfKingdom.us@SD"), "03.03 Sports - Golf")
        self.assertEqual(section("CBSSportsGolazoNetwork.us@SD"), "03.02 Sports - Soccer")
        self.assertEqual(section("UEFAHighlights.us"), "03.02 Sports - Soccer")
        self.assertEqual(section("CBSSportsHQ.us@SD"), "03.09 Sports - News and analysis")
        self.assertEqual(section("TVSBoxing.us@SD"), "03.05 Sports - Combat")
        self.assertEqual(section("TVSBowlingNetwork.us@SD"), "03.06 Sports - Bowling")
        self.assertEqual(section("LacrosseTV.us@SD"), "03.07 Sports - Lacrosse")
        self.assertEqual(section("30ADarcizzleOffshore.us@SD"), "03.08 Sports - Outdoors")
        self.assertEqual(section("RaceCentral.us"), "03.04 Sports - Motorsports")
        self.assertEqual(section("Unknown.us@HD"), "03.10 Sports - Multisport")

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
            {"03.01 Sports - NFL coverage", "03.03 Sports - Golf", "03.10 Sports - Multisport"},
        )
        self.assertEqual(len(parsed), 3)
        self.assertIn("**Sports:** 3", guide)
        self.assertIn("TEAMS.md", guide)
        self.assertIn("GAMES.md", guide)
        count = mix.quality_gate(text, None, {"sports": 3})
        self.assertEqual(count["sports"], 3)
        with self.assertRaises(ValueError):
            mix.quality_gate(text, None, {"sports": 4})
