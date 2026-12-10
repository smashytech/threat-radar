# Feature spec: Terminal theme with a CRT radar

| | |
|---|---|
| **Spec ID** | 025-terminal-theme |
| **Status** | Approved 2026-12-10 ("goooo", 21:01). Built; AC-5 is the owner's live check |
| **Owner** | smashytech |
| **Builds on** | [007](../007-briefing-redesign/spec.md) (Today, light/dark toggle), [H9](../housekeeping.md) (header buttons), [023](../023-watch-list/spec.md) (watch list), [018](../018-adversaries/spec.md) (gang profiles) |
| **Created** | 2026-12-10, from "lets go with D · Root shell on a CRT theme … we also need a radar in a CRT feel way. cant have something named threat radar without a radar" (20:56), mockups D, G and H on the design canvas, and the owner's choices: a separate `>_` button; the radar big on Today; blips show real data; the command prompt is look-only |

---

## 1. Summary

A third look, **Terminal**, next to light and dark: green phosphor on black, monospace text,
faint scanlines and a soft glow, like mockup D. It's switched on with a new round `>_` button in
the header. In this look, the Today page shows a large **CRT radar**: a sweeping arm over a
round scope, where every blip is something real from this week and opens it.

## 2. Why

The owner likes the 3270/CRT look and the site is called Threat Radar; a radar that shows the
week's threats at a glance is both on-brand and useful. As an opt-in look it adds character
without making the everyday light and dark themes harder to read.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| Switching | A third round button `>_` in the header, after LinkedIn and light/dark (all 44 × 44 px). `aria-pressed` shows whether Terminal is on; name and tooltip "Terminal look". Pressing it again goes back to the look you had. Pressing light/dark while Terminal is on turns Terminal off and switches to that look | The owner's choice (a separate button). One clear rule for the two buttons |
| Remembered | In this browser, like light/dark today (`localStorage`, set before anything is drawn, so no flash). Never the default; never sent anywhere | Opt-in; same privacy as now |
| Look | Every page: background near-black green (#031103), text phosphor green, headings and data pale green-white, red for exploited and due dates, amber for "not yet exploited" and overdue; JetBrains Mono everywhere (already on the site); labels and navigation in lower case like a shell (`exploited ▾`); body text stays normal case | Mockup D. Only colour tokens and fonts change, so every page and chart follows. Normal-case body text keeps long text readable |
| CRT effects | Scanlines (a fixed, see-through stripe layer above the page that never blocks clicks) and a soft text glow; no flicker or screen shake | The CRT feel without hurting readability |
| Command prompt | Look-only: page headings get a `root@threat-radar:~#` style prefix drawn by CSS (hidden from screen readers), and Today shows a blinking cursor. Nothing can be typed | The owner's choice. The CVE lookup box stays as it is |
| Radar: where | On Today only, in the top section beside the headline (under it on a phone), and only in the Terminal look | The owner's choice ("big on Today", not in every theme) |
| Radar: size | About **320 px** wide on desktop, beside the headline; on a phone under the headline, at most 280 px. No text inside the scope at these sizes (it would be too small to read): the legend with counts and the fold-out list carry the names, and hover or focus shows each blip's label | The owner: "the radar looks very big, is that really needed?" (21:00). 480 px took half the screen; around 280–320 px the sweep, colours and distances still read |
| Radar: what the blips are | Three sectors: **exploited** (red): CVEs CISA added this week (today and the 6 days before, the same week as the rest of Today); **not yet exploited** (amber): watch-list entries from the same week; **gangs** (green): the 6 most active gangs in the newest Breach Wire, dot size by claims. Distance from the centre is age: centre is now, rings at 24 hours, 3 days and 7 days. At most 20 blips per sector (newest first) | Mockup G. Every blip is real and readable at a glance: closer is newer, colour is kind |
| Radar: using it | Every blip is a link with a name read by screen readers ("CVE-2026-145693, Microsoft Exchange Server, exploited, added 3 days ago"). Hover or keyboard focus shows a small label; clicking opens it (Exploited entry, watch-list entry, or gang profile). Under the radar: the legend with counts, and a "List what's on the radar" fold-out with the same items as plain links | Works with mouse, touch, keyboard and screen readers |
| Radar: motion | The sweeping arm turns once every 6 seconds (CSS only). With "reduce motion" on, the arm stands still and the cursor doesn't blink | Respects the visitor's setting |
| Security and privacy | No change to the security policy: all drawing is SVG built in the browser from the site's own data, styled from `styles.css`; no inline styles or code | Same rules as every page |
| Contrast | Every text colour on the Terminal background meets WCAG AA (4.5 : 1), checked by a test | Readable as well as fun |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Logic tests (radar): sectors, age to distance (0, 24 h, 3 d, 7 d, older left out), the 20-per-sector cap, dot sizes, the blips' names and links, and the fold-out list; empty data draws an empty scope with "nothing on the radar" |
| **AC-2** | Theme tests: the `>_` button turns Terminal on and off, remembers it, restores the earlier look, light/dark turns it off; no flash on load; every header has exactly one `>_` button |
| **AC-3** | Contrast test: every Terminal text colour on its background is at least 4.5 : 1 |
| **AC-4** | Browser check, every page in Terminal at 360 px and 1280 px: colours and font applied, scanlines don't block clicks, no sideways scroll, no errors, no request leaves the site; Today: the radar shows the real data, blips open the right pages, keyboard focus shows the label, the fold-out lists the same items; with reduced motion the arm doesn't move |
| **AC-5** | The owner tries it live on zelin.se on desktop and phone |

## 5. Out of scope

- A working command line
- The radar in the light and dark looks, or on other pages
- Sound, flicker, screen curvature
