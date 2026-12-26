"""One country at a time, independent of the current number of feeds in the catalog."""

import re
import unittest

import mix
from test_wepa import item


class CountryTests(unittest.TestCase):
    def test_direct_groups_are_not_limited_to_old_regions_or_a_handful_of_stations(self):
        countries = {
            "DO": "Dominican Republic",
            "CO": "Colombia",
            "US": "United States",
            "PH": "Philippines",
            "AR": "Argentina",
            "GD": "Grenada",
        }
        rows = [item(f"local{i}.do", f"Station {i:03}", "country", "DO") for i in range(155)]
        rows += [item(cc, name + " News", "country", cc) for cc, name in countries.items() if cc != "DO"]
        text, guide = mix.render(reversed(rows), countries)
        parsed = list(mix.parse_m3u(text).values())
        groups = list(dict.fromkeys(m["group-title"] for m in parsed))
        self.assertEqual(
            groups,
            ["Dominican Republic", "Colombia", "United States", "Argentina", "Grenada", "Philippines"],
        )
        self.assertEqual(groups, re.findall(r"^## (.+) \(\d+\)$", guide, re.MULTILINE))
        self.assertEqual([m["tvg-name"] for m in parsed[:155]], [f"Station {i:03}" for i in range(155)])
        self.assertTrue(all(m["group-title"] == countries[m["tvg-country"]] for m in parsed))
        self.assertEqual(mix.quality_gate(text, None, {"Dominican Republic": 155})["countries"], 6)
        self.assertEqual((text, guide), mix.render(rows, countries))

    def test_only_explicitly_reviewed_broadcast_endpoints_can_use_a_nonstandard_port(self):
        self.assertTrue(mix.public_media("https://fox.hostlagarto.com:8081/telenord8/playlist.m3u8"))
        for link in (
            "https://elsewhere.org:8081/tv.m3u8",
            "https://fox.hostlagarto.com:8443/live.m3u8",
            "https://fox.hostlagarto.com:8081/file.mp4",
            "https://fox.hostlagarto.com:8081/../watch.m3u8",
            "https://fox.hostlagarto.com:8081/live.m3u8?x=1",
            "https://fox.hostlagarto.com.evil.org:8081/a.m3u8",
        ):
            self.assertFalse(mix.public_media(link), link)

    def test_more_local_stations_require_the_reviewed_id_url_country_and_source(self):
        import world

        self.assertTrue(hasattr(world, "additions"), "No country expansion path")
        url = "https://media.example.org/channel/live.m3u8"
        site = "https://www.example.org/en-vivo/"
        key = "Local.do@HD"
        row = {
            "id": key,
            "name": "Local",
            "country": "DO",
            "language": "Spanish",
            "via": "regional",
            "url": url,
            "evidence": site,
        }
        meta = {
            "Local.do": {
                "country": "DO",
                "is_nsfw": "FALSE",
                "closed": "",
                "categories": "news",
                "replaced_by": "",
            }
        }
        hit = {
            "tvg-id": key,
            "tvg-country": "DO",
            "duration": -1,
            "x-status": "verified",
            "x-tier": "community",
        }
        master = {url: hit}

        def titles(pin=row, iptv=master, other=master, doubo=master, db=meta, blocked=None, flags=None):
            more = world.additions([pin], iptv, other, doubo, db)
            return [v["name"] for v in mix.live(more, iptv, db, blocked or set(), flags or set())]

        self.assertEqual(titles(), ["Local"])
        for change in (
            {"country": "CO"},
            {"id": "Local.do@Other"},
            {"url": url + "?login=blocked"},
            {"url": url.replace("live", "other")},
            {"via": "unlisted"},
        ):
            self.assertEqual(titles(row | change), [])
        for case in (
            {"flags": {url}},
            {"blocked": {"Local.do"}},
            {"iptv": {}},
            {"other": {}},
            {"other": {url: hit | {"tvg-id": "Wrong.do"}}},
            {"other": {url: hit | {"tvg-country": "CO"}}},
            {"other": {url: hit | {"x-status": "untested"}}},
            {"db": {}},
            {"db": {"Local.do": meta["Local.do"] | {"replaced_by": "Other.do"}}},
        ):
            self.assertEqual(titles(**case), [])
        self.assertEqual(titles(row | {"via": "doubo"}, other={}, iptv={}), ["Local"])
        self.assertEqual(titles(row | {"via": "doubo"}, doubo={}), [])
        self.assertEqual(titles(row | {"via": "doubo"}, doubo={url: hit | {"tvg-country": "CO"}}), [])
        self.assertEqual(titles(row | {"via": "owner"}, other={}), ["Local"])
        self.assertEqual(titles(row | {"via": "owner"}, iptv={}), [])
        self.assertEqual(titles(row | {"via": "publisher"}, iptv={}, other={}), ["Local"])

    def test_expand_without_echoes_or_substitution(self):
        import world

        url = "https://cdnfox.hostlagarto.com/telenord8/playlist.m3u8"
        old = "https://fox.hostlagarto.com:8081/telenord8/playlist.m3u8"
        pin = {
            "id": "Local.do@SD",
            "name": "Local 8",
            "country": "DO",
            "via": "moved",
            "url": url,
            "origin": old,
            "evidence": "https://station.example.org/",
        }
        meta = {"Local.do": {"country": "DO", "categories": "general", "is_nsfw": "FALSE", "closed": ""}}
        hit = {
            "tvg-id": pin["id"],
            "duration": -1,
            "tvg-country": "DO",
            "x-status": "verified",
            "x-tier": "community",
        }
        directory = {old: hit}

        def import_one(row, flags=()):
            rows = world.additions([row], directory, directory, {}, meta)
            return list(mix.live(rows, directory, meta, set(), set(flags)))

        self.assertEqual(len(import_one(pin)), 1)
        for bad in (
            url.replace("telenord8", "other"),
            url.replace("cdnfox.hostlagarto.com", "other.example.org"),
        ):
            self.assertEqual(import_one(pin | {"url": bad}), [])
        self.assertEqual(import_one(pin, [old]), [])
        self.assertEqual(import_one(pin, [url]), [])
        original = pin | {
            "via": "publisher",
            "name": "Main station",
            "id": "Local.do@HD",
            "url": "https://station.example.org/master.m3u8",
            "group": "country",
        }
        rows = world.additions([pin], directory, directory, {}, meta)
        self.assertEqual(len(list(mix.live([original, *rows], directory, meta, set(), set()))), 1)

    def test_expansion_survives_daily_rebuild_only_with_the_same_directory_records(self):
        import json
        from datetime import datetime, timezone
        from pathlib import Path
        from tempfile import TemporaryDirectory

        self.assertIn("doubo", mix.SOURCES, "Missing country directory on refresh")
        self.assertIn("verified", mix.SOURCES)
        source = "https://media.example.org/rd.m3u8"
        key = "Canal.do@HD"
        text = f'#EXTM3U\n#EXTINF:-1 tvg-id="{key}" tvg-country="DO",Canal\n{source}\n'
        alt = text.replace("Canal.do@HD", "Alternate.do@SD").replace("rd.m3u8", "different.m3u8")
        config = {
            "input_minimum": {k: (0 if k == "nexonic" else 1) for k in mix.SOURCES},
            "minimum": {"live": 1, "Dominican Republic": 1},
            "exclude_ids": [],
            "world": True,
        }
        pin = {
            "via": "doubo",
            "id": key,
            "name": "Canal",
            "country": "DO",
            "language": "Spanish",
            "evidence": "https://Canal.example.org/",
            "url": source,
            "limited": True,
        }
        feed = {url: alt for url in mix.SOURCES.values()}
        feed.update(
            {
                mix.SOURCES[
                    "channels"
                ]: "id,country,is_nsfw,closed,categories,website,name\nCanal.do,DO,FALSE,,news,https://canal.example.org,Canal\n",
                mix.SOURCES["blocked"]: "channel,reason\nOther.do,dmca\n",
                mix.SOURCES["countries"]: "code,name\nDO,Dominican Republic\n",
                mix.SOURCES["nexonic"]: json.dumps(
                    {"reference_time": datetime.now(timezone.utc).isoformat(), "channels": []}
                ),
                mix.SOURCES["doubo"]: text,
            }
        )
        with TemporaryDirectory() as td:
            d = Path(td)
            for name, obj in (
                ("config", config),
                ("picks", []),
                ("library", {"archive": [], "shorts": []}),
                ("stations", [pin]),
            ):
                (d / (name + ".json")).write_text(json.dumps(obj), encoding="utf8")
            result = mix.refresh(d, feed.__getitem__)
            self.assertEqual(result["live"], 1)
            self.assertIn("Doubo Public Channel Directory", (d / "GUIDE.md").read_text("utf8"))
            self.assertTrue(
                (d / "websites.json").is_file(), "Web-only station links not packaged separately"
            )
            self.assertEqual(json.loads((d / "websites.json").read_bytes()), {})
            out = (d / "tv.m3u").read_bytes()
            self.assertIn(b'group-title="Dominican Republic"', out)
            self.assertIn(b'x-schedule="part-time"', out)
            self.assertIn(b"Doubo Public Channel Directory", out)
            for new in (alt, text.replace('DO"', 'CO"'), text.replace(",Canal", ",Canal [Geo-blocked]")):
                feed[mix.SOURCES["doubo"]] = new
                with self.assertRaises(ValueError):
                    mix.refresh(d, feed.__getitem__)
                self.assertEqual((d / "tv.m3u").read_bytes(), out)

    def test_optional_websites_are_not_channels_and_exclude_closed_or_unsafe_links(self):
        import world

        self.assertTrue(hasattr(world, "websites"), "No distinct website directory")
        station = {
            "country": "DO",
            "website": "https://news.example.org/watch",
            "name": "Local news",
            "is_nsfw": "FALSE",
            "closed": "",
            "categories": "news",
        }
        db = {
            "News.do": station,
            "NewsCopy.do": station,
            "Active.do": station | {"website": "https://second.example.org/"},
            "Gone.do": station | {"website": "https://gone.example.org/"},
        }
        grouped = world.websites(db, {"DO": "Dominican Republic"}, {"Gone.do"}, {"Active.do@SD"})
        self.assertEqual(grouped, {"DO": [["Local news", "https://news.example.org/watch"]]})
        for update in (
            {"website": "javascript:alert(1)"},
            {"website": "https://127.0.0.1/"},
            {"website": "https://test.local/home"},
            {"website": "https://news.example.org/login?state=example"},
            {"website": "https://news.example.org/app.exe"},
            {"website": "https://news.example.org/tv.m3u8"},
            {"website": "http://news.example.org/"},
            {"closed": "2019-01-02"},
            {"replaced_by": "Different.do"},
            {"is_nsfw": "TRUE"},
            {"categories": "xxx;news"},
            {"country": "XY"},
        ):
            self.assertEqual(
                world.websites({"News.do": station | update}, {"DO": "Dominican Republic"}, set(), set()),
                {},
                update,
            )

    def test_new_local_stations_stay_under_their_country_even_if_they_show_films(self):
        import world

        url = "https://tv.example.org/rd.m3u8"
        pin = {
            "id": "Local.do@HD",
            "country": "DO",
            "name": "Local",
            "via": "publisher",
            "url": url,
            "evidence": "https://tv.example.org/",
        }
        meta = {"Local.do": {"country": "DO", "is_nsfw": "FALSE", "closed": "", "categories": "movies"}}
        rows = world.additions([pin], {}, {}, {}, meta)
        result = list(mix.live(rows, {}, meta, set(), set()))
        self.assertEqual(result[0]["group"], "country")
        original = pin | {"group": "movies"}
        self.assertEqual(next(mix.live([original], {}, meta, set(), set()))["group"], "movies")

    def test_m3u_carries_complete_attribution_without_writing_web_links_as_channels(self):
        title = item("Local.do", "Local", "country", "DO")
        text, _ = mix.render([dict(title, via="doubo")], {"DO": "Dominican Republic"})
        row = next(iter(mix.parse_m3u(text).values()))
        self.assertIn("https://github.com/streamline-iptv/iptv-playlists", row["x-credit"])
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", row["x-credit"])
        self.assertEqual(text.count("#EXTINF:"), 1)
