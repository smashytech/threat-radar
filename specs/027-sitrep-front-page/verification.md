# Verification: The Sitrep as a front page

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-14 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | Pass | `tests/sitrep.test.mjs`: 8 new tests (ISO week incl. year end; tabs for Mon/Wed/Fri, a year-end week and a weekend issue; previous/next week; action split incl. a lone "(1)" and inline "(1)"; the marker in any case and spacing; only the five Nordic flags; flag + marker together; top CVSS). All 270 JS tests pass |
| **AC-2** | Pass | `browser-check.py`: 126 checks on the 14 Dec issue and the oldest stored issue, light, dark and Terminal, 360 and 1280 px: week eyebrow, date, tabs (one current, empty days not links), TL;DR, a 6-step numbered action box, emerging items with descriptions, 10 cards, 2 "Not yet exploited" and 2 🇸🇪 Sweden chips, In KEV chips, a severity chip, archive closed then opened by "Archive →", an old issue opens the archive with its row marked and shows "Next week", no sideways scroll, no errors. Locally `scores.json` is replaced by a clearly fake test file for the severity check (it's built at deploy) |
| **AC-3** | Pass | No change under `site/data/`; `add_sitrep.py --check` OK (30 issues); feed and Today teaser untouched; Python tests OK; H8 (archive), H9 (header), 024 and 025 checks pass (H8 opens the folded archive first; 024/025 list `scores.json` as a deploy-only file, like `status.json`). The 018 check's 4 failures happen without this change too (curated adversary data) |
| **AC-4** | Owner | Live on zelin.se after the deploy |

## Fix after the owner's first look (2026-12-14, 09:21)

"when clicking a week back the layout changes": on an older issue the row also holds "Next week ›", which made
it too wide to sit beside the date, so it dropped below it; and the "Tick your stack" line wrapping moved the
tabs down. The header is now a two-column grid: the tabs are pinned right beside the date, and the stack line
has its own full-width row. No decided choice changed, so this is a fix within the spec. `browser-check.py` now
also checks that the tabs, the date and the lead sit in the same place on the newest and an older issue
(141 checks, all pass).
