"""Build WEPA from public directories. Standard library only, Python 3.11+."""

import csv
import html
import io
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from urllib.request import urlopen

import catalog
import modern as lineup
import recent
import sports
import wepa
import world

INFO = re.compile(r'^#EXTINF:(-?\d+)((?:[^",]|"[^"]*")*),(.*)$')
ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def parse_m3u(text, restricted=None):
    """Pair each EXTINF with its URL; a quoted attribute may contain commas."""
    if restricted is None and lineup.LINK in text:
        text = lineup.canonical(text)
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or not re.match(r"^#EXTM3U(?:\s|$)", lines[0]):
        raise ValueError("Missing M3U header")
    entries = {}
    pending = None
    for line in lines[1:]:
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            match = INFO.fullmatch(line)
            if pending is not None or not match:
                raise ValueError("Invalid or incomplete EXTINF")
            duration, fields, title = match.groups()
            pending = dict(ATTR.findall(fields))
            pending.update(duration=int(duration), title=title)
            flagged = "[geo-blocked]" in title.casefold()
        elif line.startswith("#"):
            flagged = True
        elif pending is None:
            raise ValueError("Unexpected URL without EXTINF")
        else:
            if flagged:
                if restricted is not None:
                    restricted.add(line)
            else:
                entries[line] = pending
            pending = None
    if pending is not None or not entries:
        raise ValueError("Truncated or empty playlist")
    return entries


PUBLIC_NAME = re.compile(r"(?:[a-zA-Z0-9][a-zA-Z0-9-]{0,62}\.)+[a-zA-Z]{2,24}")
SKIP_DOMAINS = (
    "localhost",
    "internal",
    "local",
    "lan",
    "home",
    "arpa",
    "test",
    "invalid",
    "tinyurl.com",
    "jmp2.uk",
    "bit.ly",
    "mjh.nz",
    "nip.io",
    "sslip.io",
)


def public_media(url):
    """Only accept plain HTTPS media paths. No credentials, query strings or options."""
    if not isinstance(url, str) or len(url) > 600:
        return False
    m = re.fullmatch(
        r"https://([A-Za-z0-9.-]+)(?::([0-9]{1,5}))?/([A-Za-z0-9._~()+%:,/-]+\.(?:mp4|m3u8))", url
    )
    if not m or not PUBLIC_NAME.fullmatch(m[1]):
        return False
    host, port, path = m[1].lower(), m[2], m[3]
    if port not in (None, "443") and (
        f"{host}:{port}" not in world.HLS_HOSTS or not path.endswith(".m3u8")
    ):
        return False
    if any(host == s or host.endswith("." + s) for s in SKIP_DOMAINS):
        return False
    if (
        "%" in path
        and not lineup.nasa_file(url)
        and (host != "archive.org" or re.search(r"%(?!20|21|27|28|29|2C|3A|26|22)", path, re.IGNORECASE))
    ):
        return False
    return not any(part in {"", ".", ".."} for part in path.split("/"))


BASES = {"official-cdn-stream", "official-broadcaster-stream", "public-sector-stream"}
THEMES = ("sports", "movies", "series")


def official(records):
    """Use the evidence-bearing station report, not the mixed community playlist."""
    for r in records:
        if (
            r["admission"] not in {"curated", "automated"}
            or r["authorization_basis"] not in BASES
            or not r["evidence_url"]
            or r["in_verified_playlist"] is not True
            or r["quarantined"] is not False
            or r["geo_restricted"] not in (False, "unknown")
            or r["protocol"] != "hls"
            or r["health"]["last_status"] != "VERIFIED_WORKING"
        ):
            continue
        yield {
            "id": r["epg_id"] or "nx." + r["id"],
            "name": r["name"],
            "country": r["country"].upper(),
            "language": ", ".join(r["language_names"]),
            "themes": r["categories"],
            "url": r["stream_url"],
            "via": "nexonic",
            "evidence": r["evidence_url"],
            "group": next((c for c in THEMES if c in r["categories"]), "country"),
        }


def station_name(row):
    return row["country"], row["name"].casefold().strip()


def feed_identity(row):
    return tuple(row.get(k) for k in ("id", "url", "country", "name", "language", "evidence"))


