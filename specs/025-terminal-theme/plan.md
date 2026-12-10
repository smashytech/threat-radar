# Plan: Terminal theme with a CRT radar

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · **Tasks** | [tasks.md](./tasks.md) |

- `site/theme.js`: a second stored choice (`terminal` on/off) next to light/dark; sets `<html data-look="terminal">` before drawing; the `>_` buttons (`data-look-toggle`).
- `scripts/site_chrome.py`: the `>_` button in every header, after LinkedIn and light/dark.
- `site/styles.css`: a `[data-look="terminal"]` block: colour tokens, JetBrains Mono, scanline layer (`pointer-events: none`), glow, lower-case navigation, the CSS prompt prefix and cursor, reduced-motion rules.
- `site/radar-logic.js` (new, pure): `radarItems(kev, watch, breachIssue, today)` → blips with sector, distance, size, name, link; `radarList(items)` for the fold-out.
- `site/today.js` + `site/index.html`: the radar section (hidden unless Terminal), drawn with `svgEl`; loads `data/watchlist.json` and the newest Breach Wire issue (already loaded for Today).
- Tests: `tests/radar.test.mjs`, a theme test, a contrast test over the Terminal tokens; `specs/025-terminal-theme/browser-check.py`.
