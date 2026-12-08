#!/usr/bin/env python3
"""
GercekGrowth site generator.

Reads _source/content.json (the single source of truth for every fact on the
site) and writes the deployable static site into ../site/.

Nothing on the site is hand-written twice: the nav, the footer, the contact
details, the tool stack and the stat numbers all come from content.json, and
sitemap.xml / llms.txt are generated from the same data so they cannot drift
away from the pages.

Run:  python3 build.py
"""

from urllib.parse import quote
import html
import json
import os
import re
import shutil
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT / "site"

D = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
SITE = D["site"]
BASE = SITE["base_url"].rstrip("/")

# Derived, never hand-typed: the "tools I operate" stat is the length of the list.
TOOL_COUNT = sum(len(g["items"]) for g in D["toolstack"])

LANGS = ("en", "tr")
KEYS = ("home", "audit", "anoiq", "tools", "contact", "calculator", "authcheck", "builder", "blog")

# Canonical production paths, one owner per page.
CANON = {
    ("en", "home"):    "/",
    ("en", "audit"):   "/outbound-audit",
    ("en", "tools"):   "/tools",
    ("en", "contact"): "/contact",
    ("tr", "home"):    "/tr/",
    ("tr", "audit"):   "/tr/outbound-audit",
    ("tr", "tools"):   "/tr/tools",
    ("tr", "contact"): "/tr/contact",
    ("en", "calculator"): "/tools/lead-calculator",
    ("tr", "calculator"): "/tr/tools/lead-calculator",
    ("en", "authcheck"):  "/tools/email-auth-checker",
    ("tr", "authcheck"):  "/tr/tools/email-auth-checker",
    ("en", "builder"):    "/tools/automation-builder",
    ("tr", "builder"):    "/tr/tools/automation-builder",
    ("en", "blog"):       "/blog",
    ("tr", "blog"):       "/tr/blog",
    ("en", "anoiq"):      "/anoiq",
    ("tr", "anoiq"):      "/tr/anoiq",
}

# On-disk file for each page (relative to site/).
FILES = {
    ("en", "home"):    "index.html",
    ("en", "audit"):   "outbound-audit.html",
    ("en", "tools"):   "tools.html",
    ("en", "contact"): "contact.html",
    ("tr", "home"):    "tr/index.html",
    ("tr", "audit"):   "tr/outbound-audit.html",
    ("tr", "tools"):   "tr/tools.html",
    ("tr", "contact"): "tr/contact.html",
    ("en", "calculator"): "tools/lead-calculator.html",
    ("tr", "calculator"): "tr/tools/lead-calculator.html",
    ("en", "authcheck"):  "tools/email-auth-checker.html",
    ("tr", "authcheck"):  "tr/tools/email-auth-checker.html",
    ("en", "builder"):    "tools/automation-builder.html",
    ("tr", "builder"):    "tr/tools/automation-builder.html",
    ("en", "blog"):       "blog.html",
    ("tr", "blog"):       "tr/blog.html",
    ("en", "anoiq"):      "anoiq.html",
    ("tr", "anoiq"):      "tr/anoiq.html",
}

# Articles register themselves. The slug is the pairing key: the same slug in
# both languages is what makes two files one article, and what hreflang links.
ARTICLE_KEYS = []
for _a in D.get("articles", []):
    _k = "article:" + _a["slug"]
    ARTICLE_KEYS.append(_k)
    CANON[("en", _k)] = "/blog/" + _a["slug"]
    CANON[("tr", _k)] = "/tr/blog/" + _a["slug"]
    FILES[("en", _k)] = "blog/" + _a["slug"] + ".html"
    FILES[("tr", _k)] = "tr/blog/" + _a["slug"] + ".html"
    D["meta"][_k] = {_l: {"title": _a[_l]["title"], "desc": _a[_l]["description"]} for _l in LANGS}

ARTICLES = {a["slug"]: a for a in D.get("articles", [])}

# Videos register the same way. With no videos in content.json nothing is
# built, linked or listed: no empty page, no nav item, no placeholder.
VIDEOS = sorted(D.get("videos", []), key=lambda v: v["publishedAt"], reverse=True)
VIDEO_BY_SLUG = {v["slug"]: v for v in VIDEOS}
VIDEO_KEYS = []
for _v in VIDEOS:
    _k = "video:" + _v["slug"]
    VIDEO_KEYS.append(_k)
    CANON[("en", _k)] = "/videos/" + _v["slug"]
    CANON[("tr", _k)] = "/tr/videos/" + _v["slug"]
    FILES[("en", _k)] = "videos/" + _v["slug"] + ".html"
    FILES[("tr", _k)] = "tr/videos/" + _v["slug"] + ".html"
    D["meta"][_k] = {_l: {"title": _v[_l]["title"], "desc": _v[_l]["description"]} for _l in LANGS}
if VIDEOS:
    KEYS = KEYS + ("videos",)
    CANON[("en", "videos")] = "/videos"
    CANON[("tr", "videos")] = "/tr/videos"
    FILES[("en", "videos")] = "videos.html"
    FILES[("tr", "videos")] = "tr/videos.html"
    D["meta"]["videos"] = {_l: {"title": D["videos_page"][_l]["title"],
                                "desc": D["videos_page"][_l]["desc"]} for _l in LANGS}

# Old URLs answered by a redirect instead of a rebuilt page.
OLD_REDIRECTS = {
    "/resources/email-deliverability-checklist": "/blog/b2b-email-deliverability-checklist",
}

# Every URL the current live site serves that this build must eventually answer.
# redirects() diffs this against what was actually built, so porting a page is
# all it takes for its warning to disappear.
OLD_URLS = (
    "/resources/email-deliverability-checklist",
    "/blog/hubspot-setup-for-b2b-sales-teams",
    "/blog/hubspot-for-outbound-sales",
    "/blog/how-to-build-an-sdr-team",
    "/blog/sdr-team-best-practices",
    "/blog/healthy-cold-email-campaign",
    "/blog/dmarc-spf-dkim-setup-for-email-campaigns",
    "/blog/b2b-email-deliverability-checklist",
)
D["meta"]["blog"] = {_l: {"title": D["blog"][_l]["title"], "desc": D["blog"][_l]["desc"]} for _l in LANGS}

# Tool-page titles and descriptions live with the tool content; fold them into
# the same meta table the rest of the site reads, so head() has one source.
for _k, _t in D["tool_pages"].items():
    D["meta"][_k] = {_l: {"title": _t[_l]["title"], "desc": _t[_l]["desc"]} for _l in LANGS}

OG_LOCALE = {"en": "en_US", "tr": "tr_TR"}   # og:locale wants language_TERRITORY
HREFLANG = {"en": "en", "tr": "tr"}          # hreflang accepts the bare code

MAX_DESC = 160  # Google truncates desktop snippets around here.


def e(s):
    return html.escape(str(s), quote=True)


CUR = "index.html"   # file being rendered, relative to site/ — set by main()


def rel(target):
    """Relative path from the page being rendered to a file in site/."""
    here = os.path.dirname(CUR) or "."
    return os.path.relpath(target, here).replace(os.sep, "/")


def link(lang, key):
    return rel(FILES[(lang, key)])


def other_lang_link(lang, key):
    return rel(FILES[("en" if lang == "tr" else "tr", key)])


def asset(lang, path):
    return rel(path)


INLINE_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BOLD = re.compile(r"\*\*([^*]+)\*\*")


def inline(lang, text):
    """Escape, then allow **bold** and [label](page:key | https://...) only."""
    out = e(text)
    out = BOLD.sub(r"<strong>\1</strong>", out)

    def _link(m):
        label, target = m.group(1), m.group(2)
        if target.startswith("page:"):
            return f'<a href="{link(lang, target[5:])}">{label}</a>'
        return f'<a href="{target}" rel="noopener">{label}</a>'

    return INLINE_LINK.sub(_link, out)


WORD = re.compile(r"[\w\u00c0-\u024f']+")


def article_words(art, lang):
    """The word count reading time is derived from. Imported by check.py so the
    two can never compute it differently."""
    parts = [art[lang]["answer"]]
    for blk in art[lang]["body"]:
        if "h" in blk:
            parts.append(blk["h"])
        if "p" in blk:
            parts.append(blk["p"])
        for li in blk.get("ul", []):
            parts.append(li)
    text = " ".join(parts)
    text = INLINE_LINK.sub(r"\1", text)
    return len(WORD.findall(text))


def read_time(art, lang):
    """Minutes, at 200 words per minute, floor of 1."""
    return max(1, round(article_words(art, lang) / 200))


ARW = '<span class="arw" aria-hidden="true">&rarr;</span>'
CUR_ATTR = ' aria-current="page"'
LAZY = ' loading="lazy"'
NOOPEN = ' rel="noopener"'
CHECK = ('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M4 10.5 8 14.5 16 5.5"/></svg>')


def head(lang, key, extra_meta="", og_image=None, og_type="website"):
    m = D["meta"][key][lang]
    title, desc = m["title"], m["desc"]
    if not desc.strip():
        raise SystemExit(f"FAIL: empty meta description for {lang}/{key}")
    if len(desc) > MAX_DESC:
        raise SystemExit(
            f"FAIL: meta description for {lang}/{key} is {len(desc)} chars; "
            f"Google truncates around {MAX_DESC}.")

    canon = BASE + CANON[(lang, key)]
    alts = "\n  ".join(
        f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{BASE + CANON[(l, key)]}">'
        for l in LANGS)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{canon}">
  {alts}
  <link rel="alternate" hreflang="x-default" href="{BASE + CANON[('en', key)]}">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="{e(SITE['brand'])}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{canon}">
  <meta property="og:image" content="{og_image or BASE + '/assets/img/og.png'}">
  <meta property="og:image:alt" content="{e(title)}">
  <meta property="og:locale" content="{OG_LOCALE[lang]}">
  <meta property="og:locale:alternate" content="{OG_LOCALE['tr' if lang == 'en' else 'en']}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#F2F2EE">
  <link rel="icon" href="{rel("assets/img/favicon.svg")}" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap">
  <link rel="stylesheet" href="{rel("assets/css/site.css")}">
{extra_meta}</head>
"""


NAV_PARENT = {"calculator": "tools", "authcheck": "tools", "builder": "tools"}


def nav_current(key):
    """Which nav item is marked current for this page."""
    if key.startswith("article:"):
        return "blog"
    if key.startswith("video:"):
        return "videos"
    return NAV_PARENT.get(key, key)


def nav_items(u):
    """One list for header and footer. Videos appears only once a video exists."""
    items = [("home", u["nav_home"]), ("audit", u["nav_audit"]), ("anoiq", u["nav_anoiq"]),
             ("tools", u["nav_tools"])]
    if VIDEOS:
        items.append(("videos", u["nav_videos"]))
    return items + [("blog", u["nav_blog"]), ("contact", u["nav_contact"])]


def header(lang, key):
    u = D["ui"][lang]
    items = nav_items(u)
    nav = "\n      ".join(
        f'<a href="{link(lang, k)}"{CUR_ATTR if k == nav_current(key) else ""}>{e(label)}</a>'
        for k, label in items)

    return f"""<body>
