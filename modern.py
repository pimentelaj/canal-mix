"""WEPA's year policy, reviewed film pins and country shortcuts for flat players."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import catalog
import sports

FIRST_YEAR = 2000
PREFIX = "Sports · "
LINK = ' x-wepa-ref="'
TAG = re.compile(r'([\w-]+)="([^"\r\n]*)"')
NASA = "https://images-assets.nasa.gov/video/"
PIN_FIELDS = frozenset(
    [
        "slug",
        "title",
        "year",
        "seconds",
        "language",
        "genre",
        "url",
        "source",
        "rights",
        "license",
        "license_url",
        "credit",
    ]
)


def valid_year(value, today):
    return bool(re.fullmatch(r"20[0-9]{2}", str(value))) and FIRST_YEAR <= int(value) <= today.year


def selected(rows, today):
    """Filter films after the type correction for TV anthologies. Never age out a TV series here."""
    for row in rows:
        if row["group"] == "film":
            year = row.get("year")
            match = re.search(r"\(([0-9]{4})\)$", row["name"])
            if not valid_year(year, today) or (match and match[1] != str(year)):
                continue
            if not match:
                row = dict(row, name=f"{row['name']} ({year})")
        yield row


def nasa_url(asset):
    if (
        not isinstance(asset, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+(?: {1,2}[A-Za-z0-9_-]+)*", asset)
        or len(asset) > 138
    ):
        raise ValueError("Invalid NASA asset identifier")
    slug = quote(asset, safe="_")
    return NASA + slug + "/" + slug + "~medium.mp4"


def nasa_file(url):
    if not url.startswith(NASA):
        return False
    try:
        return nasa_url(unquote(url[len(NASA) :].split("/")[0])) == url
    except ValueError:
        return False


def binding(pin):
    """A review fingerprint detects accidental edits to a title, rights reference or media version."""
    payload = {k: pin[k] for k in PIN_FIELDS}
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


# Source review is separate from the data file. A scheduled refresh never signs off new editions.
REVIEWED = json.loads(Path(__file__).with_name("film-reviews.json").read_bytes())


def approved_path(pin):
    """Restrict the provider and edition separately from non-media credit links."""
    url = pin["url"]
    terms = pin["license_url"]
    cc = bool(
        re.fullmatch(
            r"https://creativecommons\.org/(?:licenses/by(?:-nc)?(?:-sa|-nd)?/[1-4]\.[05]/(?:br/|uk/|us/)?|publicdomain/zero/1\.0/)",
            terms,
        )
    )
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+/[a-zA-Z0-9%._~()+,:/?&=-]*", pin["rights"]):
        return False
    archive = re.fullmatch(
        r"https://archive\.org/download/([A-Za-z0-9_.-]+)/(?:[A-Za-z0-9_.-]+/)?[A-Za-z0-9_.%()-]+\.mp4", url
    )
    if archive:
        return (
            pin["source"] == "https://archive.org/details/" + archive[1]
            and (cc or terms == pin["rights"] == "https://monochrom.at/hacking-at-leaves/")
            and urlsplit(pin["rights"]).hostname
            in {
                "archive.org",
                "web.archive.org",
                "creativecommons.org",
                "monochrom.at",
                "www.decayfilm.com",
                "www.valkaama.com",
                "www.sitasingstheblues.com",
                "www.20minutos.es",
                "educacionprohibida.com",
                "freegovinfo.info",
                "www.safecreative.org",
                "vodzilla.co",
            }
        )
    if (
        nasa_file(url)
        or url == "https://images-assets.nasa.gov/video/GRC-2023-CM-0215/GRC-2023-CM-0215~orig.mp4"
        or url.startswith("https://assets.science.nasa.gov/content/dam/science/cds/svs/")
    ):
        return (
            urlsplit(pin["source"]).hostname
            in {
                "images.nasa.gov",
                "plus.nasa.gov",
                "science.nasa.gov",
                "svs.gsfc.nasa.gov",
                "ntrs.nasa.gov",
                "www.nasa.gov",
            }
            and pin["rights"] == terms == "https://www.nasa.gov/nasa-brand-center/images-and-media/"
            and pin["credit"].startswith("NASA")
        )
    if url.startswith("https://media.esa.int/legacy/delivery/public/videos/"):
        return (
            terms
            == pin["rights"]
            == "https://www.esa.int/terms-and-conditions/terms-and-conditions-for-images-and-videos"
            and pin["source"].startswith("https://www.esa.int/media/")
            and "©ESA" in pin["credit"]
        )
    return False


def films(pins, today):
    """Only reviewed complete editions. No storefront, service, or trailer links as movie files."""
    seen, urls, titles = set(), set(), set()
    for pin in pins:
        if (
            not isinstance(pin, dict)
            or set(pin) != PIN_FIELDS
            or not isinstance(pin["slug"], str)
            or REVIEWED.get(pin["slug"]) != binding(pin)
        ):
            raise ValueError("Recheck the film edition and rights")
        key, year, seconds, title, url = (pin[k] for k in ("slug", "year", "seconds", "title", "url"))
        if not all(
            isinstance(pin[k], str)
            and pin[k].strip() == pin[k]
            and pin[k]
            and pin[k].isprintable()
            and not any(x in pin[k] for x in '<>|"')
            for k in PIN_FIELDS - {"year", "seconds"}
        ):
            raise ValueError("Invalid movie field")
        if (
            type(year) is not int
            or not valid_year(year, today)
            or type(seconds) is not int
            or not 60 <= seconds < 21600
            or key in seen
            or url in urls
            or (title.casefold(), year) in titles
            or len(title) > 142
            or not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", key)
            or pin["genre"] not in catalog.MOVIE_GENRES
            or not all(
                re.fullmatch(r"https://[a-zA-Z0-9.-]+/[a-zA-Z0-9%._~()+,:/-]*", pin[k])
                for k in ("url", "source", "license_url")
            )
            or not url.endswith(".mp4")
            or not approved_path(pin)
        ):
            raise ValueError("Invalid or unreviewed film source: " + key)
        seen.add(key)
        urls.add(url)
        titles.add((title.casefold(), year))
        fmt = "feature" if seconds >= 2400 else "short"
        yield {
            "id": "film." + key,
            "name": f"{title} ({year})",
            "group": "film",
            "via": "open",
            "format": fmt,
            "shelf": "film" if fmt == "feature" else "short",
            "year": str(year),
            "duration": seconds,
            "language": pin["language"],
            "genre": pin["genre"],
            "url": url,
            "evidence": pin["source"],
            "credit": pin["credit"],
            "rights": pin["rights"],
            "license": pin["license"],
            "license_url": pin["license_url"],
        }


def classify(row, countries):
    if row["duration"] != -1:
        return row
    name = countries[row["country"]]
    if row.get("genre") == "Sports":
        return dict(row, group="sports", home=name)
    return dict(row, home=name)


def label(row, original):
    if row["group"] == "sports":
        return PREFIX + original
    if row["group"] == "country":
        return original + " · " + row["genre"]
    if row["group"] == "film" and row["format"] == "short":
        return "Movies · Shorts · " + row["genre"]
    return original


def records(text):
    lines = text.splitlines()
    if not lines or lines[0] != "#EXTM3U" or len(lines) % 2 != 1:
        raise ValueError("Invalid WEPA playlist")
    for h, u in zip(lines[1::2], lines[2::2]):
        if not h.startswith("#EXTINF:") or not u.startswith("https://"):
            raise ValueError("Invalid playlist record")
        yield h, u


def shortcut(h, attrs):
    key = attrs["tvg-id"]
    tag = attrs["group-title"]
    home = attrs.get("x-home", "")
    if (
        not home
        or tag.removeprefix(PREFIX) not in sports.ORDER
        or not h.startswith("#EXTINF:-1 ")
        or attrs["tvg-genre"] != "Sports"
    ):
        raise ValueError("Invalid sports shortcut target")
    return h.replace(f'tvg-id="{key}"', f'tvg-id="shortcut.{key}" x-wepa-ref="{key}"', 1).replace(
        f'group-title="{tag}"', f'group-title="{home} · Sports"', 1
    )


def dual(text):
    """Repeat only the navigation path for a sports feed, never manufacture a game or a new URL."""
    ordinary = {}
    links = {}
    rest = []
    for h, u in records(text):
        a = dict(TAG.findall(h))
        group = a.get("group-title", "")
        home = a.get("x-home", "")
        if LINK in h or a.get("tvg-id", "").startswith("shortcut."):
            raise ValueError("Reserved shortcut marker")
        if group.startswith(PREFIX):
            links.setdefault(home, []).extend([shortcut(h, a), u])
            rest.extend([h, u])
        elif home and group == home + " · " + a.get("tvg-genre", ""):
            ordinary.setdefault(home, []).extend([h, u])
        else:
            rest.extend([h, u])
    out = ["#EXTM3U"]
    for home, items in ordinary.items():
        out.extend(items)
        out.extend(links.pop(home, []))
    for home in sorted(links):
        out.extend(links[home])
    return "\n".join(out + rest) + "\n"


def canonical(text):
    """Only exact generated cross-listings can be removed before uniqueness and loss checks."""
    if LINK not in text:
        return text
    lines = ["#EXTM3U"]
    for h, u in records(text):
        if LINK not in h:
            lines.extend([h, u])
    core = "\n".join(lines) + "\n"
    if dual(core) != text.replace("\r\n", "\n"):
        raise ValueError("Sports shortcuts do not match their original stations")
    return core


def comparison_size(previous):
    # Migrate the previous snapshot without waiving the 15% live/total loss limits.
    # Only the deliberately retired, positively dated film records can leave the denominator.
    n = 0
    for header, _ in records(canonical(previous)):
        a = dict(TAG.findall(header))
        year = a.get("x-year", "")
        if (
            a.get("tvg-type") == "movie"
            and re.fullmatch(r"(18|19)[0-9]{2}", year)
            and re.match(r"^#EXTINF:[1-9][0-9]* ", header)
        ):
            continue
        n += 1
    return n
