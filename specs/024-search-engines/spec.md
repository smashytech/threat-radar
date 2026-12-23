# Feature spec: Findable in Google (basics)

| | |
|---|---|
| **Spec ID** | 024-search-engines |
| **Status** | Approved 2026-12-10 ("go", 20:48). Built; AC-5 is the owner's Search Console check |
| **Owner** | smashytech |
| **Builds on** | [009](../009-previews-and-speed/spec.md) (titles, descriptions, link previews), [014](../014-first-impressions/spec.md) (404 page with `noindex`) |
| **Created** | 2026-12-10, from "we need a robots.txt and everything else google needs to pick up on my site" (20:43) and the owner's choices (basics only; ownership proved with a DNS TXT record, 20:45) |

---

## 1. Summary

Give search engines what they need to find and understand zelin.se: a `robots.txt`, a sitemap
built at every deploy, a canonical address on every page and a small structured-data label on the
home page. Ownership for Google Search Console is proved with a DNS record, outside the repo. No change to how pages look.

## 2. Why

Today Google can only find pages by following links, and nothing tells it which address is the
real one or who runs the site. Every page already has its own title, description and link-preview
tags (009), and issue pages set their own title when they open, so these basics close the gap.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| `robots.txt` | Allow everything, and name the sitemap: `User-agent: *`, `Allow: /`, `Sitemap: https://zelin.se/sitemap.xml`. The data folder is **not** blocked | Google fills the pages by reading `data/*.json`, like a browser; blocking it would leave pages empty in Google's view. The 404 and the old `/ransomware/` address already say `noindex` |
| Sitemap: what's in it | The 8 main pages (Today, Exploited, CVE lookup, Not yet exploited, Sitrep, Breaches, Adversaries, Feeds), every Sitrep issue (`/sitrep/?d=…`), every Breach Wire issue (`/breaches/?d=…`) and every group profile (`/adversaries/group/?g=…`) | Every address that shows distinct content. Not in it: the 404, `/ransomware/`, CVE lookups (one per CVE number, endless) and `#` links |
| Sitemap: dates | `lastmod` is the issue's date; for main pages, the newest date in the data they show (KEV, Sitrep, Breach Wire) | Tells Google what changed, so it doesn't recrawl everything |
| Sitemap: how | `scripts/build_sitemap.py` writes `site/sitemap.xml` at deploy from the stored indexes and `adversaries.json` (gitignored, like the other derived files) | Always current; never hand-edited |
| Canonical address | Pages that show one thing get `<link rel="canonical" href="https://zelin.se/…/">` in their HTML (written by `site_chrome.py`). The three issue/profile pages (Sitrep, Breaches, group profile) get it **only from their script**, pointing at the issue shown (`…/sitrep/?d=2026-12-09`) | A fixed canonical on those three would tell Google every issue is a copy of the bare page. Google's guidance: if the canonical is set by JavaScript, leave it out of the HTML |
| Structured data | On the home page only: a JSON-LD block saying "WebSite: Threat Radar, https://zelin.se/, by Person: Rikard Zelin (LinkedIn)". It's a `<script type="application/ld+json">` **data** block, which browsers never run | It's how Google learns the site's name and owner. The site rule "no inline code" stays true: the site test gets one exception, for exactly this data type, checked to be valid JSON |
| Ownership | A **Domain** property `zelin.se` in Search Console, verified with the TXT record Google gives, added at the domain registrar. Nothing goes into the repo | The owner's choice. Covers the whole domain (http, https, any subdomain) |
| Search Console | The owner adds the TXT record, verifies, and submits `https://zelin.se/sitemap.xml` | Only the owner can do this |
| Security policy, look | Unchanged | Nothing new loads in the browser |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Sitemap tests: the 8 main pages, every Sitrep and Breach Wire issue and every group profile, each once, with valid dates; no 404, `/ransomware/` or CVE lookups; valid XML (escaped `&`), under Google's limits (50,000 addresses, 50 MB) |
| **AC-2** | Site tests: `robots.txt` allows all and names the sitemap; every single-view page has exactly one canonical, an absolute `https://zelin.se/` address matching its own path; the three issue/profile pages have none in their HTML; the home page's structured data is valid JSON with the right name, address and author; no other inline `<script>` anywhere |
| **AC-3** | Browser check: on Sitrep, Breaches and a group profile the script sets one canonical for the issue shown, and changes it when another issue is opened |
| **AC-4** | Deployed: `https://zelin.se/robots.txt` and `/sitemap.xml` load; Google's Rich Results Test reads the structured data |
| **AC-5** | The owner verifies ownership in Search Console and submits the sitemap; Search Console reports the sitemap as read (the owner's check) |

## 5. Out of scope

- A static page per issue with its own address (the "issue pages" option, not chosen now)
- Bing Webmaster Tools and other search engines (they read the same `robots.txt` and sitemap)
- Anything about ranking (keywords, backlinks)