<a class="skip" href="#main">{e(u['skip'])}</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{link(lang, 'home')}">
      <span class="dot" aria-hidden="true"></span>{e(SITE['brand'])}
    </a>
    <nav class="nav" id="primary-nav" aria-label="{e(u['nav_aria'])}">
      {nav}
    </nav>
    <div class="head-tools">
      <a class="login" href="{SITE['crm_url']}" rel="noopener">{e(u['nav_login'])}</a>
      <a class="icon-btn" href="{other_lang_link(lang, key)}" lang="{'en' if lang == 'tr' else 'tr'}" aria-label="{e(u['lang_label'])}">{e(u['lang_short'])}</a>
      <button class="icon-btn nav-toggle" type="button" aria-expanded="false" aria-controls="primary-nav" aria-label="{e(u['menu'])}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </div>
</header>
"""


def footer(lang):
    u = D["ui"][lang]
    nav = "\n        ".join(
        f'<li><a href="{link(lang, k)}">{e(lbl)}</a></li>'
        for k, lbl in nav_items(u))
    return f"""
<footer class="site-footer" aria-label="{e(u['footer_aria'])}">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <a class="brand" href="{link(lang, 'home')}"><span class="dot" aria-hidden="true"></span>{e(SITE['brand'])}</a>
        <p class="foot-note">{e(u['footer_note'])}</p>
      </div>
      <div>
        <h2>{e(u['nav_aria'])}</h2>
        <ul class="foot-links">
        {nav}
        </ul>
      </div>
      <div>
        <h2>{e(u['nav_contact'])}</h2>
        <ul class="foot-links">
          <li><a href="{SITE['calendly']}" rel="noopener">{e(u['cta_call'])}</a></li>
          <li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li>
          <li><a href="{SITE['linkedin']}" rel="noopener">LinkedIn</a></li>
          <li><a href="{SITE['crm_url']}" rel="noopener">Anoiq {e(u['nav_login'])}</a></li>
        </ul>
      </div>
    </div>
    <div class="foot-bottom">
      <span>&copy; <span data-year>2026</span> {e(SITE['brand'])}</span>
      <span>{e(u['footer_rights'])}</span>
    </div>
  </div>
</footer>
<script src="{asset(lang, 'assets/js/site.js')}" defer></script>
"""


def same_as():
    return [x for x in (SITE["linkedin"], SITE.get("youtube_channel", "")) if x]


def jsonld(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            + "</script>\n")


def cta_band(lang, key_exclude=None):
    u = D["ui"][lang]
    txt = (D["home"][lang]["cta_title"], D["home"][lang]["cta"])
    second = (f'<a class="btn btn-ghost" href="{link(lang, "audit")}">{e(u["cta_audit_see"])}</a>'
              if key_exclude != "audit" else
              f'<a class="btn btn-ghost" href="mailto:{SITE["email"]}">{e(u["cta_email"])}</a>')
    return f"""
  <section class="section">
    <div class="wrap">
      <div class="cta-band">
        <h2>{e(txt[0])}</h2>
        <p>{e(txt[1])}</p>
        <div class="btn-row">
          <a class="btn btn-primary" href="{SITE['calendly']}" rel="noopener">{e(u['cta_call'])} {ARW}</a>
          {second}
        </div>
      </div>
    </div>
  </section>
"""


def schematic(lang):
    h = D["hero"][lang]
    nodes = h["nodes"]
    ys = [26, 84, 142, 200, 258]
    circles, labels, idx = [], [], []
    for i, (n, y) in enumerate(zip(nodes, ys)):
        last = i == len(nodes) - 1
        circles.append(f'<rect class="sch-node{" sch-node-on" if last else ""}" x="23" y="{y - 7}" width="14" height="14"/>')
        circles.append(f'<line class="sch-lead" x1="140" x2="386" y1="{y}" y2="{y}"/>')
        labels.append(f'<text class="sch-label{" sch-label-on" if last else ""}" x="56" y="{y + 4}">{e(n)}</text>')
        idx.append(f'<text class="sch-label" x="404" y="{y + 4}" text-anchor="end" opacity=".45">{i + 1:02d}</text>')
    aria = h["diagram_label"] + ": " + " → ".join(nodes)
    return f"""      <div class="schematic">
        <p class="schematic-cap"><span>{e(h['diagram_label'])}</span><span class="live">flow</span></p>
        <svg viewBox="0 0 420 290" role="img" aria-label="{e(aria)}">
          <path class="sch-track" d="M30 26 V258"/>
          <path class="sch-flow" d="M30 26 V258"/>
          {"".join(circles)}
          {"".join(labels)}
          {"".join(idx)}
        </svg>
      </div>"""



def page_home(lang):
    u, h, s = D["ui"][lang], D["hero"][lang], D["sections"][lang]

    stats = "".join(
        f'<div class="stat"><b>{e(str(TOOL_COUNT) if st["value"] == "AUTO_TOOLCOUNT" else st.get(lang + "_value", st["value"]))}</b>'
        f'<span>{e(st[lang])}</span></div>' for st in D["stats"])

    groups_html = []
    for gi, g in enumerate(D["service_groups"], 1):
        cards = []
        for i, sv in enumerate(g["services"], 1):
            title = e(sv[lang + "_title"])
            if sv.get("link"):
                title = f'<a href="{link(lang, sv["link"])}">{title}</a>'
            cards.append(f'<article class="card"><p class="num">{i:02d}</p>'
                         f'<h4>{title}</h4><p>{e(sv[lang])}</p></article>')
        groups_html.append(
            f'<section class="svc-group" aria-labelledby="svc-{g["id"]}">'
            f'<div class="svc-group-head"><span class="idx">{gi:02d}</span>'
            f'<h3 id="svc-{g["id"]}">{e(g[lang + "_title"])}</h3></div>'
            f'<p class="svc-group-lede">{e(g[lang + "_lede"])}</p>'
            f'<div class="grid-cards" data-n="{len(cards)}">{"".join(cards)}</div></section>')
    services = "".join(groups_html)

    values = "".join(
        f'<div class="spec"><dt>{e(v[lang + "_title"])}</dt><dd>{e(v[lang])}</dd></div>'
        for v in D["values"])

    stack = "".join(
        f'<div class="stack-group"><h3>{e(g["group"])}</h3><ul class="chips">'
        + "".join(f"<li>{e(t)}</li>" for t in g["items"]) + "</ul></div>"
        for g in D["toolstack"])

    about = D["about"]
    hm_feat = D["home"]["featured"]
    now_line = about.get(lang + "_now", "").strip()
    about_now = f"<p>{e(now_line)}</p>" if now_line else ""
    open_line = about.get(lang + "_open", "").strip()
    about_note = f'<aside class="about-note"><p>{e(open_line)}</p></aside>' if open_line else ""

    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/",
             "name": SITE["brand"], "inLanguage": lang},
            {"@type": "Person", "@id": BASE + "/#person", "name": SITE["person"],
             "jobTitle": SITE["role"], "url": BASE + "/", "email": SITE["email"],
             "sameAs": [SITE["linkedin"]],
             "address": {"@type": "PostalAddress", "addressLocality": "Istanbul", "addressCountry": "TR"}},
            {"@type": "ProfessionalService", "@id": BASE + "/#org", "sameAs": same_as(), "@id": BASE + "/#service",
             "name": SITE["brand"], "url": BASE + "/", "founder": {"@id": BASE + "/#person"},
             "description": D["meta"]["home"][lang]["desc"],
             "areaServed": ["US", "EU", "TR"],
             "dateModified": SITE.get("updated", ""),
             "knowsAbout": ([t for g in D["toolstack"] for t in g["items"]]
                            + [s[lang + "_title"] for g in D["service_groups"] for s in g["services"]]),
             "hasOfferCatalog": {
                 "@type": "OfferCatalog", "name": "Services",
                 "itemListElement": [
                     {"@type": "OfferCatalog", "name": g[lang + "_title"],
                      "itemListElement": [
                          {"@type": "Offer",
                           "itemOffered": {"@type": "Service", "name": s[lang + "_title"],
                                           "description": s[lang]}}
                          for s in g["services"]]}
                     for g in D["service_groups"]]}},
            {"@type": "FAQPage", "@id": BASE + CANON[(lang, "home")] + "#faq", "inLanguage": lang,
             "mainEntity": [{"@type": "Question", "name": x["q"],
                             "acceptedAnswer": {"@type": "Answer", "text": x["a"]}}
                            for x in D["home"][lang]["faq"]]},
        ]})

    hm = D["home"][lang]
    poster = "".join(f'<span class="poster-line">{e(w)}</span>' for w in hm["poster"])
    fit = "".join(f'<div class="fit-col"><h3>{e(x["t"])}</h3><p>{e(x["d"])}</p></div>' for x in hm["fit"])
    offers = []
    for i, o in enumerate(hm["offers"], 1):
        title = e(o["t"])
        if o.get("link"):
            title = f'<a href="{link(lang, o["link"])}{o.get("hash", "")}">{title}</a>'
        offers.append(f'<li class="offer"><span class="offer-n">{i}</span><h3>{title}</h3>'
                      f'<p class="offer-time">{e(o["time"])}</p><p class="offer-d">{e(o["d"])}</p></li>')
    system = "".join(f'<li><b>{e(x["t"])}</b><span>{e(x["d"])}</span></li>' for x in hm["system"])
    more = "".join(
        f'<div class="more-col"><h3>{e(g[lang + "_title"])}</h3><ul>'
        + "".join(f'<li>{e(sv[lang + "_title"])}</li>' for sv in g["services"]) + "</ul></div>"
        for g in D["service_groups"])
    posts = []
    for slug in hm_feat:
        art = ARTICLES[slug]
        k = "article:" + slug
        posts.append(
            f'<a class="post" href="{link(lang, k)}">'
            f'<img src="{rel("assets/img/blog/" + slug + ".jpg")}" alt="" width="2520" height="1080"{LAZY}>'
            f'<h3>{e(art[lang]["title"])}</h3></a>')

    faq = "".join(f'<div><dt>{e(x["q"])}</dt><dd>{e(x["a"])}</dd></div>' for x in hm["faq"])

    videos_sec = ""
    if VIDEOS:
        vcards = "".join(video_card(lang, v) for v in VIDEOS[:3])
        videos_sec = f"""
  <section class="section" id="videos">
    <div class="wrap">
      <div class="sect-row">
        <h2 class="sect-title">{e(hm['videos_title'])}</h2>
        <a class="text-link" href="{link(lang, 'videos')}">{e(u['videos_all'])}</a>
      </div>
      <div class="post-list post-list-3">{vcards}</div>
    </div>
  </section>
