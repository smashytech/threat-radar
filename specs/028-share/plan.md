# Plan: Share with your team

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |

| File | Change |
|---|---|
| `site/share-logic.js` (new) | Pure: `cveShareText(entry, { scores, watch })`, `sitrepItemShareText(item, date, n)`, `sitrepIssueShareText(issue)`, `SITE_ORIGIN` |
| `tests/share.test.mjs` (new) | Tests first (AC-1) |
| `site/share.js` (new) | `shareButton(getText, title)`: share sheet on touch screens, else clipboard with "Copied ✓", else the manual-copy box |
| `site/exploited/index.html`, `app.js` | Button next to "Open on NVD" in the dialog |
| `site/cve/index.html`, `cve.js` | Button under the answer |
| `site/sitrep/index.html`, `sitrep.js` | Button per card and under the TL;DR; card ids `item-n` |
| `site/styles.css` | `.share-button`, `.share-box` |
| `specs/028-share/browser-check.py` | AC-2 |
| `specs/README.md` | Row for 028 |
