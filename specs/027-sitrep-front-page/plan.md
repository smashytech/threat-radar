# Plan: The Sitrep as a front page

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |

## Files

| File | Change |
|---|---|
| `site/sitrep-logic.js` | New pure functions: `weekDays(date)`, `weekTabs(date, issueDates)`, `adjacentWeeks(date, issueDates)`, `splitActions(text)`, `cleanTitle(title)` → `{ title, notYetExploited, nordic }`, `topCvss(cves, scores)` |
| `tests/sitrep.test.mjs` | Tests for the above, written first (AC-1) |
| `site/sitrep/index.html` | New structure: header with tabs, lead + action box, emerging strip, card grid, archive in a `<details>` below. Same security policy and head |
| `site/sitrep/sitrep.js` | Render the new structure; load `scores.json` alongside KEV (as on Exploited); keep the stack tags and CVE chips; archive unchanged inside the `<details>` |
| `site/styles.css` | `.sitrep-front*` styles using the existing tokens (light, dark, Terminal); remove the old `.sitrep-layout` two-column rules once unused |
| `specs/027-sitrep-front-page/browser-check.py` | Playwright check for AC-2 |
| `specs/README.md` | Row for 027; note on 002 and 007 |

## Order

1. Logic tests, then the logic.
2. HTML, then the script, then the styles.
3. Browser check in all three looks and two widths; fix; full test run.
4. Commit, push, check the deploy; give the owner the prompt line to paste.
