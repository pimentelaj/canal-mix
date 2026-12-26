"""Selection, playback class and episode validation for the extended library."""

import unittest

import mix


def record(title="Sample", seconds=3600, **fields):
    return {
        "id": "M",
        "name": title,
        "duration": seconds,
        "url": "https://archive.org/download/M/M.mp4",
        "evidence": "https://archive.org/details/M",
        "via": "archive",
        "group": "film",
        **fields,
    }


class VideoLibraryTests(unittest.TestCase):
    def test_split_shorts_and_identify_without_audio(self):
        for shelf, label in [
            ("short", "06.07 Short films on Demand"),
            ("silent", "06.08 Silent films on Demand"),
            ("film", "06.09 Other features on Demand"),
        ]:
            row = record(shelf=shelf)
            text, guide = mix.render([row], {})
            entry = next(iter(mix.parse_m3u(text).values()))
            self.assertEqual(entry["group-title"], label)
            self.assertEqual(entry["tvg-type"], "movie")
            self.assertIn(label, guide)
            if shelf == "silent":
                self.assertIn("no audio", entry["title"].lower())
        with self.assertRaises(ValueError):
            mix.render([record(shelf="Bad group")], {})

    def test_numbered_collection_needs_current_public_anchor(self):
        self.assertTrue(hasattr(mix, "season_rows"))
        key = "SherlockHolmes1954"
        first = "https://archive.org/download/SherlockHolmes1954/Sherlock%20Holmes%2001%20Title.mp4"
        gate = {
            "x-source": "https://archive.org/details/" + key,
            "x-type": "series",
            "x-tier": "free-vod",
            "x-licence": "Public Domain Mark 1.0",
            "duration": 1600,
        }
        two = {"number": 2, "title": "The Case Of Lady Beryl", "duration": 1613}
        season = {
            "anchor": first,
            "episodes": [
                two,
                two,
                {"number": 0, "title": "Invalid", "duration": 11},
                {"number": 39, "title": "The Case of the Tyrant's Daughter", "duration": 1620},
            ],
        }
        rows = list(mix.season_rows(season, {first: gate}))
        self.assertEqual(
            [x["name"] for x in rows],
            [
                "Sherlock Holmes (1954) S01E02 - The Case Of Lady Beryl",
                "Sherlock Holmes (1954) S01E39 - The Case of the Tyrant's Daughter",
            ],
        )
        self.assertTrue(
            rows[0]["url"].endswith("Sherlock%20Holmes%2002%20The%20Case%20Of%20Lady%20Beryl.mp4")
        )
        self.assertIn("%27", rows[1]["url"])
        self.assertEqual(len({r["id"] for r in rows}), 2)
        for bad in [
            {},
            {first: gate | {"x-licence": "None"}},
            {first: gate | {"x-type": "movie"}},
            {first: gate | {"x-source": "https://archive.org/details/other"}},
        ]:
            self.assertEqual(list(mix.season_rows(season, bad)), [])
        self.assertEqual(
            list(mix.season_rows(season | {"episodes": [two | {"title": "../Private"}]}, {first: gate})), []
        )

    def test_publisher_episodes_get_a_distinct_fresh_group_newest_first(self):
        first = record("Zed", seconds=1810, group="episode", via="twit", date="2026-09-03")
        second = dict(first, id="L", name="Alpha", url="https://cdn.example.org/L.mp4", date="2026-09-02")
        self.assertIn("twit", mix.ORIGIN)
        text, guide = mix.render([second, first], {})
        parsed = list(mix.parse_m3u(text).values())
        self.assertEqual([q["title"] for q in parsed], ["Zed", "Alpha"])
        self.assertEqual({q["group-title"] for q in parsed}, {"08.02 Technology on Demand"})
        self.assertIn("TWiT.tv", guide)
        self.assertIn("WATCH.md", guide)

    def test_movie_growth_cannot_hide_live_station_loss(self):
        channels = [
            record(
                f"Channel {n}",
                seconds=-1,
                id=f"live{n}",
                country="US",
                group="country",
                url=f"https://x.example.org/{n}.m3u8",
            )
            for n in range(20)
        ]
        films = [
            record(f"Movie {n}", id=f"film{n}", url=f"https://x.example.org/{n}.mp4") for n in range(12)
        ]

        def render(live):
            return mix.render(live + films, {"US": "United States"})[0]

        old = render(channels)
        self.assertEqual(mix.quality_gate(render(channels[:17]), old, {})["live"], 17)
        with self.assertRaisesRegex(ValueError, "live"):
            mix.quality_gate(render(channels[:16]), old, {})

    def test_new_archive_files_pin_the_duration_and_rights_checked(self):
        pick = record(type="movie", reviewed_seconds=3100, reviewed_label="CC0 1.0")
        attrs = {
            "x-source": pick["evidence"],
            "x-type": "movie",
            "x-tier": "free-vod",
            "x-licence": "CC0 1.0",
            "duration": 3100,
        }

        def records(**fields):
            return list(mix.on_demand([pick], [], {pick["url"]: attrs | fields}))

        self.assertEqual(len(records()), 1)
        self.assertFalse(records(duration=7))
        self.assertFalse(records(**{"x-licence": "Public Domain Mark 1.0"}))
