# Canal Mix

[Find a team](TEAMS.md) · [Three-day game board](GAMES.md) · [Browse the channel guide](GUIDE.md) · [Refresh status](https://github.com/pimentelaj/canal-mix/actions/workflows/refresh.yml)

**One playlist for live television, sports and on-demand viewing.** Copy this entire URL into your player, not the GitHub page address:

```text
https://raw.githubusercontent.com/pimentelaj/canal-mix/main/tv.m3u
```

### Watch in Lit IPTV

1. **iPhone:** Choose **Import M3U Playlist** on the login screen. **Fire TV:** Choose the **M3U playlist** option. Use the playlist URL field, not the Xtream login fields.[1]
2. Paste the URL, name it **Canal Mix** and import. The link needs no username or password. Lit lists one free playlist; save your existing URL and note any favorites before switching.[1]
3. Try **Canal 4 RD**, **Red+** or **30A Golf Kingdom**. The [guide](GUIDE.md) lists the current groups and links to source pages. Use the same URL for future refreshes. If your app caches an older lineup, refresh its source.

| Groups | What to look for |
|---|---|
| 01 Dominican Republic · 02 Colombia | Local television, news and music |
| 03 Sports - … | Separate groups for NFL coverage, soccer, golf, motorsports, combat, bowling, lacrosse, outdoors, news and multisport |
| 04 Movies Live · 05 Series Live | Scheduled programming. Tune in to what is playing now. |
| 06 Movies on Demand · 07 Shows on Demand | Selected classic films, open shorts and individual TV episodes. Start a title when you want. |
| 08 United States · remaining countries A–Z | Other stations grouped by origin, not viewing location |

Each channel appears once. Sports take priority over other genres, then movies, then series, then country. All eligible sports entries are included, but not every game or subscription network. For example, NFL Channel has replays and coverage, not live NFL games.[3] [PGA TOUR's free viewing options](https://www.pgatour.com/products/fast-channels) and [FIFA+ on DAZN](https://www.dazn.com/en-US/help/articles/36059662270877-fifa-is-now-on-dazn) are separate provider options, not promises of live rights in this playlist.[4][5]

### Pick a team or game

- **Inside Lit:** open the `03 Sports` groups. `03 Sports - NFL coverage` has the NFL news and replay channel, not NFL Network. Player categories come from the playlist. A TV schedule in Lit also depends on compatible guide data.[3][10][11]
- **On a phone or computer:** [pick a team](TEAMS.md) to open its current schedule, or choose a matchup on the [game board](GAMES.md). NFL names open the league's viewing guide. Other team links open ESPN schedules or fixtures. Check local availability and any subscription requirement at the provider.[12][13]
- **Times and networks:** the game board covers three Eastern dates for the listed leagues, not live scores. A network listing isn't a stream. A regional newscast or sports recap is not labeled as live game access. Off-season leagues can have no games in the window.

### Watch on demand

Lit supports on-demand media from playlists.[2] Some players show the files under groups rather than a separate library. The playlist does not supply an in-app program schedule or guarantee artwork, episode matching, full seasons or 24-hour availability.

## Change the mix

Edit the inputs, **not** `tv.m3u`, `GUIDE.md` or `GAMES.md`. The playlist and channel guide are published together. If a schedule source is unavailable, the game board keeps its previous dates.

- [`picks.json`](picks.json) — selected live feeds. Copy an entry and supply its public broadcaster page, exact HTTPS HLS URL, station ID, country, language and group (`country`, `sports`, `movies` or `series`). `via: iptv` requires the exact ID and URL to remain in the iptv-org index. `via: publisher` is for a reviewed, direct publisher feed. Check that it plays without a login or special headers first.
- [`library.json`](library.json) — selected Internet Archive files and Blender Foundation shorts. Archive entries must still match the upstream URL, identifier, type, duration rules and public-domain/CC0 label. Title labels are editable. For shorts, retain the creator page and attribution.
- [`config.json`](config.json) — set minimum input and output counts and exclude channels by station ID (before `@`) or full feed ID. Removing a pick does not block automatic discovery; use `exclude_ids` to keep it out. To change the order or labels, edit `GROUPS` in [`mix.py`](mix.py) and update the corresponding minimums and tests.

**This repository is public.** Never add account playlists, private or signed links, cookies, passwords or keys. Use a broadcaster's own service if a feed requires sign-in, payment or regional access.

### Refresh and checks

[GitHub Actions](.github/workflows/refresh.yml) runs daily at **09:43 UTC**, on changes to the inputs or builder on `main`, and on **Run workflow**. An unchanged build makes no commit. To build locally, use Python 3.11+:

```sh
python -m unittest -v
python mix.py
python games.py
```

For the playlist, a failed download, invalid input, stale station report, missing group minimum, duplicate output ID or loss of more than 15% of the entries stops publication. The previous GitHub files remain available. Inspect the failing run before lowering limits. Scheduled times can vary; the workflow status shows the most recent run.

`games.py` separately reads daily public ESPN scoreboards. It checks the league and date, converts to Eastern time, and keeps the old dated board if a schedule source fails. A sports-data outage need not stop a good TV refresh. The team directory links to external schedules and is maintained separately. `sports.py` assigns known station IDs to sports groups; new sports stations appear under Multisport until categorized. To build the board locally you need the America/New_York time-zone database (install the Python `tzdata` package if absent).

The job downloads listings, not video. It uses upstream health reports for the automatic live lineup. It does **not** replay every feed or recheck every manual selection daily. Availability can vary by device, location and time. No video is stored, relayed or re-encoded here.

### Where the listings come from

- [Nexonic IPTV](https://github.com/nexonic-technologies/nexonic-iptv) — [station report](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/reports/channels.json) and selected records from the [film](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/vod/movies.m3u) and [series](https://raw.githubusercontent.com/nexonic-technologies/nexonic-iptv/main/playlists/vod/series.m3u) catalogs. [Data: CC0](https://github.com/nexonic-technologies/nexonic-iptv/blob/main/data/LICENSE). We use the [evidence-bearing tier](https://github.com/nexonic-technologies/nexonic-iptv/blob/main/docs/SOURCE_POLICY.md), including automated domain matches, not the general community list. Automated matches are not individual rights reviews.[6][7]
- [iptv-org/iptv](https://github.com/iptv-org/iptv) — [global playlist](https://iptv-org.github.io/iptv/index.m3u) for matching approved selections and excluding flagged URLs. [iptv-org/database](https://github.com/iptv-org/database) — countries, station metadata, categories and blocklist. [Playlist license](https://github.com/iptv-org/iptv/blob/master/LICENSE) · [Database license](https://github.com/iptv-org/database/blob/master/LICENSE).[8][9]
- Direct publisher pages, including sports and regional news, are linked by title in the [guide](GUIDE.md). Internet Archive license labels are contributor-supplied metadata, not an independent rights determination. Blender Foundation open films link to the unmodified published files; the guide credits the source and its license label for each work.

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