def station_reports(records, pins):
    """Reserve configured identities even if an upstream change invalidates a pin."""
    bases, names, urls = set(), set(), set()
    for pin in pins:
        bases.add(pin["id"].partition("@")[0])
        names.add(station_name(pin))
        urls.update((pin["url"], pin.get("origin")))
    independent, overlaps = [], {}
    for row in official(records):
        if row["id"].partition("@")[0] in bases or station_name(row) in names or row["url"] in urls:
            overlaps[feed_identity(row)] = row
        else:
            independent.append(row)
    return independent, overlaps


def live(records, directory, meta, blocked, restricted, *, overlaps=None):
    """Reviewed selections come first. Ignore unreviewed changes to an indexed feed."""
    seen, ids, names = set(), set(), set()
    stations, affiliate_calls = {}, set()
    for row in records:
        key, url = row["id"], row["url"]
        base = key.partition("@")[0]
        station = meta.get(base)
        call = row.get("local_news") if row.get("additional") and world.local_affiliate(row) else None
        if (
            base in blocked
            or key in blocked
            or url in restricted
            or row.get("origin") in restricted
            or (row.get("additional") and base in stations and not (call and stations[base]))
            or (call and call in affiliate_calls)
            or not public_media(url)
            or not url.endswith(".m3u8")
            or not row.get("evidence")
            or (row["via"] not in {"iptv", "publisher", "nexonic"} and row["via"] not in world.CREDIT)
        ):
            continue
        if row["via"] == "iptv" and (not station or directory.get(url, {}).get("tvg-id") != key):
            continue
        if station and (
            station["is_nsfw"] != "FALSE" or station["closed"] or station["country"] != row["country"]
        ):
            continue
        name = station_name(row)
        if url in seen or key in ids or name in names:
            continue
        seen.add(url)
        ids.add(key)
        # Only different, individually reviewed call signs can share a network parent.
        stations[base] = bool(call)
        if call:
            affiliate_calls.add(call)
        names.add(name)
        # Preserve report grouping and credit only for an identical, already admitted feed.
        # Local affiliates always keep their individually reviewed market metadata.
        if row.get("additional") and not call and overlaps:
            row = overlaps.get(feed_identity(row), row)
        tags = set(station["categories"].split(";")) if station else set()
        tags.add(row["group"])
        # An added local station is filed in its country, also when it shows films.
        group = (
            "country" if row.get("additional") else next((tag for tag in THEMES if tag in tags), "country")
        )
        yield dict(row, group=group, duration=-1)


def on_demand(archive, shorts, catalogue):
    """Pin selections by file, item and type; archive labels are not legal determinations."""
    for pick in archive:
        url, kind, key = pick["url"], pick["type"], pick["id"]
        evidence = "https://archive.org/details/" + key
        info = catalogue.get(url, {})
        if (
            kind not in ("movie", "series")
            or not public_media(url)
            or not url.endswith(".mp4")
            or not url.startswith(f"https://archive.org/download/{key}/")
            or info.get("x-type") != kind
            or info.get("x-tier") != "free-vod"
            or info.get("x-licence") not in ("Public Domain Mark 1.0", "CC0 1.0")
            or info.get("x-source") != evidence
            or not 0 < info.get("duration", 0) < 86400
            or pick.get("reviewed_label", info["x-licence"]) != info["x-licence"]
            or abs(pick.get("reviewed_seconds", info["duration"]) - info["duration"]) > 3
        ):
            continue
        yield dict(
            pick,
            id="ia." + key,
            evidence=evidence,
            group="episode" if kind == "series" else "film",
            duration=info["duration"],
            via="archive",
            license=info["x-licence"],
        )
    for movie in shorts:
        url = movie["url"]
        if (
            movie["license"] in ("Attribution", "Attribution - Share Alike")
            and public_media(url)
            and url.startswith("https://video.blender.org/object-storage/")
            and url.endswith(".mp4")
            and 0 < movie["seconds"] < 86400
            and movie["evidence"] == "https://video.blender.org/videos/watch/" + movie["id"]
        ):
            yield dict(
                movie, id="blender." + movie["id"], group="film", via="blender", duration=movie["seconds"]
            )


