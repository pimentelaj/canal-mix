"""The modern cut keeps live stations, sports navigation and TV separate from film years."""

import json
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

import mix
from test_wepa import item

ROOT = Path(__file__).resolve().parent
TODAY = date(2026, 12, 27)


def movie(n, year, kind="feature"):
    label = "Test " + str(n) + (f" ({year})" if year else "")
    return item(f"film{n}", label, "film", year=year, genre="Drama", format=kind)


def channels():
    return [
        item("News.us", "Evening", "country", "US", genre="Local news", region="Ohio"),
        item("One.do", "Noticias", "country", "DO", genre="News"),
        item("Music.do", "Música", "country", "DO", genre="Music"),
        item("NFLChannel.us@SD", "NFL Channel - News & Replays", "sports", "US", genre="Sports"),
        item("VSiN.us@SD", "VSiN", "country", "US", genre="Sports"),
        item("CRTV.cl@SD", "CRTV", "country", "CL", genre="Sports"),
    ]


def make(rows):
    return mix.render(
        rows, {"US": "United States", "DO": "Dominican Republic", "CL": "Chile"}, modern=True
    )[0]


class ModernTests(unittest.TestCase):
    def test_films_use_original_release_year_2000_inclusive_not_upload_date(self):
        from modern import selected

        rows = [
            movie(1, "1999"),
            movie(2, "2000"),
            movie(3, "2025", "short"),
            movie(4, "1964", "silent"),
            movie(5, "2027"),
            movie(6, ""),
            movie(7, "20xx"),
            movie(8, "٢٠٢٥"),
            movie(9, "2025") | {"name": "Restored (1958)"},
            item("show", "A series (1954)", "episode", date="1954-01-30"),
            *channels(),
        ]
        rows[0]["date"] = "2026-12-10"
        filtered = list(selected(rows, TODAY))
        self.assertEqual(filtered, [*rows[1:3], *rows[9:]])
        self.assertEqual(len(list(selected([movie(2, "2000")], date(2000, 1, 1)))), 1)

    def test_shortcuts_are_exact_navigation_not_additional_channels(self):
        import modern

        text = make(channels())
        unique = modern.canonical(text)
        listing = mix.parse_m3u(unique)
        self.assertIn('group-title="United States · Sports"', text)
        self.assertIn('group-title="Chile · Sports"', text)
        self.assertIn('group-title="Sports · NFL"', text)
        self.assertNotIn("Dominican Republic · Sports", text)
        self.assertIn('group-title="Dominican Republic · News"', text)
        self.assertIn('group-title="Dominican Republic · Music"', text)
        self.assertEqual(text.count(" x-wepa-ref="), 3)
        self.assertEqual(modern.dual(unique), text)
        with self.assertRaisesRegex(ValueError, "shortcut"):
            mix.quality_gate(unique, None, {}, modern=True)
        # The single-list phone version must still be checked without synthetic duplicate entries.
        import catalog

        self.assertEqual(
            mix.quality_gate(catalog.phone(text), None, {}, modern=True, phone=True)["total"], 6
        )
        self.assertEqual(len(listing), 6)
        self.assertEqual(listing[channels()[3]["url"]]["tvg-id"], "NFLChannel.us@SD")
        self.assertEqual(
            mix.quality_gate(text, None, {"United States": 3, "sports": 3, "live": 6}, modern=True)[
                "total"
            ],
            6,
        )
        for k, v in [("sports", 4), ("United States", 4), ("live", 7)]:
            with self.assertRaisesRegex(ValueError, k):
                mix.quality_gate(text, None, {k: v}, modern=True)
        for bad in [
            text.replace("United States · Sports", "Chile · Sports", 1),
            text.replace('x-wepa-ref="', 'x-wepa-ref="fake.', 1),
            text.replace(channels()[3]["url"], "https://example.org/not-the-original.m3u8", 1),
            text + text.split("\n", 1)[1],
            text + unique.split("\n", 1)[1],
        ]:
            with self.assertRaises(ValueError):
                mix.quality_gate(bad, None, {}, modern=True)

    def test_current_catalog_migration_exempts_only_removed_movies_not_live_or_series(self):
        from modern import comparison_size

        def episode(i):
            return item(
                f"tv{i}",
                f"Show {i}",
                "episode",
                genre="Drama",
                show="Show",
                date="1955-05-05",
                format="episode",
                season="1",
                number=str(i),
            )

        current = channels() + [episode(i) for i in range(1, 15)]
        prior = mix.render(
            current + [movie(i, "1999") for i in range(1, 12)],
            {"US": "United States", "CL": "Chile", "DO": "Dominican Republic"},
        )[0]
        self.assertEqual(comparison_size(prior), 20)
        self.assertEqual(mix.quality_gate(make(current), prior, {}, modern=True)["total"], 20)
        with self.assertRaisesRegex(ValueError, "previous playlist"):
            mix.quality_gate(make(current[:-4]), prior, {}, modern=True)
        with self.assertRaisesRegex(ValueError, "live"):
            mix.quality_gate(make(current[1:]), prior, {}, modern=True)
        for y in ["1999", "", "2999"]:
            with self.assertRaises(ValueError):
                mix.quality_gate(make(channels() + [movie(1, y)]), None, {}, modern=True)

    def test_whole_nasa_asset_not_a_blanket_exception_for_percent_encoded_paths(self):
        from modern import nasa_url

        asset = "Planetary Defenders Full Documentary"
        link = nasa_url(asset)
        self.assertEqual(
            link,
            "https://images-assets.nasa.gov/video/Planetary%20Defenders%20Full%20Documentary/Planetary%20Defenders%20Full%20Documentary~medium.mp4",
        )
        self.assertTrue(mix.public_media(link))
        for bad in (
            link.replace("nasa.gov", "nasa.gov.invalid"),
            link.replace("20Defenders", "2fDefenders"),
            link.replace("Defenders", "Wrong", 1),
            link + "?token=private",
            link.replace("%20", "%2520"),
            link.replace("~medium", "~preview"),
        ):
            self.assertFalse(mix.public_media(bad))
        for bad in ("x/../y", "a?b", "x%20z", "https://bad", ""):
            with self.assertRaises(ValueError):
                nasa_url(bad)

    def test_new_movie_media_must_be_reviewed_together_with_year_identity_and_rights(self):
        import modern

        pins = json.loads((ROOT / "films.json").read_bytes())
        self.assertTrue(pins)
        films = list(modern.films(pins, TODAY))
        self.assertTrue(films)
        self.assertTrue(any(r["year"] == "2025" and r["duration"] >= 3600 for r in films))
        self.assertEqual(len({r["url"] for r in films}), len(films))
        for delta in (
            {"year": 1999},
            {"year": 2027},
            {"url": "https://example.org/unverified.mp4"},
            {"license": ""},
            {"rights": ""},
            {"seconds": 1},
            {"source": "https://127.0.0.1/video"},
            {"title": "Renamed trailer"},
            {"seconds": False},
        ):
            with self.assertRaises(ValueError):
                list(modern.films([pins[0] | delta], TODAY))
        with self.assertRaises(ValueError):
            list(modern.films([pins[0], pins[0]], TODAY))

    def test_exact_filmmaker_editions_not_the_upload_date_or_a_trailer(self):
        import modern

        pins = json.loads((ROOT / "films.json").read_bytes())
        verified = {r["id"]: r for r in modern.films(pins, TODAY)}
        self.assertIn("film.hacking-at-leaves", verified)
        edition = verified["film.hacking-at-leaves"]
        self.assertEqual(
            (edition["year"], edition["duration"], edition["format"]), ("2024", 6480, "feature")
        )
        self.assertIn("2025.ia.mp4", edition["url"])
        self.assertEqual(edition["credit"], "Johannes Grenzfurthner · monochrom")
        self.assertEqual(verified["film.moviemaking-mania"]["format"], "short")
        for delta in (
            {"seconds": 1},
            {"year": 2025},
            {"title": "Trailer"},
            {"source": "https://archive.org/details/unreviewed"},
            {"url": edition["url"].replace("2025.ia", "preview")},
            {"rights": "https://example.org/policy"},
        ):
            pin = next(p for p in pins if p["slug"] == "hacking-at-leaves") | delta
            self.assertNotEqual(modern.REVIEWED[pin["slug"]], modern.binding(pin))
            with self.assertRaises(ValueError):
                list(modern.films([pin], TODAY))

    def test_feature_counts_require_feature_runtime_and_the_correct_release_year(self):
        original = make([movie(1, "2020") | {"duration": 3600}])
        self.assertIn("#EXTINF:3600 ", original)
        self.assertEqual(mix.quality_gate(original, None, {"features": 1}, modern=True)["features"], 1)
        for bad in [
            original.replace("#EXTINF:3600 ", "#EXTINF:2399 "),
            original.replace('x-year="2020"', 'x-year="2021"'),
            original.replace('x-format="feature"', 'x-format="short"'),
        ]:
            with self.assertRaises(ValueError):
                mix.quality_gate(bad, None, {}, modern=True)

    def test_origin_totals_include_scheduled_channels_even_in_a_separate_group(self):
        import catalog

        data = channels() + [item("Cinema.us", "Cinema TV", "movies", "US", genre="Movies & series")]
        full = make(data)
        phone = catalog.phone(full)
        for body, compact in [(full, False), (phone, True)]:
            with self.subTest(compact=compact):
                counts = mix.quality_gate(body, None, {}, modern=True, phone=compact)
                self.assertEqual(counts["United States"], 4)
                self.assertEqual(counts["05.01 Live movie channels"], 1)
                self.assertEqual(counts["sports"], 3)
                self.assertEqual(counts["on_demand"], 0)

    def test_creator_releases_keep_edition_terms_credit_and_origin_in_both_files(self):
        import catalog
        import modern

        pins = json.loads((ROOT / "films.json").read_bytes())
        unique = {r["slug"]: r for r in pins}
        self.assertEqual(set(unique), set(modern.REVIEWED))
        self.assertIn("code-rush", unique)
        self.assertEqual(unique["code-rush"]["year"], 2000)
        self.assertIn("Peer to Peer", unique["the-tunnel"]["title"])
        self.assertIn("songs in original film only", unique["sita-sings-the-blues"]["license"])
        rows = list(modern.films(pins, TODAY))
        features = [r for r in rows if r["format"] == "feature"]
        self.assertGreaterEqual(len(features), 46)
        self.assertGreaterEqual(sum(r["language"] == "Spanish" for r in features), 3)
        raw, guide = mix.render(rows, {}, modern=True)
        for data in (raw, catalog.phone(raw)):
            parsed = mix.parse_m3u(data)
            self.assertEqual(len(parsed), len(pins))
            for r in pins:
                record = parsed[r["url"]]
                self.assertEqual(record["x-rights"], r["rights"])
                self.assertEqual(record["x-origin"], r["source"])
                self.assertEqual(record["x-license"], r["license_url"])
                self.assertIn(r["credit"], record["x-credit"])
                self.assertIn(r["license_url"], guide)
                self.assertIn(r["rights"], guide)
        for key in ("url", "source", "license_url", "rights"):
            copy = unique["the-tunnel"] | {key: "https://example.org/unapproved.mp4"}
            with self.assertRaises(ValueError):
                list(modern.films([copy], TODAY))

    def test_verified_high_school_sports_feed_appears_once_per_route(self):
        import modern

        text = (ROOT / "tv.m3u").read_text("utf8")
        station_id = "AHSAATVNetwork.us@SD"
        station = next(
            (r for r in json.loads((ROOT / "stations.json").read_bytes()) if r["id"] == station_id), None
        )
        self.assertIsNotNone(station)
        self.assertEqual(station["evidence"], "https://www.wotm.tv/ahsaa-live/")
        self.assertEqual(text.count(station["url"]), 2)
        core = modern.canonical(text)
        self.assertEqual(core.count(station["url"]), 1)
        row = mix.parse_m3u(core)[station["url"]]
        self.assertEqual(
            (row["tvg-id"], row["group-title"], row["tvg-country"]),
            (station_id, "Sports · Mixed events", "US"),
        )


