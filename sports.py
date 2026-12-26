"""Lit groups for verified sports feeds. Use stream identities, not provider name guesses."""

PREFIX = "03."
ORDER = (
    "NFL coverage",
    "Soccer",
    "Golf",
    "Motorsports",
    "Combat",
    "Bowling",
    "Lacrosse",
    "Outdoors",
    "News and analysis",
    "Multisport",
)
SPORT = {
    "NFLChannel.us": "NFL coverage",
    "CBSSportsGolazoNetwork.us": "Soccer",
    "UEFAHighlights.us": "Soccer",
    "WeAreTottenham.uk": "Soccer",
    "30AGolfKingdom.us": "Golf",
    "30ADarcizzleOffshore.us": "Outdoors",
    "HuntingFishingClub.us": "Outdoors",
    "30AWeLoveCars.us": "Motorsports",
    "TVSTurbo.us": "Motorsports",
    "RaceCentral.us": "Motorsports",
    "FightTVPlus.us": "Combat",
    "TVSBoxing.us": "Combat",
    "TVSBowlingNetwork.us": "Bowling",
    "LacrosseTV.us": "Lacrosse",
    "CBSSportsHQ.us": "News and analysis",
    "SportsLineLive.us": "News and analysis",
    "RealitateaSportiva.ro": "News and analysis",
}


def section(feed_id):
    """Keep new or mixed sports stations visible without assigning them to a league."""
    name = SPORT.get(feed_id.partition("@")[0], "Multisport")
    return f"{PREFIX}{ORDER.index(name) + 1:02} Sports - {name}"
