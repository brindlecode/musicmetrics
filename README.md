# MusicMetrics

> Live music charts & streaming statistics for every country — YouTube, Apple Music, Deezer, Shazam (and optionally Last.fm) — plus the cross-platform **Global 200**. https://musicmetrics.net

## How it works

```
GitHub Actions (daily)                                      Netlify (static hosting)
  scripts/fetch-youtube.js  ─┐                                        ▲
  scripts/fetch-apple.js    ─┼─► store/raw ─► scripts/build-data.js ─┤  hugo --minify ─► public/ ─► netlify deploy
  scripts/fetch-deezer.js   ─┤              (history, Global 200,     │
  scripts/fetch-shazam.js   ─┤               artists, songs, weekly)  │
  scripts/fetch-lastfm.js   ─┘                                        └─► data/*.json (generated, not committed)
```

- **Static site generator:** Hugo extended 0.142 — pages for charts, countries, artists, songs and weekly recaps are generated from `data/*.json` by content adapters (`content/_gen/**/_content.gotmpl`), so no content files are committed per artist/song.
- **History:** `store/history/*.json` keeps every chart position for 14 days (older days are folded into peak/days counters) → movement arrows, NEW/RE, peak, days on chart, weekly recaps.
- **YouTube daily views:** view-count snapshots every day (`store/history/youtube_views/*.json`, split in 16 files to stay under GitHub's 100 MB file limit).
- **Languages:** English at `/`, plus `/tr/ /es/ /pt/ /de/ /fr/ /ja/` (UI strings in `i18n/`, static pages in `content/<lang>/`).
- **SEO/AEO/GEO:** localized titles & descriptions, hreflang, canonical, JSON-LD (Organization, WebSite+SearchAction, BreadcrumbList, ItemList, Dataset, MusicGroup, MusicRecording, Article, FAQPage), answer boxes, `llms.txt` with live data, sitemap per language (split into 40,000-URL files when larger), IndexNow ping. `robots.txt` welcomes search engines and AI search/assistant crawlers and restricts a few bandwidth-heavy commercial crawlers (see **BOT_TRAFFIC_POLICY.md**).

- **Storage:** `store/` lives on the `store` branch (one fresh commit per day, so history never piles up; daily backups are kept 30 days as workflow artifacts). Check it out with `git worktree add store store` for local work. It holds: `history/` (positions), `catalog/` (every song & artist that ever charted, split in `songs/` 16 files and `artists/` 4 files to stay under GitHub's 100 MB file limit — pages stay online for 180 days after they leave the charts), `charts/` (last good copy of every chart, used if a source fails), `weekly/` (weekly recap archive), `cache/`. `data/` is regenerated from it on every build (`node scripts/build-data.js --offline` needs no network).
- **Schedule (nightly update):** starts every night at **02:00 Türkiye time** (23:00 UTC). GitHub's own `schedule` trigger is unreliable (in Nov–Dec 2026 it fired 3–14 hours late, and on 2026-12-01 not at all), so a Claude Code scheduled task calls `workflow_dispatch` at 02:00 TSİ. The workflow's crons (02:07, 04:37, 07:17 TSİ) are only backups: its `gate` job skips them when a run since the last 02:00 TSİ is already running or has succeeded, and runs them when tonight's run is missing or failed. Start a run by hand any time with *Actions → Update charts & deploy → Run workflow*.

## Data sources (all free)

| Source | Key needed | Script |
|---|---|---|
| YouTube Data API v3 (trending music in every region, views of up to 60,000 videos incl. every music video on known artist channels, channels) — free quota, never billed; capped at 5,000 of 10,000 units/day | `YOUTUBE_API_KEY` | `fetch-youtube.js` |
| Apple Music "Most Played" RSS (songs + albums) + iTunes top songs, ~170 storefronts | no | `fetch-apple.js` |
| Deezer API (Deezer Charts playlists, artist fans) | no | `fetch-deezer.js` |
| Shazam charts — the public CSV behind "Download CSV" on shazam.com/charts (`/services/charts/csv/top-200/<country>`), countries from `/services/charts/locations`: world + 70 countries, top 200, songs ranked by Shazams over the past 7 days. Rank/artist/title only (artwork is taken from the other platforms); own charts and song positions, **not** part of the Global 200 (weight 0). Unofficial endpoint: if it fails, the last good copy is kept for 5 days | no | `fetch-shazam.js` |
| Wikidata (Spotify artist ids, P1902, CC0 — weekly; used only for direct Spotify links and the click-to-load official embed, no Spotify data is collected) | no | `fetch-wikidata-spotify.js` |
| Spotify weekly charts — CSVs downloaded **by hand** from charts.spotify.com ("Download CSV") into `spotify/weekly/`; top 20 songs / top 10 artists shown, no stream counts, not part of the Global 200. Owner checklist and upload link: `/admin/` | no | `scripts/lib/spotify-weekly.js` |
| Last.fm API (optional) | `LASTFM_API_KEY` | `fetch-lastfm.js` |

## Repository secrets (Settings → Secrets and variables → Actions)

| Secret | Required | What |
|---|---|---|
| `YOUTUBE_API_KEY` | yes | Google Cloud → YouTube Data API v3 key |
| `NETLIFY_AUTH_TOKEN` | yes | https://app.netlify.com/user/applications → Personal access tokens |
| `NETLIFY_SITE_ID` | yes | `01306bca-34a8-4f76-996a-3f6c3e92b6b7` (musicmetrics-net) |
| `LASTFM_API_KEY` | optional | https://www.last.fm/api/account/create |

**Live site guard.** Only GitHub Actions deploys the site; Netlify's own Git builds must stay stopped (Netlify → Build & deploy → Stop builds); `scripts/check-live.js` turns them off through the Netlify API whenever it finds them on. After each deploy, `scripts/check-live.js verify` makes sure our deploy is the published one and that `https://musicmetrics.net/build.txt` shows this run. Every 3 hours `.github/workflows/site-watch.yml` re-publishes the latest "Charts update" deploy if anything else is in production, and opens an issue.

## Monetization & tracking settings (`hugo.toml` → `[params]`)

- `advertising.*` — all advertising (Adsterra now, AdSense later): master switch, provider, units, placements, consent. See **ADVERTISING_CONFIGURATION.md** (switches), **ADSTERRA_INTEGRATION.md** (how it works, owner checklist), **ADVERTISING_ROLLBACK.md** (emergency stop). Ads only load after the visitor accepts advertising cookies in the consent banner, only on eligible pages (`layouts/partials/advertising/eligibility.html`), max 2 per page. Tests: `node scripts/test-advertising.js public` (Playwright, mocked ad scripts).
- `ads.adsenseClient` — AdSense publisher id: feeds `/ads.txt` and the `google-adsense-account` verification meta tag. The AdSense ad script only loads when `advertising.adsense.enabled = true` and `advertising.provider = "adsense"` (off while the site is not approved).
- `affiliate.appleToken`, `affiliate.amazonTag`, `affiliate.ticketsUrl` — added to every Listen/Buy button.
- `analytics.googleTag` (Google tag from the GA4 data stream; replaces `analytics.ga4`), `analytics.ga4`, `analytics.clarity`, `analytics.cloudflare`; `verify.google`, `verify.bing`, `verify.yandex`.

## Local development

```bash
node scripts/fetch-apple.js && node scripts/fetch-deezer.js && node scripts/fetch-shazam.js   # no keys needed
YOUTUBE_API_KEY=xxx node scripts/fetch-youtube.js
node scripts/build-data.js            # add --offline to skip Deezer artist lookups
hugo server                           # http://localhost:1313
```

Simulate another day for history testing: `MM_NOW=2026-01-02T10:00:00Z node scripts/build-data.js --offline`.

## License

Code: MIT. Chart data belongs to the respective platforms; MusicMetrics is not affiliated with YouTube, Apple, Deezer, Spotify or Last.fm.
