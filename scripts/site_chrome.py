#!/usr/bin/env python3
"""Write the shared header and footer into every page (spec 007).

Every page has the same top bar (logo, navigation, light/dark toggle) and the
same footer. The site has no build step, so the markup lives in each HTML
file; this script keeps the copies identical. It replaces whatever sits
between the marker comments

    <!-- site-header --> ... <!-- /site-header -->
    <!-- site-footer --> ... <!-- /site-footer -->
    <!-- social --> ... <!-- /social -->        (link previews, spec 009)

Usage (from the repo root):
    python3 scripts/site_chrome.py           rewrite the pages
    python3 scripts/site_chrome.py --check   exit 1 if any page is out of date (used by the tests)
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "site"

# path → (how to get back to the site root, which nav item is "this page", page-specific footer note)
PAGES = {
    "index.html": ("", "Today", None),
    "exploited/index.html": ("../", "Exploited", None),
    "sitrep/index.html": ("../", "Sitrep",
                          "The Cyber Sitrep is compiled every weekday morning from public sources and mirrored here automatically. "
                          "Always check the linked source before acting."),
    "breaches/index.html": ("../", "Breaches",
                              "Breach Wire is compiled daily from public leak-site aggregators and mirrored here automatically as "
                              "statistics only. Victim names are never published on this site."),
    "feeds/index.html": ("../", "Feeds", None),
    # Spec 014: GitHub Pages serves this for any missing address, at any depth, so its
    # addresses start at the site root and no nav item is "this page".
    "404.html": ("/", None, None),
    # Spec 019; in the "Exploited ▾" menu (007 A6).
    "cve/index.html": ("../", "CVE lookup", None),
    # Spec 023; in the "Exploited ▾" menu.
    "watch/index.html": ("../", "Not yet exploited", None),
    # Spec 018; in the "Breaches ▾" menu.
    "adversaries/index.html": ("../", "Adversaries", None),
    "adversaries/group/index.html": ("../../", "Adversaries", None),
}

# Old addresses that forward to a page's new address (spec 003 amendment A1). Kept
# permanently: feed readers, Slack history and shared links still point there.
FORWARDS = {"ransomware/index.html": "breaches/"}

AT_PAGE = ' aria-current="page"'
NAV = [("Today", ""), ("Exploited", "exploited/"), ("Sitrep", "sitrep/"), ("Breaches", "breaches/"), ("Feeds", "feeds/")]

LOGO = ('<svg class="brand__mark" viewBox="0 0 28 28" width="28" height="28" aria-hidden="true" focusable="false">'
        '<circle class="brand__ring" cx="14" cy="14" r="12.5"/><circle class="brand__ring brand__ring--inner" cx="14" cy="14" r="7"/>'
        '<path class="brand__arm" d="M14 14 L24 7"/><circle class="brand__blip" cx="19" cy="18" r="2.2"/></svg>')
MOON = ('<svg class="theme-toggle__icon theme-toggle__icon--moon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">'
        '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>')
SUN = ('<svg class="theme-toggle__icon theme-toggle__icon--sun" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">'
       '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')


# 007 A6: pages listed in a small menu next to a top-level item, as (name, href).
SUBNAV = {"Exploited": [("All exploited", "exploited/"), ("CVE lookup", "cve/"), ("Not yet exploited", "watch/")],
          # Spec 018: the Adversaries pages belong to the Breaches section.
          "Breaches": [("Breach Wire", "breaches/"), ("Trends", "breaches/#trends"), ("Adversaries", "adversaries/")]}
CHEVRON = ('<svg class="site-nav__chevron" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true" focusable="false">'
           '<path d="M2.5 4.5 6 8l3.5-3.5"/></svg>')


def nav_item(root: str, current: str, name: str, href: str) -> str:
    sub = SUBNAV.get(name)
    if not sub:
        return f'        <a class="site-nav__link" href="{nav_href(root, href)}"{AT_PAGE if name == current else ""}>{name}</a>'
    # The top link is "current" on its own page; on a sub-page it is only underlined as the section.
    in_section = current != name and any(sub_name == current for sub_name, _ in sub)
    cls = "site-nav__link site-nav__link--section" if in_section else "site-nav__link"
    items = "\n".join(
        f'            <a class="site-nav__menu-link" href="{nav_href(root, sub_href)}"'
        f'{AT_PAGE if in_section and sub_name == current else ""}>{sub_name}</a>'
        for sub_name, sub_href in sub)
    return f"""        <span class="site-nav__group">
          <a class="{cls}" href="{nav_href(root, href)}"{AT_PAGE if name == current else ""}>{name}</a>
          <details class="site-nav__more">
            <summary class="site-nav__toggle" aria-label="More in {name}">{CHEVRON}</summary>
            <div class="site-nav__menu">
{items}
            </div>
          </details>
        </span>"""


def header(root: str, current: str) -> str:
    links = "\n".join(nav_item(root, current, name, href) for name, href in NAV)
    home = root or "./"
    return f"""<header class="site-header">
    <div class="site-header__inner">
      <a class="brand" href="{home}">{LOGO}<span class="brand__name">Threat Radar</span></a>
      <nav class="site-nav" aria-label="Sections">
{links}
      </nav>
      <div class="site-header__actions">
        <a class="header-linkedin" href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer" aria-label="Connect with me on LinkedIn" title="Connect with me on LinkedIn">{LINKEDIN_BUTTON}</a>
        <button type="button" class="theme-toggle" data-theme-toggle aria-pressed="false" aria-label="Dark mode" title="Switch to dark mode">{MOON}{SUN}</button>
        <button type="button" class="look-toggle" data-look-toggle aria-pressed="false" aria-label="Terminal look" title="Terminal look">{PROMPT}</button>
      </div>
    </div>
  </header>"""


def footer(root: str, note: str | None) -> str:
    note_html = f"\n      <p>{note}</p>" if note else ""
    return f"""<footer class="site-footer">
    <div class="site-footer__inner">{note_html}
      <p>Data: <a href="https://www.cisa.gov/known-exploited-vulnerabilities-catalog" rel="noopener noreferrer">CISA Known Exploited Vulnerabilities catalog</a> (US government, public domain; not affiliated with CISA). Leak-site claims via <a href="https://www.ransomware.live/" rel="noopener noreferrer">Ransomware.live</a> and <a href="https://www.ransomlook.io/" rel="noopener noreferrer">RansomLook</a>.</p>
      <p>Your stack is kept only in this browser, and only if you tick Remember. Follow along in a feed reader, Slack or an automation tool: <a href="{root}feeds/">Feeds</a>.</p>
      <p>No ads, no trackers, no cookies, no third-party code. If Threat Radar helps you, you can <a class="coffee-link" href="https://buymeacoffee.com/devzelin" target="_blank" rel="noopener noreferrer">{COFFEE}buy me a coffee</a>.</p>
      <p><a class="linkedin-link" href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer">{LINKEDIN}Connect with me on LinkedIn</a> · <a href="https://github.com/smashytech/threat-radar" rel="noopener noreferrer">How this site works ↗</a></p>
    </div>
  </footer>"""


COFFEE = ('<svg class="coffee-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><path d="M4 9h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9z"/><path d="M16 11h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M8 3c-.6.8-.6 1.7 0 2.5M12 3c-.6.8-.6 1.7 0 2.5"/></svg>')

LINKEDIN_URL = "https://www.linkedin.com/in/rikardzelin/"
# Spec 025: the ">_" of the Terminal look's button, drawn so it looks the same in every font.
PROMPT = ('<svg class="look-toggle__icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">'
          '<path d="M5 7l5 5-5 5M12 18h7"/></svg>')
# H9: the same icon as a header button, next to the theme toggle. A plain link: nothing loads from LinkedIn.
LINKEDIN_BUTTON = ('<svg class="header-linkedin__icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">'
                   '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5v6M8 7.5v.01M12 16.5v-6M12 13.5a2.5 2.5 0 0 1 5 0v3"/></svg>')
LINKEDIN = ('<svg class="link-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10.5v6M8 7.5v.01M12 16.5v-6M12 13.5a2.5 2.5 0 0 1 5 0v3"/></svg>')

SITE = "https://zelin.se/"
CARD = SITE + "social-card.png"
CARD_ALT = "Threat Radar: what attackers are exploiting right now, a daily briefing at zelin.se"


# Spec 024: these pages show one issue or profile chosen by ?d= / ?g=, so their script sets the
# canonical address for what's on screen; a fixed one here would mark every issue as a copy.
CANONICAL_BY_SCRIPT = {"sitrep/index.html", "breaches/index.html", "adversaries/group/index.html"}
NO_CANONICAL = CANONICAL_BY_SCRIPT | {"404.html"}


def structured_data(description: str) -> str:
    """Spec 024: a JSON-LD data block for the home page. Browsers never run it (it isn't code)."""
    data = {"@context": "https://schema.org", "@type": "WebSite", "name": "Threat Radar", "url": SITE,
            "description": html_lib.unescape(description), "inLanguage": "en",
            "author": {"@type": "Person", "name": "Rikard Zelin", "sameAs": [LINKEDIN_URL]}}
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{text}</script>'


def social(path: str, html: str) -> str:
    """Link-preview tags (Open Graph and Twitter Card), taken from the page's own
    <title> and description so they can't drift apart. Addresses must be absolute."""
    title = re.search(r"<title>([^<]*)</title>", html)
    description = re.search(r'<meta name="description" content="([^"]*)">', html)
    if not title or not description:
        raise SystemExit(f"site/{path}: needs a <title> and a meta description for link previews")
    url = SITE + path.removesuffix("index.html")
    tags = [("property", "og:type", "website"), ("property", "og:site_name", "Threat Radar"),
            ("property", "og:title", title.group(1)), ("property", "og:description", description.group(1)),
            ("property", "og:url", url), ("property", "og:image", CARD),
            ("property", "og:image:width", "1200"), ("property", "og:image:height", "630"),
            ("property", "og:image:alt", CARD_ALT), ("name", "twitter:card", "summary_large_image")]
    lines = [f'<meta {kind}="{name}" content="{value}">' for kind, name, value in tags]
    if path not in NO_CANONICAL:
        lines.append(f'<link rel="canonical" href="{url}">')
    if path == "index.html":
        lines.append(structured_data(description.group(1)))
    return "\n  ".join(lines)


def nav_href(root: str, href: str) -> str:
    if not root:
        return href or "./"
    return root + href


def render(path: str, html: str) -> str:
    root, current, note = PAGES[path]
    for name, block in (("social", social(path, html)), ("site-header", header(root, current)), ("site-footer", footer(root, note))):
        pattern = re.compile(rf"<!-- {name} -->.*?<!-- /{name} -->", re.S)
        if not pattern.search(html):
            raise SystemExit(f"site/{path}: markers <!-- {name} --> … <!-- /{name} --> missing")
        html = pattern.sub(lambda _m, b=block, n=name: f"<!-- {n} -->\n  {b}\n  <!-- /{n} -->", html, count=1)
    return html


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only report pages that are out of date")
    args = parser.parse_args(argv)
    stale = []
    for path in PAGES:
        file = ROOT / path
        before = file.read_text(encoding="utf-8")
        after = render(path, before)
        if after != before:
            stale.append(path)
            if not args.check:
                file.write_text(after, encoding="utf-8")
    if args.check and stale:
        print("Out of date (run python3 scripts/site_chrome.py): " + ", ".join(f"site/{p}" for p in stale))
        return 1
    print(("All pages up to date" if args.check else f"Updated {len(stale)} page(s)") + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
