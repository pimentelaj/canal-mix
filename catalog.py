"""One play URL per title. Build media metadata without treating store pages as streams."""

import re
from datetime import date
from zoneinfo import ZoneInfo

import recent
import sports

MOVIE_GENRES = frozenset(
    (
        "Action & adventure",
        "Animation",
        "Comedy",
        "Crime & mystery",
        "Documentary",
        "Drama",
        "Family",
        "Fantasy",
        "Film noir",
        "Horror",
        "Music & musicals",
        "Romance",
        "Science fiction",
        "Thriller",
        "War & history",
        "Western",
        "Other films",
    )
)
CLASSICS = {
    "Sherlock Holmes (1954)": "Crime & mystery",
    "The Adventures of Ellery Queen": "Crime & mystery",
    "Dragnet": "Crime & mystery",
    "Bonanza": "Western",
    "The Beverly Hillbillies": "Comedy",
    "Ozzie & Harriet": "Comedy",
}
PROGRAMS = ("News", "Science & nature", "Technology")
TOPICS = (
    "Local news",
    "National news",
    "Other news",
    "News",
    "Weather",
    "Business",
    "Sports",
    "General",
    "Movies & series",
    "Entertainment",
    "Kids & family",
    "Music",
    "Science & nature",
    "Lifestyle & travel",
    "Culture",
    "Education",
    "Community",
    "Government",
    "Faith",
    "Other",
)
NEWS_US = {
    "CBSNews247.us",
    "ABCNewsLive.us",
    "NBCNewsNOW.us",
    "Newsmax2.us",
    "NewsmaxTV.us",
    "NewsmaxSpanish.us",
    "RealAmericasVoice.us",
    "OANPlus.us",
    "AmericasVoice.us",
    "TopStoriesbyNewsy.us",
    "ScrippsNews.us",
    "LiveNOWfromFOX.us",
}
# Legacy IDs identify the newsroom directly; new affiliate entries carry their own state.
LOCAL_MARKETS = {
    "CBSNewsBayArea.us": "California",
    "CBSNewsBoston.us": "Massachusetts",
    "CBSNewsChicago.us": "Illinois",
    "CBSNewsColorado.us": "Colorado",
    "CBSNewsDetroit.us": "Michigan",
    "CBSNewsDFW.us": "Texas",
    "CBSNewsLosAngeles.us": "California",
    "CBSNewsMinnesota.us": "Minnesota",
    "CBSNewsNewYork.us": "New York",
    "CBSNewsPhilly.us": "Pennsylvania",
    "CBSNewsPittsburgh.us": "Pennsylvania",
    "BNNNewsInformation.us": "Massachusetts",
    "CBSNewsMiami.us": "Florida",
    "CBSNewsBaltimore.us": "Maryland",
    "CBSNewsSacramento.us": "California",
}
MAPPING = (
    ("Weather", {"weather"}),
    ("Business", {"business"}),
    ("Kids & family", {"family", "kids", "animation"}),
    ("Music", {"music"}),
    ("Government", {"legislative"}),
    ("Faith", {"religious"}),
    ("Science & nature", {"science", "documentary"}),
    ("Education", {"education"}),
    ("Culture", {"culture"}),
    ("Lifestyle & travel", {"outdoor", "lifestyle", "travel", "cooking", "auto", "relax"}),
    ("Entertainment", {"entertainment", "comedy", "classic", "interactive"}),
    ("Community", {"public"}),
    ("General", {"general"}),
)


def topic(row, directory):
    key = row["id"].partition("@")[0]
    station = directory.get(key, {})
    tags = set(station.get("categories", "").split(";")) | {row["group"]}
    tags.update(row.get("themes", ()))
    if key in {"TVSenado.cl", "SFGovTV2.us"}:
        return "Government"
    if row["country"] == "US" and (row.get("local_news") or key in LOCAL_MARKETS):
        return "Local news"
    if "sports" in tags or key in sports.SPORT or key in {"VSiN.us", "WomensSportsNetwork.us"}:
        return "Sports"
    if tags.intersection({"movies", "series"}):
        return "Movies & series"
    if "weather" in tags:
        return "Weather"
    if "business" in tags:
        return "Business"
    if "news" in tags:
        if row["country"] == "US":
            if key in NEWS_US:
                return "National news"
            if key.startswith(("CBSNews", "NBCNewsLocal", "ABCNewsLocal")) or re.match(
                r"^(?:K|W)[A-Z]{3}(?:\b|\d)", row["name"]
            ):
                return "Local news"
            return "Other news"
        return "News"
    if row["country"] == "US" and (
        row["name"].endswith("Public Access")
        or re.search(
            r"\b(?:Community|Public Access|City TV|CityTV|Public Channel)\b", row["name"], re.IGNORECASE
        )
    ):
        return "Community"
    return next((label for label, keys in MAPPING if keys & tags), "General")


