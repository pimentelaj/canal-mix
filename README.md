# WEPA

**In the WEPA PC player**, open **Live TV → country → category**. Select **All channels** for the full list. Search stations directly or choose **Local news → State** in the United States.

**Sports → sport → league → team** opens team schedules and viewing options. **Movies** contains films first released in 2000 or later. **TV Shows** keeps recent programs and classic series separate. **Library** searches the combined catalog.

[Recent series](WATCH.md) · [Recent movies](CINEMA.md) · [Find a team](TEAMS.md) · [Three-day game board](GAMES.md) · [Browse the channel guide](GUIDE.md) · [Refresh status](https://github.com/pimentelaj/canal-mix/actions/workflows/refresh.yml)

**Lit IPTV** uses a flat playlist. The link below follows the current `main` branch; changes in a local preview do not appear at that URL.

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
- The country total counts distinct feeds from that origin, including specialist channels. Select **Sports** for local sports channels when listed. **Guide** means there is no dedicated local feed here. Use **Teams & guides** for the regional directory or the main **Sports** tab to browse worldwide. Part-time stations may be off air.
- **Station sites** opens a separate directory. It lists external broadcaster websites, not guaranteed live players. Countries without an eligible feed are marked **Web** below the live list. Links aren't opened until selected and never enter a playlist. This directory is based on public station metadata, not a review of every website.[9]
- **Save country M3U** includes every channel from that country even if a search is active. Under **Playlist & guides**, select **Save live TV by country** for one group per live origin, or **Save full M3U** for the complete catalog with specialist groups. File exports are snapshots, not auto-updating URLs.
- **By category ↓** saves the selected country as a dedicated M3U with one group for each subject. It includes every live channel from that origin, including the specialist groups. Changing the state, category, or search does not shorten the file. All news is a combined filter, not a second copy of a channel.
- **Phone or tablet:** the full playlist separates countries into topic groups. For fewer groups, **Save phone M3U** ([phone.m3u](phone.m3u)) keeps a single entry per stream and adds searchable labels such as `Local news · CBS News Boston` inside ordinary country groups. The same sports stations appear under `Sports · …` in this version. Choose one file, not both.
- Lit uses playlist categories and has a Favorites filter.[1][10][11] Its menus need not reproduce the browser’s nested folders. If a count is low, check the selected source, turn off Favorites and clear any search. The **United States** group excludes U.S. stations filed under sports, live movies or live series. Search all channels to find those stations. Do not delete your account to update a playlist.

| Full M3U groups | What to look for |
|---|---|
| Country · category | For example, `Dominican Republic · News` or `United States · Local news`. A country gets a Sports group only when it has a dedicated feed. |
| Sports · NFL, Sports · GOLF, Sports · Soccer, and other sports groups | Separate sports directory. Each country shortcut points to the exact same channel as its sports listing. |
| 05.01–05.02 Live movies and series | Scheduled broadcasts. Tune in to what is playing now. |
| Movies · genre and Movies · Shorts · genre | Original release year 2000 or later. Features first in WEPA, with a separate format filter for short films. |
| TV Shows · genre · series | Available episodes grouped by series. Numbered shows sort in season and episode order; news, technology and science programs sort by date. |

`tv.m3u` adds one shortcut per sports station. The `shortcut.` ID carries `x-wepa-ref` with the original ID and reuses the same URL. These are not additional channels. Some players may merge them. WEPA, `phone.m3u`, the live-only file and the single-country downloads count each source once. The scheduled film and series channels still follow their own timetables.

League folders do not include every game or subscription network. For example, NFL Channel has replays and coverage, not live NFL games.[3] [PGA TOUR's free viewing options](https://www.pgatour.com/products/fast-channels) and [FIFA+ on DAZN](https://www.dazn.com/en-US/help/articles/36059662270877-fifa-is-now-on-dazn) are separate provider options, not promises of live rights in this playlist.[4][5]

### Pick a team or game

- **Inside Lit:** look for groups such as `Sports · NFL` and `Sports · GOLF`. Lit reads playlist groups and available guide data.[10][11] Team lookup runs in WEPA, not in the flat playlist. NFL Channel carries coverage and replays, not live NFL games or NFL Network.[3]
- **Inside WEPA:** open **Sports → Football → NFL → Washington Commanders**, or **Sports → Soccer → Chile → Colo Colo**. Search by team across leagues. The directory has 443 team records in 20 leagues. The six LIDOM teams have separate links to official pages, not in-player live listings.[97] Golf separates 30A Golf Kingdom from tournament guides. A play icon means a channel, not a guarantee that it carries a particular event.
- **Live team checks on this computer:** with Python 3.11+ and time-zone data, run `python localtv.py` from the project and open the printed loopback address. `--chrome` opens Chrome on Windows. The companion reads public schedules for listed teams only and stops after 30 minutes without requests. It is not an IPTV server. If current data is unavailable, WEPA shows a dated listing or the official guide, never an assumed live game.
- **Selecting a team:** only a fresh in-progress game and a corresponding U.S. feed can trigger playback. An explicit CBS Sports Golazo listing can use that soccer channel; CBS Sports HQ and NFL Channel never stand in for game networks. To use your own authorized coverage, select **Use my channel for this game** and choose a trusted local M3U. Only an unambiguous exact network name and a plain HTTPS HLS URL are eligible. Confirm the host for this game. The file is not uploaded or stored, and the choice expires when the page reloads. Playback connects directly to the provider. No private or credential-bearing playlist belongs in this repository.
- **On a phone or computer:** [pick a team](TEAMS.md) or use the [game board](GAMES.md). NFL names in the directory link to the league’s viewing guide. The other scheduled leagues use ESPN team fixtures or schedules.[12][13] Check the provider’s regional and subscription requirements.
- **Times and networks:** the game board covers three Eastern dates for the listed leagues, not live scores. A network listing isn't a stream. A regional newscast or sports recap is not labeled as live game access. Off-season leagues can have no games in the window.
- **Local sports guides:** The Dominican directory includes LIDOM teams and the national soccer calendar.[97][115]
- Colombia has DIMAYOR fixtures. Ecuador links to LigaPro standings and Chile links to the national team calendar.[116][117][118]
- The US mixed-events group includes WOTM’s AHSAA TV Network for Alabama high school sports.[114]

### Watch on demand

Lit supports on-demand media from playlists.[2] Some players show the files under groups rather than a separate library. The playlist does not supply an in-app program schedule or guarantee artwork, episode matching, full seasons or 24-hour availability.

**Play in WEPA** lists direct media. Pick **Feature films** for movies of at least 40 minutes, then filter by genre, year or language. Try **Spanish** for *La Educación Prohibida*. The original release must be from 2000 onward. This rule does not remove TV episodes or change a live channel’s schedule. **On Tubi ↗** links separately to provider pages, including *Kill Will* and *Escape del pasado*.[98][99]

See [recent additions](https://tubitv.com/category/recently_added) for more titles.[103] Availability may vary. **New releases ↗** is a separate, date-stamped guide. It never adds store, provider or episode pages to the playlist.

**Looking for a new series?** Open [Recent series](WATCH.md) for series and season premieres or the latest episode of a returning show. The guide filters U.S. and international web schedules to English and Spanish and uses the past 14 Eastern dates. The title opens the TVmaze episode listing; where available, a linked network opens a provider page. Check local access there. The filtered schedule is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).[16]

**Looking for a new movie?** [Recent movies](CINEMA.md) lists editions dated within the past 180 days in selected U.S. Apple charts. These listings may require a rental or purchase.[17] Neither browser guide adds subscription programs, store pages or trailers as playable entries. A listed date is not proof of availability in your region.

The release guide filters known older works and labeled reissues. For example, a 2026 listing for a restored film describes the 1971 original, so the guide excludes that edition.[119][120] The separate playable catalog requires a reviewed original year for every film.

## Change the mix

Edit the inputs, **not** `tv.m3u`, `phone.m3u`, `releases.json`, `recent.json`, `websites.json`, `GUIDE.md`, `GAMES.md`, `fixtures.json`, `WATCH.md` or `CINEMA.md`. The playlist and channel guide are published together. If a schedule source is unavailable, the game board keeps its previous dates.

- [`picks.json`](picks.json) — selected live feeds. Copy an entry and supply its public broadcaster page, exact HTTPS HLS URL, station ID, country, language and group (`country`, `sports`, `movies` or `series`). `via: iptv` requires the exact ID and URL to remain in the iptv-org index. `via: publisher` is for a reviewed, direct publisher feed. Check that it plays without a login or special headers first.
- [`stations.json`](stations.json) — additional public stations with a pinned ID, country, channel URL and evidence page. Add only a stable, public HTTPS HLS link after a playback check. The `checked_by` field records the initial test, not a guarantee: `HLS` means a live manifest and a video transport fragment; `Chrome` means an audio/video playback sample; `FFmpeg` means moving video and audio were checked with a native decoder, not necessarily in a browser. Station availability changes with time, location, and browser support. The refresh rechecks the identity and source criteria in [`world.py`](world.py); it does not test every stream again. No country has a per-channel cap.
- A US local affiliate has a distinct station call sign as well as a network ID. The `local_news` and `region` fields distinguish reviewed city streams from a second encode of the same channel. Check the newsroom’s exact public Watch Live page and the feed registry before adding an ID. Scripps, TEGNA and Sinclair list their stations separately.[41][47][56] No similar channel or other regional feed is substituted during a refresh.
- [`world.py`](world.py) — source checks, narrowly permitted broadcast-service HTTPS ports and the optional station-site directory. `owner` and `indexed` require an exact iptv-org channel/URL. `regional` additionally needs the same station, URL, country and verified status in Nexonic; `regional-nx` checks a reviewed Nexonic endpoint. `moved` checks an approved, same-path CDN migration. `doubo` requires the exact Doubo entry; `publisher` is a reviewed broadcaster page. The station metadata and blocks apply across these additions. No community list is imported wholesale.
- [`films.json`](films.json) — reviewed movie editions. Check the original release date, source, complete file, permission and license URL. Confirm the runtime, sample both tracks and review the `binding()` fingerprint in [`modern.py`](modern.py) before adding it to [`film-reviews.json`](film-reviews.json). The daily job never approves a new movie. A fingerprint detects changes, not copyright status. Never accept an entire upload collection.
- [`library.json`](library.json) — selected TV files and Blender Foundation shorts. The Archive TV selections must still match the upstream URL, identifier, type, duration rules and public-domain/CC0 label. The `holmes` collection has separate numbered files; retain the source spelling, episode order and the independent files for episodes 1 and 23.[24]
- [`recent.py`](recent.py) — public, noncommercial video feeds only. The dated snapshot in `recent.json` is automatically rebuilt. A candidate must have an approved feed, episode page, publication date and MP4 path. Use the original enclosure without changing tracking paths or removing ads. Never add a private podcast or Club TWiT feed.[14][15]
- [`catalog.py`](catalog.py) and [`catalog.json`](catalog.json) — the topic rules, film genres and dates, named series, matched episode numbers and reviewed science entries. Categories are browsing aids, not ratings. An unreviewed future series mapping fails the build rather than inventing season numbers. A show may contain only some episodes. TVmaze episode data is linked and adapted under CC BY-SA 4.0.[16]
- [`config.json`](config.json) — keep `modern` enabled and set input and output minimums. Use `exclude_ids` for a whole station or an exact feed. Edit [`wepa.py`](wepa.py) for priority order and [`sports.py`](sports.py) for sport assignments. Movie, episode and recent-program minimums are independent. Shorts cannot satisfy the feature minimum.

**This repository is public.** Never add account playlists, private or signed links, cookies, passwords or keys. Use a broadcaster's own service if a feed requires sign-in, payment or regional access.

### Browser playback

The browser player in [`docs/`](docs/) loads `tv.m3u` from the raw URL above and the optional `websites.json` directory and `releases.json` listings from the same branch. The local launcher uses the files on your PC instead. Live streams go straight to their providers. **Load order** accepts only a rearranged copy of the current catalog, not a different set of sources.

Streams play directly from their sources. Some work in a TV app but not a web browser. The player includes the light build of [hls.js 1.7.5](https://github.com/video-dev/hls.js/tree/v1.7.5), with its notices and Apache 2.0 license in **Playlist & guides**. See the [channel guide](GUIDE.md) for individual credits.

### Refresh and checks

[GitHub Actions](.github/workflows/refresh.yml) runs daily at **09:43 UTC**, on changes to the inputs or builder on `main`, and on **Run workflow**. An unchanged build makes no commit. To build locally, use Python 3.11+ and Node.js 22+ for the player tests:

```sh
python -m unittest -v
node --test test_teams.cjs
node --test test_library.cjs
node --test test_next.cjs
python recent.py
python mix.py
python games.py
python watch.py
```

A partial download, stale station report, duplicate ID, altered shortcut or missing minimum stops the build. The loss checks compare distinct entries and live stations separately, rejecting drops over 15%. Only the intentional migration of dated pre-2000 films is excluded from the comparison. The workflow tests the player again on the regenerated files before committing. The scheduled job updates the published branch, not an already downloaded local snapshot.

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
- *Hacking at Leaves* premiered in 2024. The filmmaker released it for public viewing on the Internet Archive in 2025; the file name is not the film year.[94][95][101]
- *Lights, Camera, Action! Moviemaking Mania* is the complete short, linked as released by Alderson Productions; see the source for its music exceptions.[100]
- **Independent films:** use the unmodified edition for personal, noncommercial viewing. The movie card links to the release and use terms. The [guide](GUIDE.md) includes creator credits and supporting notices; **Archived notice** identifies a historical publisher page. Do not use a mirror’s newer tag to override the original terms. No public performance, music extraction, editing or rebroadcast rights are implied.
- For *Sita Sings the Blues*, Nina Paley’s waiver does not cover the songs separately. Keep the music within the original film.[112] *The Tunnel* here is only the Peer to Peer edition under its 2011 notice.[113]
- **The Daily Dweebs** © Blender Foundation. Film years follow the studio’s releases, not the upload timestamps.[31][32]
- **The Bat** is a 1960 TV episode of *The Dow Hour of Great Mysteries*, not a movie.[40][89]
- Skywatching: **Courtesy NASA/JPL-Caltech**.[29][35]
- **NASA:** *Planetary Defenders* is the feature. *This Is Not an Exercise* is a separate short.[96][102]
- *The Color of Space* and *The Europa Concept* use their original NASA release years.[104][105]
- The NASA Goddard Hubble documentary and *Of Ashes and Atoms* use the original publication records, not later file dates.[106][107]
- *Planet Aqua* ©ESA · European Space Agency. The film is linked intact for educational viewing.[108][109]
- [Europe to the Stars (2012)](https://www.eso.org/public/videos/europe_stars_full/) opens at the European Southern Observatory. The direct file stalled in Chrome, so it is not in the playlist. See ESO’s page for the full credits and CC BY-ND 4.0 terms.[110][111]
- Earth science shorts also link to the original educational media.[30][33][34] Retain individual credits. Third-party contributions may have separate terms. No endorsement is implied.
- No video files are copied or republished. A directory listing, a successful test and permission to redistribute a work are different things. Omit uncertain editions and check individual rights before reuse.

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
[40] https://archive.org/details/TheBat1960
[41] https://scripps.com/our-brands/local-media
[42] https://www.wusa9.com/watch
[47] https://www.tegna.com/brands
[54] https://wjla.com/watch
[56] https://sbgi.net/newsletters
[86] https://www.wtvr.com/live
[89] https://en.wikipedia.org/wiki/Dow_Hour_of_Great_Mysteries
[94] https://monochrom.at/hacking-at-leaves — monochrom · Hacking at Leaves — filmmaker release
[95] https://blog.archive.org/2025/10/15/hacking-at-leaves — Internet Archive · Film premiere and public release
[96] https://plus.nasa.gov/video/planetary-defenders — NASA+ · Planetary Defenders
[97] https://lidom.com/estadisticas/calendario — LIDOM · Calendario de juegos
[98] https://tubitv.com/movies/100055710/kill-will — Tubi · Kill Will
[99] https://tubitv.com/movies/100058803/escape-del-pasado — Tubi · Escape del pasado
[100] https://archive.org/details/aldersonproductions-lightscameraaction — Alderson Productions · Lights, Camera, Action!
[101] https://archive.org/details/hacking_at_leaves_release_version — Internet Archive · Hacking at Leaves release edition
[102] https://images.nasa.gov/details/NHQ_2026_0928_Planetary%20Defenders%20This%20Is%20Not%20an%20Exercise — NASA media library · Planetary Defenders short
[103] https://tubitv.com/category/recently_added — Tubi · Recent additions
[104] https://www.nasa.gov/humans-in-space/nasas-the-color-of-space-documentary-celebrates-black-space-explorers
[105] https://plus.nasa.gov/video/the-europa-concept
[106] https://svs.gsfc.nasa.gov/14193
[107] https://ntrs.nasa.gov/citations/20050092354
[108] https://www.esa.int/media/planet-aqua-solutions-from-space-for-clean-water
[109] https://www.esa.int/terms-and-conditions/terms-and-conditions-for-images-and-videos
[110] https://www.eso.org/public/videos/europe_stars_full
[111] https://eso.org/public/announcements/ann12070
[112] https://www.sitasingstheblues.com/license.html
[113] https://web.archive.org/web/20110706080559/http://www.thetunnelmovie.net/license
[114] https://www.wotm.tv/ahsaa-live
[115] https://www.ligadominicanadefutbol.com/calendario
[116] https://dimayor.com.co/liga-betplay-dimayor
[117] https://ligapro.ec/tabla-de-posiciones
[118] https://laroja.cl/calendarios
[119] https://tv.apple.com/us/movie/ken-russells-the-devils/umc.cmc.5ugtjadatxag2r7mjhhftx58o
[120] https://www.bfi.org.uk/bfi-film-releases/ken-russells-devils
