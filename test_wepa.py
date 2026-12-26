"""WEPA's visible order is part of the public playlist contract."""

import re
import unittest

import mix


def item(key, title, group, country="", **extra):
    live = bool(country)
    return {
        "id": key,
        "name": title,
        "group": group,
        "country": country,
        "url": f"https://media.example.org/{key.partition('@')[0]}." + ("m3u8" if live else "mp4"),
        "duration": -1 if live else 2700,
        "evidence": f"https://example.org/{key.partition('@')[0]}",
        "via": "publisher" if live else "archive",
        **extra,
    }


class WepaTests(unittest.TestCase):
    def test_guide_and_playlist_share_the_approved_order_across_refreshes(self):
        countries = {
            "DO": "Dominican Republic",
            "CO": "Colombia",
            "US": "United States",
            "FR": "France",
            "IT": "Italy",
        }
        rows = [
            item("rd", "Canal 4 RD", "country", "DO"),
            item("co", "Red+", "country", "CO"),
            item("NFLChannel.us@SD", "Football", "sports", "US"),
            item("30AGolfKingdom.us", "Golf", "sports", "US"),
            item("us", "Local", "country", "US"),
            item("cinema", "Films", "movies", "US"),
            item("tv", "Shows", "series", "US"),
            item("new", "Z (1960)", "film"),
            item("old", "A (1949)", "film"),
            item("short", "Mini (1962)", "film", shelf="short"),
            item("silent", "No sound (1929)", "film", shelf="silent"),
            item("case2", "Sherlock Holmes (1954) S01E02 - B", "episode"),
            item("case3", "Sherlock Holmes (1954) S01E03 - A", "episode"),
            item("la", "Dragnet: The Big Lamp", "episode"),
            item("news", "News", "episode", via="democracy", date="2026-12-20"),
            item("tech", "Tech", "episode", via="twit", date="2026-12-21"),
            item("fr", "Zulu", "country", "FR"),
            item("it", "Alpha", "country", "IT"),
        ]
        text, guide = mix.render(reversed(rows), countries)
        entries = list(mix.parse_m3u(text).values())
        labels = list(dict.fromkeys(e["group-title"] for e in entries))
        self.assertEqual(
            labels,
            [
                "Dominican Republic",
                "Colombia",
                "United States",
                "France",
                "Italy",
                "NFL",
                "GOLF",
                "05.01 Live movie channels",
                "05.02 Live series channels",
                "06.01 Features - 1960s on Demand",
                "06.03 Features - 1940s on Demand",
                "06.07 Short films on Demand",
                "06.08 Silent films on Demand",
                "07.01 Sherlock Holmes (1954) on Demand",
                "07.03 Dragnet on Demand",
                "08.01 News on Demand",
                "08.02 Technology on Demand",
            ],
        )
        expected = rows[:2] + [rows[4]] + rows[-2:] + rows[2:4] + rows[5:-2]
        self.assertEqual([e["tvg-id"] for e in entries], [r["id"] for r in expected])
        self.assertEqual(labels, re.findall(r"^## (.+) \(\d+\)$", guide, re.MULTILINE))
        self.assertEqual((text, guide), mix.render(rows, countries))
        self.assertTrue(guide.startswith("# WEPA"))

    def test_feature_and_classic_minimums_cannot_be_met_by_shorts_or_podcasts(self):
        rows = [
            item("old", "Alpha (1922)", "film"),
            item("new", "Zulu (1961)", "film"),
            item("short", "One minute (1956)", "film", shelf="short"),
            item("silent", "Silent (1922)", "film", shelf="silent"),
            item("first", "Dragnet: Example", "episode"),
            item("second", "Bonanza S01E05", "episode"),
            item("recent", "Podcast", "episode", via="twit", date="2026-12-25"),
        ]
        text, _ = mix.render(rows, {})
        stats = mix.quality_gate(text, None, {})
        self.assertEqual((stats["features"], stats["classic_shows"]), (2, 2))
        for key in ("features", "classic_shows"):
            mix.quality_gate(text, None, {key: 2})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                mix.quality_gate(text, None, {key: 3})
