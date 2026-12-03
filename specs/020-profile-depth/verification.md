# Verification: Profiles worth the click

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · [plan.md](./plan.md) · [tasks.md](./tasks.md) |
| **Date** | 2026-12-03 |
| **Result** | All acceptance criteria met |

| AC | How it was checked | Result |
|---|---|---|
| **AC-1** | `scripts/test_build_adversaries.py` (class `ProfileDepth`): daily claims only within the 60 days; rank, gang count and share for this month and last; ties by name; a month without claims gives no rank; share rounded half up exactly like Trends' `Math.round` (6.25 → 6.3); ranks equal `build_breach_stats` for the same data. On real data the top 15 for November and December match Trends exactly | ✅ |
| **AC-2** | `tests/adversaries.test.mjs`: 60 slots with zeros filled in, peak (first of equal days), screen-reader summary, rank lines, months across a year end | ✅ |
| **AC-3** | [`../018-adversaries/browser-check.py`](../018-adversaries/browser-check.py): 60 day slots; the peak label matches the file; the chart has a summary; rank this month matches the file; "Claims since" gone from the profile (still on the card); Trends' #1 this month is "#1" on its profile with the same share; state profiles unchanged; 360/390/1280 px, both themes, no sideways scroll, no errors, no requests to other sites. 158 checks, all pass | ✅ |

**Fix during the build:** on a phone the 60-day chart was first scaled down with the page, which made its dates unreadable. The bars are now sized to the space available (5–10 px per day) and redrawn when the window changes size, so the labels stay at full size.

**Caught by the existing tests:** the first push used the browser's language for month names; the site rule test ("dates and numbers always use the site's language") failed in GitHub and the deploy stopped before anything went live. Month names now use the site's language (en-GB).