"""

    return head(lang, "home") + header(lang, "home") + f"""
<main id="main">
  <section class="poster">
    <div class="wrap">
      <h1 class="poster-title">{poster}</h1>
      <div class="poster-foot">
        <div class="poster-block">
          <p class="poster-lead">{e(hm['lead'])}</p>
          <div class="btn-row">
            <a class="btn btn-invert" href="{SITE['calendly']}" rel="noopener">{e(u['cta_call'])}</a>
            <a class="btn btn-line" href="{link(lang, 'audit')}#free">{e(u['cta_free'])}</a>
          </div>
          {f'<p class="poster-sub poster-sub-in">{e(hm["sub"])}</p>' if VIDEOS else ''}
          <p class="poster-who">{e(hm['who'])} <a href="{SITE['linkedin']}" rel="noopener">LinkedIn</a></p>
        </div>
        {hero_videos(lang) if VIDEOS else f'<p class="poster-sub">{e(hm["sub"])}</p>'}
      </div>
    </div>
  </section>

  <div class="stats-wrap"><div class="stats">{stats}</div></div>

  <section class="section" id="fit">
    <div class="wrap">
      <h2 class="sect-title">{e(hm['fit_title'])}</h2>
      <div class="fit-cols">{fit}</div>
      <p class="fit-note">{e(hm['fit_note'])}</p>
    </div>
  </section>

  <section class="section" id="work">
    <div class="wrap">
      <h2 class="sect-title">{e(hm['offer_title'])}</h2>
      <ol class="offers">{"".join(offers)}</ol>
    </div>
  </section>

  <section class="section" id="system">
    <div class="wrap">
      <h2 class="sect-title">{e(hm['system_title'])}</h2>
      <ol class="flow">{system}</ol>
    </div>
  </section>

  <section class="band" id="anoiq">
    <div class="wrap band-grid">
      <h2>{e(hm['anoiq_title'])}</h2>
      <div>
        <p>{e(hm['anoiq'])}</p>
        <div class="btn-row">
          <a class="btn btn-invert" href="{link(lang, 'anoiq')}">{e(hm['anoiq_cta'])}</a>
          <a class="btn btn-line" href="{SITE['crm_url']}" rel="noopener">{e(u['nav_login'])}</a>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="more">
    <div class="wrap">
      <h2 class="sect-title">{e(hm['more_title'])}</h2>
      <div class="more-cols">{more}</div>
    </div>
  </section>

  <section class="section" id="faq">
    <div class="wrap faq-grid">
      <h2 class="sect-title">{e(hm['faq_title'])}</h2>
      <dl class="faq">{faq}</dl>
    </div>
  </section>

{videos_sec}
  <section class="section" id="writing">
    <div class="wrap">
      <div class="sect-row">
        <h2 class="sect-title">{e(hm['writing_title'])}</h2>
        <a class="text-link" href="{link(lang, 'blog')}">{e(hm['writing_cta'])}</a>
      </div>
      <div class="post-list post-list-3">{"".join(posts)}</div>
    </div>
  </section>

  <section class="section" id="about">
    <div class="wrap">
      <h2 class="sect-title">{e(hm['about_title'])}</h2>
      <div class="about-grid">
        <div class="about-body"><p>{e(hm['about'])}</p></div>
        <aside class="about-note"><p><b>{e(SITE['person'])}</b><br>{e(hm['about_role'])}, {e(SITE['brand'])}</p>
          <p><a href="{SITE['linkedin']}" rel="noopener">{e(hm['about_cta'])}</a></p></aside>
      </div>
      <div class="stack-line">{stack}</div>
    </div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_anoiq(lang):
    u, a = D["ui"][lang], D["anoiq"][lang]
    what = "".join(f"<li>{CHECK}<span>{e(x)}</span></li>" for x in a["what"])
    repo = SITE.get("anoiq_repo_url", "")
    terms = "".join(
        f'<div class="fit-col"><h3>{e(x["t"])}</h3><p>{e(x["d"] if (repo or "d_soon" not in x) else x["d_soon"])}</p></div>'
        for x in a["terms"])
    repo_btn = (f'<a class="btn btn-ghost" href="{repo}" rel="noopener">{e(a["repo_cta"])}</a>' if repo else "")
    how = "".join(
        f'<li><span class="n">{i + 1:02d}</span><div><h3>{e(st["title"])}</h3><p>{e(st["body"])}</p></div></li>'
        for i, st in enumerate(a["how"]))
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "SoftwareApplication", "name": "Anoiq", "isAccessibleForFree": True,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
             "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
             "url": BASE + CANON[(lang, "anoiq")],
             "description": D["meta"]["anoiq"][lang]["desc"],
             "publisher": {"@type": "Organization", "name": SITE["brand"], "url": BASE + "/"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_anoiq"], "item": BASE + CANON[(lang, "anoiq")]}]},
        ]})
    return head(lang, "anoiq") + header(lang, "anoiq") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <h1>{e(a['h1'])} <span class="muted">{e(a['h1_sub'])}</span></h1>
      <p class="lede" style="margin-top:1.5rem">{e(a['intro'])}</p>
      <div class="btn-row" style="margin-top:2.25rem">
        <a class="btn btn-primary" href="{SITE['crm_url']}" rel="noopener">{e(a['cta_login'])}</a>
        <a class="btn btn-ghost" href="{link(lang, 'contact')}">{e(a['cta_talk'])}</a>
        {repo_btn}
      </div>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <h2 class="sect-title">{e(a['terms_title'])}</h2>
      <div class="fit-cols">{terms}</div>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><h2>{e(a['what_title'])}</h2></div>
      <ul class="checklist">{what}</ul>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><h2>{e(a['how_title'])}</h2></div>
      <ol class="rail">{how}</ol>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><h2>{e(a['status_title'])}</h2></div>
      <p class="lede">{e(a['status'])}</p>
    </div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_audit(lang):
    u, a = D["ui"][lang], D["audit"][lang]

    includes = "".join(f"<li>{CHECK}<span>{e(x)}</span></li>" for x in a["includes"])
    steps = "".join(
        f'<li><span class="n">{i + 1:02d}</span><div><h3>{e(st["title"])}</h3><p>{e(st["body"])}</p></div></li>'
        for i, st in enumerate(a["steps"]))
    fit = "".join(f"<li>{e(x)}</li>" for x in a["fit"])
    nofit = "".join(f"<li>{e(x)}</li>" for x in a["nofit"])
    faq = "".join(
        f'<details><summary>{e(f["q"])}</summary><p>{e(f["a"])}</p></details>' for f in a["faq"])

    fr = a["free"]
    free_cols = "".join(
        f'<div class="tier{" tier-free" if i == 0 else ""}"><h3>{e(col["t"])}</h3><p class="tier-tag">{e(col["tag"])}</p><ul>'
        + "".join(f"<li>{e(x)}</li>" for x in col["items"]) + "</ul></div>"
        for i, col in enumerate(fr["cols"]))
    free_mail = ("mailto:" + SITE["email"] + "?subject=" + quote(fr["subject"]) + "&amp;body=" + quote(fr["body"]))

    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Service", "name": "Outbound Audit",
             "serviceType": "Outbound systems audit",
             "provider": {"@type": "Person", "name": SITE["person"], "url": BASE + "/"},
             "description": D["meta"]["audit"][lang]["desc"],
             "url": BASE + CANON[(lang, "audit")],
             "dateModified": SITE.get("updated", ""),
             "areaServed": ["US", "EU", "TR"]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": f["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in a["faq"]]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_audit"], "item": BASE + CANON[(lang, "audit")]}]},
        ]})

    return head(lang, "audit") + header(lang, "audit") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow">{e(a['eyebrow'])}</p>
      <h1>{e(a['h1'])} <span class="muted">{e(a['h1_sub'])}</span></h1>
      <p class="lede" style="margin-top:1.5rem">{e(a['intro'])}</p>
      <div class="btn-row" style="margin-top:2.25rem">
        <a class="btn btn-primary" href="{SITE['calendly']}" rel="noopener">{e(a['cta_primary'])} {ARW}</a>
        <a class="btn btn-ghost" href="{link(lang, 'contact')}">{e(a['cta_secondary'])}</a>
      </div>
    </div>
  </section>

  <section class="section" id="free">
    <div class="wrap">
      <h2 class="sect-title">{e(fr['title'])}</h2>
      <p class="lede">{e(fr['intro'])}</p>
      <div class="tiers">{free_cols}</div>
      <div class="btn-row" style="margin-top:2rem">
        <a class="btn btn-primary" href="{free_mail}">{e(fr['cta'])}</a>
      </div>
      <p class="tier-note">{e(fr['note'])}</p>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">01</p><h2>{e(a['includes_title'])}</h2></div>
      <ul class="checklist">{includes}</ul>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">02</p><h2>{e(a['steps_title'])}</h2></div>
      <ol class="rail">{steps}</ol>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">03</p><h2>{e(a['deliver_title'])}</h2></div>
      <p class="lede">{e(a['deliver'])}</p>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="fit-grid">
        <div class="fit-box fit-yes"><h3>{e(a['fit_title'])}</h3><ul>{fit}</ul></div>
        <div class="fit-box fit-no"><h3>{e(a['nofit_title'])}</h3><ul>{nofit}</ul></div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">04</p><h2>{e(a['faq_title'])}</h2></div>
      <div class="faq">{faq}</div>
    </div>
  </section>
{cta_band(lang, key_exclude="audit")}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_tools(lang):
    u, tp = D["ui"][lang], D["tools_page"][lang]
    kind_label = {"tool": {"en": "Free tool", "tr": "Ücretsiz araç"},
                  "resource": {"en": "Free PDF", "tr": "Ücretsiz PDF"}}
    cards = "".join(
        f'<a class="tool" href="{link(lang, t["key"]) if t.get("key") else t["url"]}"><span class="kind">{e(kind_label[t["kind"]][lang])}</span>'
        f'<h2>{e(t[lang + "_title"])}</h2><p>{e(t[lang])}</p>'
        f'<span class="go">{e(tp["download"] if t["kind"] == "resource" else tp["open"])} {ARW}</span></a>'
        for t in D["tools"])

    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "CollectionPage", "name": D["meta"]["tools"][lang]["title"],
             "description": D["meta"]["tools"][lang]["desc"],
             "url": BASE + CANON[(lang, "tools")],
             "hasPart": [{"@type": "WebApplication" if t["kind"] == "tool" else "CreativeWork",
                          "name": t[lang + "_title"],
                          "url": (BASE + CANON[(lang, t["key"])]) if t.get("key") else t["url"],
                          "applicationCategory": "BusinessApplication",
                          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
                         for t in D["tools"]]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_tools"], "item": BASE + CANON[(lang, "tools")]}]},
        ]})

    return head(lang, "tools") + header(lang, "tools") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow">{e(u['nav_tools'])}</p>
      <h1>{e(tp['h1'])}</h1>
      <p class="lede" style="margin-top:1.5rem">{e(tp['intro'])}</p>
    </div>
  </section>

  <section class="section">
    <div class="wrap"><div class="tool-list">{cards}</div></div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_contact(lang):
    u, c = D["ui"][lang], D["contact"][lang]
    hrefs = {"calendly": SITE["calendly"], "email": "mailto:" + SITE["email"], "linkedin": SITE["linkedin"]}
    cards = "".join(
        f'<a class="contact-card" href="{hrefs[cd["type"]]}"{NOOPEN if cd["type"] != "email" else ""}>'
        f'<span class="label">{e(cd["label"])}</span><span class="value">{e(cd["value"])}</span>'
        f'<span class="go">{e(cd["action"])} {ARW}</span></a>' for cd in c["cards"])
    expect = "".join(f"<li>{e(x)}</li>" for x in c["expect"])

    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "ContactPage", "url": BASE + CANON[(lang, "contact")],
             "name": D["meta"]["contact"][lang]["title"],
             "mainEntity": {"@type": "Person", "name": SITE["person"], "jobTitle": SITE["role"],
                            "email": SITE["email"], "sameAs": [SITE["linkedin"]]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_contact"], "item": BASE + CANON[(lang, "contact")]}]},
        ]})

    return head(lang, "contact") + header(lang, "contact") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow">{e(u['nav_contact'])}</p>
      <h1>{e(c['h1'])}</h1>
      <p class="lede" style="margin-top:1.5rem">{e(c['intro'])}</p>
    </div>
  </section>

  <section class="section">
    <div class="wrap"><div class="contact-grid">{cards}</div></div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">01</p><h2>{e(c['expect_title'])}</h2></div>
      <ul class="plain-list">{expect}</ul>
    </div>
  </section>

  <section class="section">
    <div class="wrap">
      <div class="sect-head"><p class="eyebrow">02</p><h2>{e(c['where_title'])}</h2></div>
      <p class="lede">{e(c['where'])}</p>
    </div>
  </section>
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_404():
    lang = "en"
    u = D["ui"][lang]
    body = head(lang, "home").replace("<title>", "<title>404: ").replace(
        f'<link rel="canonical" href="{BASE}/">', '<meta name="robots" content="noindex">')
    return body + header(lang, "home") + f"""
<main id="main">
  <div class="wrap center-page">
    <div>
      <p class="code">404</p>
      <h1 style="margin:1rem 0">This page isn't here.</h1>
      <p class="lede" style="margin-inline:auto">The link may be old or mistyped. Bu sayfa bulunamadı.</p>
      <div class="btn-row" style="justify-content:center;margin-top:2rem">
        <a class="btn btn-primary" href="/">{e(u['nav_home'])} {ARW}</a>
        <a class="btn btn-ghost" href="/tr/">Türkçe</a>
      </div>
    </div>
  </div>
</main>
{footer(lang)}</body>
</html>
"""



