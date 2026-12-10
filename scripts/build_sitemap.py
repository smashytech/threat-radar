#!/usr/bin/env python3
"""Build sitemap.xml for search engines (spec 024).

Lists the main pages, every Sitrep and Breach Wire issue and every group profile, with the
date each last changed. Built at deploy from the site's own data; the file is derived and
never committed. Left out on purpose: the 404 page, the old /ransomware/ address (both
noindex), CVE lookups (one per CVE number) and in-page # links.

Run: python3 scripts/build_sitemap.py [--site site]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

DEFAULT_SITE = Path(__file__).resolve().parent.parent / "site"
SITE = "https://zelin.se/"
MAX_URLS = 50_000
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEY = re.compile(r"^[^\s<>\x00-\x1f]{1,80}$")

# Main pages, and which data decides their "last changed" date.
MAIN_PAGES = {
    "": ("kev", "sitrep", "breachwire"),
    "exploited/": ("kev",),
    "cve/": ("kev",),
    "watch/": ("kev", "sitrep"),
    "sitrep/": ("sitrep",),
    "breaches/": ("breachwire",),
    "adversaries/": ("breachwire",),
    "feeds/": ("kev", "sitrep", "breachwire"),
}


def _days(index) -> list[str]:
    issues = index.get("issues", []) if isinstance(index, dict) else []
    return [i["date"] for i in issues if isinstance(i, dict) and isinstance(i.get("date"), str) and DAY.match(i["date"])]


def _url(loc: str, lastmod: str | None) -> str:
    last = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
    return f"<url><loc>{escape(loc)}</loc>{last}</url>"


def build(sitrep, breachwire, adversaries, kev) -> str:
    sitrep_days, breach_days = _days(sitrep), _days(breachwire)
    kev_days = [e["dateAdded"] for e in kev if isinstance(e, dict) and isinstance(e.get("dateAdded"), str) and DAY.match(e["dateAdded"])]
    newest = {"kev": max(kev_days, default=None), "sitrep": max(sitrep_days, default=None), "breachwire": max(breach_days, default=None)}

    urls = []
    for path, sources in MAIN_PAGES.items():
        dates = [newest[s] for s in sources if newest[s]]
        urls.append(_url(SITE + path, max(dates, default=None)))
    urls += [_url(f"{SITE}sitrep/?d={d}", d) for d in sorted(set(sitrep_days), reverse=True)]
    urls += [_url(f"{SITE}breaches/?d={d}", d) for d in sorted(set(breach_days), reverse=True)]
    groups = adversaries.get("groups", []) if isinstance(adversaries, dict) else []
    seen = set()
    for g in groups:
        key = g.get("key") if isinstance(g, dict) else None
        if not isinstance(key, str) or not KEY.match(key) or key in seen:
            continue
        seen.add(key)
        last = g.get("lastSeen") if isinstance(g.get("lastSeen"), str) and DAY.match(g.get("lastSeen")) else None
        urls.append(_url(f"{SITE}adversaries/group/?g={quote(key, safe='')}", last))
    if len(urls) > MAX_URLS:
        raise SystemExit(f"Refused: {len(urls)} addresses, over the sitemap limit of {MAX_URLS}")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(urls) + "\n</urlset>\n")


def _load(path: Path, default):
    try:
        return json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return default


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site", type=Path, default=DEFAULT_SITE, help="the site folder")
    args = parser.parse_args(argv)
    data = args.site / "data"
    xml = build(_load(data / "sitrep" / "index.json", {}), _load(data / "breachwire" / "index.json", {}),
                _load(data / "adversaries.json", {}), _load(data / "kev.json", []))
    (args.site / "sitemap.xml").write_text(xml, encoding="utf-8")
    print(f"Wrote sitemap.xml: {xml.count('<url>')} addresses.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
