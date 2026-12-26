"""Lit groups for verified sports feeds. Use stream identities, not provider name guesses."""

# Empty league folders are not playable channels. Reserve their place for future reviewed feeds.
ORDER = (
    "NFL",
    "MLB",
    "NBA",
    "GOLF",
    "NHL",
    "WNBA",
    "Soccer",
    "Racing",
    "Combat",
    "Bowling",
    "Lacrosse",
    "Outdoors",
    "News & analysis",
    "Mixed events",
)
SPORT = {
    "NFLChannel.us": "NFL",
    "CBSSportsGolazoNetwork.us": "Soccer",
    "UEFAHighlights.us": "Soccer",
    "WeAreTottenham.uk": "Soccer",
    "30AGolfKingdom.us": "GOLF",
    "30ADarcizzleOffshore.us": "Outdoors",
    "HuntingFishingClub.us": "Outdoors",
    "30AWeLoveCars.us": "Racing",
    "TVSTurbo.us": "Racing",
    "RaceCentral.us": "Racing",
    "FightTVPlus.us": "Combat",
    "TVSBoxing.us": "Combat",
    "TVSBowlingNetwork.us": "Bowling",
    "LacrosseTV.us": "Lacrosse",
    "CBSSportsHQ.us": "News & analysis",
    "SportsLineLive.us": "News & analysis",
    "RealitateaSportiva.ro": "News & analysis",
}


def section(feed_id):
    """Keep new or mixed sports stations visible without assigning them to a league."""
    return SPORT.get(feed_id.partition("@")[0], "Mixed events")


def sort_key(group):
    """Sort after the two priority regions, without displaying a prefix in Lit."""
    return f"03.{ORDER.index(group):02}" if group in ORDER else group
