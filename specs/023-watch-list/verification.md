# Verification: Watch list of critical flaws not yet exploited

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-09 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | ✅ | `scripts/test_build_watchlist.py`, 15 tests: marker (any case, extra spaces), CVE in title or description, emerging threats never count, one entry per CVE, first date kept and newest mention wins, newest first; a CVE in KEV leaves with its head start in days, or drops out if CISA had it before it was marked; vendor and product from a published record for the same CVE, VMware Tanzu merged like the stack; missing, other-CVE, rejected, "n/a", over-long, markup and malformed records give no vendor; graduated CVEs are never looked up; a failed lookup doesn't stop the build |
| **AC-2** | ✅ | `tests/watch.test.mjs`, 6 tests: checking the file (bad entries dropped, unsafe links and over-long names removed, newest first, bad input gives an empty list), vendor-level stack match ignoring case, the 5 newest for Today, the lookup note (on the list, since listed by CISA, nothing), the head-start wording |
| **AC-3** | ✅ | `specs/023-watch-list/browser-check.py`: 66 checks at 360 dark, 390 light, 1280 dark and 1280 light, with a fixture list: the Today box (5 newest, stack badges, "See all 7", entry links), `/watch/` (all 7 newest first, menu marks it, stack filter 4 of 7, "since listed by CISA" section, safe external links, `#CVE` highlights its entry, also on hash change), the CVE lookup notes (on the list with stack match, since listed, none), the Exploited detail note; no errors and no request leaving the site; an empty list hides the Today box and the page says nothing is on it. Site tests: the new page has the strict `'self'`-only policy and the no-JavaScript note; the menu test lists "Not yet exploited" |
| **AC-4** | ✅ | `scripts/test_notify_slack.py` class `WatchList`, 4 tests: new entries give one message with escaped text and only our links; 12 new list 10 and "and 2 more"; nothing new or already in KEV sends nothing; no earlier Sitreps means no baseline, not a flood |
| **AC-5** | ⏳ | Waits for the first Sitrep with a marked item (needs the bulletin's instructions updated by the owner, edit 5) |

Notes:
- The marker is matched in any case and with extra spaces ("not yet exploited :"), so a small slip by the bulletin still counts.
- The Slack alert lists CVE, title and first Sitrep date, not the vendor (see the spec's alert row).
- An entry whose source link isn't a safe https link is kept, without the link.