def season_rows(season, index):
    """This reviewed collection has one upstream record but one distinct file per episode."""
    if not season:
        return
    key = "SherlockHolmes1954"
    anchor = season["anchor"]
    seed = {"id": key, "url": anchor, "type": "series", "name": "Sherlock Holmes (1954)"}
    root = next(on_demand([seed], [], index), None)
    if not root:
        return
    seen = set()
    for ep in season["episodes"]:
        n, title, seconds = ep["number"], ep["title"], ep["duration"]
        if (
            not 1 <= n <= 39
            or n in seen
            or not 1450 <= seconds <= 1750
            or not re.fullmatch(r"[A-Za-z0-9 .',()!_-]{1,112}", title)
        ):
            continue
        file = quote(f"Sherlock Holmes {n:02} {title}.mp4", safe="")
        url = f"https://archive.org/download/{key}/{file}"
        if public_media(url):
            seen.add(n)
            yield dict(
                root,
                id=f"ia.{key}.s01e{n:02}",
                url=url,
                duration=seconds,
                name=f"Sherlock Holmes (1954) S01E{n:02} - {title}",
            )


ORIGIN = {
    **world.CREDIT,
    "nexonic": "Nexonic",
    "iptv": "iptv-org",
    "publisher": "Broadcaster",
    "archive": "Internet Archive",
    "twit": "TWiT.tv",
    "democracy": "Democracy Now!",
    "blender": "Blender Foundation",
    "nasa": "NASA",
    "open": "Publisher archive",
}


def clean(value):
    if len(value) > 190 or any(not c.isprintable() or c in "<>|" for c in value):
        raise ValueError("Invalid field in playlist")
    return value.strip().replace('"', "'")


def render(rows, countries, *, modern=False):
    """Return a single M3U and a matching, navigable source guide."""
    groups = defaultdict(list)
    used = set()
    for r in rows:
        link = r["url"]
        if not public_media(link) or not re.fullmatch(r"[\w.@-]+", r["id"], re.ASCII):
            raise ValueError("Invalid media URL or identifier")
        if link in used:
            continue
        used.add(link)
        cc = r.get("country", "")
        if modern:
            r = lineup.classify(r, countries)
        group = wepa.group_for(r, countries)
        if not group or (r["duration"] == -1 and cc not in countries):
            raise ValueError("Missing country or group")
        groups[clean(lineup.label(r, group) if modern else group)].append(r)

    m3u = ["#EXTM3U"]
    live_origins = [r["country"] for r in chain.from_iterable(groups.values()) if r["duration"] == -1]
    sports_count = sum(
        len(items) for name, items in groups.items() if name.removeprefix(lineup.PREFIX) in sports.ORDER
    )
    guide = [
        "# WEPA · Channel guide",
        "",
        (
            f"**Live channels:** {len(live_origins)} · **Countries and territories:** {len(set(live_origins))} · "
            f"**Sports:** {sports_count} · **On demand:** {len(used) - len(live_origins)}"
        ),
        "",
        (
            "[New releases](WATCH.md) · [More films](CINEMA.md) · "
            "[Pick a team](TEAMS.md) · [Game board](GAMES.md) · [Setup and sources](README.md) · "
            "[Open the M3U](https://raw.githubusercontent.com/pimentelaj/canal-mix/main/tv.m3u)"
        ),
        "",
        (
            "Select a title to open its source. Live groups follow a broadcast schedule. "
            "On-demand runtimes are in minutes:seconds. Availability varies by region and time."
        ),
        "",
    ]
    if modern:
        guide += [
            (
                "Movies: original releases from 2000 onward. TV episodes and scheduled channels are separate. "
                "In the full M3U each sports station has a country shortcut and a Sports listing. "
                "The guide counts each station once. [Browse teams](TEAMS.md)"
            ),
            "",
        ]
    if any(t["via"] == "doubo" for g in groups.values() for t in g):
        guide += [world.ATTRIBUTION, ""]
    for group in sorted(groups, key=wepa.group_order):
        items = groups[group]
        guide += [
            f"## {group} ({len(items)})",
            "",
            "| Title | Origin / runtime | Source |",
            "|---|---|---|",
        ]
        for r in wepa.ordered(group, items, countries):
            key, title, seconds = r["id"], clean(r["name"]), r["duration"]
            if r.get("shelf") == "silent":
                title += " [Silent - no audio]"
            cc, lang = r.get("country", ""), clean(r.get("language", ""))
            attrs = {
                "tvg-id": key,
                "tvg-name": title,
                "tvg-country": cc,
                "tvg-language": lang,
                "group-title": group,
            }
            attrs.update(catalog.attributes(r))
            if r.get("limited"):
                attrs["x-schedule"] = "part-time"
            if r["via"] == "doubo":
                attrs["x-credit"] = (
                    "Doubo Public Channel Directory https://github.com/streamline-iptv/iptv-playlists "
                    "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ adapted"
                )
            if seconds > 0:
                attrs["tvg-type"] = "movie" if r["group"] == "film" else "series"
            tags = " ".join(f'{k}="{clean(v)}"' for k, v in attrs.items() if v)
            m3u += [f"#EXTINF:{seconds} {tags},{title}", r["url"]]
            site = r["evidence"]
            if not re.fullmatch(r"https?://[a-zA-Z0-9.-]+(?::\d{2,5})?[/A-Za-z0-9%._~:+&=?#,-]*", site):
                raise ValueError("Malformed evidence URL")
            note = f"{seconds // 60}:{seconds % 60:02d}" if seconds > 0 else countries[cc]
            source = ORIGIN[r["via"]]
            if r.get("license"):
                source += " · " + r["license"]
            if r["via"] == "open":
                source = (
                    html.escape(r["credit"])
                    + " · ["
                    + html.escape(r["license"])
                    + "]("
                    + r["license_url"]
                    + ")"
                )
                if r["rights"] not in {r["license_url"], site}:
                    label = (
                        "Archived notice"
                        if r["rights"].startswith("https://web.archive.org/")
                        else "Release notes"
                    )
                    source += f" · [{label}]({r['rights']})"
            escaped = html.escape(title, quote=False).replace("[", "&#91;").replace("]", "&#93;")
            guide.append(f"| [{escaped}]({site}) | {clean(note)} | {source} |")
        guide.append("")
    text = "\n".join(m3u) + "\n"
    return (lineup.dual(text) if modern else text), "\n".join(guide)


