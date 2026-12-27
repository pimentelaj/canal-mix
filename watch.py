"""Public discovery links, deliberately separate from the playable playlist."""

import html
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
WINDOW = 14
SERVICES = {
    "abc.com",
    "abc.go.com",
    "abcnews.go.com",
    "adultswim.com",
    "aetv.com",
    "amc.com",
    "amcplus.com",
    "apnews.com",
    "bravotv.com",
    "cartoonnetwork.com",
    "cbs.com",
    "discovery.com",
    "disney.com",
    "disneyplus.com",
    "espn.com",
    "foodnetwork.com",
    "fox.com",
    "fxnetworks.com",
    "hallmarkchannel.com",
    "hbo.com",
    "hbomax.com",
    "history.com",
    "hulu.com",
    "max.com",
    "natgeotv.com",
    "nbc.com",
    "netflix.com",
    "nick.com",
    "paramountplus.com",
    "pbs.org",
    "peacocktv.com",
    "play.max.com",
    "primevideo.com",
    "showtime.com",
    "starz.com",
    "telemundo.com",
    "thecw.com",
    "tlc.com",
    "tubitv.com",
    "tv.apple.com",
    "univision.com",
    "vix.com",
}


def safe_label(s):
    return html.escape(" ".join(re.sub(r"[|\\<>\[\]`*]", " ", s or "").split())[:140], quote=False)


def official(url):
    if not url or not re.fullmatch(r"https://[A-Za-z0-9./_~-]+", url):
        return ""
    parts = urlsplit(url)
    if parts.netloc.removeprefix("www.") not in SERVICES or ".." in parts.path:
        return ""
    return url


# The directory still lists a retired /novelas/ page. Pin the broadcaster's current series page by ID.
SHOW_PAGES = {20920: "https://www.telemundo.com/shows/sin-senos-si-hay-paraiso"}


def normalize(event, asof):
    """A release listing needs an elapsed airtime, not an upload year or a future schedule."""
    show = event.get("show") or event.get("_embedded", {}).get("show") or {}
    net = show.get("network") or show.get("webChannel") or {}
    if (
        (net.get("country") or {}).get("code", "US") != "US"
        or show.get("language") not in ("English", "Spanish")
        or show.get("type") not in ("Scripted", "Animation", "Documentary", "Reality", "Variety")
        or not net.get("name")
        or event.get("type") != "regular"
        or not event.get("airstamp")
    ):
        return None
    stamp = datetime.fromisoformat(event["airstamp"])
    if stamp.tzinfo is None or stamp > asof:
        return None
    day = stamp.astimezone(EASTERN).date()
    if (asof.astimezone(EASTERN).date() - day).days >= WINDOW:
        return None
    source = event.get("url") or ""
    if not re.fullmatch(
        r"https://www\.tvmaze\.com/episodes/" + str(int(event["id"])) + r"/[a-zA-Z0-9_-]+", source
    ):
        return None
    if not all(
        isinstance(n, int) and n > 0 for n in (show.get("id"), event.get("season"), event.get("number"))
    ):
        return None
    name = safe_label(show.get("name"))
    if not name:
        return None
    return {
        "show": show["id"],
        "name": name,
        "type": show["type"],
        "genres": [safe_label(x) for x in (show.get("genres") or []) if isinstance(x, str) and x.strip()][
            :5
        ]
        or [show["type"]],
        "network": safe_label(net["name"]),
        "official": official(SHOW_PAGES.get(show["id"], show.get("officialSite"))),
        "season": event["season"],
        "number": event["number"],
        "day": day.isoformat(),
        "stamp": stamp.timestamp(),
        "page": source,
        "language": show["language"],
    }


def show_rows(events, asof):
    """Keep the latest aired episode; label season drops even when several air at once."""
    latest = {}
    debuts = set()
    for event in events:
        row = normalize(event, asof)
        if not row:
            continue
        series = row["show"]
        if row["number"] == 1:
            debuts.add((series, row["season"]))
        old = latest.get(series)
        if old is None or (row["stamp"], row["season"], row["number"]) > (
            old["stamp"],
            old["season"],
            old["number"],
        ):
            latest[series] = row
    if not latest:
        raise ValueError("No qualifying episodes")
    rows = []
    for item in sorted(latest.values(), key=lambda x: (-x["stamp"], x["name"].casefold())):
        season = item["season"]
        section = "New episodes"
        if (item["show"], season) in debuts:
            section = "Series premieres" if season == 1 else "Season premieres"
        rows.append(dict(item, section=section))
    return rows