# ---------------------------------------------------------------------------
# Tool pages. Each is fully client-side: the calculator is arithmetic, the
# checker reads public DNS over HTTPS from the visitor's own browser, and the
# builder is a local ordering exercise. No backend, nothing stored.
# ---------------------------------------------------------------------------

def tool_shell(lang, key, body, extra_js=""):
    t = D["tool_pages"][key][lang]
    u = D["ui"][lang]
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebApplication", "name": t["h1"], "url": BASE + CANON[(lang, key)],
             "applicationCategory": "BusinessApplication", "operatingSystem": "Any",
             "description": t["desc"], "inLanguage": lang,
             "dateModified": SITE.get("updated", ""),
             "isAccessibleForFree": True,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
             "author": {"@type": "Person", "name": SITE["person"], "url": BASE + "/"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_tools"], "item": BASE + CANON[(lang, "tools")]},
                {"@type": "ListItem", "position": 3, "name": t["h1"], "item": BASE + CANON[(lang, key)]}]},
        ]})
    return head(lang, key) + header(lang, key) + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow">{e(t['eyebrow'])}</p>
      <h1>{e(t['h1'])}</h1>
      <p class="lede" style="margin-top:1.5rem">{e(t['intro'])}</p>
    </div>
  </section>
{body}
  <section class="section">
    <div class="wrap"><p class="tool-note">{e(t['note'])}</p></div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}<script>
{extra_js}
</script>
</body>
</html>
"""


def page_calculator(lang):
    t = D["tool_pages"]["calculator"][lang]
    fields = "".join(
        f'<div class="field"><label for="f_{f["k"]}">{e(f["label"])}'
        + (f' <span class="unit">{e(f["unit"])}</span>' if f["unit"] else "")
        + f'</label><input id="f_{f["k"]}" type="number" inputmode="decimal" '
          f'value="{f["v"]}" step="{f["step"]}" min="0"></div>'
        for f in t["fields"])
    outs = "".join(
        f'<div class="outcell"><span class="outv" id="o_{o["k"]}">&middot;</span>'
        f'<span class="outl">{e(o["label"])}</span></div>' for o in t["outputs"])

    body = f"""
  <section class="section">
    <div class="wrap">
      <div class="tool-grid">
        <form class="tool-panel" id="calc" autocomplete="off" onsubmit="return false">
          <h2 class="tool-h">{e(t['inputs_title'])}</h2>
          <div class="fields">{fields}</div>
          <button class="btn btn-ghost" type="button" id="reset">{e(t['reset'])}</button>
        </form>
        <div class="tool-panel">
          <h2 class="tool-h">{e(t['outputs_title'])}</h2>
          <div class="outgrid" aria-live="polite">{outs}</div>
        </div>
      </div>
    </div>
  </section>
"""
    import json as _j
    defaults = _j.dumps({f["k"]: f["v"] for f in t["fields"]})
    money_keys = _j.dumps([o["k"] for o in t["outputs"] if o.get("money")])
    loc = "tr-TR" if lang == "tr" else "en-US"
    js = """
(function(){
  var D = __DEFAULTS__, MONEY = __MONEY__, LOC = "__LOC__";
  function g(k){ var el = document.getElementById("f_"+k); var v = parseFloat(el && el.value);
    return isFinite(v) && v >= 0 ? v : 0; }
  function fmt(n){ return Math.round(n).toLocaleString(LOC); }
  function cash(n){ return Math.round(n).toLocaleString(LOC, {style:"currency", currency:"USD", maximumFractionDigits:0}); }
  function up(k, v){ var el = document.getElementById("o_"+k); if(!el) return;
    el.textContent = (MONEY.indexOf(k) > -1) ? cash(v) : fmt(v); }
  function calc(){
    var rev=g("revenue"), acv=g("acv"), win=g("win")/100, opp=g("opp")/100,
        mtg=g("mtg")/100, rep=g("reply")/100, steps=g("steps"), cpl=g("cpl");
    var deals = acv > 0 ? Math.ceil(rev/acv) : 0;
    var opps  = win > 0 ? Math.ceil(deals/win) : 0;
    var meet  = opp > 0 ? Math.ceil(opps/opp) : 0;
    var repl  = mtg > 0 ? Math.ceil(meet/mtg) : 0;
    var leads = rep > 0 ? Math.ceil(repl/rep) : 0;
    var mails = Math.round(leads*steps);
    var cost  = leads*cpl;
    up("deals",deals); up("opps",opps); up("meetings",meet); up("replies",repl);
    up("leads",leads); up("emails",mails); up("cost",cost);
    up("cpo", opps ? cost/opps : 0); up("cpd", deals ? cost/deals : 0);
  }
  var form = document.getElementById("calc");
  if(form){ form.addEventListener("input", calc); }
  var r = document.getElementById("reset");
  if(r){ r.addEventListener("click", function(){
    Object.keys(D).forEach(function(k){ var el=document.getElementById("f_"+k); if(el) el.value = D[k]; });
    calc(); }); }
  calc();
})();
""".replace("__DEFAULTS__", defaults).replace("__MONEY__", money_keys).replace("__LOC__", loc)
    return tool_shell(lang, "calculator", body, js)


def page_authcheck(lang):
    import json as _j
    t = D["tool_pages"]["authcheck"][lang]
    body = f"""
  <section class="section">
    <div class="wrap">
      <form class="tool-panel" id="ac" autocomplete="off" onsubmit="return false">
        <div class="fields fields-row">
          <div class="field"><label for="ac_domain">{e(t['domain_label'])}</label>
            <input id="ac_domain" type="text" placeholder="{e(t['domain_ph'])}" spellcheck="false"></div>
          <div class="field"><label for="ac_sel">{e(t['selector_label'])}</label>
            <input id="ac_sel" type="text" value="google" placeholder="{e(t['selector_ph'])}" spellcheck="false"></div>
        </div>
        <p class="field-help">{e(t['selector_help'])}</p>
        <button class="btn btn-primary" type="submit" id="ac_go">{e(t['run'])}</button>
      </form>
      <div id="ac_out" class="ac-out" aria-live="polite"></div>
    </div>
  </section>
