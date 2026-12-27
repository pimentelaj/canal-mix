"""Reviewed public broadcast additions. A matching URL alone never grants service access."""

import re

# Specific HLS endpoints used by local broadcast services. No wildcard ports or IP addresses.
HLS_HOSTS = {
    "angelistic.live:3785",
    "cloudvideo.servers10.com:8081",
    "eu1.servers10.com:8081",
    "fox.hostlagarto.com:8081",
    "media.slactech.com:1936",
    "media.streambrothers.com:1936",
    "s.emisoras.tv:8081",
    "soportedvb.click:3017",
    "ss2.tvrdomi.com:1936",
    "streaming.grupomediosdelnorte.com:19360",
    "streamrd.cloud:5443",
    "tv3.bitstreaming.net:3540",
    "video.udwn.net:19360",
    "videoserver.tmcreativos.com:19360",
}


ATTRIBUTION = (
    "Adapted links from [Doubo Public Channel Directory](https://github.com/streamline-iptv/iptv-playlists) "
    "([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Filtered, checked and reorganized by country. "
    "The license covers the directory, not the broadcasts."
)

CREDIT = {
    "doubo": "Doubo Public Channel Directory (CC BY 4.0)",
    "owner": "Broadcaster · iptv-org",
    "indexed": "Regional broadcaster · iptv-org",
    "regional": "Local broadcast · iptv-org / Nexonic",
    "regional-nx": "Local broadcast · Nexonic",
    "moved": "Local broadcast · HostLagarto",
}


# These public newsroom streams have distinct call signs under a shared network ID.
# Validate only explicit station pins. A new quality suffix is never a new station.
NEWS_NETWORKS = frozenset({"ABC.us", "CBS.us", "NBC.us", "Fox.us"})


def local_affiliate(row):
    """Check the market on a reviewed local news stream, not the network's full schedule."""
    call = row.get("local_news")
    key, _, feed = row["id"].partition("@")
    if (
        key not in NEWS_NETWORKS
        or row.get("via") not in {"owner", "publisher"}
        or row.get("country") != "US"
        or row.get("checked_by") != "Chrome"
        or not isinstance(call, str)
        or not re.fullmatch(r"[KW][A-Z]{2,3}", call)
        or feed not in {call, call + "TV", call + "LD", call + "DT", call + "CD"}
        or call not in row["name"]
        or not re.fullmatch(r"[A-Z][a-z]+(?: (?:[A-Z][a-z]+|of)){0,3}", row.get("region", ""))
        or not SITE.fullmatch(row.get("evidence", ""))
    ):
        return False
    u = row["url"]
    page = row["evidence"].rstrip("/")
    if page.endswith("/live"):
        return bool(re.fullmatch(r"https://content\.uplynk\.com/channel/[0-9a-f]{32}\.m3u8", u))
    if not page.endswith("/watch"):
        return False
    if u.startswith("https://video.tegnaone.com/"):
        return bool(
            re.fullmatch(
                rf"https://video\.tegnaone\.com/{call.lower()}/live/v1/master/[0-9a-z]+/{call}-Production/live/index\.m3u8",
                u,
            )
        )
    return bool(
        re.fullmatch(
            rf"https://[a-z0-9.-]+\.yospace\.com/csm/extlive/[a-z0-9_-]+,{call.lower()}-fast-hls-[a-z0-9-]+\.m3u8",
            u,
        )
    )


def additions(pins, directory, verified, doubo, stations):
    """Pin reviewed identities. Direct broadcaster pages need no other directory.

    A community playback report is only a health signal, never source permission.
    No substitution if a feed, broadcaster or country changes between refreshes.
    """
    for row in pins:
        key, cc, url, via = row["id"], row["country"], row["url"], row["via"]
        if "local_news" in row and not local_affiliate(row):
            continue
        if via == "moved":
            # Permanent HTTPS move to the same broadcaster path on its CDN's standard port.
            former = row.get("origin", "")
            prefix = "https://fox.hostlagarto.com:8081/"
            if (
                not former.startswith(prefix)
                or url != "https://cdnfox.hostlagarto.com/" + former[len(prefix) :]
            ):
                continue
            url = former
        station = stations.get(key.split("@")[0])
        if not station or station.get("replaced_by") or station["country"] != cc:
            continue
        if any(x in station["categories"].split(";") for x in ("xxx", "shop")):
            continue
        if via not in CREDIT and via != "publisher":
            continue
        if via in {"owner", "indexed", "regional", "moved"} and directory.get(url, {}).get("tvg-id") != key:
            continue
        if via in {"regional", "regional-nx", "doubo", "moved"}:
            source = doubo if via == "doubo" else verified
            rec = source.get(url, {})
            if rec.get("tvg-id") != key or rec.get("tvg-country") != cc or rec.get("duration") != -1:
                continue
            if via != "doubo" and (rec.get("x-tier") != "community" or rec.get("x-status") != "verified"):
                continue
        yield dict(row, group="country", additional=True)


