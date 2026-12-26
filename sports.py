"""Lit groups for verified sports feeds. Use stream identities, not provider name guesses."""

PREFIX = "03 Sports - "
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
    return PREFIX + SPORT.get(feed_id.partition("@")[0], "Multisport")
