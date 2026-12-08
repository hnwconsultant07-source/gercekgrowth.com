#!/usr/bin/env python3
"""
Audits the BUILT site in ../site — the HTML a browser and a crawler actually
receive, not the source that produced it. Exits non-zero on any failure.

Run:  python3 check.py
"""

import html as htmllib
import json
import re
import sys
from pathlib import Path

# Imported, never reimplemented: anything this file needs to know about how the
# site is put together comes from the builder itself, so the two cannot drift.
import build

SRC = Path(__file__).resolve().parent
SITE = SRC.parent / "site"

fails, warns, notes = [], [], []


def fail(where, msg):
    fails.append(f"{where}: {msg}")


def warn(where, msg):
    warns.append(f"{where}: {msg}")


# --------------------------------------------------------------------------
# Colour contrast, computed from the tokens in site.css (WCAG 2.x formula).
# --------------------------------------------------------------------------
def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def ratio(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def tokens_from_css(css, block_start, block_end=None):
    seg = css.split(block_start, 1)[1]
    seg = seg.split("}", 1)[0]
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9A-Fa-f]{6})", seg))


def check_contrast():
    css = (SRC / "assets" / "css" / "site.css").read_text(encoding="utf-8")
    light = tokens_from_css(css, ":root {")
    # Pairs that appear as real text on the page, and the minimum each needs.
    pairs = [
        ("text", "bg", 4.5), ("text-muted", "bg", 4.5), ("text-faint", "bg", 4.5),
        ("text", "bg-elev", 4.5), ("text-muted", "bg-elev", 4.5), ("text-faint", "bg-elev", 4.5),
        ("accent", "bg", 4.5), ("accent", "bg-elev", 4.5),
        ("accent-text", "accent", 4.5), ("warn", "bg-elev", 4.5),
        ("text-faint", "bg-sunken", 4.5),
        ("on-accent", "accent", 4.5), ("on-accent-muted", "accent", 4.5),
    ]
    for name, theme in (("brand", light),):
        for fg, bg, minimum in pairs:
            if fg not in theme or bg not in theme:
                fail("contrast", f"{name}: token --{fg} or --{bg} missing")
                continue
            r = ratio(theme[fg], theme[bg])
            line = f"{name:5s} {fg:11s} on {bg:9s} = {r:4.2f}:1 (need {minimum})"
            if r < minimum:
                fail("contrast", line)
            else:
                notes.append("contrast  " + line)


# --------------------------------------------------------------------------
# Per-page HTML audit
# --------------------------------------------------------------------------
PAGES = sorted(p for p in SITE.rglob("*.html"))


