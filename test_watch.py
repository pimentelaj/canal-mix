"""Tests for a separate link-only public viewing guide, not playlist entries."""

import unittest
from datetime import datetime, timezone
from pathlib import Path

ASOF = datetime(2026, 12, 26, 18, 5, tzinfo=timezone.utc)


def airing(**changes):
    show = {
        "name": "Series A",
        "id": 12,
        "type": "Scripted",
        "language": "Spanish",
        "webChannel": {"name": "Netflix", "country": None},
        "network": None,
        "officialSite": "https://www.netflix.com/title/12345678",
    }
    return {
        "id": 19,
        "airstamp": "2026-12-22T10:00:00+00:00",
        "season": 1,
        "number": 1,
        "type": "regular",
        "airdate": "2026-12-22",
        "show": show,
        "url": "https://www.tvmaze.com/episodes/19/series-a-1x01-one",
        **changes,
    }


def movie_chart(count):
    entries = [
        {
            "im:name": {"label": f"Movie {i}"},
            "im:releaseDate": {"label": "2026-11-26"},
            "id": {
                "label": f"https://itunes.apple.com/us/movie/film/id{i}?uo=2",
                "attributes": {"im:id": str(i)},
            },
            "category": {"attributes": {"label": "Comedy"}},
        }
        for i in range(200001, 200001 + count)
    ]
    return {"feed": {"entry": entries}}