class StationPinTests(unittest.TestCase):
    def rebuild(self, pin, conflict, *, pick=False, restricted=False, indexed=False):
        now = datetime(2026, 12, 27, tzinfo=timezone.utc)
        other = item("Other.us@SD", "Another station", "country", "US")
        directory = f'#EXTM3U\n#EXTINF:-1 tvg-id="{other["id"]}",Other\n{other["url"]}\n'
        inputs = dict.fromkeys(mix.SOURCES, directory)
        if indexed:
            inputs["iptv"] += f'#EXTINF:-1 tvg-id="{pin["id"]}",Local\n{pin["url"]}\n'
        if restricted:
            inputs["verified"] += f"#EXTINF:-1,Local [Geo-blocked]\n{pin['url']}\n"
        inputs["countries"] = "code,name\nUS,United States\n"
        inputs["blocked"] = "channel,reason\nBlocked.us,dmca\n"
        base = pin["id"].partition("@")[0]
        inputs["channels"] = f"id,country,is_nsfw,closed,categories\n{base},US,FALSE,,sports\n"
        reports = [
            {
                "epg_id": row["id"],
                "name": row["name"],
                "stream_url": row["url"],
                "country": "us",
                "language_names": ["English"],
                "categories": ["sports"],
                "evidence_url": row["evidence"],
                "authorization_basis": "official-broadcaster-stream",
                "admission": "automated",
                "in_verified_playlist": True,
                "protocol": "hls",
                "geo_restricted": False,
                "quarantined": False,
                "health": {"last_status": "VERIFIED_WORKING"},
            }
            for row in (conflict, other)
        ]
        inputs["nexonic"] = json.dumps({"reference_time": now.isoformat(), "channels": reports})
        config = {
            "world": True,
            "input_minimum": dict.fromkeys(inputs, 1),
            "minimum": {"live": 1},
            "exclude_ids": [],
        }
        library = {"stations": [] if pick else [pin], "archive": [], "shorts": []}
        text, guide, _ = mix.assemble(inputs, config, [pin] if pick else [], library, None, now)
        links = {r["tvg-id"]: url for url, r in mix.parse_m3u(text).items()}
        self.assertEqual(links.pop(other["id"]), other["url"])
        return links, guide

    def test_rebuilt_playlists_can_omit_but_not_substitute_a_reviewed_feed(self):
        pins = json.loads((ROOT / "picks.json").read_bytes())
        pins.extend(json.loads((ROOT / "stations.json").read_bytes()))
        bindings = {(p["id"], p["country"], p["url"]) for p in pins}
        bases = {p["id"].partition("@")[0] for p in pins}
        urls = {p["url"] for p in pins} | {p["origin"] for p in pins if "origin" in p}
        for filename in ("tv.m3u", "phone.m3u"):
            entries = mix.parse_m3u((ROOT / filename).read_text("utf8"))
            observed = {
                (row["tvg-id"], row["tvg-country"], url)
                for url, row in entries.items()
                if row["tvg-id"].partition("@")[0] in bases or url in urls
            }
            self.assertEqual(observed - bindings, set(), filename)

    def test_report_cannot_displace_a_reviewed_station_or_add_an_alias(self):
        pins = json.loads((ROOT / "stations.json").read_bytes())
        pin = next(r for r in pins if r["id"] == "AHSAATVNetwork.us@SD")
        alias = item("Alias.us@HD", "Alternate feed", "sports", "US")
        for conflict in (
            pin | {"url": alias["url"]},
            alias | {"id": "AHSAATVNetwork.us@HD"},
            alias | {"url": pin["url"]},
            alias | {"name": " " + pin["name"].lower() + " "},
        ):
            with self.subTest(conflict=conflict):
                self.assertEqual(self.rebuild(pin, conflict)[0], {pin["id"]: pin["url"]})

    def test_rejected_pin_never_unlocks_a_report_fallback(self):
        # The required directory entry is missing, even when the report agrees exactly.
        pin = item("Local.us@SD", "Local", "country", "US", via="owner", language="English")
        alias = item("Alias.us@HD", "Alternate", "country", "US")
        for conflict in (
            pin,
            pin | {"url": alias["url"]},
            alias | {"id": "Local.us@HD"},
            alias | {"url": pin["url"]},
            alias | {"name": " LOCAL "},
        ):
            with self.subTest(conflict=conflict):
                self.assertEqual(self.rebuild(pin, conflict)[0], {})
        self.assertEqual(self.rebuild(pin | {"via": "iptv"}, pin, pick=True)[0], {})
        self.assertEqual(self.rebuild(pin | {"via": "moved", "origin": alias["url"]}, alias)[0], {})
        published = pin | {"via": "publisher"}
        self.assertEqual(self.rebuild(published, alias | {"name": "Local"}, restricted=True)[0], {})
        blocked = published | {"id": "Blocked.us"}
        self.assertEqual(self.rebuild(blocked, alias | {"url": pin["url"]})[0], {})

    def test_only_an_identical_admitted_feed_keeps_its_report_credit(self):
        pin = item("Local.us@SD", "Local", "country", "US", via="owner", language="English")
        credit = f"| [Local]({pin['evidence']}) | United States | "
        links, guide = self.rebuild(pin, pin, indexed=True)
        self.assertEqual(links, {pin["id"]: pin["url"]})
        self.assertIn(credit + "Nexonic |", guide)
        for delta in ({"name": "Rebranded"}, {"evidence": "https://example.org/other"}):
            links, guide = self.rebuild(pin, pin | delta, indexed=True)
            self.assertEqual(links, {pin["id"]: pin["url"]})
            self.assertIn(credit + "Broadcaster · iptv-org |", guide)
