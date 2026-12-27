"""Offline tests for new public episodes and the separate release guide."""

import unittest
from datetime import datetime, timezone
from pathlib import Path

WHEN = datetime(2026, 12, 26, 13, 0, tzinfo=timezone.utc)
E = "https://pscrb.fm/rss/p/mgln.ai/e/294/clrtpod.com/m/cdn.twit.tv/video/twit/twit1115/twit1115_h264m_1920x1080.mp4"
PAGE = "https://twit.tv/shows/this-week-in-tech/episodes/1115"


def feed(date="Sun, 20 Dec 2026 19:25:16 PST", url=E, page=PAGE):
    return f'''<rss xmlns:i="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:c="http://backend.userland.com/creativeCommonsRssModule"><channel>
    <title>This Week in Tech (Video)</title><c:license>https://creativecommons.org/licenses/by-nc-nd/4.0/</c:license>
    <item><title>TWiT 1115: Sample</title><link>{page}</link>
    <pubDate>{date}</pubDate><i:duration>1:31:12</i:duration><enclosure type="video/mp4" url="{url}"/></item>
    </channel></rss>'''


class RecentTests(unittest.TestCase):
    def test_only_recent_public_full_show_links(self):
        self.assertTrue(Path(__file__).with_name("recent.py").is_file())
        import recent

        (row,) = recent.parse("twit", feed(), WHEN)
        self.assertEqual((row["duration"], row["url"], row["evidence"]), (5472, E, PAGE))
        self.assertEqual(row["date"], "2026-12-20")
        self.assertIn("This Week in Tech", row["name"])
        for invalid in [
            feed("Sun, 25 Oct 2026 08:00:00 GMT"),
            feed("Sun, 27 Dec 2026 12:00:00 GMT"),
            feed(url="https://cdn.example.com/wrong.mp4"),
            feed(url=E + "?signed=test"),
            feed(page="https://twit.tv/clubtwit"),
            feed(page=PAGE.replace("1115", "1100")),
            feed().replace("video/mp4", "audio/mpeg"),
            feed().replace("1:31:12", "0:01:00"),
            feed().replace("licenses/by-nc-nd", "licenses/unknown"),
        ]:
            self.assertEqual(recent.parse("twit", invalid, WHEN), [])
        with self.assertRaises(ValueError):
            recent.parse("twit", "<!DOCTYPE foo>" + feed(), WHEN)

    def test_news_enclosure_date_and_publisher_must_agree(self):
        import recent

        media = "https://dts.podtrac.com/redirect.mp4/democracynow.cachefly.net/democracynow/video-podcast/dn2026-1225.mp4"
        page = "https://www.democracynow.org/shows/2026/12/25"
        xml = (
            feed("Fri, 25 Dec 2026 08:00:00 -0500", media, page)
            .replace("This Week in Tech (Video)", "Democracy Now! Video")
            .replace("TWiT 1115: Sample", "Democracy Now! 2026-12-25 Friday")
            .replace("c:license", "c:other")
        )
        rows = recent.parse("dn", xml, WHEN)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Democracy Now! - 2026-12-25")
        self.assertEqual(recent.parse("dn", xml.replace("dn2026-1225", "dn2026-1205"), WHEN), [])
        self.assertEqual(recent.parse("dn", xml.replace("democracynow.org", "example.org"), WHEN), [])

    def test_do_not_list_unplayable_or_duplicate_enclosures(self):
        import recent

        self.assertTrue(hasattr(recent, "choose"))
        (item,) = recent.parse("twit", feed(), WHEN)
        checks = []

        def probe(url):
            checks.append(url)
            return True

        self.assertEqual(recent.choose([item, item], [], probe), [item])
        self.assertEqual(checks, [E])
        self.assertEqual(recent.choose([item], [], lambda url: False), [])
        self.assertEqual(recent.choose([item], [item], probe), [item])
        self.assertEqual(checks, [E])
        # An existing ID with a changed URL does not inherit the last media check.
        self.assertEqual(
            recent.choose([item], [dict(item, url="https://example.org/changed.mp4")], lambda u: False), []
        )

    def test_media_checks_validate_container_and_redirects(self):
        import recent

        self.assertTrue(hasattr(recent, "mp4_response"))
        self.assertTrue(recent.mp4_response(206, "video/mp4", b"\x00\x00\x00 ftypisom"))
        for status, mime, payload in [
            (200, "text/html", b"<html>Sign in"),
            (206, "video/mp4", b"login"),
            (403, "video/mp4", b"1234ftypisom"),
        ]:
            self.assertFalse(recent.mp4_response(status, mime, payload))
        self.assertTrue(recent.safe_redirect("https://cdn.twit.tv/video/demo.mp4"))
        for bad in [
            "http://cdn.twit.tv/a.mp4",
            "https://cdn.twit.tv.example.com/a.mp4",
            "https://bad@cdn.twit.tv/a.mp4",
            "https://127.0.0.1/episode.mp4",
            "file:///data",
            "https://cdn.twit.tv:9999/episode.mp4",
        ]:
            self.assertFalse(recent.safe_redirect(bad))

    def test_refresh_is_atomic_and_prior_file_survives_outage(self):
        import json
        import tempfile

        import recent

        self.assertTrue(hasattr(recent, "refresh"))
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "recent.json"
            previous = feed().encode("utf8")
            output.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                recent.refresh(output, WHEN, lambda _: "<bad>", lambda _: True)
            self.assertEqual(output.read_text(encoding="utf-8"), "[]")
            with self.assertRaises(OSError):
                recent.refresh(
                    output, WHEN, lambda _: (_ for _ in ()).throw(OSError("down")), lambda _: True
                )
            self.assertEqual(output.read_text(encoding="utf-8"), "[]")
            with self.assertRaises(ValueError):
                recent.refresh(output, WHEN, lambda _: previous.decode(), lambda _: False)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), [])

    def test_recent_rows_expire_and_cannot_change_source(self):
        import recent

        self.assertTrue(hasattr(recent, "current"))
        (good,) = recent.parse("twit", feed(), WHEN)
        self.assertEqual(list(recent.current([good], WHEN)), [good])
        for bad in [
            dict(good, evidence="1115"),
            dict(good, url="https://cdn.example.net/media.mp4"),
            dict(good, id="dn.2026-12-20"),
            dict(good, feed="other"),
            dict(good, date="2026-12-27"),
            dict(good, duration=-1),
            dict(good, group="film"),
        ]:
            self.assertEqual(list(recent.current([bad], WHEN)), [])
        self.assertEqual(list(recent.current([good], datetime(2027, 1, 31, 12, tzinfo=timezone.utc))), [])

    def test_public_feed_with_bad_identity_does_not_drop_one_show(self):
        import recent

        self.assertTrue(hasattr(recent, "feed_rows"))
        self.assertIn("twit", recent.FEEDS)
        self.assertEqual(recent.feed_rows("twit", feed(), WHEN)[0]["url"], E)
        with self.assertRaises(ValueError):
            recent.feed_rows("twit", feed().replace("licenses/by-nc-nd", "licenses/other"), WHEN)
        with self.assertRaises(ValueError):
            recent.feed_rows("twit", feed(page=PAGE.replace("1115", "822")), WHEN)
        self.assertEqual(recent.feed_rows("twit", feed("Sun, 25 Oct 2026 08:00:00 GMT"), WHEN), [])

    def test_daily_job_updates_auxiliary_files_and_playlist_together(self):
        job = (Path(__file__).parent / ".github" / "workflows" / "refresh.yml").read_text(encoding="utf-8")
        self.assertIn("if ! python3 -B recent.py", job)
        self.assertLess(job.index("python3 -B recent.py"), job.index("python3 -B mix.py"))
        self.assertIn("if ! python3 -B watch.py", job)
        for name in ["recent.py", "watch.py", "test_vod.py", "test_recent.py", "test_watch.py"]:
            self.assertIn("      - " + name + "\n", job)
        for line in ["git add -- ", "commit -m "]:
            fields = next(x for x in job.splitlines() if line in x).split(" -- ")[1].split()
            self.assertEqual(
                set(fields),
                {
                    "tv.m3u",
                    "phone.m3u",
                    "releases.json",
                    "GUIDE.md",
                    "GAMES.md",
                    "fixtures.json",
                    "recent.json",
                    "WATCH.md",
                    "CINEMA.md",
                    "websites.json",
                },
            )
