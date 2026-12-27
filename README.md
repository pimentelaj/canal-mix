# WEPA

Choose **Live TV → country → category**. A country opens on **All channels**. On small screens use the menu above the list to switch from local news to national news, weather, sports, entertainment or another available category. Pick **Movies** or **TV Shows** for on-demand browsing. The league folders open teams; **Library** searches across everything.

This is a preview branch. The import link targets the published `main` branch, not this preview. Use `python localtv.py` from the project and open the printed address to test the checked-in files. The standalone preview also works directly in Chrome; only the PC launcher checks live team listings.

[Recent series](WATCH.md) · [Recent movies](CINEMA.md) · [Find a team](TEAMS.md) · [Three-day game board](GAMES.md) · [Browse the channel guide](GUIDE.md) · [Refresh status](https://github.com/pimentelaj/canal-mix/actions/workflows/refresh.yml)

**One playlist for live television, sports and on-demand viewing.** The stable link is for the public playlist; an unpublished layout won't appear there yet:

```text
https://raw.githubusercontent.com/pimentelaj/canal-mix/main/tv.m3u
```

### Watch in Lit IPTV

1. **iPhone:** Choose **Import M3U Playlist** on the login screen. **Fire TV:** Choose the **M3U playlist** option. Use the playlist URL field, not the Xtream login fields.[1]
2. Paste the URL, name it **WEPA** and import. The link needs no username or password. Lit lists one free playlist; save your existing URL and note any favorites before switching.[1]
3. Try **Canal 4 RD**, **Red+** or **30A Golf Kingdom**. The [guide](GUIDE.md) lists the current groups and links to source pages. Use the same URL for future refreshes. If your app caches an older lineup, refresh its source.

### Browse by country

- Start with the Dominican Republic, Colombia, the United States, Chile or Ecuador. The remaining live countries and territories are alphabetical. Type `DO`, `DR`, `RD`, `República Dominicana` or part of a name to narrow the list. On a phone, use **← Countries** to return.
- Choose **United States → All news** for one combined news list, or **Local news → State** for a city or station. Search `WUSA9`, `WJLA` or `Richmond`. Stations carry their own streaming schedules, including replays, not necessarily the network’s full programming or live games.[42][54][86]
- **Channels** counts the direct feeds for that country of origin, not everything that can be received there. Channels may be local, regional or national. Part-time broadcasts can be off air.
- **Station sites** opens a separate directory. It lists external broadcaster websites, not guaranteed live players. Countries without an eligible feed are marked **Web** below the live list. Links aren't opened until selected and never enter a playlist. This directory is based on public station metadata, not a review of every website.[9]
- **Save country M3U** includes every channel from that country even if a search is active. Under **Playlist & guides**, select **Save live TV by country** for one group per live origin, or **Save full M3U** for the complete catalog with specialist groups. File exports are snapshots, not auto-updating URLs.
- **By category ↓** saves the selected country as a dedicated M3U with one group for each subject. It includes every live channel from that origin, including the specialist groups. Changing the state, category, or search does not shorten the file. All news is a combined filter, not a second copy of a channel.
- **Phone or tablet:** choose **Save phone M3U** for one complete file ([phone.m3u](phone.m3u)) that uses searchable topic labels such as `Local news · CBS News Boston` inside each country. Full and phone versions have identical stream IDs and URLs. Pick one, not both. A saved file is a snapshot; the published URL is a different source until this branch is released.
- Lit uses playlist categories and has a Favorites filter.[1][10][11] Its menus need not reproduce the browser’s nested folders. If a count is low, check the selected source, turn off Favorites, clear any search, then look for a distinctive station such as `Antena 7` in all live channels. The older `01 Dominican Republic` group is not this preview. Do not delete your account to update a playlist.

| Full M3U groups | What to look for |
|---|---|
| Dominican Republic · Colombia · United States · Chile · Ecuador · remaining countries | General live channels, grouped by home country rather than region |
| NFL · GOLF · Soccer · Racing · Combat · Bowling · Lacrosse · Outdoors · News & analysis · Mixed events | Channel categories. No number or “Sports -” prefix; the network’s own name is unchanged. |
| 05.01–05.02 Live movies and series | Scheduled broadcasts. Tune in to what is playing now. |
| Movies · genre | One primary genre per title. Newest film year first within a genre. Use the player’s format and decade filters for features, shorts and silent films. |
| TV Shows · genre · series | Available episodes grouped by series. Numbered shows sort in season and episode order; news, technology and science programs sort by date. |

Each channel appears once in an export. The full file retains the existing specialist groups for sports, scheduled films and series. New local stations stay under their country even when they carry movies. In the player’s **Live TV** view and live-only export, all of them appear under their home country as well. League folders do not include every game or subscription network. For example, NFL Channel has replays and coverage, not live NFL games.[3] [PGA TOUR's free viewing options](https://www.pgatour.com/products/fast-channels) and [FIFA+ on DAZN](https://www.dazn.com/en-US/help/articles/36059662270877-fifa-is-now-on-dazn) are separate provider options, not promises of live rights in this playlist.[4][5]

### Pick a team or game

- **Inside Lit:** choose a category such as `NFL` or `GOLF` to see the channels. Lit uses playlist groups and the available guide data.[10][11] The M3U only includes real feeds; it cannot run a lookup when a team is selected. NFL Channel is for coverage and replays, not live NFL games or NFL Network.[3]
- **In the WEPA player:** use the NFL, MLB, NBA, NHL or WNBA folders, or select a soccer league. Search across all teams. The GOLF folder separates 30A Golf Kingdom from official tournament listings. A scheduled event is not a live stream. Static pages use the dated schedule and external viewing options.
- **Live team checks on this computer:** with Python 3.11+ and time-zone data, run `python localtv.py` from the project and open the printed loopback address. `--chrome` opens Chrome on Windows. The companion reads public schedules for listed teams only and stops after 30 minutes without requests. It is not an IPTV server. If current data is unavailable, WEPA shows a dated listing or the official guide, never an assumed live game.
- **Selecting a team:** only a fresh in-progress game and a corresponding U.S. feed can trigger playback. An explicit CBS Sports Golazo listing can use that soccer channel; CBS Sports HQ and NFL Channel never stand in for game networks. To use your own authorized coverage, select **Use my channel for this game** and choose a trusted local M3U. Only an unambiguous exact network name and a plain HTTPS HLS URL are eligible. Confirm the host for this game. The file is not uploaded or stored, and the choice expires when the page reloads. Playback connects directly to the provider. No private or credential-bearing playlist belongs in this repository.
- **On a phone or computer:** [pick a team](TEAMS.md) to open its current schedule, or choose a matchup on the [game board](GAMES.md). NFL names open the league's viewing guide. Other team links open ESPN schedules or fixtures. Check local availability and any subscription requirement at the provider.[12][13]
- **Times and networks:** the game board covers three Eastern dates for the listed leagues, not live scores. A network listing isn't a stream. A regional newscast or sports recap is not labeled as live game access. Off-season leagues can have no games in the window.

### Watch on demand

Lit supports on-demand media from playlists.[2] Some players show the files under groups rather than a separate library. The playlist does not supply an in-app program schedule or guarantee artwork, episode matching, full seasons or 24-hour availability.

**Play in WEPA** is limited to the direct catalog. Use **New releases ↗** for a separate, date-stamped selection of recent films and series, filtered by genre. The series guide has premiere and language filters. Its entries go to the provider, store or an episode page, not the player. None of those links go into the M3U. A date on a podcast is the publisher’s publication date; a film year is a release year, not a later upload date.

**Looking for a new series?** Open [Recent series](WATCH.md) for series and season premieres or the latest episode of a returning show. The guide filters U.S. and international web schedules to English and Spanish and uses the past 14 Eastern dates. The title opens the TVmaze episode listing; where available, a linked network opens a provider page. Check local access there. The filtered schedule is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).[16]

**Looking for a new movie?** [Recent movies](CINEMA.md) lists films dated within the past 180 days in selected U.S. Apple charts. These listings may require a rental or purchase.[17] Neither browser guide adds subscription programs, store pages or trailers as playable entries. A listed date is not proof of availability in your region.

## Change the mix

Edit the inputs, **not** `tv.m3u`, `phone.m3u`, `releases.json`, `recent.json`, `websites.json`, `GUIDE.md`, `GAMES.md`, `fixtures.json`, `WATCH.md` or `CINEMA.md`. The playlist and channel guide are published together. If a schedule source is unavailable, the game board keeps its previous dates.

- [`picks.json`](picks.json) — selected live feeds. Copy an entry and supply its public broadcaster page, exact HTTPS HLS URL, station ID, country, language and group (`country`, `sports`, `movies` or `series`). `via: iptv` requires the exact ID and URL to remain in the iptv-org index. `via: publisher` is for a reviewed, direct publisher feed. Check that it plays without a login or special headers first.
- [`stations.json`](stations.json) — additional public stations with a pinned ID, country, channel URL and evidence page. Add only a stable, public HTTPS HLS link after a playback check. The `checked_by` field records the initial test, not a guarantee: `HLS` means a live manifest and a video transport fragment; `Chrome` means an audio/video playback sample; `FFmpeg` means moving video and audio were checked with a native decoder, not necessarily in a browser. Station availability changes with time, location, and browser support. The refresh rechecks the identity and source criteria in [`world.py`](world.py); it does not test every stream again. No country has a per-channel cap.
- A US local affiliate has a distinct station call sign as well as a network ID. The `local_news` and `region` fields distinguish reviewed city streams from a second encode of the same channel. Check the newsroom’s exact public Watch Live page and the feed registry before adding an ID. Scripps, TEGNA and Sinclair list their stations separately.[41][47][56] No similar channel or other regional feed is substituted during a refresh.
- [`world.py`](world.py) — source checks, narrowly permitted broadcast-service HTTPS ports and the optional station-site directory. `owner` and `indexed` require an exact iptv-org channel/URL. `regional` additionally needs the same station, URL, country and verified status in Nexonic; `regional-nx` checks a reviewed Nexonic endpoint. `moved` checks an approved, same-path CDN migration. `doubo` requires the exact Doubo entry; `publisher` is a reviewed broadcaster page. The station metadata and blocks apply across these additions. No community list is imported wholesale.
- [`library.json`](library.json) — selected Internet Archive files and Blender Foundation shorts. Archive entries must still match the upstream URL, identifier, type, duration rules and public-domain/CC0 label. `reviewed_seconds` and `reviewed_label` pin newly checked movie editions. The `holmes` collection has multiple numbered files for one upstream listing; retain the exact source spelling and collection order when adding episodes. Existing episode 1 and episode 23 use their own files. For open shorts, retain the creator page and attribution.[24]
- [`recent.py`](recent.py) — public, noncommercial video feeds only. The dated snapshot in `recent.json` is automatically rebuilt. A candidate must have an approved feed, episode page, publication date and MP4 path. Use the original enclosure without changing tracking paths or removing ads. Never add a private podcast or Club TWiT feed.[14][15]
- [`catalog.py`](catalog.py) and [`catalog.json`](catalog.json) — the topic rules, film genres and dates, named series, matched episode numbers and reviewed science entries. Categories are browsing aids, not ratings. An unreviewed future series mapping fails the build rather than inventing season numbers. A show may contain only some episodes. TVmaze episode data is linked and adapted under CC BY-SA 4.0.[16]
- [`config.json`](config.json) — set minimum input and output counts and exclude channels by station ID (before `@`) or full feed ID. Removing a pick does not block automatic discovery; use `exclude_ids` to keep it out. Edit [`wepa.py`](wepa.py) for the priority order, film decades and shows, and [`sports.py`](sports.py) for sport assignments. The feature-film and classic-show minimums apply across their respective subgroups.

**This repository is public.** Never add account playlists, private or signed links, cookies, passwords or keys. Use a broadcaster's own service if a feed requires sign-in, payment or regional access.

### Browser playback

The candidate page in [`docs/`](docs/) loads `tv.m3u` from the raw URL above and the optional `websites.json` directory and `releases.json` listings from the same branch. For this branch to run on GitHub Pages the player and its inputs must be deployed together. Live streams go straight to their providers. **Load order** accepts only a rearranged copy of the current catalog, not a different set of sources.

Streams play directly from their sources. Some work in a TV app but not a web browser. The player includes the light build of [hls.js 1.7.5](https://github.com/video-dev/hls.js/tree/v1.7.5), with its notices and Apache 2.0 license in **Playlist & guides**. See the [channel guide](GUIDE.md) for individual credits.

### Refresh and checks

[GitHub Actions](.github/workflows/refresh.yml) runs daily at **09:43 UTC**, on changes to the inputs or builder on `main`, and on **Run workflow**. An unchanged build makes no commit. To build locally, use Python 3.11+ and Node.js 22+ for the player tests:

```sh
python -m unittest -v
node --test test_teams.cjs
node --test test_library.cjs
python recent.py
python mix.py
python games.py
python watch.py
```

For the playlist, a failed download, invalid input, stale station report, missing group minimum, duplicate output ID or loss of more than 15% of total entries or live stations stops publication. The previous GitHub files remain available. Inspect the failing run before lowering limits. Scheduled times can vary; the workflow status shows the most recent run.

`games.py` separately reads daily public ESPN scoreboards. It checks the league and date, converts to Eastern time, and keeps the old dated board if a schedule source fails. A sports-data outage need not stop a good TV refresh. The same three-day window is saved as `fixtures.json` without live status or media URLs. Team IDs and links are in the player’s `clubs` block and [team directory](TEAMS.md); review them for roster changes between seasons. `sports.py` assigns known station IDs to sports groups; new sports stations appear under Mixed events until categorized. To build the board locally you need the America/New_York time-zone database (install the Python `tzdata` package if absent).

The job reads directories and requests a small byte range to check the file type of new episode URLs. It does not download full episodes. New or changed files must pass the MP4 header check. This is not a playback test. Only RSS programs in the latest 42 Eastern dates can appear in the recent feed groups. The separately curated science videos are dated pins; a publisher may list fewer. On a failed episode refresh the job keeps the previous snapshot, still applying the date cutoff. The two external release guides keep their last dates on a failed listing refresh. Check the run summary for warnings.

The live selection is independent of the release guides. It uses upstream health reports for the automatic live lineup and pinned, locally sampled additions. The optional directory filters closed, adult-marked, replaced and blocked station records, requires a plain HTTPS website and removes already listed station IDs. The remaining website links are provided as leads only. No station site is contacted when browsing the directory. It does **not** replay every feed or recheck every manual selection daily. Availability can vary by device, location and time. No video is stored, relayed or re-encoded here.

### Where the listings come from

- [Nexonic IPTV](https://github.com/nexonic-technologies/nexonic-iptv) — [station report](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/reports/channels.json) and selected records from the [film](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/vod/movies.m3u) and [series](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/vod/series.m3u) catalogs. [Data: CC0](https://github.com/nexonic-technologies/nexonic-iptv/blob/main/data/LICENSE). We use the [evidence-bearing tier](https://github.com/nexonic-technologies/nexonic-iptv/blob/main/docs/SOURCE_POLICY.md), including automated domain matches. The [verified playlist](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/verified.m3u) is also a health signal for separately selected public feeds. Neither a technical check nor a directory license establishes rights in a broadcast.[6][7][28]
- Adapted links from [Doubo Public Channel Directory](https://github.com/streamline-iptv/iptv-playlists), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filter and match exact links to stations, sample media, remove duplicates and regroup by country. The license covers selection of links, not the underlying streams.[25][26]
- The player embeds flags rasterized from [flag-icons](https://github.com/lipis/flag-icons), version 7.10.0. Its MIT notice is in **Playlist & guides**.[27]
- [iptv-org/iptv](https://github.com/iptv-org/iptv) — [global playlist](https://iptv-org.github.io/iptv/index.m3u) for matching approved selections and excluding flagged URLs. [iptv-org/database](https://github.com/iptv-org/database) — countries, station metadata, categories and blocklist. [Playlist license](https://github.com/iptv-org/iptv/blob/master/LICENSE) · [Database license](https://github.com/iptv-org/database/blob/master/LICENSE).[8][9]
- Direct publisher pages, including sports and regional news, are linked by title in the [guide](GUIDE.md). Internet Archive license labels are contributor-supplied metadata, not an independent rights determination. Blender Foundation open films link to the unmodified published files; the guide credits the source and its license label for each work.
- [TWiT.tv](https://twit.tv) · [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) and [Democracy Now!](https://www.democracynow.org) · [CC BY-NC-ND 3.0 US](https://creativecommons.org/licenses/by-nc-nd/3.0/us/). Full public video episodes are linked without modification. This is an independent, unofficial, noncommercial playlist, not an affiliated app or a subscription service.[14][15]
- Additional open shorts: **Sintel** © Blender Foundation · [durian.blender.org](https://durian.blender.org/), **Elephants Dream** © 2006 Blender Foundation · [blender.org](https://www.blender.org/) and **Tears of Steel** © Blender Foundation · [tearsofsteel.org](https://www.tearsofsteel.org/). The original releases include credits. Respectively [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), [CC BY 2.5](https://creativecommons.org/licenses/by/2.5/) and [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).[18][19][20]
- Archive title corrections: the Griffith file here is *Scarlet Days* (1919), not the 1945 *Scarlet Street*.[39][44] The 1960 recording of *The Bat* opens under *The Dow Hour of Great Mysteries*, season 1 episode 1. Its Archive source and original media ID are unchanged.[40][89]
- The Daily Dweebs © Blender Foundation, available under attribution as listed by Blender. Film years follow the studio’s filmography, not the upload timestamps.[31][32] The Cameraman’s Revenge dates to 1912.[36]
- Skywatching: **Courtesy NASA/JPL-Caltech**.[29][35]
- Earth science shorts: **NASA**.[30][33][34] These are links to intact public educational videos for personal viewing, not a claim of endorsement. Preserve individual credits; rights in third-party contributions may differ.
- The archival selection focuses on early releases and cross-references later titles with public-domain catalogs. The U.S. status of a historical work does not establish the status of every version, score or restoration. Omit uncertain editions and check rights before reuse.[21][22][23]

Directory licenses do not transfer rights to broadcasts, films, trademarks or logos. Respect each source's terms. To report a broken or inappropriate listing or request removal, [open an issue](https://github.com/pimentelaj/canal-mix/issues) with the title and public source page. Do not post private URLs.

## Sources

[1] https://litiptv.com/faq — Lit IPTV · Help and M3U import
[2] https://litiptv.com/features/watch-movies-on-iptv — Lit IPTV · On-demand content
[3] https://www.nfl.com/watch/nfl-channel-live — NFL · NFL Channel FAQ
[4] https://www.pgatour.com/products/fast-channels — PGA TOUR · Free viewing options
[5] https://www.dazn.com/en-US/help/articles/36059662270877-fifa-is-now-on-dazn — DAZN · FIFA+
[6] https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/docs/TIERS.md — Nexonic · Data tiers
[7] https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/data/LICENSE — Nexonic · CC0 data license
[8] https://github.com/iptv-org/iptv/blob/master/LICENSE — iptv-org · Playlist license
[9] https://github.com/iptv-org/database/blob/master/LICENSE — iptv-org · Database license
[10] https://litiptv.com/features/watch-live-sports-on-iptv — Lit IPTV · Live sports and guide coverage
[11] https://litiptv.com/guides/how-to-organize-iptv-channels — Lit IPTV · Channel groups
[12] https://www.nfl.com/ways-to-watch/team-schedule — NFL · Team schedules and viewing options
[13] https://www.espn.com/where-to-watch — ESPN · Listings by league and network
[14] https://twit.tv/about/license — TWiT.tv · Public show licensing
[15] https://www.democracynow.org/education/resources — Democracy Now! · Noncommercial reuse
[16] https://www.tvmaze.com/api — TVmaze · Schedule API and attribution
[17] https://itunes.apple.com/us/rss/topmovies/limit=200/json — Apple · U.S. movie charts
[18] https://durian.blender.org/sharing — Blender Foundation · Sintel licensing and attribution
[19] https://orange.blender.org/blog/creative-commons-license-2 — Blender Foundation · Elephants Dream license
[20] https://video.blender.org/api/v1/videos/8533ea43-4271-4a57-9694-e9d0b35e1aa1 — Blender Foundation · Tears of Steel release notes
[21] https://blogs.loc.gov/copyright/2025/12/lifecycle-of-copyright-1930-works-in-the-public-domain — Library of Congress · 1930 works and U.S. public domain
[22] https://commons.wikimedia.org/wiki/User:Spinster/WikiFlix/All — Wikimedia Commons · WikiFlix directory
[23] https://en.wikipedia.org/wiki/List_of_films_in_the_public_domain_in_the_United_States — U.S. public domain films · Additional references
[24] https://archive.org/details/SherlockHolmes1954 — Sherlock Holmes (1954) · Collection
[25] https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/main/POLICY.md
[26] https://raw.githubusercontent.com/streamline-iptv/iptv-playlists/main/LICENSE-DATA.md
[27] https://www.npmjs.com/package/flag-icons
[28] https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/verified.m3u
[29] https://www.jpl.nasa.gov/jpl-image-use-policy
[30] https://www.nasa.gov/nasa-brand-center/images-and-media
[31] https://studio.blender.org/films
[32] https://video.blender.org/api/v1/videos/7b2eff2a-35f2-4403-9d88-d0dd6e4b5ba1
[33] https://science.nasa.gov/svs/earth-data-user-roffs-fishing
[34] https://science.nasa.gov/svs/why-is-nasa-tracking-seaweed-from-space-101
[35] https://science.nasa.gov/skywatching/whats-up
[36] https://www.acmi.net.au/works/100380--the-cameramans-revenge
[39] https://archive.org/details/ScarletStreet_546
[40] https://archive.org/details/TheBat1960
[41] https://scripps.com/our-brands/local-media
[42] https://www.wusa9.com/watch
[44] https://guides.loc.gov/latinx-film-guide/alphabetical-filmography
[47] https://www.tegna.com/brands
[54] https://wjla.com/watch
[56] https://sbgi.net/newsletters
[86] https://www.wtvr.com/live
[89] https://en.wikipedia.org/wiki/Dow_Hour_of_Great_Mysteries