class Releases(unittest.TestCase):
    def test_recent_not_scheduled_future_and_no_unsafe_official_links(self):
        self.assertTrue(Path(__file__).with_name("watch.py").is_file())
        import watch

        show = airing()["show"]
        row = watch.normalize(airing(show=None, _embedded={"show": show}), ASOF)
        self.assertEqual(row["network"], "Netflix")
        self.assertEqual(row["name"], "Series A")
        self.assertEqual(row["official"], show["officialSite"])
        self.assertEqual(row["day"], "2026-12-22")
        for date in ("2026-12-26T19:00:00+00:00", "2026-11-01T17:00:00+00:00", None):
            self.assertIsNone(watch.normalize(airing(airstamp=date), ASOF))
        for bad in [
            "https://www.netflix.com.evil.example/show/demo",
            "https://account@www.netflix.com/title/13",
            "https://www.netflix.com/title/13?token=secret",
            "http://www.cbs.com/shows/demo",
        ]:
            r = watch.normalize(airing(show=show | {"officialSite": bad}), ASOF)
            self.assertEqual(r["official"], "")
        self.assertIsNone(
            watch.normalize(
                airing(show=show | {"webChannel": {"name": "Service", "country": {"code": "AU"}}}), ASOF
            )
        )
        self.assertIsNone(watch.normalize(airing(url="https://example.org/fake"), ASOF))

    def test_latest_episode_per_series_keeps_premiere_marker(self):
        import watch

        self.assertTrue(hasattr(watch, "listing"))
        pilot = airing()
        latest = airing(number=8, id=23, url="https://www.tvmaze.com/episodes/23/series-a-1x08-last")
        next_season = airing(show=pilot["show"] | {"id": 66, "name": "New | Title"}, season=4)
        md = watch.listing([latest, pilot, latest, next_season], ASOF)
        self.assertEqual(md.count("Series A"), 1)
        self.assertIn("S01E08", md)
        self.assertIn("S04E01", md)
        self.assertIn("Series premieres", md)
        self.assertIn("Season premieres", md)
        self.assertIn("Netflix", md)
        self.assertIn("CC BY-SA 4.0", md)
        self.assertNotIn(".m3u8", md)
        with self.assertRaises(ValueError):
            watch.listing([], ASOF)

    def test_movie_links_only_use_recent_store_dates_and_correct_ids(self):
        import watch

        self.assertTrue(hasattr(watch, "cinema"))

        def picture(title, day, url="https://itunes.apple.com/us/movie/film/id123456789?uo=2"):
            return {
                "im:name": {"label": title},
                "im:releaseDate": {"label": day + "T00:00:00-07:00"},
                "id": {"label": url, "attributes": {"im:id": "123456789"}},
                "category": {"attributes": {"label": "Action"}},
            }

        film = picture("Recent film", "2026-12-12")
        md = watch.cinema(
            [
                film,
                film,
                picture("Next film", "2026-12-27"),
                picture("A classic", "2025-12-16"),
                picture("Invalid", "2026-12-17", "https://example.org/title"),
                picture("Wrong", "2026-12-18", "https://itunes.apple.com/us/movie/film/id555555555?uo=2"),
            ],
            ASOF,
        )
        self.assertEqual(md.count("Recent film"), 1)
        self.assertNotRegex(md, "Next film|A classic|Invalid|Wrong")
        self.assertIn("rent", md)
        self.assertIn("https://itunes.apple.com/us/movie/film/id123456789?uo=2", md)
        with self.assertRaises(ValueError):
            watch.cinema([], ASOF)

    def test_store_refresh_cannot_turn_a_restoration_into_a_new_film(self):
        import watch

        recent, period, restored, legacy, old_id, edition, old_title, numbered, boundary = movie_chart(9)[
            "feed"
        ]["entry"]
        period["summary"] = {"label": "The story takes place in 1971 in Texas."}
        restored["summary"] = {"label": "The 1971 masterpiece returns in a new 4K restoration."}
        restored["rights"] = {"label": "© 2027 Distributor"}
        legacy["rights"] = {"label": "© 1998 Studio. Edition © 2026"}
        old_id["id"] = {
            "label": "https://itunes.apple.com/us/movie/ken-russells-the-devils/id6836892243?uo=2",
            "attributes": {"im:id": "6836892243"},
        }
        edition["im:name"] = {"label": "Example: 40th Anniversary Edition"}
        old_title["im:name"] = {"label": "Archive film (1999)"}
        numbered["im:name"] = {"label": "A Biography: Life in 1984"}
        boundary["rights"] = {"label": "Original © 2000 Studio"}
        shown = watch.film_rows(
            [recent, period, restored, legacy, old_id, edition, old_title, numbered, boundary], ASOF
        )
        self.assertEqual(
            {item[3] for item in shown},
            {m["id"]["label"] for m in [recent, period, numbered, boundary]},
        )

    def test_pre_2000_evidence_excludes_the_same_store_id_in_either_order(self):
        import watch

        edition, period = movie_chart(2)["feed"]["entry"]
        period["summary"] = {"label": "The story takes place in 1998."}
        for day, rights in (
            ("1998-11-26", "© 1998 Studio"),
            ("1998-11-26", ""),
            ("2025-11-26", "© 1998 Studio"),
        ):
            older = edition | {"im:releaseDate": {"label": day}, "rights": {"label": rights}}
            for older_first in (True, False):
                with self.subTest(day=day, rights=rights, older_first=older_first):
                    pair = (older, edition) if older_first else (edition, older)
                    shown = watch.film_rows([*pair, period], ASOF)
                    self.assertEqual([row[3] for row in shown], [period["id"]["label"]])

    def test_build_from_separate_sources_and_keep_both_outputs_on_error(self):
        import tempfile

        import watch

        self.assertTrue(hasattr(watch, "update"))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ["WATCH.md", "CINEMA.md"]:
                (root / name).write_text("Previous", encoding="utf-8")

            def outage(url):
                raise OSError("outage")

            with self.assertRaises(OSError):
                watch.update(root, ASOF, outage)
            with self.assertRaises(ValueError):
                watch.update(root, ASOF, lambda u: [])
            self.assertEqual(
                [p.read_text(encoding="utf-8") for p in root.iterdir()], ["Previous", "Previous"]
            )
            calls = []

            def schedule(url):
                calls.append(url)
                if "itunes.apple.com" in url:
                    return movie_chart(25)
                return [
                    airing(show=airing()["show"] | {"id": n, "name": f"Show {n}"}) for n in range(1, 27)
                ]

            watch.update(root, ASOF, schedule)
            self.assertIn("Show 26", (root / "WATCH.md").read_text(encoding="utf-8"))
            self.assertIn("Movie 200025", (root / "CINEMA.md").read_text(encoding="utf-8"))
            self.assertEqual(len({u for u in calls if "tvmaze.com" in u}), 28)
            self.assertTrue(any("schedule/web?date=2026-12-13" in u for u in calls))
            self.assertTrue(any("schedule?country=US&date=2026-12-26" in u for u in calls))
            self.assertFalse(any("2026-12-27" in u for u in calls))

    def test_update_requires_half_the_dated_rows_across_three_sections(self):
        import tempfile

        import watch

        show = airing()["show"]
        events = [airing(show=show | {"id": n, "name": f"Show {n}"}) for n in range(1, 184)]
        events[0]["season"] = 2
        events[1]["number"] = 2

        def schedule(show_count, movie_count):
            chart = movie_chart(movie_count)

            def read(url):
                if url in watch.CHARTS:
                    return chart
                return events[:show_count] if url.endswith("/web?date=2026-12-22") else []

            return read

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            series = root / "WATCH.md"
            films = root / "CINEMA.md"
            watch.update(root, ASOF, schedule(183, 20))
            previous_series = series.read_bytes()
            previous_films = films.read_bytes()
            self.assertEqual(previous_series.count(b"| Air date |"), 3)
            self.assertEqual(previous_series.count(b"| 2026-12-22 |"), 183)

            with self.assertRaisesRegex(ValueError, "Incomplete release guide"):
                watch.update(root, ASOF, schedule(91, 10))
            self.assertEqual(series.read_bytes(), previous_series)
            self.assertEqual(films.read_bytes(), previous_films)

            watch.update(root, ASOF, schedule(92, 10))
            self.assertEqual(series.read_bytes().count(b"| 2026-12-22 |"), 92)
            self.assertEqual(films.read_bytes().count(b"| 2026-11-26 |"), 10)

    def test_telemundo_uses_verified_show_link_instead_of_retired_page(self):
        import watch

        show = airing()["show"] | {
            "name": "Sin Senos Sí Hay Paraíso",
            "id": 20920,
            "network": {"name": "Telemundo"},
            "officialSite": "https://www.telemundo.com/novelas/sin-senos-si-hay-paraiso/capitulos",
        }
        md = watch.listing([airing(show=show)], ASOF)
        self.assertIn("https://www.telemundo.com/shows/sin-senos-si-hay-paraiso", md)
        self.assertNotIn("/novelas/", md)