def classic(row, meta):
    show = meta["show"]
    season = meta["season"]
    number = meta["number"]
    stamp = meta["date"]
    if (
        show not in CLASSICS
        or not row["name"].startswith((show + " ", show + ":"))
        or not all(type(x) is int and 1 <= x <= 999 for x in [season, number])
        or date.fromisoformat(stamp).isoformat() != stamp
        or not re.fullmatch(r"https://www\.tvmaze\.com/episodes/\d+/[\w-]+", meta["page"], re.ASCII)
    ):
        raise ValueError("Bad series metadata: " + row["id"])
    title = row["name"][len(show) :].lstrip(" :-")
    tagged = re.match(r"^S(\d+)E(\d+) - ", title)
    if tagged:
        if [season, number] != [int(x) for x in tagged.groups()]:
            raise ValueError("Conflicting episode numbers: " + row["id"])
        title = title[tagged.end() :]
    title = re.sub(r" \(\d{4}\)$", "", title)
    return dict(
        row,
        name=f"{show} S{season:02}E{number:02} - {title}",
        show=show,
        genre=CLASSICS[show],
        season=str(season),
        number=str(number),
        date=stamp,
        format="episode",
        episode_source=meta["page"],
    )


def annotate(rows, directory, data):
    """Production metadata: no guesses from an upload date, network, or filename alone."""
    for row in rows:
        key = row["id"]
        if row["duration"] == -1:
            area = row.get("region") or LOCAL_MARKETS.get(key.partition("@")[0], "")
            yield dict(row, genre=topic(row, directory), region=area)
        elif key == "ia.TheBat1960" and row["via"] == "archive":
            # The source directory calls this a movie. The recording is the 1960 TV premiere.
            show = "The Dow Hour of Great Mysteries"
            if row["url"] != "https://archive.org/download/TheBat1960/TheBat1960.mp4":
                raise ValueError("Unexpected edition of The Bat")
            yield dict(
                row,
                group="episode",
                show=show,
                genre="Crime & mystery",
                format="episode",
                name=f"{show} S01E01 - The Bat",
                date="1960-03-31",
                season="1",
                number="1",
            )
        elif row["group"] == "film":
            genre = data.get("genres", {}).get(key, row.get("genre", "Other films"))
            fmt = {"film": "feature", "short": "short", "silent": "silent"}.get(row.get("shelf", "film"))
            if genre not in MOVIE_GENRES or not fmt:
                raise ValueError("Bad film metadata: " + key)
            datepart = re.search(r"\((\d{4})\)$", row["name"])
            year = data.get("years", {}).get(key, datepart[1] if datepart else row.get("date", "")[:4])
            if year and not re.fullmatch(r"(?:18|19|20)\d{2}", str(year)):
                raise ValueError("Bad film date: " + key)
            yield dict(row, genre=genre, format=fmt, year=str(year or ""))
        elif row["via"] == "democracy":
            yield dict(row, genre="News", show="Democracy Now!", format="program")
        elif row["via"] == "twit":
            yield dict(row, genre="Technology", show=recent.SHOWS[row["feed"]][0], format="program")
        elif row["via"] == "nasa":
            yield row
        elif row["group"] == "episode":
            entry = data.get("episodes", {}).get(key)
            if not entry:
                raise ValueError("Unreviewed episode: " + key)
            yield classic(row, entry)
        else:
            raise ValueError("Unexpected program type")


