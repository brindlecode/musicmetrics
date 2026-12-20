#!/usr/bin/env python3
"""Internal link audit of a built site (public/), with a real HTML parser.

Every <a href>, <link href>, <script src>, <img src/srcset>, <source srcset>,
<iframe src> and same-site og:url / og:image / twitter:image in every HTML file
is resolved against the actual generated file inventory and the Netlify rules in
public/_redirects (first match wins, "!" forces, otherwise only when no file
exists; a directory without trailing slash gets Netlify's pretty-URL 301).

The file inventory is read once into memory, so resolving a link is a set
lookup, not a filesystem call.

Usage:
  python3 scripts/audit-links.py public [--json report.json] [--workers 4]
Needs: pip install selectolax (falls back to Python's html.parser if missing).
Exit code 1 when any internal link is broken.
"""
import argparse, json, os, re, sys, time
from collections import Counter, defaultdict
from multiprocessing import Pool
from urllib.parse import unquote, urljoin, urlsplit

HOSTS = {"musicmetrics.net", "www.musicmetrics.net"}
LANGS = {"tr", "es", "pt", "de", "fr", "ja"}
TYPES = {".css": "css", ".js": "js", ".woff2": "font", ".woff": "font", ".ttf": "font", ".png": "image",
         ".jpg": "image", ".jpeg": "image", ".svg": "image", ".webp": "image", ".gif": "image", ".ico": "image",
         ".xml": "xml", ".json": "json", ".txt": "text", ".webmanifest": "manifest", ".html": "html", ".csv": "csv"}

ROOT = FILES = DIRS = RULES = None
try:
    import selectolax.lexbor  # noqa: F401
    PARSER = "selectolax (Lexbor, HTML5)"
except ImportError:
    PARSER = "html.parser"


