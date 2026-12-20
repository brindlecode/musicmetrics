# Bot traffic policy (bandwidth protection)

Since December 2026 a few commercial crawlers used most of the Netlify
bandwidth (Legacy Free plan, 100 GB shared by 31 projects). The policy lives in
one file: **`layouts/robots.txt`** (Hugo renders it to `/robots.txt`;
`enableRobotsTXT = true` in `hugo.toml`). There is no Edge Function, no
serverless function, no IP or country block and no change to any page.

## What robots.txt does

| Group | Crawlers | Rule |
|---|---|---|
| A, restricted | `ShapBot`, `ExaSearchBot`, `Epochal-Search`, `DataForSeoBot`, `AwarioBot`, `KeenableBot`, `ElevenlabsCrawler`, `AhrefsBot`, `GPTBot`, `Bytespider`, `Reflectionbot` | `Disallow: /`, one group per crawler |
| B, protected | Googlebot (all Google crawlers incl. `Mediapartners-Google`, `AdsBot-Google`), `bingbot`, `Applebot`, `OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Perplexity-User`, `Claude-SearchBot`, `Claude-User`, social preview bots | unchanged |
| C, watched | `YandexBot`, `Baiduspider`, `Amazonbot`, `meta-webindexer`, `meta-externalagent`, `HatchFeed`, others | unchanged |

Each restricted token was checked on the operator's own crawler page (links
are in the comments in `layouts/robots.txt`), except `Bytespider`: ByteDance
publishes no crawler page, so its token comes from its user agent string and
its compliance is unknown.

The user-initiated fetchers of the same companies are separate tokens and are
not named, so they are not restricted: `Shap-User`, `ExaUser`, `Epochal-User`,
`Keenable-User`, `ElevenlabsBot`, `AhrefsSiteAudit`, `ChatGPT-User`.

robots.txt is a request, not enforcement. A crawler that ignores it keeps
crawling; see "Next steps" below.

## Check before deploying

```bash
hugo --gc --minify          # or the full build in the deploy workflow
python3 -m pip install protego
python3 scripts/check-robots.py public/robots.txt
```

`scripts/check-robots.py` fails if a restricted crawler can fetch any page or
if a protected crawler, a search engine, an ad crawler or the `*` group lost
access to any page, sitemap, `ads.txt` or asset.

## Rollback

robots.txt is the only behaviour change, so rolling back is one file:

1. `git revert <commit that changed layouts/robots.txt>` (or restore the
   previous `layouts/robots.txt` from git history), and
2. run the normal deploy (Actions → *Update charts & deploy* → Run workflow).

Crawlers re-read robots.txt on their own schedule (usually within 24 hours).
Removing a single crawler from the list: delete its `User-agent` / `Disallow`
pair and deploy.

## Monitoring

Netlify → musicmetrics-net → Observability (this plan keeps about one hour):
top user agents by bandwidth, status codes, and top URLs. Look at the same
hour of day each time. Expected after crawlers re-read robots.txt: restricted
crawlers fetch only `/robots.txt`; Googlebot, bingbot, OAI-SearchBot,
PerplexityBot and real browsers unchanged.

Google Search Console: Settings → Crawl stats, Pages (indexing), Performance.
GA4: Acquisition → Traffic acquisition (organic search and referrals from
chatgpt.com, perplexity.ai, claude.ai).

## Next steps that need the owner's approval

- A crawler that keeps coming after 72 hours ignores robots.txt. Blocking it
  needs enforcement outside robots.txt (Netlify traffic rules if the plan has
  them, or a CDN such as Cloudflare in front of Netlify). Both change
  infrastructure and are not done here.
- Unlabelled scrapers (for example an old `Chrome/109` user agent from many
  addresses in one range) cannot be handled by robots.txt at all.
