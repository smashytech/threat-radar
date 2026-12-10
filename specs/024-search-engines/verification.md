# Verification: Findable in Google (basics)

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-10 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | ✅ | `scripts/test_build_sitemap.py`, 9 tests: the 8 main pages, every Sitrep and Breach Wire issue and every group profile once; no 404, `/ransomware/`, CVE lookups or `#` links; dates from each issue, each group's last activity (none for state-backed groups) and the newest data behind each main page; odd dates and keys skipped, `&` escaped; empty or missing data still gives the 8 main pages; under the 50,000 limit. With today's data: 228 addresses |
| **AC-2** | ✅ | `scripts/test_site_chrome.py`: `robots.txt` exactly allows all and names the sitemap; every single-view page has one canonical, `https://zelin.se/` plus its own path; Sitrep, Breaches, the group profile and the 404 have none in their HTML; the home page (only) has a JSON-LD block that parses, with name, address and author (LinkedIn as `sameAs`), inside `<head>`. `tests/site.test.mjs`: still no inline `<script>` except that data block; a canonical tag isn't counted as loading something but may not point at another domain. `tests/ui.test.mjs`: `canonicalUrl` |
| **AC-3** | ✅ | [`browser-check.py`](browser-check.py), 19 checks: `robots.txt` and `sitemap.xml` (228 addresses) served; the structured data parses in the browser; Sitrep and Breaches: the bare page points at itself, an older issue (`?d=`) at its own address, opening another issue from the archive changes it, an unknown date falls back to the bare page; a group profile points at its own address; the other pages have exactly one canonical; no errors. Note: the site's security policy (no `eval`) blocks Playwright's `wait_for_function`, so the check polls from Python instead |
| **AC-4** | ⏳ | After deploy: the live files load; the owner can paste `https://zelin.se/` into Google's Rich Results Test |
| **AC-5** | ⏳ | The owner: DNS TXT record, verify the Domain property `zelin.se`, submit `https://zelin.se/sitemap.xml` |