def load(root):
    files, dirs = set(), set()
    for d, ds, fs in os.walk(root):
        rel = os.path.relpath(d, root)
        rel = "" if rel == "." else rel.replace(os.sep, "/") + "/"
        dirs.add(rel)
        for f in fs:
            files.add(rel + f)
    rules = []
    rpath = os.path.join(root, "_redirects")
    if os.path.exists(rpath):
        for line in open(rpath, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if not line:
                continue
            p = line.split()
            if len(p) > 3:  # Country= / Language= conditions: only visitors with that geo/language
                continue
            rx = "^" + re.escape(p[0]).replace(r"\*", "(?P<splat>.*)") + "/?$"
            rx = re.sub(r"\\?:(\w+)", r"(?P<\1>[^/]+)", rx)
            rules.append((re.compile(rx), p[1], int(p[2].rstrip("!")), p[2].endswith("!")))
    return files, dirs, rules


def init(root):
    global ROOT, FILES, DIRS, RULES
    ROOT = root
    FILES, DIRS, RULES = load(root)


def served(path):
    """Is there a file Netlify serves 200 for this path (no redirects)?"""
    p = path.lstrip("/")
    if p == "" or p.endswith("/"):
        return (p + "index.html") in FILES
    return p in FILES


def resolve(path, depth=0):
    """-> 'ok' | 'redirect' | 'broken' (path is decoded, no query/fragment)."""
    exists = served(path)
    for rx, dst, status, force in RULES:
        m = rx.match(path)
        if not m or (exists and not force):
            continue
        if status in (301, 302) and depth < 3:
            target = dst
            for k, v in m.groupdict().items():
                target = target.replace(":" + k, v or "")
            return "redirect" if resolve(target, depth + 1) == "ok" else "broken"
        if status == 200:
            return "ok" if served(dst) else "broken"
        return "broken"  # 404 rule
    if exists:
        return "ok"
    p = path.lstrip("/")
    if p and not p.endswith("/") and (p + "/") in DIRS and (p + "/index.html") in FILES:
        return "redirect"  # pretty URL: /x -> /x/
    return "broken"


def page_url(rel):
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    if rel == "index.html":
        return "/"
    return "/" + rel


def classify_page(url):
    parts = [x for x in url.strip("/").split("/") if x]
    lang = "en"
    if parts and parts[0] in LANGS:
        lang, parts = parts[0], parts[1:]
    if not parts:
        return lang, "home"
    t = parts[0]
    if t == "charts" and len(parts) > 1:
        t = "charts/" + parts[1] if parts[1] in ("global", "youtube", "spotify", "albums", "apple-music-albums") else "charts/platform"
    elif t.endswith(".html"):
        t = "404"
    return lang, t


def target_kind(path):
    parts = [x for x in path.strip("/").split("/") if x]
    lang = "en"
    if parts and parts[0] in LANGS:
        lang, parts = parts[0], parts[1:]
    if len(parts) >= 2 and parts[0] in ("songs", "artists"):
        return lang, parts[0]
    return lang, "other"


def links_of(html):
    """Yield (context, url) for every URL-bearing attribute, using an HTML parser."""
    try:
        from selectolax.lexbor import LexborHTMLParser
        tree = LexborHTMLParser(html)
        for n in tree.css("a[href]"):
            yield ("a-hreflang" if n.attributes.get("hreflang") else "a"), n.attributes.get("href")
        for n in tree.css("link[href]"):
            rel = (n.attributes.get("rel") or "").lower()
            ctx = "link-hreflang" if n.attributes.get("hreflang") else "link-" + (rel.split()[0] if rel else "other")
            yield ctx, n.attributes.get("href")
        for n in tree.css("script[src], iframe[src]"):
            yield n.tag, n.attributes.get("src")
        for n in tree.css("img[src]"):
            yield "img", n.attributes.get("src")
        for n in tree.css("img[srcset], source[srcset]"):
            for part in (n.attributes.get("srcset") or "").split(","):
                if part.strip():
                    yield "srcset", part.strip().split()[0]
        for n in tree.css("meta[property], meta[name]"):
            key = n.attributes.get("property") or n.attributes.get("name") or ""
            if key in ("og:url", "og:image", "twitter:image"):
                yield "meta-" + key, n.attributes.get("content")
        return
    except ImportError:
        pass
    from html.parser import HTMLParser
    out = []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "a" and a.get("href") is not None:
                out.append(("a-hreflang" if a.get("hreflang") else "a", a["href"]))
            elif tag == "link" and a.get("href") is not None:
                rel = (a.get("rel") or "").lower()
                out.append(("link-hreflang" if a.get("hreflang") else "link-" + (rel.split()[0] if rel else "other"), a["href"]))
            elif tag in ("script", "iframe") and a.get("src"):
                out.append((tag, a["src"]))
            elif tag == "img" and a.get("src"):
                out.append(("img", a["src"]))
            if tag in ("img", "source") and a.get("srcset"):
                out.extend(("srcset", x.strip().split()[0]) for x in a["srcset"].split(",") if x.strip())
            if tag == "meta" and (a.get("property") or a.get("name")) in ("og:url", "og:image", "twitter:image"):
                out.append(("meta-" + (a.get("property") or a.get("name")), a.get("content")))
    P().feed(html)
    yield from out


def audit(rels):
    c = Counter()
    broken = Counter()          # (dest) -> occurrences
    broken_by = Counter()       # (src_lang, src_type, target_kind, ctx)
    cache = {}
    for rel in rels:
        url = page_url(rel)
        slang, stype = classify_page(url)
        c["pages"] += 1
        c["pages:" + slang] += 1
        with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as f:
            html = f.read()
        for ctx, raw in links_of(html):
            if raw is None:
                continue
            raw = raw.strip()
            if not raw or raw.startswith(("javascript:", "mailto:", "tel:", "data:", "sms:")):
                c["skipped_scheme"] += 1
                continue
            if raw.startswith("#"):
                c["fragment_only"] += 1
                continue
            sp = urlsplit(urljoin("https://musicmetrics.net" + url, raw))
            if sp.scheme not in ("http", "https") or sp.hostname not in HOSTS:
                c["external"] += 1
                continue
            if sp.query:
                c["with_query"] += 1
            if sp.fragment:
                c["with_fragment"] += 1
            path = unquote(sp.path) or "/"
            ext = os.path.splitext(path)[1].lower()
            rtype = "page" if (path.endswith("/") or not ext) else TYPES.get(ext, "other")
            c["internal"] += 1
            c["internal:" + rtype] += 1
            res = cache.get(path)
            if res is None:
                res = cache[path] = resolve(path)
            c["result:" + res] += 1
            tlang, tkind = target_kind(path)
            if tkind != "other" and ctx.startswith("a") and res == "ok":
                c[f"ok_link:{'localized' if tlang != 'en' else 'english'}_{tkind}" + (":from_" + ("en" if slang == "en" else "other_lang"))] += 1
            if res == "broken":
                broken[path] += 1
                broken_by[(slang, stype, f"{tlang}/{tkind}" if tkind != "other" else "other", ctx)] += 1
    return c, broken, broken_by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--json")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    t0 = time.time()
    init(a.root)
    pages = sorted(f for f in FILES if f.endswith(".html"))
    chunks = [pages[i::a.workers * 8] for i in range(a.workers * 8)]
    total, broken, broken_by = Counter(), Counter(), Counter()
    with Pool(a.workers, initializer=init, initargs=(a.root,)) as pool:
        for c, b, bb in pool.imap_unordered(audit, chunks):
            total.update(c); broken.update(b); broken_by.update(bb)
    by = lambda i: dict(sum((Counter({k[i]: v}) for k, v in broken_by.items()), Counter()).most_common())
    report = {
        "root": a.root, "seconds": round(time.time() - t0, 1),
        "parser": PARSER,
        "totals": dict(sorted(total.items())),
        "broken_occurrences": sum(broken.values()), "broken_unique_destinations": len(broken),
        "broken_by_source_language": by(0), "broken_by_source_page_type": by(1),
        "broken_by_target": by(2), "broken_by_context": by(3),
        "broken_top_destinations": broken.most_common(40),
    }
    if a.json:
        json.dump(report, open(a.json, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "broken_top_destinations"}, ensure_ascii=False, indent=1))
    print("top broken:", report["broken_top_destinations"][:10])
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
