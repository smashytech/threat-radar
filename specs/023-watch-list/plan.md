# Plan: Watch list of critical flaws not yet exploited

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · **Tasks** | [tasks.md](./tasks.md) |

## Data flow

```
Bulletin task (marks "Not yet exploited: ")  →  Sitrep email
  → Sitrep publisher (unchanged)  →  site/data/sitrep/YYYY-MM-DD.json (titles kept verbatim, cves derived)
  → deploy: scripts/build_watchlist.py  +  site/data/kev.json  +  CVE records (vendor/product)
  → site/data/watchlist.json  { "entries": [...], "graduated": {CVE: {since, kevAdded, days}} }
  → Today box, /watch/, CVE lookup, Exploited note, Slack alert
```

## Pieces

- `scripts/build_watchlist.py` (new): `MARKER = "Not yet exploited: "`; `entries(sitreps)`, `split_kev(entries, kev)`, `record_vendor(json, cve)` (untrusted, length-limited), `build()`, `main()`. Fetches CVE records with a short time-out; failures leave the vendor empty.
- `.github/workflows/refresh-and-deploy.yml`: one new build step after "Build the CVE news links", and `watchlist.json` in `.gitignore`.
- `scripts/notify_slack.py`: a watch-list message alongside the KEV one, with its own "last alerted" state.
- `site/watch-logic.js` (new): `matchesStack`, `todayPicks`, `lookupNote`. `site/watch/index.html` + `watch.js` (new page, same CSP as other pages: `'self'` only).
- `scripts/site_chrome.py`: the page in PAGES, "Not yet exploited" in the "Exploited ▾" SUBNAV.
- Today page box, CVE lookup answer, Exploited row note: small additions in their existing scripts.

## Order

Build script and its tests first, then the alert, then the browser pieces, then a browser check and deploy.
