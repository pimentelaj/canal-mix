"""Loopback-only WEPA team listings for a personal computer. No media or file uploads."""

import argparse
import json
import re
import subprocess
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore, Lock
from urllib.parse import urlsplit

import games

API = "https://site.api.espn.com/apis/site/v2/sports/"


def paths(teams, day):
    """Only fixed public scoreboards and approved roster IDs can be requested."""
    allowed = {}
    for sport, ids in teams.items():
        if sport not in games.LEAGUES.values():
            raise ValueError("Unknown league")
        for date in (day, day - timedelta(days=1)):
            key = f"{sport}/scoreboard?dates={date:%Y%m%d}&limit=100"
            allowed["/listings/" + key] = API + key
        for tid in ids:
            if not re.fullmatch(r"[0-9]{1,12}", tid):
                raise ValueError("Invalid team")
            key = f"{sport}/teams/{tid}/schedule"
            if sport.startswith("soccer/"):
                key += "?fixture=true"
            allowed["/listings/" + key] = API + key
    return allowed


def checked(url, read=games.fetch):
    info = json.loads(read(url))
    if not isinstance(info, dict) or "events" not in info or not isinstance(info["events"], list):
        raise ValueError("No events")
    src = urlsplit(url).path.split("/")
    if src[-1] == "scoreboard":
        if (
            not info.get("leagues")
            or info["leagues"][0].get("slug") != src[-2]
            or len(info["events"]) >= 100
        ):
            raise ValueError("Incomplete or incorrect scoreboard")
    elif (
        src[-1] != "schedule" or str(info.get("team", {}).get("id")) != src[-2] or len(info["events"]) > 400
    ):
        raise ValueError("Wrong team schedule")
    return json.dumps(info, ensure_ascii=False, separators=(",", ":")).encode()


class Listings:
    def __init__(self, html):
        self.html = html
        block = re.search(r'<script type="application/json" id="clubs">(.+?)</script>', html.decode("utf8"))
        if not block:
            raise ValueError("Roster missing")
        roster = json.loads(block[1])
        self.roster = {
            league["sport"]: {team["id"] for team in league["teams"]} for league in roster.values()
        }
        if set(self.roster) != set(games.LEAGUES.values()):
            raise ValueError("Mismatched roster")
        self.cache = {}
        self.lock = Lock()
        self.slots = BoundedSemaphore(3)
        self.routes()
        self.active = time.monotonic()

    def routes(self):
        return paths(self.roster, datetime.now(games.EASTERN).date())

    def lookup(self, url):
        stamp = time.monotonic()
        with self.lock:
            hit = self.cache.get(url)
            if hit and hit[0] > stamp:
                return hit[1]
        if not self.slots.acquire(timeout=1):
            raise TimeoutError()
        try:
            data = checked(url)
        finally:
            self.slots.release()
        with self.lock:
            if len(self.cache) >= 18:
                self.cache.pop(next(iter(self.cache)))
            self.cache[url] = (stamp + (8 if "/scoreboard?" in url else 300), data)
        return data


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, data=b"", kind="text/plain"):
        try:
            self.send_response(status)
            if status != 204:
                self.send_header("Content-Type", kind + "; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (
            self.headers.get("Host") != host
            or self.headers.get("Origin", "http://" + host) != "http://" + host
        ):
            return self.respond(403)
        app = self.server.app
        if self.path == "/":
            app.active = time.monotonic()
            return self.respond(200, app.html, "text/html")
        if (
            self.headers.get("X-WEPA-Listings") != "1"
            or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
        ):
            return self.respond(403)
        if self.path == "/listings/active":
            app.active = time.monotonic()
            return self.respond(204)
        url = app.routes().get(self.path)
        if not url:
            return self.respond(404)
        app.active = time.monotonic()
        try:
            return self.respond(200, app.lookup(url), "application/json")
        except (KeyError, ValueError, TypeError, OSError, AttributeError, IndexError):
            return self.respond(503)


def project_page(root):
    """Supply the local checked outputs, not a second or user-imported playlist."""

    def inline(name, value):
        data = json.dumps(value, ensure_ascii=True).replace("<", r"\u003c").replace(">", r"\u003e")
        return f'<script type="application/json" id="{name}">{data}</script>\n'

    page = (root / "docs" / "index.html").read_text(encoding="utf-8")
    entry = '<script id="player">'
    if page.count(entry) != 1:
        raise ValueError("Unexpected page structure")
    sources = inline("calendar", json.loads((root / "fixtures.json").read_bytes()))
    sources += inline("stationSites", json.loads((root / "websites.json").read_bytes()))
    if (root / "releases.json").is_file():
        sources += inline("releaseData", json.loads((root / "releases.json").read_bytes()))
    sources += inline("localLineup", (root / "tv.m3u").read_text(encoding="utf-8"))
    return page.replace(entry, sources + entry).encode("utf-8")


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--chrome", action="store_true")
    cli.add_argument("--player", type=Path, help="Location of a standalone WEPA.html preview")
    args = cli.parse_args()
    app = Listings(
        args.player.read_bytes() if args.player else project_page(Path(__file__).resolve().parent)
    )
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.app = app
        server.timeout = 3
        url = f"http://127.0.0.1:{server.server_port}/"
        if args.chrome:
            chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
            subprocess.Popen([str(chrome), "--new-window", url])
        else:
            print("WEPA local player:", url, flush=True)
        while time.monotonic() - app.active < 1800:
            server.handle_request()


if __name__ == "__main__":
    run()
