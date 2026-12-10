# Amendments: Terminal theme with a CRT radar

## A1 · A tidy radar list and legend (2026-12-10)

- **Request:** the owner, during the live check (AC-5), with two screenshots: "that doesn't look neat" (21:13). The fold-out showed each item as its long screen-reader sentence, wrapped, underlined and bulleted, stretching the narrow radar column far below the headline; clicking it drew a heavy box around the button.
- **Decision** (a fix to the just-built feature; the most conventional layout, open to the owner's change):
  - The fold-out moves out of the radar column to **under the headline and the radar, full width**, with **three columns** (exploited, not yet exploited, gangs) that stack on a phone.
  - **One short line per item**, like a terminal listing: CVE, product (cut with "…" when long) and age ("today", "1d ago"); for gangs, name and claims. The full sentence stays as each link's spoken name.
  - The toggle reads `[+] List what's on the radar` / `[-]`, with a focus ring for keyboard use only.
  - The legend becomes a small aligned table with the counts on the right.
- **Check:** every row is one line; the list spans the full width under the headline; the legend's counts match the blips.
- **Verified 2026-12-10:** [`browser-check.py`](browser-check.py) now also checks one-line rows (≤ 30 px), that each row keeps its full spoken name, and the list's width at 360 and 1280 px; 97 checks, all pass. Screenshots looked over at both sizes.

## A2 · The radar in every look, and on Exploited (2026-12-10)

- **Request:** "we need the same radar at all the themes, but corresponding 'colors'. Also the radar at exploited could be the same radar, just smaller. Or what do you think, is it redundant or a funny feature?" (21:21). Advice given: not redundant if each radar answers its own question (Today: this week's mix; Exploited: this month's exploited and whether they're yours). The owner: "go" (21:22).
- **Decision:**
  - Today's radar shows in **light, dark and Terminal**, coloured by each look's own colours (a pale scope in light, dark in dark, the green CRT in Terminal). Headline and radar sit side by side in every look; the list and legend from A1 too. It replaces spec 025's "only in the Terminal look".
  - The Exploited page's small radar (spec 001) is **replaced by the same radar at 200 px** (160 px on a phone): exploited vulnerabilities of the **last 30 days**, rings at 7, 14 and 30 days, each CVE in its own fixed direction, tinted red when used in ransomware and orange when added this week, a ring around the ones in your stack and the rest faded with "My stack only", as before. New: every blip has a name, a hover/focus label, and opens its entry.
  - One drawing module (`site/radar-draw.js`) serves both pages; the old radar's markup, script and styles are removed.
- **Check:** the radar on Today and Exploited in all three looks, with colours that differ by look; Exploited's blips open the right entry and the stack's are ringed; reduced motion still stops the arm.
- **Verified 2026-12-10:** `tests/radar.test.mjs` (+2: the 30-day window, tints, stack and labels; fixed directions, newer closer, inside the scope). [`browser-check.py`](browser-check.py): 113 checks, all pass, including Today's and Exploited's radar in light, dark and Terminal (three different scope colours), Exploited 200 / 160 px, stack rings matching marked blips, a blip opening its own entry, no errors. The H9, 023 and 024 browser checks still pass.