def attributes(row):
    extra = {}
    for src, dest in [
        ("genre", "tvg-genre"),
        ("home", "x-home"),
        ("region", "x-region"),
        ("year", "x-year"),
        ("format", "x-format"),
        ("show", "x-show"),
        ("season", "x-season"),
        ("number", "x-episode"),
        ("date", "x-date"),
    ]:
        if row.get(src):
            extra[dest] = str(row[src])
    if row.get("episode_source"):
        extra["x-credit"] = "TVmaze · CC BY-SA 4.0 · adapted episode data · " + row["episode_source"]
    if row["via"] == "open":
        extra["x-credit"] = row["credit"] + " · " + row["license"]
        extra["x-rights"] = row["rights"]
        extra["x-license"] = row["license_url"]
        extra["x-origin"] = row["evidence"]
    if row["via"] == "nasa":
        extra["x-credit"] = row["license"]
    if row["via"] == "blender":
        extra["x-credit"] = (
            "Blender Foundation · " + row.get("license", "Attribution") + " · " + row["evidence"]
        )
    return extra


def phone(text):
    """Flat player fallback: one country and one play URL, with a visible subject in both display fields."""
    from modern import canonical

    lines = canonical(text).splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("#EXTINF:-1 "):
            continue
        tags = dict(re.findall(r'([\w-]+)="([^"\r\n]+)"', line))
        category = tags.get("tvg-genre")
        group = tags["group-title"]
        if not category or group in sports.ORDER or group.startswith(("05.", "Sports · ")):
            continue
        if category not in TOPICS:
            raise ValueError("Unknown channel category")
        name = tags["tvg-name"]
        if not line.endswith("," + name):
            raise ValueError("Title mismatch")
        if tags.get("x-home"):
            line = line.replace(f'group-title="{group}"', f'group-title="{tags["x-home"]}"', 1)
        shown = category + " · " + name
        lines[i] = line[: -len(name)].replace(f'tvg-name="{name}"', f'tvg-name="{shown}"', 1) + shown
    return "\n".join(lines) + "\n"


# Whole, unmodified NASA visualizations whose source pages explicitly allow sharing.
EARTH = {
    "14692": (
        "2024-09-30",
        "Why Is NASA Tracking Seaweed From Space?",
        234,
        "a014600/a014692/14692_Sargassum_Final.mp4",
        "why-is-nasa-tracking-seaweed-from-space-101",
    ),
    "15057": (
        "2026-06-23",
        "Earth Data User: ROFFS Fishing",
        135,
        "a015000/a015057/DataUsers_ROFFS.mp4",
        "earth-data-user-roffs-fishing",
    ),
}
JPL = re.compile(
    r"JPL-(20\d{6})-WHATSUf-0001-Whats_Up_(January|February|March|April|May|June|July|August|September|October|November|December)_(20\d{2})"
)


def science(rows, now):
    """Build direct media and source URLs only from approved, checked asset IDs."""
    seen = set()
    today = now.astimezone(ZoneInfo("America/New_York")).date()
    for pin in rows:
        asset = pin["asset"]
        day = pin["date"]
        n = pin["seconds"]
        stamp = date.fromisoformat(day)
        if day != stamp.isoformat() or asset in seen or type(n) is not int or not 60 <= n <= 900:
            raise ValueError("Invalid science entry")
        seen.add(asset)
        core = {"via": "nasa", "duration": n, "language": "English", "date": day, "id": "nasa." + asset}
        if asset in EARTH:
            when, title, duration, path, slug = EARTH[asset]
            if when != day or n != duration:
                raise ValueError("Unapproved science film")
            row = dict(
                core,
                group="film",
                shelf="short",
                genre="Documentary",
                name=f"{title} ({stamp.year})",
                url="https://assets.science.nasa.gov/content/dam/science/cds/svs/a010000/" + path,
                evidence=f"https://science.nasa.gov/svs/{slug}/",
                license="NASA · share intact",
            )
        else:
            match = JPL.fullmatch(asset)
            if not match or date.fromisoformat(match[1]) != stamp:
                raise ValueError("Invalid JPL asset identity")
            show = "What's Up: Skywatching Tips from NASA"
            row = dict(
                core,
                group="episode",
                show=show,
                format="program",
                genre="Science & nature",
                name=f"{show} - {match[2]} {match[3]}",
                url=f"https://images-assets.nasa.gov/video/{asset}/{asset}~medium.mp4",
                evidence=f"https://images.nasa.gov/details/{asset}",
                license="Courtesy NASA/JPL-Caltech · unmodified",
            )
        if stamp <= today:
            yield row
