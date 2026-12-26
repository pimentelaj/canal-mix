"""Import public, unmodified noncommercial video feeds. Never import a subscriber URL."""

import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
WINDOW = 42
SHOWS = {
    "twit": ("This Week in Tech", "this-week-in-tech"),
    "mbw": ("MacBreak Weekly", "macbreak-weekly"),
    "twig": ("Intelligent Machines", "intelligent-machines"),
    "hoai": ("Hands-On AI", "hands-on-ai"),
    "howin": ("Hands-On Windows", "hands-on-windows"),
    "tnw": ("Tech News Weekly", "tech-news-weekly"),
    "uls": ("Untitled Linux Show", "untitled-linux-show"),
    "ww": ("Windows Weekly", "windows-weekly"),
}
FEEDS = {code: f"https://feeds.twit.tv/{code}_video_hd.xml" for code in SHOWS}
FEEDS["dn"] = "https://www.democracynow.org/podcast-video.xml"
LICENSE = "https://creativecommons.org/licenses/by-nc-nd/4.0/"


def episode(code, link, media, published, seconds, title):
    if code == "dn":
        dt = datetime.fromisoformat(published).date()
        expected = (
            "https://dts.podtrac.com/redirect.mp4/democracynow.cachefly.net/democracynow/video-podcast/"
        )
        if (
            link != f"https://www.democracynow.org/shows/{dt.year}/{dt.month}/{dt.day}"
            or media != expected + f"dn{dt:%Y-%m%d}.mp4"
        ):
            return None
        return {
            "id": f"dn.{published}",
            "name": f"Democracy Now! - {published}",
            "url": media,
            "evidence": link,
            "duration": seconds,
            "group": "episode",
            "via": "democracy",
            "language": "English",
            "date": published,
            "license": "CC BY-NC-ND 3.0 US",
            "feed": code,
        }
    show, slug = SHOWS[code]
    prefix = f"https://twit.tv/shows/{slug}/episodes/"
    if not link.startswith(prefix):
        return None
    num = link.removeprefix(prefix)
    if not re.fullmatch(r"[1-9]\d{0,5}", num):
        return None
    filename = f"{code}{int(num):04d}"
    path = f"cdn.twit.tv/video/{code}/{filename}/{filename}_h264m_1920x1080.mp4"
    if media not in {f"https://pscrb.fm/rss/p/mgln.ai/e/294/{hop}{path}" for hop in ("", "clrtpod.com/m/")}:
        return None
    title = re.sub(r"^\S+ \d+:\s*", "", " ".join(title.split()))
    title = re.sub(r"[<>|\[\]`*\\]", " ", title).strip()
    if not title or not title.isprintable():
        return None
    return {
        "id": f"twit.{code}.{num}",
        "name": f"{show} #{num} - {title[:125]} ({published})",
        "url": media,
        "evidence": link,
        "duration": seconds,
        "group": "episode",
        "via": "twit",
        "language": "English",
        "date": published,
        "license": "CC BY-NC-ND 4.0",
        "feed": code,
    }


def feed_rows(code, xml, now):
    return parse(code, xml, now, require_match=True)


def parse(code, xml, now, *, require_match=False):
    if "<!doctype" in xml.lower() or "<!entity" in xml.lower():
        raise ValueError("Invalid feed")
    channel = ET.fromstring(xml).find("channel")
    if channel is None:
        raise ValueError("No channel in feed")
    expected = "Democracy Now! Video" if code == "dn" else SHOWS[code][0] + " (Video)"
    if channel.findtext("title") != expected or (
        code != "dn" and channel.findtext("{*}license") != LICENSE
    ):
        if require_match:
            raise ValueError("Unexpected publisher or licence: " + code)
        return []
    matched = False
    result = {}
    for item in channel.findall("item"):
        enc = item.find("enclosure")
        if enc is None or enc.get("type") != "video/mp4":
            continue
        try:
            dt = parsedate_to_datetime(item.findtext("pubDate", ""))
            if dt.tzinfo is None or dt > now:
                continue
            stamped = dt.astimezone(EASTERN).date()
            raw = item.findtext("{*}duration", "")
            if not re.fullmatch(r"\d{1,5}(?::[0-5]\d){0,2}", raw):
                continue
            secs = sum(int(val) * 60**i for i, val in enumerate(reversed(raw.split(":"))))
            if not 360 <= secs <= 21600:
                continue
            entry = episode(
                code,
                item.findtext("link", ""),
                enc.get("url", ""),
                stamped.isoformat(),
                secs,
                item.findtext("title", ""),
            )
            if entry:
                matched = True
                if (now.astimezone(EASTERN).date() - stamped).days < WINDOW:
                    result.setdefault(entry["id"], entry)
        except (TypeError, ValueError, OverflowError):
            continue
    if require_match and not matched:
        raise ValueError("No valid full episodes: " + code)
    return list(result.values())