def quality_gate(text, previous, floors, *, modern=False, phone=False):
    """Reject a partial refresh, even if it was an HTTP 200 with a valid heading."""
    aliases = text.count(lineup.LINK)
    text = lineup.canonical(text)
    if previous:
        previous = lineup.canonical(previous)
    entries = parse_m3u(text)
    if len(entries) != text.count("#EXTINF:"):
        raise ValueError("Duplicate or flagged media")
    counts = Counter()
    ids, countries, news_areas = set(), set(), set()
    for link, fields in entries.items():
        key = fields.get("tvg-id")
        if not public_media(link) or not key or key in ids or not fields.get("group-title"):
            raise ValueError("Missing metadata, duplicate ID or unsafe URL")
        ids.add(key)
        counts[fields["group-title"]] += 1
        if fields["duration"] == -1 and link.endswith(".m3u8"):
            section = fields["group-title"]
            if section.removeprefix(lineup.PREFIX) in sports.ORDER:
                counts["sports"] += 1
            if modern:
                home = fields.get("x-home")
                genre = fields.get("tvg-genre")
                if not genre or not fields.get("tvg-country"):
                    raise ValueError("Missing live category")
                if genre == "Sports":
                    if (
                        not home
                        or not section.startswith(lineup.PREFIX)
                        or section.removeprefix(lineup.PREFIX) not in sports.ORDER
                    ):
                        raise ValueError("Unlinked sports feed")
                elif not section.startswith("05.") and (
                    not home or section not in (home, home + " · " + genre)
                ):
                    raise ValueError("Country group mismatch")
                if home and home != section:
                    counts[home] += 1
            if fields["tvg-country"] == "US" and fields.get("tvg-genre") == "Local news":
                counts["us_local_news"] += 1
                if fields.get("x-region"):
                    news_areas.add(fields["x-region"])
            countries.add(fields["tvg-country"])
            counts["live"] += 1
        elif fields["duration"] > 0 and link.endswith(".mp4"):
            counts["on_demand"] += 1
            group = fields["group-title"]
            fmt = fields.get("x-format")
            if modern:
                if fields.get("tvg-type") == "movie" and not lineup.valid_year(
                    fields.get("x-year"), datetime.now(recent.EASTERN).date()
                ):
                    raise ValueError("Only movies from 2000 onward are allowed")
                if fields.get("tvg-type") == "movie":
                    expected = "feature" if fields["duration"] >= 2400 else "short"
                    if fmt != expected or not fields["title"].endswith(" (" + fields["x-year"] + ")"):
                        raise ValueError("Movie year or runtime class does not match the edition")
                if not group.startswith(("Movies · ", "TV Shows · ")):
                    raise ValueError("Unknown video shelf")
            if group.startswith(("Movies · ", "TV Shows · ")):
                film = group.startswith("Movies · ")
                if (
                    not fields.get("tvg-genre")
                    or fields.get("tvg-type") != ("movie" if film else "series")
                    or fmt not in (("feature", "short", "silent") if film else ("episode", "program"))
                ):
                    raise ValueError("Inconsistent on-demand category")
                counts[
                    {
                        "feature": "features",
                        "short": "short_films",
                        "silent": "silent_films",
                        "episode": "classic_shows",
                        "program": "public_programs",
                    }[fmt]
                ] += 1
            elif group in wepa.FEATURES.values() or group == wepa.OTHER_FEATURES:
                counts["features"] += 1
            elif group.startswith("07."):
                counts["classic_shows"] += 1
        else:
            raise ValueError("Inconsistent media type")
    if modern and aliases != (0 if phone else counts["sports"]):
        raise ValueError("Missing or unexpected sports shortcuts")
    counts.update({"countries": len(countries), "total": len(entries), "us_news_areas": len(news_areas)})
    for field, minimum in floors.items():
        if counts[field] < minimum:
            raise ValueError(f"{field}: {counts[field]} below required {minimum}")
    previous_size = (
        (lineup.comparison_size(previous) if modern else previous.count("#EXTINF:")) if previous else 0
    )
    if len(entries) * 100 < previous_size * 85:
        raise ValueError("Refusing to remove over 15% of the previous playlist")
    if previous and counts["live"] * 100 < previous.count("#EXTINF:-1 ") * 85:
        raise ValueError("Refusing to remove over 15% of live stations")
    return counts


