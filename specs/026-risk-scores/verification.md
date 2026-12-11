# Verification: Risk scores on every CVE (EPSS and CVSS)

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-11 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | ✅ | `scripts/test_build_scores.py`, 15 tests: CVSS from the vendor's newest version (4.0, 3.1, 3.0; v2 left out), else CISA's ADP; odd, out-of-range, rejected or other-CVE records give none; an odd scorer name is dropped, not the score; FIRST's string answers parsed and range-checked; batches of at most 100 and under FIRST's 2,000-character limit; the CVE set (KEV, watch list, Sitrep items and emerging threats); first run fetches everything; known CVSS reused and only new CVEs fetched; unscored asked again after 3 days, scored after 90; a failed EPSS call keeps the last good scores and date; a failed record read is retried next time, never cached; CVEs no longer listed dropped; a bad cached entry fetched again; everything failing still writes an empty file and exits 0 |
| **AC-2** | ✅ | `tests/scores.test.mjs`, 6 tests: checking `scores.json`; EPSS text (`EPSS 94%`, `EPSS <1%`) and bands (≥10% high, ≥1% mid); percentile text; CVSS text and bands; "Most likely exploited" (highest first, unscored last, newest on ties, input unchanged); FIRST's answer for the lookup (scored, none, odd); CVSS from a record chosen as at deploy. `tests/site.test.mjs`: only the lookup page may reach `raw.githubusercontent.com` and `api.first.org`, nothing else anywhere |
| **AC-3** | ✅ | [`browser-check.py`](browser-check.py), 42 checks in light 1280, dark 360 and Terminal 1280, with a fixture `scores.json` and the lookup's two outside requests answered by the check: chips on Exploited's rows with the right colour bands; "Most likely exploited" puts the 97% entry first and says so; details show "97% in the next 30 days · higher than 99% of all CVEs" and "critical 9.8 · CVSS 3.1, scored by microsoft"; back to newest first; chips on the watch list and Today's box; the lookup shows stored scores at once (no outside request) for a KEV CVE and for a watch-list CVE (plain button); for an unlisted CVE nothing is sent before the click, then EPSS (21%) from FIRST and CVSS (high 7.5) from the record appear with the description; only those two addresses were asked; no sideways scroll; no errors |
| **AC-4** | ⏳ | The owner's live check after the first deploy |
