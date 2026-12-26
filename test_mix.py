"""Offline tests for the public playlist build. Run: python -m unittest -v"""

import unittest

import mix


class MixTests(unittest.TestCase):
    def test_upstream_m3u(self):
        src = (
            '\ufeff#EXTM3U x-tvg-url="https://example.org/a,b"\r\n'
            '#EXTINF:-1 tvg-id="First.do@HD" tvg-name="News, local",Channel, One\r\n'
            "https://video.example.org/public.m3u8\r\n"
            '#EXTINF:260 x-type="movie" x-tier="free-vod",Film\n'
            "https://archive.org/download/free/Film.mp4\n"
        )
        rows = mix.parse_m3u(src)
        self.assertEqual(
            list(rows),
            ["https://video.example.org/public.m3u8", "https://archive.org/download/free/Film.mp4"],
        )
        self.assertEqual(next(iter(rows.values()))["tvg-id"], "First.do@HD")
        self.assertEqual(next(iter(rows.values()))["title"], "Channel, One")
        self.assertEqual(list(rows.values())[1]["duration"], 260)
        self.assertEqual(list(rows.values())[1]["x-type"], "movie")

    def test_incomplete_input_rejected(self):
        for bad in [
            "<html>Not a playlist",
            "#EXTM3U\n#EXTINF:-1,Missing URL",
            "#EXTM3U\n#EXTINF:-1,A\n#EXTINF:-1,B\nhttps://tv.example.com/t.m3u8",
            "#EXTM3U\n#EXTINF:invalid\nhttps://tv.example.com/one.m3u8",
            "#EXTM3U\nhttps://tv.example.com/orphan.m3u8",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                mix.parse_m3u(bad)

    def test_direct_streams_only(self):
        src = (
            "#EXTM3U\n#EXTINF:-1,Foo\n#EXTVLCOPT:http-referrer=https://tv.example.org/\n"
            "https://cdn.example.org/requires-header.m3u8\n"
            "#EXTINF:-1,Other [Geo-blocked]\nhttps://cdn.example.org/local.m3u8\n"
            "#EXTINF:-1,Public\nhttps://cdn.example.org/sports.m3u8\n"
        )
        self.assertEqual(list(mix.parse_m3u(src)), ["https://cdn.example.org/sports.m3u8"])

    def test_only_stable_public_media_can_enter_mix(self):
        valid = "https://cdn.example.org:443/stream/live.smil/playlist.m3u8"
        validator = mix.public_media
        self.assertTrue(validator(valid))
        self.assertTrue(validator("https://archive.org/download/name/The%20General.mp4"))
        for url in (
            "http://site.example.org/live.m3u8",
            valid + "?x=1",
            valid + "#fragment",
            "file:///media.m3u8",
            "https://127.0.0.1/live.m3u8",
            "https://user@cdn.example.org/feed.m3u8",
            "https://local.lan/live.m3u8",
            "https://[::1]/live.m3u8",
            "https://localhost/live.m3u8",
            "https://cdn.example.org/../secret.m3u8",
            valid + "\n#EXTINF:1,x",
            "https://example.org/video%0a.mp4",
            "https://tinyurl.com/one.m3u8",
            "https://cdn.example.org/live.m3u8|X=A",
            "https://cdn.example.org:90/l.m3u8",
        ):
            self.assertFalse(validator(url), url)

    def test_official_worldwide_with_sports_priority(self):
        record = {
            "id": "deporte",
            "name": "Fútbol",
            "country": "cl",
            "categories": ["movies", "sports"],
            "epg_id": "Deporte.cl@HD",
            "stream_url": "https://tv.example.org/one.m3u8",
            "language_names": ["Spanish"],
            "evidence_url": "https://tv.example.org/watch",
            "authorization_basis": "official-broadcaster-stream",
            "admission": "automated",
            "in_verified_playlist": True,
            "protocol": "hls",
            "geo_restricted": "unknown",
            "quarantined": False,
            "health": {"last_status": "VERIFIED_WORKING"},
        }
        (row,) = mix.official([record])
        self.assertEqual(
            (row["country"], row["name"], row["group"], row["language"]),
            ("CL", "Fútbol", "sports", "Spanish"),
        )
        for change in (
            {"geo_restricted": True},
            {"quarantined": True},
            {"admission": "community"},
            {"evidence_url": ""},
            {"authorization_basis": "unknown"},
            {"in_verified_playlist": False},
            {"health": {"last_status": "TIMEOUT"}},
        ):
            self.assertEqual(list(mix.official([record | change])), [])

    def test_live_merge_pins_exact_urls_and_preserves_overrides(self):
        row = {
            "id": "Test.do@SD",
            "url": "https://cdn.example.org/a.m3u8",
            "name": "Canal",
            "country": "DO",
            "language": "Spanish",
            "evidence": "https://example.org/watch",
            "group": "country",
            "via": "iptv",
        }
        db = {"Test.do": {"country": "DO", "is_nsfw": "FALSE", "closed": "", "categories": "sports"}}
        master = {row["url"]: {"tvg-id": row["id"]}}
        records = [
            row,
            dict(row, name="Alias", via="nexonic"),
            dict(row, via="publisher", url="https://cdn.example.org/back.m3u8"),
        ]
        output = list(mix.live(records, master, db, set(), set()))
        self.assertEqual([(x["name"], x["group"], x["via"]) for x in output], [("Canal", "sports", "iptv")])
        for changed in [{}, {row["url"]: {"tvg-id": "Other.do"}}]:
            self.assertFalse(list(mix.live([row], changed, db, set(), set())))
        for field in [{"is_nsfw": "TRUE"}, {"closed": "2020-01-01"}, {"country": "RU"}]:
            bad_db = {"Test.do": db["Test.do"] | field}
            self.assertFalse(list(mix.live([row], master, bad_db, set(), set())))
        self.assertFalse(list(mix.live(records, master, db, {"Test.do"}, set())))
        self.assertFalse(list(mix.live([row], master, db, set(), {row["url"]})))

    def test_vod_only_reviewed_files_and_license(self):
        track = {
            "id": "classic",
            "type": "series",
            "name": "Classic: Episode 1",
            "url": "https://archive.org/download/classic/episode.mp4",
        }
        attrs = {
            "x-source": "https://archive.org/details/classic",
            "x-type": "series",
            "duration": 700,
            "x-licence": "Public Domain Mark 1.0",
            "x-tier": "free-vod",
        }
        clip = {
            "id": "clip",
            "name": "Open Short",
            "seconds": 72,
            "license": "Attribution",
            "url": "https://video.blender.org/object-storage/web_videos/movie.mp4",
            "evidence": "https://video.blender.org/videos/watch/clip",
        }
        rows = list(mix.on_demand([track], [clip], {track["url"]: attrs}))
        self.assertEqual([(r["group"], r["duration"]) for r in rows], [("episode", 700), ("film", 72)])
        for changes in [
            {"x-source": "https://archive.org/details/other"},
            {"x-type": "movie"},
            {"x-licence": "not public domain"},
            {"duration": -1},
            {"x-tier": "community"},
        ]:
            self.assertEqual(list(mix.on_demand([track], [], {track["url"]: attrs | changes})), [])
        self.assertEqual(list(mix.on_demand([track], [clip | {"license": "Unknown"}], {})), [])

    def test_one_playlist_clean_groups_and_evidence(self):
        def row(key, country, group, name):
            recorded = group in ("episode", "film")
            return {
                "id": key,
                "country": country,
                "group": group,
                "duration": 90 if recorded else -1,
                "name": name,
                "url": f"https://x.example.org/{key}." + ("mp4" if recorded else "m3u8"),
                "evidence": "https://example.org/" + key,
                "via": "archive" if recorded else "nexonic",
                "license": "CC0 1.0",
                "language": "Spanish",
            }

        movies = row("film", "", "film", "Cine, hoy")
        rows = [
            row("cl", "CL", "country", "Chile"),
            movies,
            row("tv", "", "episode", "Part 1"),
            row("golf", "US", "sports", "Golf"),
            row("co", "CO", "country", "Red+"),
            row("rd", "DO", "country", "Canal 4 RD"),
            movies,
        ]
        countries = {"DO": "Dominican Republic", "CO": "Colombia", "US": "United States", "CL": "Chile"}
        playlist, guide = mix.render(rows, countries)
        self.assertEqual((playlist, guide), mix.render(list(reversed(rows)), countries))
        parsed = list(mix.parse_m3u(playlist).values())
        self.assertEqual(
            [r["group-title"] for r in parsed],
            [
                "Dominican Republic",
                "Colombia",
                "Chile",
                "Mixed events",
                "06.09 Other features on Demand",
                "07.07 Other shows on Demand",
            ],
        )
        self.assertEqual(parsed[4]["title"], "Cine, hoy")
        self.assertEqual(parsed[3]["tvg-country"], "US")
        self.assertEqual(parsed[5]["duration"], 90)
        self.assertEqual(playlist.count("#EXTINF:"), 6)
        self.assertIn("https://example.org/golf", guide)
        self.assertIn("CC0 1.0", guide)
        with self.assertRaises(ValueError):
            mix.render([dict(movies, name="bad\n#EXTINF:-1,Injected")], countries)

    def test_previous_lineup_survives_partial_or_duplicate_builds(self):
        def sample(n):
            data = ["#EXTM3U"]
            for i in range(n):
                data.extend(
                    [
                        f'#EXTINF:-1 tvg-id="s{i}" tvg-country="DO" group-title="01 Dominican Republic",Ch{i}',
                        f"https://example.org/s{i}.m3u8",
                    ]
                )
            return "\n".join(data) + "\n"

        floors = {"countries": 1, "live": 1, "01 Dominican Republic": 2}
        self.assertEqual(mix.quality_gate(sample(17), sample(20), floors)["live"], 17)
        for bad in [
            sample(15),
            sample(14),
            sample(1),
            sample(20).replace("s2.m3u8", "s1.m3u8"),
            sample(20).replace('"s2"', '"s1"'),
            sample(20).replace(".m3u8", ".m3u8?key=X"),
        ]:
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                mix.quality_gate(bad, sample(20), floors)
        with self.assertRaises(ValueError):
            mix.quality_gate(sample(25), None, {"sports": 1})

    def test_checks_full_inputs_and_freshness(self):
        from datetime import datetime, timezone

        stamp = "2026-01-02T00:00:00Z"
        now = datetime(2026, 1, 2, 7, tzinfo=timezone.utc)
        info = {
            "channels": "id,country,is_nsfw,closed,categories\nGolf.us,US,FALSE,,sports\n",
            "blocked": "channel,reason,ref\nOffline.us,dmca,\n",
            "countries": "code,name\nUS,United States\n",
            "nexonic": '{"reference_time":"' + stamp + '", "channels":[]}',
            "iptv": '#EXTM3U\n#EXTINF:-1 tvg-id="Golf.us@HD",Golf\nhttps://tv.example.org/g.m3u8\n',
            "movies": "#EXTM3U\n#EXTINF:510,Short\nhttps://archive.org/download/x/a.mp4\n",
            "series": "#EXTM3U\n#EXTINF:550,Show\nhttps://archive.org/download/y/b.mp4\n",
        }
        config = {"exclude_ids": [], "minimum": {"live": 1}, "input_minimum": {k: 1 for k in info}}
        config["input_minimum"]["nexonic"] = 0
        picks = [
            {
                "id": "Golf.us@HD",
                "name": "Golf",
                "country": "US",
                "language": "English",
                "via": "iptv",
                "group": "sports",
                "url": "https://tv.example.org/g.m3u8",
                "evidence": "https://example.org/watch",
            }
        ]
        library = {"archive": [], "shorts": []}
        out, guide, counts = mix.assemble(info, config, picks, library, None, now)
        self.assertIn("Mixed events", out)
        self.assertIn("Golf", guide)
        self.assertEqual(counts["total"], 1)
        for problem in [
            {"blocked": "channel,reason,ref\n"},
            {"channels": "<!DOCTYPE html>"},
            {"nexonic": info["nexonic"].replace("2026", "2025")},
            {"nexonic": info["nexonic"].replace("2026", "2027")},
            {"movies": "#EXTM3U\n"},
            {"series": ""},
        ]:
            with self.subTest(field=next(iter(problem))), self.assertRaises(ValueError):
                mix.assemble(info | problem, config, picks, library, out, now)
        with self.assertRaises(ValueError):
            mix.assemble(info, config | {"exclude_ids": ["Golf.us"]}, picks, library, out, now)

    def test_atomic_refresh_loads_only_fixed_sources(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out = root / "tv.m3u"
            guide = root / "GUIDE.md"
            out.write_bytes(b"last good")
            guide.write_bytes(b"old guide")
            for name in ["config", "picks", "library"]:
                (root / (name + ".json")).write_bytes(b"{}")
            calls = []

            def offline(url):
                calls.append(url)
                raise OSError("upstream down")

            with self.assertRaises(OSError):
                mix.refresh(root, offline)
            self.assertTrue(calls)
            self.assertTrue(
                all(
                    url.startswith(("https://iptv-org.github.io/", "https://raw.githubusercontent.com/"))
                    for url in calls
                )
            )
            self.assertEqual(out.read_bytes(), b"last good")
            self.assertEqual(guide.read_bytes(), b"old guide")

    def test_guide_includes_exact_summary_for_rendered_rows(self):
        row = {
            "id": "Info.fr",
            "via": "nexonic",
            "name": "Info",
            "country": "FR",
            "evidence": "https://media.example.org/guide",
            "url": "https://cdn.example.org/news.m3u8",
            "duration": -1,
            "group": "country",
        }
        new = dict(
            row, id="Games.fr", name="Games", url="https://cdn.example.org/game.m3u8", group="sports"
        )
        _, guide = mix.render([row, row, new], {"FR": "France"})
        self.assertIn("**Live channels:** 2", guide)
        self.assertIn("**Countries and territories:** 1", guide)
        self.assertIn("**On demand:** 0", guide)
        self.assertIn("**Sports:** 1", guide)


class DownloadTests(unittest.TestCase):
    @staticmethod
    def response(url, body, length):
        from http.client import HTTPResponse
        from io import BytesIO

        class LocalSocket:
            def makefile(self, mode):
                header = "" if length is None else f"Content-Length: {length}\r\n"
                return BytesIO(f"HTTP/1.1 200 OK\r\n{header}\r\n".encode("ascii") + body)

        response = HTTPResponse(LocalSocket())
        response.url = url
        response.begin()
        return response

    def test_short_blocklist_at_row_boundary_preserves_both_outputs(self):
        import json
        from datetime import datetime, timezone
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        floors = dict.fromkeys(mix.SOURCES, 1)
        floors.update(blocked=520, nexonic=0)
        config = {"exclude_ids": [], "minimum": {"live": 1}, "input_minimum": floors}
        pick = {
            "id": "Golf.us",
            "name": "Golf",
            "country": "US",
            "via": "iptv",
            "group": "sports",
            "url": "https://tv.example.org/g.m3u8",
            "evidence": "https://example.org/watch",
        }
        playlist = f'#EXTM3U\n#EXTINF:-1 tvg-id="Golf.us",Golf\n{pick["url"]}\n'
        report = {"reference_time": datetime.now(timezone.utc).isoformat(), "channels": []}
        rows = "".join(f"Other{i}.us,dmca\n" for i in range(floors["blocked"]))
        inputs = {
            mix.SOURCES["blocked"]: "channel,reason\n" + rows,
            mix.SOURCES["channels"]: "id,country,is_nsfw,closed,categories\nGolf.us,US,FALSE,,sports\n",
            mix.SOURCES["countries"]: "code,name\nUS,United States\n",
            mix.SOURCES["nexonic"]: json.dumps(report),
            mix.SOURCES["iptv"]: playlist,
            mix.SOURCES["movies"]: playlist,
            mix.SOURCES["series"]: playlist,
            mix.SOURCES["doubo"]: playlist,
            mix.SOURCES["verified"]: playlist,
        }

        def offline(url, timeout):
            body = inputs[url].encode()
            missing = b"Golf.us,dmca\n" if url == mix.SOURCES["blocked"] else b""
            return self.response(url, body, len(body) + len(missing))

        with TemporaryDirectory() as td, patch.object(mix, "urlopen", offline):
            root = Path(td)
            (root / "config.json").write_bytes(json.dumps(config).encode())
            (root / "picks.json").write_bytes(json.dumps([pick]).encode())
            (root / "library.json").write_bytes(b'{"archive":[],"shorts":[]}')
            (root / "tv.m3u").write_bytes(b"last good")
            (root / "GUIDE.md").write_bytes(b"old guide")
            with self.assertRaisesRegex(ValueError, "Content-Length"):
                mix.refresh(root)
            self.assertEqual((root / "tv.m3u").read_bytes(), b"last good")
            self.assertEqual((root / "GUIDE.md").read_bytes(), b"old guide")

    def test_download_accepts_matching_or_absent_content_length(self):
        from unittest.mock import patch

        url = mix.SOURCES["countries"]
        text = "code,name\nMX,México\n"
        body = text.encode("utf-8-sig")
        for length in (len(body), None):
            with self.subTest(length=length):
                response = self.response(url, body, length)
                with patch.object(mix, "urlopen", return_value=response):
                    self.assertEqual(mix.download(url), text)