# Extra web-only paths, confirmed on the broadcaster's public site (not media URLs).
STATION_PAGES = {
    "Telemicro.do": "https://telemicro.com.do/telemicro-en-vivo/",
    "Telecentro.do": "https://telemicro.com.do/telecentro-en-vivo/",
    "Digital15.do": "https://telemicro.com.do/digital-15-en-vivo/",
    "ColorVision.do": "https://colorvision.com.do/en-vivo/",
    "CDN.do": "https://cdn.com.do/",
    "LiveNOWfromFOX.us": "https://www.livenowfox.com/live",
    "CBSNewsBaltimore.us": "https://www.cbsnews.com/baltimore/live/",
    "CBSNewsMiami.us": "https://www.cbsnews.com/miami/live/",
    "CBSNewsSacramento.us": "https://www.cbsnews.com/sacramento/live/",
}

# These are optional links, not playable entries. No auto-requests to the broadcasters.
SITE_CATEGORIES = frozenset(
    [
        "general",
        "news",
        "public",
        "legislative",
        "culture",
        "education",
        "music",
        "science",
        "weather",
        "business",
        "religious",
        "travel",
        "kids",
        "documentary",
    ]
)
SKIP_SITES = frozenset(
    [
        "local",
        "internal",
        "lan",
        "home",
        "arpa",
        "invalid",
        "test",
        "localhost",
        "example",
        "onion",
        "nip.io",
        "sslip.io",
        "bit.ly",
        "bitly.com",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "t.me",
        "youtu.be",
        "youtube.com",
        "github.io",
        "github.com",
        "githubusercontent.com",
        "linktr.ee",
        "facebook.com",
        "instagram.com",
        "tiktok.com",
        "twitter.com",
        "x.com",
        "wa.me",
        "blogspot.com",
        "wixsite.com",
        "workers.dev",
        "vimeo.com",
        "tvdominicana.net",
        "canalesdominicanos.live",
        "vivalivetv.com",
        "dominicanchannels.com",
        "memorias.tv",
        "rdmusica.com",
        "dyndns.org",
        "no-ip.org",
        "duckdns.org",
        "ddns.net",
        "wordpress.com",
        "google.com",
        "docs.google.com",
        "sites.google.com",
        "me.link",
    ]
)
SITE = re.compile(
    r"https://((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24})(?:/[\w/~-]*(?:\.(?:php|html?|aspx?))?)?",
    re.IGNORECASE | re.ASCII,
)


# These stations publish public local viewing pages but not playlist-ready sources here.
# Different network affiliates can be streamed and web-only in different cities.
AFFILIATE_SITES = {
    "Fox.us@WTTG": ("FOX 5 News – Washington, DC", "https://www.fox5dc.com/live"),
    "NBC.us@WRCTV": ("NBC4 News – Washington, DC", "https://www.nbcwashington.com/watch/"),
    "Telemundo.us@WZDCCD": ("Telemundo 44 – Washington, DC", "https://www.telemundowashingtondc.com/ver/"),
}


def websites(stations, countries, blocked, live_ids):
    """Return plain broadcaster pages by origin, never M3U entries or redirects."""
    skip = {s.partition("@")[0] for s in (set(blocked) | set(live_ids))}
    sites = {}
    used = set()
    extra = {}
    for identity, (label, page) in AFFILIATE_SITES.items():
        base = identity.partition("@")[0]
        parent = stations.get(base)
        if (
            parent
            and parent.get("country") == "US"
            and base not in blocked
            and identity not in blocked
            and identity not in live_ids
        ):
            extra[identity] = dict(parent, name=label, website=page)
    for key, row in sorted(
        (stations | extra).items(), key=lambda x: (x[0] not in STATION_PAGES and x[0] not in extra, x[0])
    ):
        cc = row["country"]
        name = row.get("name", "").strip()
        url = STATION_PAGES.get(key, row.get("website", ""))
        categories = set(row["categories"].split(";"))
        if (
            key in skip
            or cc not in countries
            or row["is_nsfw"] != "FALSE"
            or row["closed"]
            or row.get("replaced_by")
            or categories & {"xxx", "shop"}
            or (not categories & SITE_CATEGORIES and key not in STATION_PAGES)
            or not name
            or not name.isprintable()
            or len(name) > 120
            or any(m in name for m in "<>|")
            or not url
            or len(url) > 190
            or "//" in url[8:]
            or not (m := SITE.fullmatch(url))
        ):
            continue
        host = m.group(1).lower()
        if any(host == s or host.endswith("." + s) for s in SKIP_SITES):
            continue
        if re.search(
            r"(?:\b(?:adult|sex|porn|xxx|iptv|casino|betting|redirect|logout|signin|login|account)\b|\+18|18\+)",
            name + " " + url,
            re.IGNORECASE,
        ):
            continue
        token = (cc, url.rstrip("/").casefold())
        label = (cc, name.casefold())
        if token in used or label in used:
            continue
        used.update((token, label))
        sites.setdefault(cc, []).append([name, url])
    return {cc: sorted(rows, key=lambda pair: pair[0].casefold()) for cc, rows in sorted(sites.items())}