def listing(events, asof):
    return format_shows(show_rows(events, asof), asof)


def format_shows(latest, asof):
    sections = {"Series premieres": [], "Season premieres": [], "New episodes": []}
    for item in latest:
        section, season = item["section"], item["season"]
        network = item["network"]
        if item["official"]:
            network = f"[{network}]({item['official']})"
        sections[section].append(
            f"| {item['day']} | [{item['name']}]({item['page']}) | S{season:02}E{item['number']:02} | {network} | {item['type']} · {item['language']} |"
        )
    end = asof.astimezone(EASTERN).date()
    lines = [
        "# WEPA · Recent series",
        "",
        f"**{len(latest)} shows · {end - timedelta(days=WINDOW - 1)} to {end} · Eastern time**",
        "",
        "[Recent films](CINEMA.md) · [Playable in Lit](GUIDE.md) · [Setup](README.md)",
        "",
        (
            "Use the title for episode details or a linked network to visit its show page. "
            "These are listings, not video links. Availability, ads and subscription requirements vary."
        ),
        "",
        "English and Spanish selections from U.S. and international web schedules. One row per series, showing the latest episode whose scheduled airtime has passed. Premiere groups include full-season drops.",
        "",
        " · ".join(
            f"[{title}](#{title.lower().replace(' ', '-')})" for title, items in sections.items() if items
        ),
        "",
    ]
    for title, items in sections.items():
        if items:
            lines.extend(
                [
                    f"## {title}",
                    "",
                    "| Air date | Show | Latest | Network or service | Type |",
                    "|---|---|---|---|---|",
                    *items,
                    "",
                ]
            )
    lines += [
        "---",
        "",
        "Source: [TVmaze](https://www.tvmaze.com/api). Schedule data filtered, grouped, dated and reformatted by WEPA. This guide is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).",
    ]
    return "\n".join(lines) + "\n"


MOVIE_WINDOW = 180
CHART = "https://itunes.apple.com/us/rss/topmovies/limit=200/json"
# The store can use the date of a restoration instead of the film's release.
# Keep the known original year even when the short description is missing.
ORIGINAL_YEARS = {"6836892243": 1971}  # Ken Russell's The Devils
REISSUE = re.compile(
    r"\b(?:remaster(?:ed|ing)?|re[- ]?(?:release|issue)d?|\d+(?:st|nd|rd|th) anniversary|"
    r"(?:[248]K|digital|film) restoration|restored (?:in |to )?(?:[248]K|edition|version))\b",
    re.IGNORECASE,
)


def film_rows(entries, asof):
    """Filter recent store editions separately from the reviewed playable films."""
    end = asof.astimezone(EASTERN).date()
    by_id = {}
    exclude = set()
    for item in entries:
        meta = item["id"]
        key = meta["attributes"]["im:id"]
        address = meta["label"]
        if not re.fullmatch(r"\d+", key) or not re.fullmatch(
            r"https://itunes\.apple\.com/us/movie/[A-Za-z0-9%_-]+/id" + key + r"(?:\?uo=2)?", address
        ):
            continue
        day = datetime.fromisoformat(item["im:releaseDate"]["label"]).date()
        name = safe_label(item["im:name"]["label"])
        if not name:
            continue
        # Even an out-of-window listing can disqualify a recent edition with the same ID.
        # Do not mistake years in a story's setting for the date of the film.
        rights = (item.get("rights") or {}).get("label") or ""
        summary = (item.get("summary") or {}).get("label") or ""
        if (
            day.year < 2000
            or (key in ORIGINAL_YEARS and ORIGINAL_YEARS[key] < 2000)
            or re.search(r"\((?:18|19)\d{2}\)", name)
            or re.search(r"\b(?:18|19)\d{2}\b", rights)
            or REISSUE.search(name)
            or REISSUE.search(summary)
        ):
            exclude.add(key)
            continue
        if not 0 <= (end - day).days < MOVIE_WINDOW:
            continue
        category = safe_label(item["category"]["attributes"]["label"])
        by_id[key] = (day, name, category, address)
    for key in exclude:
        by_id.pop(key, None)
    if not by_id:
        raise ValueError("No recent movies")
    return sorted(by_id.values(), key=lambda row: (-row[0].toordinal(), row[1].casefold()))


def cinema(entries, asof):
    return format_films(film_rows(entries, asof), asof)


