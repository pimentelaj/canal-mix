"""The phone export, browser and daily build must agree on identity and labels."""

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import mix
import watch
from test_watch import airing, movie_chart
from test_wepa import item

NOW = datetime(2026, 12, 26, 23, 0, tzinfo=timezone.utc)


class OrganizedTests(unittest.TestCase):
    def test_country_topics_not_a_second_copy_of_the_feed(self):
        import catalog

        inputs = [
            item("CBSNewsBoston.us@SD", "CBS News Boston", "country", "US"),
            item("CBSNews247.us@SD", "CBS News 24/7", "country", "US"),
            item("weather", "Weather", "country", "US"),
            item("m", "Music", "country", "EC"),
            item("mix", "Local", "country", "EC"),
            item("NFLChannel.us@SD", "NFL Channel - News & Replays", "sports", "US"),
        ]
        tags = {
            "CBSNewsBoston.us": {"categories": "news"},
            "CBSNews247.us": {"categories": "news"},
            "weather": {"categories": "weather"},
            "m": {"categories": "music"},
        }
        rows = list(catalog.annotate(inputs, tags, {}))
        text, _ = mix.render(rows, {"US": "United States", "EC": "Ecuador"})
        current = mix.parse_m3u(text)
        self.assertEqual(
            [current[r["url"]]["tvg-genre"] for r in inputs],
            ["Local news", "National news", "Weather", "Music", "General", "Sports"],
        )
        self.assertEqual(current[inputs[-1]["url"]]["group-title"], "NFL")
        phone = catalog.phone(text)
        mobile = mix.parse_m3u(phone)
        self.assertEqual(list(current), list(mobile))
        for src, before in current.items():
            after = mobile[src]
            self.assertEqual(before["tvg-id"], after["tvg-id"])
            self.assertEqual(before["group-title"], after["group-title"])
        self.assertEqual(mobile[inputs[0]["url"]]["title"], "Local news · CBS News Boston")
        self.assertEqual(mobile[inputs[-1]["url"]]["title"], inputs[-1]["name"])
        self.assertEqual(phone, catalog.phone(text))

    def test_movie_genres_newest_first_and_runtime_classes(self):
        import catalog

        films = [
            item("ia.a", "First (1930)", "film"),
            item("ia.z", "Last (1960)", "film"),
            item("ia.s", "Short (1941)", "film", shelf="short"),
            item("ia.t", "Silent (1934)", "film", shelf="silent"),
        ]
        tags = {"genres": {r["id"]: "Comedy" for r in films}}
        text, _ = mix.render(catalog.annotate(films, {}, tags), {})
        data = list(mix.parse_m3u(text).values())
        self.assertEqual([r["tvg-id"] for r in data], ["ia.z", "ia.s", "ia.t", "ia.a"])
        self.assertEqual({r["group-title"] for r in data}, {"Movies · Comedy"})
        self.assertEqual([r["x-format"] for r in data], ["feature", "short", "silent", "feature"])
        self.assertIn("Silent - no audio", data[2]["title"])
        self.assertEqual(catalog.phone(text), text)
        for low, count in [("features", 2), ("short_films", 1), ("silent_films", 1)]:
            self.assertEqual(mix.quality_gate(text, None, {low: count})[low], count)
            with self.assertRaises(ValueError):
                mix.quality_gate(text, None, {low: count + 1})
        for bad in ["Horror\n#EXTINF:", "", "Untagged"]:
            with self.assertRaises(ValueError):
                list(catalog.annotate(films, {}, {"genres": {"ia.a": bad}}))

    def test_series_episode_numbers_are_real_and_recent_matches_do_not_invent_seasons(self):
        import catalog

        classic = item("ia.dragnet", "Dragnet: The Big Hate", "episode")
        fresh = item(
            "dn.2026-12-25",
            "Democracy Now! - 2026-12-25",
            "episode",
            via="democracy",
            date="2026-12-25",
            feed="dn",
        )
        meta = {
            "show": "Dragnet",
            "season": 2,
            "number": 14,
            "date": "1953-02-12",
            "page": "https://www.tvmaze.com/episodes/200/dragnet-2x14-the-big-hate",
        }
        text, _ = mix.render(
            catalog.annotate([fresh, classic], {}, {"episodes": {classic["id"]: meta}}), {}
        )
        rows = mix.parse_m3u(text)
        old = rows[classic["url"]]
        news = rows[fresh["url"]]
        self.assertIn("S02E14", old["title"])
        self.assertEqual(old["group-title"], "TV Shows · Crime & mystery · Dragnet")
        self.assertEqual(old["x-date"], "1953-02-12")
        self.assertEqual(old["x-show"], "Dragnet")
        self.assertIn("TVmaze", old["x-credit"])
        self.assertIn("https://www.tvmaze.com/episodes/200/", old["x-credit"])
        self.assertIn("News", news["group-title"])
        self.assertEqual(news["x-date"], fresh["date"])
        self.assertNotIn("x-season", news)
        self.assertEqual(mix.quality_gate(text, None, {})["classic_shows"], 1)
        for change in [{"show": "Bonanza"}, {"season": 0}, {"number": 0}, {"date": "not a date"}]:
            with self.assertRaises(ValueError):
                list(catalog.annotate([classic], {}, {"episodes": {classic["id"]: meta | change}}))

    def test_release_data_is_dated_external_only_and_unchanged_on_error(self):
        with TemporaryDirectory() as d:
            root = Path(d)

            def get(url):
                if "itunes." in url:
                    return movie_chart(18)
                return [
                    airing(
                        show=airing()["show"]
                        | {"id": n, "name": f"Show {n}", "genres": ["Drama", "Comedy"]}
                    )
                    for n in range(1, 21)
                ]

            watch.update(root, NOW, get)
            dest = root / "releases.json"
            self.assertTrue(dest.is_file())
            original = dest.read_bytes()
            obj = json.loads(original)
            self.assertEqual(obj["asof"], "2026-12-26")
            self.assertEqual(len(obj["movies"]), 18)
            self.assertEqual(len(obj["shows"]), 20)
            for group in ["movies", "shows"]:
                self.assertEqual(
                    [r["day"] for r in obj[group]], sorted([r["day"] for r in obj[group]], reverse=True)
                )
                for r in obj[group]:
                    self.assertNotIn("url", r)
                    self.assertNotIn(".mp4", r["page"])
                    self.assertIn("genres", r)
            self.assertIn("Drama", obj["shows"][0]["genres"])
            with self.assertRaises(ValueError):
                watch.update(root, NOW, lambda u: [])
            self.assertEqual(original, dest.read_bytes())

    def test_public_shorts_use_pinned_source_and_no_release_leak(self):
        import catalog

        a = "JPL-20261130-WHATSUf-0001-Whats_Up_December_2026"
        row = {"asset": a, "date": "2026-11-30", "seconds": 183}
        selected = list(catalog.science([row], NOW))
        self.assertEqual(len(selected), 1)
        self.assertEqual(
            selected[0]["url"], "https://images-assets.nasa.gov/video/" + a + "/" + a + "~medium.mp4"
        )
        self.assertEqual(selected[0]["group"], "episode")
        self.assertEqual(selected[0]["genre"], "Science & nature")
        line = next(iter(mix.parse_m3u(mix.render(selected, {})[0]).values()))
        self.assertIn("Courtesy NASA/JPL-Caltech", line["x-credit"])
        for changes in (
            {"asset": a + "?token=gone"},
            {"asset": "https://other.test/x.mp4"},
            {"seconds": 0},
            {"date": "2028-12-01"},
            {"asset": a.replace("December", "NoMonth")},
        ):
            with self.assertRaises(ValueError):
                list(catalog.science([row | changes], NOW))
        self.assertEqual(list(catalog.science([row], NOW.replace(month=7))), [])
        with self.assertRaises(ValueError):
            list(catalog.science([row, row], NOW))

    def test_five_priority_origins_stay_visible_in_both_phone_and_browser(self):
        countries = {
            "US": "United States",
            "EC": "Ecuador",
            "DO": "Dominican Republic",
            "CO": "Colombia",
            "CL": "Chile",
            "AR": "Argentina",
        }
        channels = [item(cc, cc, "country", cc) for cc in countries]
        text, _ = mix.render(channels, countries)
        self.assertEqual(
            [row["tvg-country"] for row in mix.parse_m3u(text).values()],
            ["DO", "CO", "US", "CL", "EC", "AR"],
        )

    def test_live_outputs_exclude_the_confirmed_audio_only_feed(self):
        # The official playlist supplied AAC only in two independent decoder checks.
        base = Path(__file__).parent
        for filename in ("tv.m3u", "phone.m3u"):
            rows = mix.parse_m3u((base / filename).read_text("utf8"))
            self.assertNotIn("MTNATV.cl@SD", {r["tvg-id"] for r in rows.values()})

    def test_reviewed_city_news_is_not_a_duplicate_encode_or_an_entitlement(self):
        import catalog
        import world

        # The same registry parent has separate local-news channels in different TV markets.
        entries = json.loads((Path(__file__).parent / "stations.json").read_bytes())
        ids = {"CBS.us@WUSA", "CBS.us@WTVRTV", "CBS.us@WTKR", "ABC.us@WJLATV"}
        pins = [p for p in entries if p["id"] in ids]
        self.assertEqual({p["id"] for p in pins}, ids)
        meta = {
            k: {"is_nsfw": "FALSE", "closed": "", "country": "US", "categories": "general"}
            for k in ("ABC.us", "CBS.us")
        }
        directory = {p["url"]: {"tvg-id": p["id"], "duration": -1} for p in pins}

        def run(test, blocked=(), deny=()):
            more = world.additions(test, directory, {}, {}, meta)
            return list(
                catalog.annotate(mix.live(more, directory, meta, set(blocked), set(deny)), meta, {})
            )

        keep = run(pins)
        self.assertEqual({p["id"] for p in keep}, ids)
        self.assertEqual({(p["genre"], p["group"]) for p in keep}, {("Local news", "country")})
        self.assertEqual({p["region"] for p in keep}, {"Virginia", "District of Columbia"})
        self.assertEqual({p["id"] for p in run(pins, blocked=["CBS.us"])}, {"ABC.us@WJLATV"})
        first = next(p for p in pins if p["id"] == "CBS.us@WUSA")
        self.assertFalse(run([first], deny=[first["url"]]))
        for patch in [
            {"local_news": "WJLA"},
            {"local_news": True},
            {"id": "CBS.us@HD"},
            {"country": "CA"},
            {"url": "https://unknown.example.org/live.m3u8"},
            {"region": ""},
            {"evidence": "https://invalid.example.org/login"},
        ]:
            self.assertFalse(run([first | patch]), patch)
        remap = first | {"name": "Same station second stream", "id": "CBS.us@WUSATV"}
        self.assertEqual(len(run([first, remap])), 1)
        plain = dict(first, name="Second encode", id="CBS.us@HD", url="https://example.org/feed.m3u8")
        plain.pop("local_news")
        self.assertEqual(len(run([first, plain])), 1)
        self.assertEqual(len(run([plain, first])), 1)
        header = next(iter(mix.parse_m3u(mix.render(keep, {"US": "United States"})[0]).values()))
        self.assertTrue(header["x-region"])

    def test_station_menu_keeps_the_five_priority_news_views_and_known_labels(self):
        import catalog

        rows = [
            item("TVSenado.cl@SD", "TV Senado", "country", "CL"),
            item("BNNNewsInformation.us@SD", "BNN News & Information", "country", "US"),
            item("ScrippsNews.us@SD", "Scripps News", "country", "US"),
        ]
        metadata = {
            "TVSenado.cl": {"categories": "general"},
            "BNNNewsInformation.us": {"categories": "news"},
            "ScrippsNews.us": {"categories": "news"},
        }
        self.assertEqual(
            [r["genre"] for r in catalog.annotate(rows, metadata, {})],
            ["Government", "Local news", "National news"],
        )

    def test_movie_shelf_follows_the_original_work_not_the_mislabeled_archive_page(self):
        catalog = json.loads((Path(__file__).parent / "library.json").read_bytes())
        by_id = {p["id"]: p for p in catalog["archive"]}
        self.assertNotIn("ScarletStreet_546", by_id)
        self.assertEqual([r["id"] for r in by_id.values() if r["type"] == "movie"], ["TheBat1960"])
        self.assertEqual(by_id["TheBat1960"]["name"], "The Bat — The Dow Hour of Great Mysteries (1960)")

    def test_station_sites_can_include_a_different_local_affiliate_without_duplicating_the_live_feed(self):
        import world

        station = {
            "country": "US",
            "categories": "general",
            "is_nsfw": "FALSE",
            "closed": "",
            "website": "https://www.fox.com/",
            "name": "Fox",
        }

        def links(blocked=(), active=()):
            return dict(
                world.websites({"Fox.us": station}, {"US": "United States"}, set(blocked), set(active)).get(
                    "US", []
                )
            )

        by_site = links(active=["Fox.us@KSTU"])
        self.assertIn("https://www.fox5dc.com/live", by_site.values())
        self.assertNotIn("https://www.fox5dc.com/live", links(active=["Fox.us@WTTG"]).values())
        self.assertNotIn("https://www.fox5dc.com/live", links(blocked=["Fox.us"]).values())
        self.assertNotIn("https://www.fox5dc.com/live", links(blocked=["Fox.us@WTTG"]).values())
        self.assertEqual(links(blocked=["Fox.us"]), {})

    def test_unavailable_part_time_station_stays_as_a_site_until_video_is_confirmed(self):
        root = Path(__file__).parent
        shown = json.loads((root / "websites.json").read_bytes())
        self.assertIn("https://payamjavan.com/", dict(shown["US"]).values())
        self.assertIn("https://www.mtna.tv/", dict(shown["CL"]).values())
        for name in ("tv.m3u", "phone.m3u"):
            entries = mix.parse_m3u((root / name).read_text("utf8"))
            self.assertFalse(any(r["tvg-id"] == "PayamJavanTV.us@SD" for r in entries.values()))

    def test_us_broad_news_label_does_not_hide_the_local_and_national_choices(self):
        import catalog

        rows = [
            item("Foreign.us@SD", "News from abroad", "country", "US"),
            item("General.ec@SD", "Noticias", "country", "EC"),
        ]
        categories = {row["id"].partition("@")[0]: {"categories": "news"} for row in rows}
        self.assertEqual(
            [x["genre"] for x in catalog.annotate(rows, categories, {})], ["Other news", "News"]
        )
        self.assertIn("Other news", catalog.TOPICS)

    def test_priority_market_floor_cannot_be_satisfied_by_other_countries_or_specialty_channels(self):
        import catalog

        test_rows = [
            item("ct1", "One", "country", "US", local_news="WAAA", region="Texas"),
            item("ct2", "Two", "country", "US", local_news="WBBB", region="Texas"),
            item("foreign", "Other", "country", "CL"),
            item("CBSNews247.us@SD", "National", "country", "US"),
        ]
        meta = {"foreign": {"categories": "news"}, "CBSNews247.us": {"categories": "news"}}
        playlist = mix.render(
            catalog.annotate(test_rows, meta, {}), {"US": "United States", "CL": "Chile"}
        )[0]
        counts = mix.quality_gate(playlist, "", {})
        self.assertEqual(counts["us_local_news"], 2)
        self.assertEqual(counts["us_news_areas"], 1)
        for gate in ({"us_local_news": 3}, {"us_news_areas": 2}):
            with self.assertRaises(ValueError):
                mix.quality_gate(playlist, "", gate)
        self.assertEqual(
            catalog.topic(item("SFGovTV2.us@SD", "SFGovTV2", "country", "US"), {}), "Government"
        )

    def test_the_bat_stays_at_its_licensed_url_but_opens_under_the_1960_anthology(self):
        root = Path(__file__).parent
        for filename in ["tv.m3u", "phone.m3u"]:
            records = mix.parse_m3u((root / filename).read_text("utf8"))
            r = records["https://archive.org/download/TheBat1960/TheBat1960.mp4"]
            self.assertEqual(r["tvg-type"], "series")
            self.assertEqual(r["x-show"], "The Dow Hour of Great Mysteries")
            self.assertEqual(r["x-date"], "1960-03-31")
            self.assertIn("S01E01 - The Bat", r["tvg-name"])
            self.assertNotIn("TVmaze", r.get("x-credit", ""))