def current(rows, now):
    """Recheck source, file identity and age when using the last successful snapshot."""
    for row in rows:
        code = row["feed"]
        if code not in FEEDS or not 360 <= row["duration"] <= 21600:
            continue
        stamp = datetime.fromisoformat(row["date"]).date()
        if (
            row["date"] != stamp.isoformat()
            or not 0 <= (now.astimezone(EASTERN).date() - stamp).days < WINDOW
        ):
            continue
        check = episode(code, row["evidence"], row["url"], row["date"], row["duration"], "Title")
        if check and all(row.get(k) == v for k, v in check.items() if k != "name"):
            yield dict(check, name=row["name"])


def choose(incoming, previous, probe):
    """Only admit exact, vetted enclosures; recheck replacements with the same ID."""
    known = {(r["id"], r["url"]) for r in previous}
    out = {}
    for r in incoming:
        if r["id"] in out:
            continue
        if (r["id"], r["url"]) in known or probe(r["url"]):
            out[r["id"]] = r
    return sorted(out.values(), key=lambda r: (r["date"], r["id"]), reverse=True)


MEDIA_HOSTS = {
    "pscrb.fm",
    "mgln.ai",
    "clrtpod.com",
    "cdn.twit.tv",
    "twit.cachefly.net",
    "dts.podtrac.com",
    "democracynow.cachefly.net",
}


def safe_redirect(url):
    link = urlsplit(url)
    return link.scheme == "https" and link.netloc in MEDIA_HOSTS and not link.query and not link.fragment


class PublicMedia(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_redirect(newurl):
            raise ValueError("Unexpected media redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def mp4_response(status, mime, payload):
    return status in {200, 206} and mime == "video/mp4" and payload[4:8] == b"ftyp"


def playable_container(url):
    """Only a lightweight format check, not end-to-end playback."""
    if not safe_redirect(url):
        return False
    try:
        request = Request(
            url, headers={"Range": "bytes=0-255", "User-Agent": "CanalMix/2.0 (noncommercial listing)"}
        )
        with build_opener(PublicMedia()).open(request, timeout=8) as stream:
            return mp4_response(stream.status, stream.headers.get_content_type(), stream.read(256))
    except (OSError, ValueError):
        return False


def download(url):
    if url not in FEEDS.values():
        raise ValueError("Unknown feed")
    limit = 2 * 1024 * 1024
    # Feeds must return a complete document at the reviewed location.
    with urlopen(url, timeout=12) as r:
        body = r.read(limit + 1)
        length = r.headers.get("Content-Length")
        if (
            r.status != 200
            or r.url != url
            or len(body) > limit
            or (length is not None and int(length) != len(body))
        ):
            raise ValueError("Invalid feed response")
        return body.decode("utf-8-sig")


def refresh(path, now, read=download, probe=playable_container):
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    incoming = []
    for code, url in FEEDS.items():
        try:
            rows = feed_rows(code, read(url), now)
        except ET.ParseError as e:
            raise ValueError("Malformed RSS") from e
        incoming.extend(rows)
    if len(incoming) < 12 or len({r["feed"] for r in incoming}) < 4:
        raise ValueError("Incomplete publisher feeds")
    result = choose(incoming, previous, probe)
    if len(result) < 12 or len(result) * 100 < len(previous) * 75 or len(result) * 100 < len(incoming) * 80:
        raise ValueError("Unexpected episode loss; retained old snapshot")
    if not any(r["feed"] == "dn" for r in result):
        raise ValueError("News feed unavailable; retained old snapshot")
    with TemporaryDirectory(dir=path.parent) as td:
        tmp = Path(td) / "recent.json"
        tmp.write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
        tmp.replace(path)
    return len(result)


if __name__ == "__main__":
    print(
        "Eligible recent episodes:",
        refresh(Path(__file__).with_name("recent.json").resolve(), datetime.now(EASTERN)),
    )