def format_films(by_id, asof):
    end = asof.astimezone(EASTERN).date()
    lines = [
        "# WEPA · Recent movies",
        "",
        f"**{len(by_id)} titles · U.S. charts · {end - timedelta(days=MOVIE_WINDOW - 1)} to {end}**",
        "",
        "[Recent series](WATCH.md) · [Playable in Lit](GUIDE.md) · [Setup](README.md)",
        "",
        "These links open the Apple store, not the playlist. Check if you need to rent or buy. Dates refer to the listed edition. Known pre-2000 films and identified reissues are excluded.",
        "",
        "For more no-cost options, browse [Tubi recently added](https://tubitv.com/category/recently_added), [Plex](https://www.plex.tv/watch-free/) or [PBS](https://www.pbs.org/video/). Availability varies by location.",
        "",
        "| Listed date | Movie | Category |",
        "|---|---|---|",
    ]
    lines.extend(f"| {day} | [{title}]({url}) | {genre} |" for day, title, genre, url in by_id)
    lines.extend(["", "---", "", f"Source: [Apple US movie charts]({CHART}) and selected genre charts."])
    return "\n".join(lines) + "\n"


GENRES = (4401, 4402, 4404, 4405, 4406, 4408, 4410, 4412, 4413, 4416, 4418, 4420)
CHARTS = (CHART, *(f"https://itunes.apple.com/us/rss/topmovies/limit=100/genre={g}/json" for g in GENRES))


def fetch(url):
    if url not in CHARTS and not re.fullmatch(
        r"https://api\.tvmaze\.com/schedule(?:/web\?|\?country=US&)date=\d{4}-\d{2}-\d{2}", url
    ):
        raise ValueError("Unexpected chart address")
    limit = 4 * 1024 * 1024
    time.sleep(0.65)
    request = Request(
        url, headers={"User-Agent": "CanalMix/2 (noncommercial guide; github.com/pimentelaj/canal-mix)"}
    )
    with urlopen(request, timeout=12) as response:
        if response.status != 200 or response.url != url:
            raise ValueError("Invalid chart response")
        body = response.read(limit + 1)
        length = response.headers.get("Content-Length")
        if len(body) > limit or length is not None and len(body) != int(length):
            raise ValueError("Incomplete or oversized chart")
        return json.loads(body)


def count_dated_rows(contents):
    return len(re.findall(r"^\| \d{4}-\d{2}-\d{2} \|", contents, re.MULTILINE))


def update(root, asof, read=fetch):
    events = []
    for offset in range(WINDOW):
        day = asof.astimezone(EASTERN).date() - timedelta(days=offset)
        for path in ("/web?", "?country=US&"):
            data = read(f"https://api.tvmaze.com/schedule{path}date={day}")
            if not isinstance(data, list):
                raise TypeError("Invalid TV data")
            events.extend(data)
    latest = show_rows(events, asof)
    shows = format_shows(latest, asof)
    movies = []
    for url in CHARTS:
        batch = read(url)["feed"]["entry"]
        if not isinstance(batch, list) or not batch:
            raise ValueError("Empty chart")
        movies.extend(batch)
    titles = film_rows(movies, asof)
    films = format_films(titles, asof)
    # These links are a discovery guide, never EXTINF rows or media URLs.
    releases = {
        "asof": asof.astimezone(EASTERN).date().isoformat(),
        "movies": [
            {
                "name": html.unescape(name),
                "day": d.isoformat(),
                "genres": [html.unescape(genre)],
                "page": url,
            }
            for d, name, genre, url in titles
        ],
        "shows": [
            dict(
                r,
                name=html.unescape(r["name"]),
                network=html.unescape(r["network"]),
                genres=[html.unescape(g) for g in r["genres"]],
            )
            for r in latest
        ],
    }
    with TemporaryDirectory(dir=root) as folder:
        for name, contents in [("CINEMA.md", films), ("WATCH.md", shows)]:
            count = count_dated_rows(contents)
            old = root / name
            prior = count_dated_rows(old.read_text(encoding="utf-8")) if old.exists() else 0
            if count < 10 or count * 2 < prior:
                raise ValueError("Incomplete release guide")
            (Path(folder) / name).write_bytes(contents.encode("utf-8"))
        (Path(folder) / "releases.json").write_bytes(
            (json.dumps(releases, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        )
        for filename in ("CINEMA.md", "WATCH.md", "releases.json"):
            (Path(folder) / filename).replace(root / filename)


if __name__ == "__main__":
    update(Path(__file__).resolve().parent, datetime.now(EASTERN))
