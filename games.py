"""Rolling U.S. TV listings. Game pages are links, never pretend media streams."""

import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")


def label(text):
    """Treat names as plain text in a public Markdown table."""
    text = " ".join(text.split())
    return html.escape(re.sub(r"[\[\]|\\`<>*]", " ", text), quote=False).strip()


def matchup(event, day):
    stamp = datetime.fromisoformat(event["date"])
    if stamp.tzinfo is None:
        raise ValueError("Event has no timezone")
    when = stamp.astimezone(EASTERN)
    if when.date() != day:
        return None
    game = event["competitions"][0]
    sides = {s["homeAway"]: label(s["team"]["displayName"]) for s in game["competitors"]}
    name = f"{sides['away']} at {sides['home']}"
    for link in event.get("links", []):
        url = link.get("href", "")
        match = re.fullmatch(
            r"https://www\.espn\.com/[a-z0-9-]+/(?:game|match)/_/gameId/(\d+)(?:/[\w-]+)?", url
        )
        if match and match[1] == event["id"] and "summary" in link.get("rel", []):
            name = f"[{name}]({url})"
            break
    media = []
    for feed in game.get("geoBroadcasts", []):
        kind = feed.get("type", {}).get("shortName", "").lower()
        if feed.get("region") == "us" and kind in {"tv", "streaming"}:
            title = label(feed.get("media", {}).get("shortName", ""))
            if title:
                media.append("NFL Network" if title == "NFL Net" else title)
    network = ", ".join(dict.fromkeys(media)) or "Check listings"
    time = when.strftime("%I:%M %p").lstrip("0") if game.get("timeValid", True) else "TBD"
    state = game.get("status", {}).get("type", {}).get("name", "")
    if state in {"STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_CANCELLED", "STATUS_SUSPENDED"}:
        time = state.removeprefix("STATUS_").title()
        network = "Check listings"
    return f"| {time} | {name} | {network} |"


LEAGUES = {
    "NFL": "football/nfl",
    "NBA": "basketball/nba",
    "WNBA": "basketball/wnba",
    "MLB": "baseball/mlb",
    "NHL": "hockey/nhl",
    "MLS": "soccer/usa.1",
    "Premier League": "soccer/eng.1",
    "LaLiga": "soccer/esp.1",
    "Liga MX": "soccer/mex.1",
    "Colombia": "soccer/col.1",
    "Serie A": "soccer/ita.1",
    "Championship": "soccer/eng.2",
    "Chile": "soccer/chi.1",
    "Ecuador": "soccer/ecu.1",
    "NWSL": "soccer/usa.nwsl",
    "Bundesliga": "soccer/ger.1",
    "Ligue 1": "soccer/fra.1",
    "Argentina": "soccer/arg.1",
    "Brazil": "soccer/bra.1",
    "Portugal": "soccer/por.1",
}


def board(first, schedule):
    """Generate a dated snapshot. Only link event pages, not unverified game feeds."""
    days = [first + timedelta(days=i) for i in range(3)]
    lines = [
        "# WEPA · Game board",
        "",
        f"**{first} to {days[-1]} · Eastern time** · [Find your team](TEAMS.md) · [Lit channels](GUIDE.md)",
        "",
        (
            "Select a matchup for game details or a league for team schedules. These are U.S. TV and "
            "streaming listings, not direct streams. A subscription or local access may be required. "
            "NFL Network is not the free NFL Channel. Times and TV assignments can change."
        ),
        "",
        " · ".join(f"[{lg}](TEAMS.md#{lg.lower().replace(' ', '-')})" for lg in LEAGUES),
        "",
        (
            "[All sports on TV](https://www.espn.com/where-to-watch) · "
            "[NFL viewing options](https://www.nfl.com/ways-to-watch/team-schedule) · "
            "[PGA Tour](https://www.espn.com/where-to-watch/leagues/pga)"
        ),
        "",
    ]
    shown = set()
    for day in days:
        lines += [f"## {day:%A, %B %d}", ""]
        before = len(shown)
        for league in LEAGUES:
            entries = []
            for event in sorted(schedule(league, day), key=lambda ev: ev["date"]):
                key = (league, event["id"])
                row = matchup(event, day)
                if row and key not in shown:
                    entries.append(row)
                    shown.add(key)
            if entries:
                slug = league.lower().replace(" ", "-")
                lines += [
                    f"### [{league}](TEAMS.md#{slug})",
                    "",
                    "| ET | Game details | Listed networks |",
                    "|---|---|---|",
                    *entries,
                    "",
                ]
        if len(shown) == before:
            lines += ["No games listed for these leagues on this date.", ""]
    if not shown:
        raise ValueError("Empty game board; preserving the prior snapshot")
    lines += [
        "---",
        "",
        (
            "Source: [ESPN schedules and TV listings](https://www.espn.com/where-to-watch). "
            "This is a daily schedule, not a live score feed. [More leagues and team links](TEAMS.md)."
        ),
    ]
    return "\n".join(lines) + "\n"