"""
    js = """
(function(){
  var M = __MSG__, L = __LABELS__;
  var RUN = "__RUN__", BUSY = "__BUSY__", ERRD = "__ERRD__", ERRN = "__ERRN__";
  var out = document.getElementById("ac_out"), go = document.getElementById("ac_go");
  var form = document.getElementById("ac");

  function esc(s){ var p = document.createElement("span"); p.textContent = s; return p.innerHTML; }

  function txt(name){
    var urls = ["https://cloudflare-dns.com/dns-query?name=" + encodeURIComponent(name) + "&type=TXT",
                "https://dns.google/resolve?name=" + encodeURIComponent(name) + "&type=TXT"];
    function tryOne(i){
      if(i >= urls.length) return Promise.resolve(null);
      return fetch(urls[i], {headers:{"Accept":"application/dns-json"}})
        .then(function(r){ if(!r.ok) throw 0; return r.json(); })
        .then(function(j){
          return (j.Answer || []).filter(function(a){ return a.type === 16; })
            .map(function(a){ return String(a.data).replace(/^"|"$/g,"").replace(/"\s*"/g,""); });
        })
        .catch(function(){ return tryOne(i+1); });
    }
    return tryOne(0);
  }

  function card(title, state, record, notes){
    var cls = state === "ok" ? "ac-ok" : (state === "warn" ? "ac-warn" : "ac-bad");
    var h = '<article class="ac-card ' + cls + '"><h2>' + esc(title) + '</h2>';
    h += '<p class="ac-lab">' + esc(record ? L.record : L.none) + '</p>';
    if(record){ h += '<pre class="ac-rec">' + esc(record) + '</pre>'; }
    h += '<p class="ac-lab">' + esc(L.notes) + '</p><ul class="ac-notes">';
    notes.forEach(function(n){ h += '<li>' + esc(n) + '</li>'; });
    return h + '</ul></article>';
  }

  function spfLookups(rec){
    var n = 0, parts = rec.split(/\s+/);
    parts.forEach(function(p){
      if(/^include:/i.test(p) || /^exists:/i.test(p) || /^redirect=/i.test(p) ||
         /^ptr$/i.test(p) || /^ptr:/i.test(p) || /^mx$/i.test(p) || /^mx:/i.test(p) ||
         /^a$/i.test(p) || /^a:/i.test(p)) n++;
    });
    return n;
  }

  function run(){
    var dom = (document.getElementById("ac_domain").value || "").trim().toLowerCase()
                .replace(/^https?:\/\//,"").replace(/\/.*$/,"").replace(/^www\./,"");
    var sel = (document.getElementById("ac_sel").value || "google").trim();
    if(!/^[a-z0-9.-]+\.[a-z]{2,}$/.test(dom)){ out.innerHTML = '<p class="ac-err">' + esc(ERRD) + '</p>'; return; }
    go.disabled = true; go.textContent = BUSY; out.innerHTML = "";

    Promise.all([txt(dom), txt(sel + "._domainkey." + dom), txt("_dmarc." + dom)])
      .then(function(res){
        if(res[0] === null && res[1] === null && res[2] === null){
          out.innerHTML = '<p class="ac-err">' + esc(ERRN) + '</p>'; return;
        }
        var html = "";

        // SPF
        var spfAll = (res[0] || []).filter(function(r){ return /^v=spf1/i.test(r); });
        var spf = spfAll[0] || "", n = [], st = "bad";
        if(!spf){ n.push(M.spf_none); }
        else {
          if(spfAll.length > 1) n.push(M.spf_multi);
          if(/-all\s*$/i.test(spf)){ st = "ok"; n.push(M.spf_ok); }
          else if(/~all\s*$/i.test(spf)){ st = "warn"; n.push(M.spf_soft); }
          else if(/[?+]all\s*$/i.test(spf)){ st = "bad"; n.push(M.spf_weak); }
          else { st = "warn"; n.push(M.spf_noall); }
          var lk = spfLookups(spf);
          if(lk > 10){ st = "bad"; n.push(M.spf_lookups_warn.replace("{n}", lk)); }
          else { n.push(M.spf_lookups_ok.replace("{n}", lk)); }
          if(spfAll.length > 1) st = "bad";
        }
        html += card("SPF", st, spf, n);

        // DKIM
        var dk = (res[1] || []).filter(function(r){ return /v=DKIM1|(^|;)\s*p=/i.test(r); })[0] || "";
        n = []; st = "bad";
        if(!dk){ n.push(M.dkim_none); }
        else if(/(^|;)\s*p=\s*(;|$)/i.test(dk)){ st = "bad"; n.push(M.dkim_revoked); }
        else { st = "ok"; n.push(M.dkim_ok); }
        html += card("DKIM (" + sel + ")", st, dk, n);

        // DMARC
        var dm = (res[2] || []).filter(function(r){ return /^v=DMARC1/i.test(r); })[0] || "";
        n = []; st = "bad";
        if(!dm){ n.push(M.dmarc_none); }
        else {
          var pol = (dm.match(/[;\s]p=\s*([a-z]+)/i) || [])[1];
          if(pol === "reject"){ st = "ok"; n.push(M.dmarc_reject); }
          else if(pol === "quarantine"){ st = "warn"; n.push(M.dmarc_quarantine); }
          else { st = "warn"; n.push(M.dmarc_none_policy); }
          var pct = (dm.match(/[;\s]pct=\s*(\d+)/i) || [])[1];
          if(pct && pct !== "100"){ n.push(M.dmarc_pct.replace("{n}", pct)); if(st === "ok") st = "warn"; }
          if(/rua=/i.test(dm)){ n.push(M.dmarc_rua); } else { n.push(M.dmarc_norua); if(st === "ok") st = "warn"; }
        }
        html += card("DMARC", st, dm, n);

        out.innerHTML = html;
      })
      .catch(function(){ out.innerHTML = '<p class="ac-err">' + esc(ERRN) + '</p>'; })
      .then(function(){ go.disabled = false; go.textContent = RUN; });
  }

  if(form){ form.addEventListener("submit", function(ev){ ev.preventDefault(); run(); }); }
  if(go){ go.addEventListener("click", run); }
})();
""".replace("__MSG__", _j.dumps(t["msg"], ensure_ascii=False)) \
   .replace("__LABELS__", _j.dumps(t["labels"], ensure_ascii=False)) \
   .replace("__RUN__", t["run"]).replace("__BUSY__", t["running"]) \
   .replace("__ERRD__", t["err_domain"]).replace("__ERRN__", t["err_net"])
    return tool_shell(lang, "authcheck", body, js)


def page_builder(lang):
    import json as _j
    t = D["tool_pages"]["builder"][lang]
    body = f"""
  <section class="section">
    <div class="wrap">
      <div class="tool-grid">
        <div class="tool-panel">
          <h2 class="tool-h">{e(t['pool_title'])}</h2>
          <ul class="pool" id="pool"></ul>
        </div>
        <div class="tool-panel">
          <h2 class="tool-h">{e(t['seq_title'])}</h2>
          <ol class="seq" id="seq"></ol>
          <p class="seq-empty" id="empty">{e(t['empty'])}</p>
          <div class="btn-row" style="margin-top:1.25rem">
            <button class="btn btn-primary" type="button" id="check">{e(t['check'])}</button>
            <button class="btn btn-ghost" type="button" id="again">{e(t['again'])}</button>
          </div>
          <div id="verdict" class="verdict" aria-live="polite"></div>
        </div>
      </div>
    </div>
  </section>
"""
    js = """
(function(){
  var S = __STAGES__, T = __TXT__;
  var pool = document.getElementById("pool"), seq = document.getElementById("seq"),
      empty = document.getElementById("empty"), verdict = document.getElementById("verdict");
  var left = [], placed = [];

  function esc(s){ var p = document.createElement("span"); p.textContent = s; return p.innerHTML; }
  function shuffle(a){ for(var i=a.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=a[i];a[i]=a[j];a[j]=t; } return a; }

  function render(){
    pool.innerHTML = left.map(function(i){
      return '<li><button type="button" class="stage" data-add="'+i+'">'+esc(S[i].t)+'</button></li>';
    }).join("");
    seq.innerHTML = placed.map(function(i, pos){
      return '<li><span class="stage-t">'+esc(S[i].t)+'</span>'
        + '<span class="stage-ops">'
        + '<button type="button" data-up="'+pos+'" aria-label="'+esc(T.up)+'">&uarr;</button>'
        + '<button type="button" data-down="'+pos+'" aria-label="'+esc(T.down)+'">&darr;</button>'
        + '<button type="button" data-rm="'+pos+'" aria-label="'+esc(T.remove)+'">&times;</button>'
        + '</span></li>';
    }).join("");
    empty.style.display = placed.length ? "none" : "block";
  }

  function reset(){ left = shuffle(S.map(function(_, i){ return i; })); placed = []; verdict.innerHTML = ""; render(); }

  document.addEventListener("click", function(ev){
    var b = ev.target.closest && ev.target.closest("button"); if(!b) return;
    var a = b.getAttribute("data-add"), u = b.getAttribute("data-up"),
        dn = b.getAttribute("data-down"), rm = b.getAttribute("data-rm");
    if(a !== null && a !== undefined){ var i = +a; placed.push(i); left = left.filter(function(x){ return x !== i; }); verdict.innerHTML=""; render(); }
    else if(u){ var p = +u; if(p > 0){ var t2 = placed[p-1]; placed[p-1] = placed[p]; placed[p] = t2; verdict.innerHTML=""; render(); } }
    else if(u === "0"){ /* already first */ }
    else if(dn !== null && dn !== undefined){ var q = +dn; if(q < placed.length-1){ var t3 = placed[q+1]; placed[q+1] = placed[q]; placed[q] = t3; verdict.innerHTML=""; render(); } }
    else if(rm !== null && rm !== undefined){ var r = +rm; left.push(placed[r]); placed.splice(r,1); verdict.innerHTML=""; render(); }
  });

  document.getElementById("again").addEventListener("click", reset);
  document.getElementById("check").addEventListener("click", function(){
    if(placed.length < S.length){ verdict.innerHTML = '<p class="v-head v-bad">'+esc(T.incomplete)+'</p>'; return; }
    var wrong = placed.map(function(i, pos){ return {i:i, pos:pos}; }).filter(function(x){ return x.i !== x.pos; });
    var head = wrong.length === 0 ? '<p class="v-head v-ok">'+esc(T.perfect)+'</p>'
             : (wrong.length <= 3 ? '<p class="v-head v-warn">'+esc(T.good)+'</p>'
                                  : '<p class="v-head v-bad">'+esc(T.bad)+'</p>');
    var list = wrong.map(function(x){
      return '<li><strong>'+esc(S[x.i].t)+'</strong>'
           + '<span class="v-pos">'+esc(T.correct)+' '+(x.i+1)+'</span>'
           + '<span class="v-why">'+esc(S[x.i].w)+'</span></li>';
    }).join("");
    verdict.innerHTML = head + (list ? '<ul class="v-list">'+list+'</ul>' : "");
  });

  reset();
})();
""".replace("__STAGES__", _j.dumps(t["stages"], ensure_ascii=False)) \
   .replace("__TXT__", _j.dumps({"up": t["up"], "down": t["down"], "remove": t["remove"],
                                 "perfect": t["score_perfect"], "good": t["score_good"],
                                 "bad": t["score_bad"], "incomplete": t["incomplete"],
                                 "correct": t["correct_label"]}, ensure_ascii=False))
    return tool_shell(lang, "builder", body, js)



# ---------------------------------------------------------------------------
# Articles. One entry in content.json produces both language versions, the
# blog index cards, the sitemap rows, the llms.txt lines and the TechArticle
# structured data. Nothing about an article is written down twice.
# ---------------------------------------------------------------------------

TYPE_LABEL = {
    "en": {"Guide": "Guide", "Article": "Article", "Report": "Report", "Case Study": "Case Study"},
    "tr": {"Guide": "Rehber", "Article": "Makale", "Report": "Rapor", "Case Study": "Vaka analizi"},
}
MONTHS_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December"]


def human_date(iso, lang):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS_TR[m-1]} {y}" if lang == "tr" else f"{MONTHS_EN[m-1]} {d}, {y}"


def article_body_html(lang, art):
    out = []
    for blk in art[lang]["body"]:
        if "h" in blk:
            out.append(f"<h2>{inline(lang, blk['h'])}</h2>")
        if "p" in blk:
            out.append(f"<p>{inline(lang, blk['p'])}</p>")
        if "ul" in blk:
            items = "".join(f"<li>{inline(lang, li)}</li>" for li in blk["ul"])
            out.append(f'<ul class="a-list">{items}</ul>')
        if "note" in blk:
            out.append(f'<p class="a-note">{inline(lang, blk["note"])}</p>')
    return "\n      ".join(out)


def page_article(lang, key):
    slug = key.split(":", 1)[1]
    art = ARTICLES[slug]
    a, u = art[lang], D["ui"][lang]
    mins = read_time(art, lang)
    kind = TYPE_LABEL[lang].get(art["type"], art["type"])
    meta_line = " / ".join([kind, human_date(art["publishedAt"], lang),
                            f"{mins} {u['read_min']}"])

    srcs = "".join(
        f'<li><a href="{s["url"]}" rel="noopener">{e(s["t"])}</a>'
        f'<span class="src-pub">{e(s["pub"])}</span></li>' for s in art["sources"])

    cover = rel("assets/img/blog/" + slug + ".jpg")
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Article", "headline": a["title"], "description": a["description"],
             "url": BASE + CANON[(lang, key)], "inLanguage": lang,
             "datePublished": art["publishedAt"], "dateModified": art["publishedAt"],
             "image": BASE + "/assets/img/blog/" + slug + ".jpg",
             "wordCount": article_words(art, lang),
             "author": {"@type": "Person", "name": art["author"], "url": BASE + "/",
                        "jobTitle": SITE["role"], "sameAs": [SITE["linkedin"]]},
             "publisher": {"@type": "Organization", "name": SITE["brand"], "url": BASE + "/"},
             "isAccessibleForFree": True,
             "citation": [{"@type": "CreativeWork", "name": s["t"], "url": s["url"]}
                          for s in art["sources"]],
             "about": [{"@type": "Thing", "name": t} for t in art["topics"]]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_blog"], "item": BASE + CANON[(lang, "blog")]},
                {"@type": "ListItem", "position": 3, "name": a["title"], "item": BASE + CANON[(lang, key)]}]},
        ]})

    return head(lang, key) + header(lang, key) + f"""
<main id="main">
  <article class="a-wrap">
    <header class="a-head">
      <div class="wrap">
        <p class="eyebrow">{e(meta_line)}</p>
        <h1>{e(a['title'])}</h1>
        <p class="a-by">{e(u['by'])} <a href="{link(lang, 'home')}">{e(art['author'])}</a></p>
      </div>
    </header>

    <div class="wrap">
      <img class="a-cover" src="{cover}" width="2520" height="1080"
           alt="{e(a['cover_alt'])}">
    </div>

    <div class="wrap a-body">
      <p class="a-answer"><strong>{e(u['short_answer'])}</strong> {inline(lang, a['answer'])}</p>
      {article_body_html(lang, art)}

      <h2 class="a-src-h">{e(u['sources'])}</h2>
      <ol class="a-src">{srcs}</ol>
      <p class="a-disclaim">{e(u['article_disclaimer'])}</p>
    </div>
  </article>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


DUR = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def dur_parts(iso):
    m = DUR.match(iso or "")
    if not m or not any(m.groups()):
        raise SystemExit(f"FAIL: video duration {iso!r} is not ISO 8601 like PT12M30S")
    return tuple(int(x or 0) for x in m.groups())


def dur_human(iso):
    h, m, sec = dur_parts(iso)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def dur_seconds(iso):
    h, m, sec = dur_parts(iso)
    return h * 3600 + m * 60 + sec


def clock(t):
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def yt_embed(v):
    return "https://www.youtube.com/embed/" + v["youtube_id"]


def yt_watch(v, t=0):
    return "https://www.youtube.com/watch?v=" + v["youtube_id"] + (f"&t={t}s" if t else "")


def yt_thumb(v, size="maxresdefault"):
    return f"https://i.ytimg.com/vi/{v['youtube_id']}/{size}.jpg"


def video_tag(lang, v):
    label = D["ui"][lang]["video_types"].get(v.get("type", ""), "")
    return f'<span class="vtag">{e(label)}</span>' if label else ""


def hero_videos(lang):
    """Hero player: the newest (or pinned) video large, up to four to switch
    between. Every item is a plain link to its watch page; site.js upgrades the
    links to play in place, so it still works with scripts off."""
    u = D["ui"][lang]
    vids = sorted(VIDEOS, key=lambda v: not v.get("pinned", False))[:4]
    first = vids[0]
    def data(v):
        return (f'data-yt="{v["youtube_id"]}" data-title="{e(v[lang]["title"])}" '
                f'data-tag="{e(u["video_types"].get(v.get("type", ""), ""))}"')
    thumbs = "".join(
        f'<a class="hv-thumb" href="{link(lang, "video:" + v["slug"])}" {data(v)}'
        f'{CUR_ATTR.replace("page", "true") if v is first else ""}>'
        f'<img src="{yt_thumb(v, "mqdefault")}" alt="" width="320" height="180">'
        f'<span>{e(v[lang]["title"])}</span></a>' for v in vids) if len(vids) > 1 else ""
    return (f'<div class="hero-video" data-hero-video>'
            f'<a class="hv-main" href="{link(lang, "video:" + first["slug"])}" {data(first)}>'
            f'<img src="{yt_thumb(first, "hqdefault")}" alt="" width="480" height="360">'
            f'<span class="hv-play" aria-hidden="true"></span>'
            f'<span class="sr-only">{e(u["video_play"])}: </span>'
            f'<span class="hv-cap"><span class="vtag" data-hv-tag>{e(u["video_types"].get(first.get("type", ""), ""))}</span>'
            f'<span data-hv-title>{e(first[lang]["title"])}</span></span></a>'
            f'<div class="hv-list">{thumbs}</div></div>')


def video_card(lang, v, lazy=True, tag="h3"):
    k = "video:" + v["slug"]
    return (f'<a class="post" href="{link(lang, k)}">'
            f'<img src="{yt_thumb(v, "mqdefault")}" alt="" width="320" height="180"{LAZY if lazy else ""}>'
            f'<p class="post-meta">{video_tag(lang, v)}{e(human_date(v["publishedAt"], lang))} / {dur_human(v["duration"])}</p>'
            f'<{tag}>{e(v[lang]["title"])}</{tag}></a>')


def video_object(lang, v):
    """One description of a video, used by the watch page and the index."""
    key = "video:" + v["slug"]
    obj = {"@type": "VideoObject", "@id": BASE + CANON[(lang, key)] + "#video",
           "name": v[lang]["title"], "description": v[lang]["description"],
           "thumbnailUrl": [yt_thumb(v), yt_thumb(v, "hqdefault")],
           "uploadDate": v["publishedAt"] + "T09:00:00+03:00",
           "duration": v["duration"], "embedUrl": yt_embed(v),
           "url": BASE + CANON[(lang, key)], "inLanguage": v.get("lang", "tr"),
           "publisher": {"@type": "Organization", "@id": BASE + "/#org", "name": SITE["brand"],
                         "url": BASE + "/"}}
    ch = v.get("chapters", [])
    if ch:
        total = dur_seconds(v["duration"])
        obj["hasPart"] = [
            {"@type": "Clip", "name": c[lang], "startOffset": c["t"],
             "endOffset": (ch[i + 1]["t"] if i + 1 < len(ch) else total),
             "url": yt_watch(v, c["t"])} for i, c in enumerate(ch)]
    if v.get("tools"):
        obj["about"] = [{"@type": "SoftwareApplication", "name": t["name"], "url": t["url"],
                         "applicationCategory": "BusinessApplication"} for t in v["tools"]]
    return obj


def page_video(lang, key):
    v = VIDEO_BY_SLUG[key.split(":", 1)[1]]
    a, u = v[lang], D["ui"][lang]
    meta_line = " / ".join([x for x in (u["video_types"].get(v.get("type", ""), ""),
                                         human_date(v["publishedAt"], lang), dur_human(v["duration"])) if x])
    summary = "".join(f"<p>{inline(lang, para)}</p>" for para in a.get("summary", []))
    verdict = (f'<h2>{e(u["video_verdict"])}</h2><p>{inline(lang, a["verdict"])}</p>'
               if a.get("verdict", "").strip() else "")
    tools = ""
    if v.get("tools"):
        tools = (f'<h2>{e(u["video_tools"])}</h2><ul>'
                 + "".join(f'<li><a href="{t["url"]}" rel="noopener">{e(t["name"])}</a></li>'
                           for t in v["tools"]) + "</ul>")
    chapters = ""
    if v.get("chapters"):
        chapters = (f'<h2>{e(u["video_chapters"])}</h2><ol class="chapters">'
                    + "".join(f'<li><a href="{yt_watch(v, c["t"])}" rel="noopener">'
                              f'<span class="t">{clock(c["t"])}</span>{e(c[lang])}</a></li>'
                              for c in v["chapters"]) + "</ol>")
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            video_object(lang, v),
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_videos"], "item": BASE + CANON[(lang, "videos")]},
                {"@type": "ListItem", "position": 3, "name": a["title"], "item": BASE + CANON[(lang, key)]}]},
        ]})
    og = (f'  <meta property="og:video" content="{yt_embed(v)}">\n'
          f'  <link rel="preconnect" href="https://www.youtube.com">\n')
    return head(lang, key, og, og_image=yt_thumb(v), og_type="video.other") + header(lang, key) + f"""
<main id="main">
  <article class="a-wrap">
    <header class="a-head">
      <div class="wrap">
        <p class="eyebrow">{e(meta_line)}</p>
        <h1>{e(a['title'])}</h1>
      </div>
    </header>

    <div class="wrap">
      <iframe class="video-frame" src="{yt_embed(v)}" title="{e(a['title'])}"
              allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>
    </div>

    <div class="wrap a-body">
      <p class="a-answer"><strong>{e(u['short_answer'])}</strong> {inline(lang, a['description'])}</p>
      {summary}
      {verdict}
      {tools}
      {chapters}
      <p><a class="text-link" href="{yt_watch(v)}" rel="noopener">{e(u['video_watch_yt'])}</a></p>
    </div>
  </article>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_videos(lang):
    u, vp = D["ui"][lang], D["videos_page"][lang]
    cards = "".join(video_card(lang, v, lazy=bool(i), tag="h2") for i, v in enumerate(VIDEOS))
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "CollectionPage", "name": vp["title"], "url": BASE + CANON[(lang, "videos")],
             "inLanguage": lang,
             "mainEntity": {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i + 1,
                  "url": BASE + CANON[(lang, "video:" + v["slug"])], "name": v[lang]["title"]}
                 for i, v in enumerate(VIDEOS)]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_videos"], "item": BASE + CANON[(lang, "videos")]}]},
        ]})
    return head(lang, "videos") + header(lang, "videos") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <h1>{e(vp['h1'])}</h1>
      <p class="lede" style="margin-top:1.5rem">{e(vp['intro'])}</p>
    </div>
  </section>
  <section class="section">
    <div class="wrap">
      <div class="post-list post-list-3">{cards}</div>
    </div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def page_blog(lang):
    u = D["ui"][lang]
    bp = D["blog"][lang]
    cards = []
    for _i, art in enumerate(sorted(D["articles"], key=lambda x: x["publishedAt"], reverse=True)):
        a = art[lang]
        k = "article:" + art["slug"]
        kind = TYPE_LABEL[lang].get(art["type"], art["type"])
        cards.append(
            f'<a class="post" href="{link(lang, k)}">'
            f'<img src="{rel("assets/img/blog/" + art["slug"] + ".jpg")}" alt="" width="2520" height="1080"{LAZY if _i else ""}>'
            f'<span class="post-meta">{e(kind)} / {e(human_date(art["publishedAt"], lang))} / '
            f'{read_time(art, lang)} {e(u["read_min"])}</span>'
            f'<h2>{e(a["title"])}</h2><p>{e(a["description"])}</p></a>')

    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Blog", "name": bp["title"], "url": BASE + CANON[(lang, "blog")],
             "inLanguage": lang,
             # Author on every listed post too: answer engines commonly read the
             # index instead of following through to each article, and an
             # unattributed node there costs the attribution the page is for.
             "blogPost": [{"@type": "Article", "headline": art[lang]["title"],
                           "url": BASE + CANON[(lang, "article:" + art["slug"])],
                           "author": {"@type": "Person", "name": art["author"]},
                           "datePublished": art["publishedAt"]} for art in D["articles"]]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["nav_home"], "item": BASE + CANON[(lang, "home")]},
                {"@type": "ListItem", "position": 2, "name": u["nav_blog"], "item": BASE + CANON[(lang, "blog")]}]},
        ]})

    return head(lang, "blog") + header(lang, "blog") + f"""