def check_pages():
    titles, canons = {}, {}
    for p in PAGES:
        rel = str(p.relative_to(SITE))
        h = p.read_text(encoding="utf-8")
        # Markup only: script bodies are code, not elements on the page.
        markup = re.sub(r"<script\b[^>]*>.*?</script>", "", h, flags=re.S)

        # -- one main landmark ------------------------------------------------
        n_main = len(re.findall(r"<main[\s>]", h))
        if n_main != 1:
            fail(rel, f"{n_main} <main> elements (must be exactly 1)")

        # -- lang -------------------------------------------------------------
        m = re.search(r'<html lang="([a-zA-Z-]+)"', h)
        if not m:
            fail(rel, "missing <html lang>")
        elif rel.startswith("tr/") and m.group(1) != "tr":
            fail(rel, f'lang="{m.group(1)}" on a Turkish page')

        # -- title ------------------------------------------------------------
        t = re.search(r"<title>(.*?)</title>", h, re.S)
        if not t or not t.group(1).strip():
            fail(rel, "empty or missing <title>")
        else:
            tt = t.group(1).strip()
            titles.setdefault(tt, []).append(rel)
            # Measure what a search engine sees: entities decoded, not the markup.
            shown = htmllib.unescape(tt)
            if len(shown) > 60:
                fail(rel, f"<title> is {len(shown)} chars (>60, Google truncates): {shown}")

        # -- description ------------------------------------------------------
        d = re.search(r'<meta name="description" content="(.*?)">', h, re.S)
        if rel == "404.html":
            pass
        elif not d or not d.group(1).strip():
            fail(rel, "empty or missing meta description")
        else:
            # Decode entities first, exactly as the <title> check does. Measuring
            # the raw attribute counts every Turkish apostrophe as the five
            # characters of &#39;, which fails descriptions that are in fact
            # inside the limit, and disagrees with the guard in build.py.
            shown = htmllib.unescape(d.group(1))
            if len(shown) > 160:
                fail(rel, f"meta description {len(shown)} chars (>160, Google truncates)")

        # -- canonical --------------------------------------------------------
        cs = re.findall(r'<link rel="canonical" href="(.*?)">', h)
        if rel == "404.html":
            if cs:
                fail(rel, "404 page must not declare a canonical")
            if 'name="robots" content="noindex"' not in h:
                fail(rel, "404 page is missing noindex")
        elif len(cs) != 1:
            fail(rel, f"{len(cs)} canonical tags (must be exactly 1)")
        else:
            if not cs[0].startswith("https://gercekgrowth.com"):
                fail(rel, f"canonical points off-domain: {cs[0]}")
            canons.setdefault(cs[0], []).append(rel)

        # -- hreflang ---------------------------------------------------------
        if rel != "404.html":
            hl = dict(re.findall(r'<link rel="alternate" hreflang="([\w-]+)" href="(.*?)"', h))
            for want in ("en", "tr", "x-default"):
                if want not in hl:
                    fail(rel, f"missing hreflang={want}")
            for code in hl:
                if "_" in code:
                    fail(rel, f'hreflang="{code}" uses an underscore; hreflang takes en / tr')

        # -- og:locale must be language_TERRITORY -----------------------------
        for loc in re.findall(r'<meta property="og:locale(?::alternate)?" content="(.*?)"', h):
            if not re.fullmatch(r"[a-z]{2}_[A-Z]{2}", loc):
                fail(rel, f'og:locale "{loc}" is not language_TERRITORY')

        # -- skip link + target -----------------------------------------------
        if 'class="skip" href="#main"' not in h:
            fail(rel, "no skip link to #main")
        if 'id="main"' not in h:
            fail(rel, "no element with id=main for the skip link")
        if re.search(r"\.skip\s*\{[^}]*display:\s*none", h):
            fail(rel, "skip link is display:none — removed from the focus order")

        # -- JSON-LD parses ----------------------------------------------------
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                json.loads(blob)
            except json.JSONDecodeError as ex:
                fail(rel, f"invalid JSON-LD: {ex}")

        # -- every svg is either labelled or hidden ----------------------------
        for tag in re.findall(r"<svg\b[^>]*>", markup):
            if 'aria-hidden="true"' not in tag and "aria-label=" not in tag:
                fail(rel, f"unlabelled, unhidden <svg>: {tag[:70]}")

        # -- heading hierarchy must not skip a level ----------------------------
        lv = [int(x) for x in re.findall(r"<h([1-6])[\s>]", markup)]
        skips = [f"h{a}->h{b}" for a, b in zip(lv, lv[1:]) if b - a > 1]
        if skips:
            fail(rel, f"heading level skipped: {', '.join(sorted(set(skips)))}")

        # -- images need alt ----------------------------------------------------
        for tag in re.findall(r"<img\b[^>]*>", markup):
            if "alt=" not in tag:
                fail(rel, f"<img> without alt: {tag[:70]}")

        # -- malformed attributes: a closing quote followed by a non-delimiter --
        for m in re.finditer(r'<[a-zA-Z][^>]*?="[^"]*"[^\s/>]', markup):
            fail(rel, f"malformed tag attribute: {m.group(0)[-70:]}")

        # -- exactly one aria-current in the nav ---------------------------------
        nav = re.search(r'<nav\b.*?</nav>', markup, re.S)
        if nav and rel != "404.html":
            n_cur = nav.group(0).count('aria-current="page"')
            if n_cur != 1:
                fail(rel, f"{n_cur} aria-current=page in nav (expected exactly 1)")

        # -- house style: no em or en dashes anywhere in the copy ---------------
        for bad in ("\u2014", "\u2013", "&mdash;", "&ndash;"):
            if bad in markup:
                i = markup.find(bad)
                fail(rel, f"dash {bad!r} in copy: ...{markup[max(0,i-45):i+25]}...")

        # -- no unresolved template debris --------------------------------------
        for marker in ("AUTO_TOOLCOUNT", "{e(", "{link(", "{SITE[", ">None<", ">undefined<"):
            if marker in h:
                fail(rel, f"literal {marker!r} left in the rendered output")

        # -- buttons and links carry an accessible name --------------------------
        for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", markup, re.S):
            attrs, inner = m.group(1), m.group(2)
            name = re.sub(r"<[^>]+>", "", inner).strip()
            if "aria-label=" not in attrs and not name:
                warn(rel, f"<button> with no accessible name: {m.group(0)[:60]}")

        # -- internal links resolve ---------------------------------------------
        for href in re.findall(r'href="([^"#][^"]*)"', markup):
            if href.startswith(("http", "mailto:", "//", "#")):
                continue
            path, _, frag = href.partition("#")
            target = (p.parent / path).resolve()
            if href.startswith("/"):
                target = (SITE / path.lstrip("/")).resolve()
            if not target.exists():
                fail(rel, f"broken internal link -> {href}")
            elif frag and target.is_file() and f'id="{frag}"' not in target.read_text(encoding="utf-8"):
                fail(rel, f"link to a missing anchor -> {href}")

    for t, where in titles.items():
        if len(where) > 1:
            fail("titles", f"duplicate <title> {t!r} on {', '.join(where)}")
    for c, where in canons.items():
        if len(where) > 1:
            fail("canonical", f"{len(where)} pages share canonical {c}: {', '.join(where)}")


