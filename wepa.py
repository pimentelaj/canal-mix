"""WEPA: one group per home country, then the specialty and on-demand shelves."""

import re
import unicodedata

import catalog
import sports

FIXED = {
    "DO": "Dominican Republic",
    "CO": "Colombia",
    "US": "United States",
    "movies": "05.01 Live movie channels",
    "series": "05.02 Live series channels",
    "short": "06.07 Short films on Demand",
    "silent": "06.08 Silent films on Demand",
    "democracy": "08.01 News on Demand",
    "twit": "08.02 Technology on Demand",
}
FEATURES = {
    decade: f"06.{slot:02} Features - {decade}s on Demand"
    for slot, decade in enumerate((1960, 1950, 1940, 1930, 1920, 1910), 1)
}
OTHER_FEATURES = "06.09 Other features on Demand"
SHOWS = (
    "Sherlock Holmes (1954)",
    "Ozzie & Harriet",
    "Dragnet",
    "Bonanza",
    "The Adventures of Ellery Queen",
    "The Beverly Hillbillies",
)
FIRST = (FIXED["DO"], FIXED["CO"], FIXED["US"], "Chile", "Ecuador")


def group_order(name):
    if name.startswith("Sports · "):
        return 2, sports.ORDER.index(name.removeprefix("Sports · "))
    if " · " in name and not name.startswith(("Movies · ", "TV Shows · ")):
        origin, topic = name.split(" · ", 1)
        rank = catalog.TOPICS.index(topic)
        if origin in FIRST:
            return 0, (FIRST.index(origin), rank)
        return 1, (unicodedata.normalize("NFKD", origin).casefold(), rank)
    if name in FIRST:
        return 0, (FIRST.index(name), 0)
    if name in sports.ORDER:
        return 2, sports.ORDER.index(name)
    if name.startswith("Movies · "):
        return 4, name.casefold()
    if name.startswith("TV Shows · "):
        return (6 if name.split(" · ")[1] in catalog.PROGRAMS else 5), name.casefold()
    if re.match(r"^0[5-8]\.", name):
        return 3, name
    return 1, (unicodedata.normalize("NFKD", name).casefold(), 0)


def group_for(row, countries):
    kind = row["group"]
    if kind == "sports":
        return sports.section(row["id"])
    if kind == "country":
        return countries.get(row["country"])
    if kind in ("movies", "series"):
        return FIXED[kind]
    if row.get("genre") and kind == "film":
        return "Movies · " + row["genre"]
    if row.get("genre") and kind == "episode":
        return "TV Shows · " + row["genre"] + " · " + row["show"]
    if kind == "film":
        shelf = row.get("shelf", "film")
        if shelf in ("short", "silent"):
            return FIXED[shelf]
        if shelf != "film":
            raise ValueError("Unknown movie category")
        year = re.search(r"\(([0-9]{3})[0-9]\)$", row["name"])
        return FEATURES.get(int(year[1]) * 10, OTHER_FEATURES) if year else OTHER_FEATURES
    if kind == "episode":
        if row["via"] in ("twit", "democracy"):
            return FIXED[row["via"]]
        for slot, show in enumerate(SHOWS, 1):
            if row["name"].startswith((show + " ", show + ":")):
                return f"07.{slot:02} {show} on Demand"
        return "07.07 Other shows on Demand"
    raise ValueError("Unknown group")


def ordered(group, rows, countries):
    """Sort each country by station name and keep new episodes first."""
    items = sorted(rows, key=lambda row: (row["name"].casefold(), row["id"]))
    if group.startswith("Movies · "):
        items.sort(key=lambda row: row.get("year", ""), reverse=True)
    elif group.startswith("TV Shows · ") and items[0].get("format") == "episode":
        items.sort(key=lambda row: (int(row["season"]), int(row["number"])))
    elif group.startswith(("08.", "TV Shows · ")):
        items.sort(key=lambda row: row["date"], reverse=True)
    elif items and items[0]["group"] == "country" and items[0].get("genre"):
        items.sort(key=lambda row: catalog.TOPICS.index(row["genre"]))
    return items
