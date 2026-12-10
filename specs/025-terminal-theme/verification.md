# Verification: Terminal theme with a CRT radar

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-10 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | ✅ | `tests/radar.test.mjs`, 8 tests: age words; exploited = CISA's additions this week (today and the 6 days before, the same week as Today's headline), newest first, with name, link and spoken label; not yet exploited = watch-list entries of the same week; gangs = the 6 most active in the newest Breach Wire, linked with the site's own gang key, bigger dots for more claims; at most 20 per sector; odd or missing data gives no blips; every blip inside its own sector and the scope, newer closer to the centre, same-age blips spread apart |
| **AC-2** | ✅ | `tests/look.test.mjs`, 7 tests (theme.js in a fake browser): off by default; a stored choice is applied before drawing; `>_` turns it on, remembers it, and back off leaves the earlier light/dark untouched; light/dark while Terminal is on turns it off and switches; odd stored values ignored; works with blocked storage; follows another tab. `scripts/test_site_chrome.py`: one `>_` button in every header, after light/dark, named "Terminal look". The existing theme tests still pass |
| **AC-3** | ✅ | `tests/contrast.test.mjs`: Terminal sets every colour light and dark set; all text colours on every background, coloured labels on their chips, button text and control borders pass WCAG AA |
| **AC-4** | ✅ | [`browser-check.py`](browser-check.py), 93 checks at 360 and 1280 px: off by default; `>_` turns it on and the radar draws only then; on every page it's remembered, the background and font change, nothing scrolls sideways, and the scanline layer doesn't catch clicks; the radar shows this week's exploited CVEs (13, the same as the headline), the watch list and up to 6 gangs; legend and fold-out list match; blips have names and links, keyboard focus shows the label, a gang blip opens its profile; 320 px (280 px on a phone), square, nothing overlapping it; light/dark turns Terminal off; the Exploited page's own small radar (spec 001) still shows; with reduced motion the arm stands still; no errors and no request leaving the site |
| **AC-5** | ⏳ | The owner tries it live on zelin.se |

Found and fixed while building:
- The new radar first used the class name `radar`, which the Exploited page's small radar (spec 001) already uses: it would have hidden that radar and restyled its rings. Everything new is now `crt-radar`, and the browser check guards the old one.
- The radar first counted 7 full days back (14 entries) while Today's headline counts this week as today and the 6 days before (13). It now uses the same week.
- On a phone the radar's square shape wasn't counted by its column and the numbers below overlapped it; it now has a fixed size.
