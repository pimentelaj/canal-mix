"""The WEPA menu. Number by slot, not feed count, so a missing group doesn't rename the rest."""

import re

import sports

FIXED = {
    "DO": "01 Dominican Republic",
    "CO": "02 Colombia",
    "US": "04 United States",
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
REGIONS = (
    ("Latin America", "AR BO BR CL EC GY HN MX PY PE VE"),
    ("Caribbean", "AG BQ CW LC MQ TT"),
    ("Canada", "CA"),
    (
        "Europe",
        "AL AT BE BG CH CY CZ DE DK EE ES FI FO FR GR HR HU IE IS IT LT LU MC MD ME MK NL NO PL PT RO RS RU SE UA UK",
    ),
    ("Africa", "BI BJ CI GQ KE MZ NG RW SD TN UG ZA"),
    ("Middle East", "AE IL IQ IR LB QA SA TR"),
    ("Asia & Pacific", "AU AZ CN GE ID IN JP KG KH KR KZ MN NZ PK TH VN"),
)
WORLD = {
    code: f"09.{slot:02} World TV - {name}"
    for slot, (name, codes) in enumerate(REGIONS, 1)
    for code in codes.split()
}


def group_for(row):
    kind = row["group"]
    if kind == "sports":
        return sports.section(row["id"])
    if kind == "country":
        code = row["country"]
        if code in ("DO", "CO", "US"):
            return FIXED[code]
        return WORLD.get(code, "09.08 World TV - Other regions")
    if kind in ("movies", "series"):
        return FIXED[kind]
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
    """Retain the within-country order in regional groups and keep new episodes first."""
    items = sorted(rows, key=lambda row: (row["name"].casefold(), row["id"]))
    if group.startswith("09."):
        items.sort(key=lambda row: countries[row["country"]])
    elif group.startswith("08."):
        items.sort(key=lambda row: row["date"], reverse=True)
    return items