def table(text, key, required):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not {key, *required}.issubset(reader.fieldnames or []):
        raise ValueError(f"Invalid directory header: expected {key}")
    rows = {}
    for row in reader:
        if not row[key] or None in row or any(row[c] is None for c in required):
            raise ValueError("Malformed directory row")
        rows[row[key]] = row
    return rows


def assemble(inputs, config, picks, library, previous, now):
    report = json.loads(inputs["nexonic"])
    age = now - datetime.fromisoformat(report["reference_time"])
    if not -timedelta(hours=1) <= age <= timedelta(hours=72):
        raise ValueError("Channel report timestamp is stale or in the future")
    restricted = set()
    data = {
        "countries": table(inputs["countries"], "code", ["name"]),
        "channels": table(inputs["channels"], "id", ["categories", "closed", "country", "is_nsfw"]),
        "blocked": table(inputs["blocked"], "channel", ["reason"]),
        "iptv": parse_m3u(inputs["iptv"], restricted),
        "nexonic": report["channels"],
        "movies": parse_m3u(inputs["movies"]),
        "series": parse_m3u(inputs["series"]),
    }
    if config.get("world"):
        for key in ("verified", "doubo"):
            data[key] = parse_m3u(inputs[key], restricted)
    for key, rows in data.items():
        if len(rows) < config["input_minimum"][key]:
            raise ValueError(f"Incomplete input: {key}")
    countries = {code: v["name"] for code, v in data["countries"].items()}
    blocked = set(data["blocked"]).union(config["exclude_ids"])
    picks = tuple(picks)
    pins = tuple(library["stations"]) if config.get("world") else ()
    more = ()
    if pins:
        more = world.additions(pins, data["iptv"], data["verified"], data["doubo"], data["channels"])
    reports, overlaps = station_reports(data["nexonic"], chain(picks, pins))
    candidates = chain(picks, more, reports)
    live_rows = live(candidates, data["iptv"], data["channels"], blocked, restricted, overlaps=overlaps)
    library_rows = on_demand(library["archive"], library["shorts"], data["movies"] | data["series"])
    added_episodes = season_rows(library.get("holmes"), data["series"])
    new_episodes = recent.current(library.get("recent", []), now)
    rows = chain(live_rows, library_rows, added_episodes, new_episodes)
    if config.get("organized"):
        metadata = library["catalog"]
        if not metadata.get("genres") or not metadata.get("episodes"):
            raise ValueError("Incomplete genre or series metadata")
        rows = catalog.annotate(
            chain(rows, catalog.science(metadata.get("science", []), now)), data["channels"], metadata
        )
    modern = config.get("modern", False)
    if modern:
        today = now.astimezone(recent.EASTERN).date()
        rows = lineup.selected(chain(rows, lineup.films(library["films"], today)), today)
    text, guide = render(rows, countries, modern=modern)
    return text, guide, quality_gate(text, previous, config["minimum"], modern=modern)