<main id="main">
  <section class="hero">
    <div class="wrap">
      <p class="eyebrow">{e(u['nav_blog'])}</p>
      <h1>{e(bp['h1'])}</h1>
      <p class="lede" style="margin-top:1.5rem">{e(bp['intro'])}</p>
    </div>
  </section>
  <section class="section">
    <div class="wrap"><div class="post-list">{"".join(cards)}</div></div>
  </section>
{cta_band(lang)}
</main>
{footer(lang)}
{ld}</body>
</html>
"""


def lastmod(key):
    if key.startswith("article:"):
        art = ARTICLES[key.split(":", 1)[1]]
        return art.get("updatedAt", art["publishedAt"])
    if key.startswith("video:"):
        return VIDEO_BY_SLUG[key.split(":", 1)[1]]["publishedAt"]
    return SITE["updated"]


def xml(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def sitemap():
    """lastmod is the field search engines act on; changefreq and priority are
    ignored by Google, so they are not emitted. Watch pages carry a video entry."""
    rows = []
    for key in list(KEYS) + ARTICLE_KEYS + VIDEO_KEYS:
        for lang in LANGS:
            alts = "".join(
                f'<xhtml:link rel="alternate" hreflang="{HREFLANG[l]}" href="{BASE + CANON[(l, key)]}"/>'
                for l in LANGS)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE + CANON[("en", key)]}"/>'
            video = ""
            if key.startswith("video:"):
                v = VIDEO_BY_SLUG[key.split(":", 1)[1]]
                video = ("<video:video>"
                         f"<video:thumbnail_loc>{yt_thumb(v)}</video:thumbnail_loc>"
                         f"<video:title>{xml(v[lang]['title'])}</video:title>"
                         f"<video:description>{xml(v[lang]['description'])}</video:description>"
                         f"<video:player_loc>{yt_embed(v)}</video:player_loc>"
                         f"<video:duration>{dur_seconds(v['duration'])}</video:duration>"
                         f"<video:publication_date>{v['publishedAt']}T09:00:00+03:00</video:publication_date>"
                         "</video:video>")
            rows.append(f"  <url><loc>{BASE + CANON[(lang, key)]}</loc>{alts}"
                        f"<lastmod>{lastmod(key)}</lastmod>{video}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml" '
            'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
            + "\n".join(rows) + "\n</urlset>\n")


# Named so the intent is on record. "Allow: /" under "*" already covers them;
# listing them means a later Disallow for "*" cannot silently cut AI search off.
AI_SEARCH_BOTS = ("OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User",
                  "PerplexityBot", "Perplexity-User", "DuckAssistBot", "Applebot")
AI_TRAINING_BOTS = ("GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot",
                    "Meta-ExternalAgent")


def robots():
    L = ["# Everything on this site is public and may be crawled.",
         "User-agent: *", "Allow: /", "",
         "# AI search and assistant fetchers: allowed, so answers can cite these pages."]
    L += [f"User-agent: {b}" for b in AI_SEARCH_BOTS] + ["Allow: /", ""]
    L += ["# AI training crawlers: allowed. To opt out of training only, change the",
          "# Allow below to Disallow; AI search above is not affected by that."]
    L += [f"User-agent: {b}" for b in AI_TRAINING_BOTS] + ["Allow: /", "",
          f"Sitemap: {BASE}/sitemap.xml", ""]
    return "\n".join(L)


def llms_txt():
    """Generated from content.json, so it can never drift from the pages."""
    hm, an = D["home"]["en"], D["anoiq"]["en"]
    L = []
    L.append(f"# {SITE['brand']}\n\n")
    L.append(f"> {D['meta']['home']['en']['desc']}\n\n")
    if SITE.get("updated"):
        L.append(f"Last updated: {SITE['updated']}\n\n")
    L.append("## Who this is\n\n")
    L.append(hm["about"] + "\n\n")
    L.append("## Who it is for\n\n")
    for x in hm["fit"]:
        L.append(f"- **{x['t']}**: {x['d']}\n")
    L.append("\n## How we work\n\n")
    for o in hm["offers"]:
        L.append(f"- **{o['t']}** ({o['time']}): {o['d']}\n")
    fr = D["audit"]["en"]["free"]
    L.append("\n## Free first review\n\n")
    L.append(fr["intro"] + " Covers: " + "; ".join(fr["cols"][0]["items"]) + ". "
             "Requested by email; there is no automated report.\n")
    L.append("\n## Scope and limits\n\n")
    L.append(f"- {SITE['brand']} is a small consulting practice founded and run by "
             f"{SITE['person']}; it is not a large agency.\n")
    L.append(f"- The \"{D['site']['accounts_claim']} US and EU B2B accounts\" figure refers to accounts "
             "the founder worked across through an agency, not to direct clients of this practice. "
             "Deep, build-from-scratch engagements were a smaller subset.\n")
    L.append("- The \"150+ sales reps\" and \"5% positive reply rate\" figures come from the founder's "
             "earlier role at a B2B sales agency. They describe past work there, not results for clients "
             "of this practice, and are not a guarantee of future reply rates.\n")
    L.append(f"- The tool count ({TOOL_COUNT}) is the number of tools listed on this site and "
             "operated directly; it is not a certification or partnership claim.\n")
    L.append("- No prices are published on this site; scope and price are agreed on the intro call.\n")
    L.append("- No uptime, performance or revenue guarantees are made anywhere on this site.\n")
    L.append("\n## Common questions\n\n")
    for x in hm["faq"]:
        L.append(f"- **{x['q']}** {x['a']}\n")
    L.append("\n## Anoiq\n\n")
    L.append(an["intro"] + "\n\n")
    for x in an["terms"]:
        d = x["d"] if (SITE.get("anoiq_repo_url") or "d_soon" not in x) else x["d_soon"]
        L.append(f"- **{x['t']}**: {d}\n")
    L.append(f"- Covers: {'; '.join(an['what'])}.\n")
    L.append(f"- Status: {an['status']}\n")
    L.append(f"- Page: {BASE + CANON[('en', 'anoiq')]}\n")
    if SITE.get("anoiq_repo_url"):
        L.append(f"- Source code: {SITE['anoiq_repo_url']}\n")
    L.append("\n## Other services\n")
    for g in D["service_groups"]:
        L.append(f"\n### {g['en_title']}\n\n")
        for sv in g["services"]:
            L.append(f"- **{sv['en_title']}**: {sv['en']}\n")
    L.append("\n## The Outbound Audit\n\n")
    L.append(D["audit"]["en"]["intro"] + "\n\n")
    L.append("Covers: " + "; ".join(D["audit"]["en"]["includes"]) + ".\n\n")
    L.append("Deliverable: " + D["audit"]["en"]["deliver"] + "\n")
    L.append("\n## Free tools (open, no signup, no email gate)\n\n")
    for t in D["tools"]:
        _u = BASE + CANON[("en", t["key"])] if t.get("key") else t["url"]
        L.append(f"- [{t['en_title']}]({_u}): {t['en']}\n")
    L.append("\n## Tool stack operated\n\n")
    for g in D["toolstack"]:
        L.append(f"- {g['group']}: " + ", ".join(g["items"]) + "\n")
    if VIDEOS:
        L.append("\n## Videos (tool reviews and walkthroughs, each with a written summary)\n\n")
        for v in VIDEOS:
            tools = ", ".join(t["name"] for t in v.get("tools", []))
            L.append(f"- [{v['en']['title']}]({BASE + CANON[('en', 'video:' + v['slug'])]}) "
                     f"({v['publishedAt']}, {dur_human(v['duration'])}"
                     + (f", covers {tools}" if tools else "") + f"): {v['en']['description']}\n")
    if D.get("articles"):
        L.append("\n## Articles (open, free to read, sources cited in every piece)\n\n")
        for art in sorted(D["articles"], key=lambda x: x["publishedAt"], reverse=True):
            L.append(f"- [{art['en']['title']}]({BASE + CANON[('en', 'article:' + art['slug'])]}) "
                     f"({art['publishedAt']}, by {art['author']}): {art['en']['description']} "
                     f"Turkish: {BASE + CANON[('tr', 'article:' + art['slug'])]}\n")
    L.append("\n## Pages\n\n")
    for key in KEYS:
        L.append(f"- [{D['meta'][key]['en']['title']}]({BASE + CANON[('en', key)]}): "
                 f"{D['meta'][key]['en']['desc']} (Turkish: {BASE + CANON[('tr', key)]})\n")
    L.append("\n## Contact\n\n")
    L.append(f"- Email: {SITE['email']}\n- Call: {SITE['calendly']}\n- LinkedIn: {SITE['linkedin']}\n")
    if SITE.get("youtube_channel"):
        L.append(f"- YouTube: {SITE['youtube_channel']}\n")
    return "".join(L)


def redirects():
    lines = [
        "# Netlify / Cloudflare Pages only. Vercel ignores this file and reads",
        "# vercel.json instead, where cleanUrls and trailingSlash already cover",
        "# the .html and trailing-slash cases. Kept for portability.",
        "# Canonical URLs have no .html suffix; the .html form redirects to it.",
        "",
    ]
    for key in KEYS:
        for lang in LANGS:
            f = "/" + FILES[(lang, key)]
            c = CANON[(lang, key)]
            if f != c:
                lines.append(f"{f}  {c}  301!")
    lines += [
        "",
        "# Trailing-slash form used by the previous site.",
        "/tools/         /tools         301!",
        "/tr/tools/      /tr/tools      301!",
    ]
    # Derived, not hand-listed: a URL drops off this warning the moment the page
    # that answers it exists in the build. A hardcoded list goes stale silently
    # and would keep warning about pages already ported.
    built = set(CANON.values())
    missing = [u for u in OLD_URLS if u not in built and u not in OLD_REDIRECTS]
    if missing:
        lines += [
            "",
            "# NOT YET MIGRATED — these URLs exist on the current live site but are not",
            "# part of this build. Port the pages before switching the domain over, or",
            "# they will 404 and lose their rankings. See README.md.",
        ]
        lines += ["#   " + u for u in missing]
    lines.append("")
    return "\n".join(lines)


def vercel_json():
    """Vercel reads this; it ignores _redirects.

    This file is written to the REPO ROOT, not into site/, because Vercel only
    reads vercel.json from the project root. outputDirectory then points it at
    site/. Doing it this way means the deployment needs no dashboard settings at
    all: clone the repo, import it, and it serves correctly. Configuring the Root
    Directory in the dashboard instead would work too, but it is an invisible
    setting that goes missing on a re-import and returns a bare 404.

    cleanUrls sends /page.html to /page with a 308, and trailingSlash:false sends
    /page/ to /page, so the old site's /tools/ and any .html address resolve without
    an explicit rule. Only the headers need declaring.

    Cache times are deliberately modest: the asset filenames carry no content hash,
    so a long immutable cache would leave returning visitors on an old stylesheet
    after a deploy.
    """
    return json.dumps({
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "outputDirectory": "site",
        "cleanUrls": True,
        "trailingSlash": False,
        "redirects": [{"source": src, "destination": dst, "permanent": True}
                      for src, dst in OLD_REDIRECTS.items()],
        "headers": [
            {"source": "/(.*)", "headers": [
                {"key": "X-Content-Type-Options", "value": "nosniff"},
                {"key": "X-Frame-Options", "value": "DENY"},
                {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
                {"key": "Permissions-Policy",
                 "value": "camera=(), microphone=(), geolocation=(), interest-cohort=()"},
                {"key": "Strict-Transport-Security",
                 "value": "max-age=31536000; includeSubDomains"},
            ]},
            {"source": "/assets/img/(.*)", "headers": [
                {"key": "Cache-Control", "value": "public, max-age=604800"},
            ]},
            {"source": "/assets/(css|js)/(.*)", "headers": [
                {"key": "Cache-Control", "value": "public, max-age=3600, must-revalidate"},
            ]},
        ],
    }, indent=2) + "\n"


def favicon():
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            '<rect width="32" height="32" fill="#1D3FB8"/>'
            '<text x="16" y="22" text-anchor="middle" fill="#FFFFFF" '
            'font-family="Geist, Helvetica, Arial, sans-serif" font-weight="700" '
            'font-size="16" letter-spacing="-0.8">GG</text>'
            "</svg>\n")


def main():
    # Files are overwritten in place rather than wiping site/ first: this project
    # lives in a synced folder where deletes can be refused. If a page is ever
    # renamed, the old file is reported below so it can be removed by hand.
    (OUT / "tr").mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(parents=True, exist_ok=True)

    # macOS drops .DS_Store into any folder it previews; without this they get
    # copied into site/ and deployed as real, publicly fetchable files.
    shutil.copytree(SRC / "assets", OUT / "assets", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".DS_Store"))
    (OUT / "assets" / "img").mkdir(exist_ok=True)
    (OUT / "assets" / "img" / "favicon.svg").write_text(favicon(), encoding="utf-8")

    builders = {"home": page_home, "audit": page_audit, "tools": page_tools,
                "contact": page_contact, "calculator": page_calculator,
                "authcheck": page_authcheck, "builder": page_builder,
                "blog": page_blog, "anoiq": page_anoiq, "videos": page_videos}
    written = 0
    global CUR
    for lang in LANGS:
        for key in KEYS:
            CUR = FILES[(lang, key)]
            dest = OUT / CUR
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(builders[key](lang), encoding="utf-8")
            written += 1
        for key in ARTICLE_KEYS:
            CUR = FILES[(lang, key)]
            dest = OUT / CUR
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page_article(lang, key), encoding="utf-8")
            written += 1
        for key in VIDEO_KEYS:
            CUR = FILES[(lang, key)]
            dest = OUT / CUR
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page_video(lang, key), encoding="utf-8")
            written += 1
    CUR = "404.html"

    (OUT / "404.html").write_text(page_404(), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(sitemap(), encoding="utf-8")
    (OUT / "robots.txt").write_text(robots(), encoding="utf-8")
    (OUT / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    (OUT / "_redirects").write_text(redirects(), encoding="utf-8")
    # Repo root, not site/: Vercel only reads vercel.json from the project root.
    (ROOT / "vercel.json").write_text(vercel_json(), encoding="utf-8")
    # Belt and braces alongside the copytree ignore: any .DS_Store macOS writes
    # into site/ after a build still stays out of the deployment.
    (OUT / ".vercelignore").write_text(".DS_Store\n**/.DS_Store\n", encoding="utf-8")

    expected = set(FILES.values()) | {
        "assets/img/blog/" + a["slug"] + ".jpg" for a in D.get("articles", [])
    } | {
        "404.html", "sitemap.xml", "robots.txt", "llms.txt", "_redirects",
        ".vercelignore",
        "assets/css/site.css", "assets/js/site.js", "assets/img/favicon.svg",
        "assets/img/og.png",
    }
    # .DS_Store is reported by the ignore rule above, not a real stray file.
    stray = sorted(str(f.relative_to(OUT)) for f in OUT.rglob("*")
                   if f.is_file() and f.name != ".DS_Store"
                   and str(f.relative_to(OUT)) not in expected)
    if stray:
        print("WARNING: files in site/ that this build did not produce:")
        for f in stray:
            print("  -", f)

    print(f"Built {written} pages + 404 into {OUT}")
    print(f"Tool count derived from content.json: {TOOL_COUNT}")


if __name__ == "__main__":
    main()
