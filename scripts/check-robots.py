"""Check the generated robots.txt: restricted crawlers are blocked everywhere, protected
crawlers (search engines, ad crawlers, AI search and user agents, social previews) keep
full access, and the * group keeps its rules. See BOT_TRAFFIC_POLICY.md.
Usage: python3 scripts/check-robots.py public/robots.txt   (needs: pip install protego)"""
import sys, json
from protego import Protego

path = sys.argv[1]
txt = open(path, encoding="utf-8").read()
rp = Protego.parse(txt)

BASE = "https://musicmetrics.net"
CONTENT = ["/", "/songs/sezen-aksu-son-bakis/", "/artists/myke-towers/", "/tr/countries/tr/",
           "/ja/songs/david-guetta-flames/", "/charts/global/", "/charts/youtube/most-viewed/",
           "/charts/apple-music/us/", "/charts/spotify/", "/weekly/", "/es/charts/deezer/es/",
           "/sitemap.xml", "/tr/sitemap.xml", "/ads.txt", "/llms.txt", "/search-index.json",
           "/css/main.min.abc.css", "/js/main.min.abc.js", "/fonts/archivo-latin-wdth-normal.woff2",
           "/flags/tr.png", "/icons.svg", "/og-default.png", "/7c1f3a9e5b2d4e8f9a6c0b1d2e3f4a5b.txt"]
STAR_BLOCKED = ["/search/?q=tarkan", "/tr/search/?q=x", "/admin/"]

# token -> observed full UA (from Netlify Observability) or documented UA
RESTRICTED = {
    "ShapBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ShapBot/0.1.0",
    "ExaSearchBot": "Mozilla/5.0 (compatible; ExaSearchBot/1.0; +https://crawler.exa.ai/)",
    "Epochal-Search": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36 (compatible; Epochal-Search/1.0; +https://crawler.epochal.com)",
    "DataForSeoBot": "Mozilla/5.0 (compatible; DataForSeoBot/1.0; +https://dataforseo.com/dataforseo-bot)",
    "AwarioBot": "Mozilla/5.0 (compatible; AwarioBot/1.0; +https://awario.com/bots.html)",
    "KeenableBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; KeenableBot/1.0; +https://keenable.ai/bot)",
    "ElevenlabsCrawler": "Mozilla/5.0 (compatible; ElevenlabsCrawler/1.0; +https://elevenlabs.io/docs/bots)",
    "AhrefsBot": "Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.4; +https://openai.com/gptbot)",
    "Bytespider": "Mozilla/5.0 (compatible; Bytespider; spider-feedback@bytedance.com) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/70.0.0.0 Safari/537.36",
    "Reflectionbot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Reflectionbot/1.0; +https://reflection.ai/bot) Chrome/159.0.0.0 Safari/537.36",
}
# Group B: must keep full access to content (the * group's /search/? and /admin/ rules may apply)
PROTECTED = ["Googlebot", "Googlebot-Image", "Googlebot-Video", "Googlebot-News", "GoogleOther",
             "Google-InspectionTool", "Mediapartners-Google", "AdsBot-Google", "AdsBot-Google-Mobile",
             "Storebot-Google", "bingbot", "Applebot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot",
             "Perplexity-User", "Claude-SearchBot", "Claude-User", "facebookexternalhit", "Twitterbot",
             "LinkedInBot", "WhatsApp", "TelegramBot", "Discordbot", "Slackbot",
             # user-initiated siblings of restricted crawlers
             "Shap-User", "ExaUser", "Epochal-User", "Keenable-User", "ElevenlabsBot", "AhrefsSiteAudit",
             # Group C: unchanged
             "YandexBot", "Baiduspider", "Amazonbot", "meta-webindexer", "meta-externalagent", "HatchFeed",
             "ClaudeBot", "CCBot", "Google-Extended", "Applebot-Extended", "SomeUnknownBot"]

fail = []
res = {"restricted": {}, "protected": {}}
for tok, ua in RESTRICTED.items():
    for agent in (tok, ua):
        allowed = [p for p in CONTENT if rp.can_fetch(BASE + p, agent)]
        res["restricted"].setdefault(tok, {})["token" if agent == tok else "fullUA"] = f"{len(CONTENT)-len(allowed)}/{len(CONTENT)} blocked"
        if allowed:
            fail.append(f"RESTRICTED {tok} ({'token' if agent == tok else 'full UA'}) still allowed: {allowed[:3]}")
for tok in PROTECTED:
    blocked = [p for p in CONTENT if not rp.can_fetch(BASE + p, tok)]
    res["protected"][tok] = f"{len(CONTENT)-len(blocked)}/{len(CONTENT)} allowed"
    if blocked:
        fail.append(f"PROTECTED {tok} blocked on {blocked}")
# the * group's existing restrictions still apply to an unnamed crawler and Googlebot
for tok in ["Googlebot", "bingbot", "SomeUnknownBot"]:
    for p in STAR_BLOCKED:
        if rp.can_fetch(BASE + p, tok):
            fail.append(f"existing * rule lost: {tok} may fetch {p}")
print("sitemaps:", list(rp.sitemaps))
print(json.dumps(res, indent=1, ensure_ascii=False))
print("FAILURES:" if fail else "ALL PROTEGO CHECKS PASSED", *fail, sep="\n  ")
sys.exit(1 if fail else 0)