NX = "https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/"
DB = "https://raw.githubusercontent.com/iptv-org/database/master/data/"
SOURCES = {
    "iptv": "https://iptv-org.github.io/iptv/index.m3u",
    "channels": DB + "channels.csv",
    "countries": DB + "countries.csv",
    "blocked": DB + "blocklist.csv",
    "nexonic": NX + "reports/channels.json",
    "movies": NX + "playlists/vod/movies.m3u",
    "series": NX + "playlists/vod/series.m3u",
    "doubo": "https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/dist/index.m3u",
    "verified": NX + "playlists/verified.m3u",
}
LIMIT = 16 * 1024 * 1024


def download(url):
    if url not in SOURCES.values():
        raise ValueError("Unexpected directory URL")
    with urlopen(url, timeout=35) as response:
        if response.status != 200 or response.url != url:
            raise ValueError("Unexpected upstream response")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Oversized directory")
        length = response.headers.get("Content-Length")
        if length is not None and len(data) != int(length):
            raise ValueError("Directory Content-Length mismatch")
        return data.decode("utf-8-sig")


def refresh(root, fetch=download):
    """Fetch and validate everything before replacing either local output."""

    def settings(name):
        return json.loads((root / (name + ".json")).read_text(encoding="utf-8-sig"))

    output = root / "tv.m3u"
    previous = output.read_text(encoding="utf-8") if output.exists() else None
    with ThreadPoolExecutor(max_workers=3) as pool:
        data = dict(zip(SOURCES, pool.map(fetch, SOURCES.values())))
    library = settings("library")
    config = settings("config")
    if config.get("organized"):
        library["catalog"] = settings("catalog")
    if config.get("world"):
        library["stations"] = settings("stations")
    if config.get("modern"):
        library["films"] = settings("films")
    if (root / "recent.json").exists():
        library["recent"] = settings("recent")
    playlist, guide, counts = assemble(
        data,
        config,
        settings("picks"),
        library,
        previous,
        datetime.now(timezone.utc),
    )
    files = {"GUIDE.md": guide, "tv.m3u": playlist}
    if config.get("organized"):
        phone = catalog.phone(playlist)
        quality_gate(phone, previous, config["minimum"], modern=config.get("modern", False), phone=True)
        if list(parse_m3u(phone)) != list(parse_m3u(playlist)):
            raise ValueError("Phone playlist migration lost sources")
        files["phone.m3u"] = phone
    if config.get("world"):
        stations = table(
            data["channels"], "id", ["name", "website", "country", "categories", "closed", "is_nsfw"]
        )
        blocked = set(table(data["blocked"], "channel", ["reason"])) | set(config["exclude_ids"])
        live_ids = {r["tvg-id"] for r in parse_m3u(playlist).values() if r["duration"] == -1}
        directory = world.websites(stations, table(data["countries"], "code", ["name"]), blocked, live_ids)
        if len(directory) < config.get("web_minimum", 0):
            raise ValueError("Incomplete broadcaster directory")
        files["websites.json"] = json.dumps(directory, ensure_ascii=False, separators=(",", ":")) + "\n"
    with TemporaryDirectory(dir=root) as staging:
        temp = Path(staging)
        for name, text in files.items():
            (temp / name).write_bytes(text.encode("utf-8"))
        for name in files:
            (temp / name).replace(root / name)
    return counts


if __name__ == "__main__":
    stats = refresh(Path(__file__).resolve().parent)
    keys = (
        "total",
        "live",
        "countries",
        "sports",
        "on_demand",
        "features",
        "classic_shows",
        *wepa.FIRST,
        "short_films",
        "public_programs",
        "us_local_news",
    )
    print(json.dumps({k: stats[k] for k in keys}))