def fetch(url):
    with urlopen(url, timeout=14) as response:
        if response.status != 200 or response.url != url:
            raise ValueError("Unexpected schedule response")
        limit = 4 * 1024 * 1024
        body = response.read(limit + 1)
        length = response.headers.get("Content-Length")
        if len(body) > limit or (length is not None and len(body) != int(length)):
            raise ValueError("Incomplete or oversized schedule")
        return body


def calendar(first, data):
    """Three days of static listings only. Never export a stale live state or stream URL."""
    listings = {value: [] for value in LEAGUES.values()}
    seen = set()
    for (league, day), events in data.items():
        for event in events:
            instant = datetime.fromisoformat(event["date"])
            if instant.tzinfo is None or instant.astimezone(EASTERN).date() != day:
                continue
            match = event["competitions"][0]
            key = (league, event["id"])
            if key in seen:
                continue
            teams = {side["homeAway"]: str(side["team"].get("id", "")) for side in match["competitors"]}
            if not all(teams.get(side, "").isdigit() for side in ("home", "away")):
                continue
            if not str(event["id"]).isdigit() or teams["home"] == teams["away"]:
                continue
            state = match.get("status", {}).get("type", {}).get("name", "")
            if state in {"STATUS_CANCELED", "STATUS_CANCELLED", "STATUS_POSTPONED", "STATUS_SUSPENDED"}:
                continue
            seen.add(key)
            media = [
                label(b.get("media", {}).get("shortName", ""))
                for b in match.get("geoBroadcasts", [])
                if b.get("region") == "us"
                and b.get("type", {}).get("shortName", "").lower() in {"streaming", "tv"}
            ]
            listings[LEAGUES[league]].append(
                {
                    "id": str(event["id"]),
                    "start": event["date"],
                    "timed": bool(match.get("timeValid", True)),
                    **teams,
                    "nets": list(dict.fromkeys(net for net in media if net)),
                }
            )
    if not any(listings.values()):
        raise ValueError("No team identities, keeping the previous calendar")
    return (
        json.dumps(
            {
                "first": first.strftime("%Y%m%d"),
                "last": (first + timedelta(days=2)).strftime("%Y%m%d"),
                "games": listings,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )


def update(path, first, read=fetch):
    def load(pair):
        name, date = pair
        sport = LEAGUES[name]
        url = f"https://site.api.espn.com/apis/site/v2/sports/{sport}/scoreboard?dates={date:%Y%m%d}&limit=100"
        feed = json.loads(read(url))
        events = feed["events"]
        if (
            not isinstance(events, list)
            or len(events) >= 100
            or feed["leagues"][0]["slug"] != sport.split("/")[-1]
        ):
            raise ValueError("Incomplete or mismatched league data")
        return pair, events

    pairs = [(league, first + timedelta(days=i)) for i in range(3) for league in LEAGUES]
    with ThreadPoolExecutor(max_workers=3) as pool:
        data = dict(pool.map(load, pairs))
    rendered = board(first, lambda league, day: data[(league, day)])
    dated = calendar(first, data)
    with TemporaryDirectory(dir=path.parent) as root:
        temp = Path(root) / "GAMES.md"
        snapshot = Path(root) / "fixtures.json"
        temp.write_bytes(rendered.encode("utf-8"))
        snapshot.write_bytes(dated.encode("utf-8"))
        snapshot.replace(path.with_name("fixtures.json"))
        temp.replace(path)


if __name__ == "__main__":
    update(Path(__file__).with_name("GAMES.md").resolve(), datetime.now(EASTERN).date())