def check_sitemap():
    xml = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>(.*?)</loc>", xml)
    # Derived, not hand-typed: every page key and every article, in both languages.
    expected_urls = (len(build.KEYS) + len(build.ARTICLE_KEYS) + len(build.VIDEO_KEYS)) * len(build.LANGS)
    if len(locs) != expected_urls:
        fail("sitemap", f"{len(locs)} URLs (expected {expected_urls})")
    if len(set(locs)) != len(locs):
        fail("sitemap", "duplicate <loc> entries")
    for page in PAGES:
        rel = str(page.relative_to(SITE))
        if rel == "404.html":
            continue
        h = page.read_text(encoding="utf-8")
        c = re.search(r'<link rel="canonical" href="(.*?)">', h)
        if c and c.group(1) not in locs:
            fail("sitemap", f"{rel} canonical {c.group(1)} is not listed in sitemap.xml")
    for page in PAGES:
        h = page.read_text(encoding="utf-8")
        if 'content="noindex"' in h:
            c = re.search(r'<link rel="canonical" href="(.*?)">', h)
            if c and c.group(1) in locs:
                fail("sitemap", f"noindex page {page.name} is listed in the sitemap")


def check_generated_from_source():
    """llms.txt must agree with content.json — it is generated, never hand-edited."""
    data = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
    llms = (SITE / "llms.txt").read_text(encoding="utf-8")
    count = sum(len(g["items"]) for g in data["toolstack"])
    if f"({count})" not in llms:
        fail("llms.txt", f"tool count {count} from content.json does not appear in llms.txt")
    for t in data["tools"]:
        if t["url"] not in llms:
            fail("llms.txt", f"tool URL missing: {t['url']}")
    home = (SITE / "index.html").read_text(encoding="utf-8")
    if any(st["value"] == "AUTO_TOOLCOUNT" for st in data["stats"]) and f">{count}<" not in home:
        fail("index.html", f"stat strip does not show the derived tool count {count}")
    for x in data["home"]["en"]["faq"]:
        if htmllib.escape(x["q"]) not in home or x["q"] not in llms:
            fail("faq", f"question missing from home page or llms.txt: {x['q']}")
    for g in data["service_groups"]:
        if htmllib.escape(g["en_title"]) not in home:
            fail("index.html", f"service group missing from rendered page: {g['en_title']}")
        for s in g["services"]:
            if htmllib.escape(s["en_title"]) not in home:
                fail("index.html", f"service missing from rendered page: {s['en_title']}")


def check_article_bylines():
    """Every article must be attributed, in all three places it is read from.

    The visible byline is for people, the Article JSON-LD author is for search
    engines and answer engines, and content.json is the source both come from.
    Checking only one of the three would let an article ship attributed to
    nobody in the surface that was not checked.
    """
    person = build.SITE["person"]

    def articles_in(node):
        """Every node typed Article, at any depth. The Article sits inside an
        @graph on article pages and inside blogPost on the index, so walking is
        the only form that survives either being reshaped."""
        if isinstance(node, dict):
            if node.get("@type") == "Article":
                yield node
            for v in node.values():
                yield from articles_in(v)
        elif isinstance(node, list):
            for v in node:
                yield from articles_in(v)

    def ld_articles(h):
        out = []
        for blob in re.findall(
                r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                out += list(articles_in(json.loads(blob)))
            except ValueError:
                pass  # reported by the JSON-LD check in check_pages
        return out

    # The blog index lists every article; an unattributed node there is the same
    # miss as one on the article itself.
    for lang in build.LANGS:
        rel = build.FILES[(lang, "blog")]
        for node in ld_articles((SITE / rel).read_text(encoding="utf-8")):
            if (node.get("author") or {}).get("name") != person:
                fail(rel, f"listed article not attributed to {person!r}: "
                          f"{node.get('headline')!r}")

    for art in build.D["articles"]:
        declared = art.get("author", "")
        if declared != person:
            fail("content.json", f"article {art['slug']}: author {declared!r} "
                                 f"is not the site person {person!r}")
            continue
        for lang in build.LANGS:
            rel = build.FILES[(lang, "article:" + art["slug"])]
            h = (SITE / rel).read_text(encoding="utf-8")

            body = re.search(r'<p class="a-by">(.*?)</p>', h, re.S)
            if not body:
                fail(rel, "no visible byline on the article")
            elif htmllib.escape(person) not in body.group(1):
                fail(rel, f"visible byline does not name {person!r}")

            found = ld_articles(h)
            if not found:
                fail(rel, "no Article node in the JSON-LD")
            for node in found:
                if (node.get("author") or {}).get("name") != person:
                    fail(rel, f"Article JSON-LD author is not {person!r}: "
                              f"{node.get('headline')!r}")
    notes.append(f"byline    {len(build.D['articles'])} articles attributed to "
                 f"{person} in copy, JSON-LD and source")


def main():
    check_contrast()
    check_pages()
    check_sitemap()
    check_generated_from_source()
    check_article_bylines()

    print(f"Audited {len(PAGES)} built pages in {SITE}\n")
    for n in notes:
        print("  ok    ", n)
    if warns:
        print()
        for w in warns:
            print("  WARN  ", w)
    if fails:
        print()
        for f in fails:
            print("  FAIL  ", f)
        print(f"\n{len(fails)} failure(s).")
        return 1
    print(f"\nAll checks passed. {len(warns)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
