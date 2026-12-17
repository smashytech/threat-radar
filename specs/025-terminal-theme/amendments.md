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

## A3 · Today's radar uses the whole circle (2026-12-17)

- **Request:** the owner, with a screenshot of Today's radar (20 exploited flaws from CISA's 16 December batch piled up near the centre): "this wasn't that esteticly nice btw" (09:36). I showed two fixes (rows; a scatter inside each sector); the owner: "wouldn't it be better to pop it around the whole radar? the distance is the important part, right?" (09:42), then "yeah" (09:44) to the plan below.
- **Decision** (Today's radar only; the Exploited page's radar is unchanged):
  - **Distance is still age** (centre = now, edge = 7 days), but grows with the square root of age, so the recent days get room: the 24h and 3d rings move outward.
  - **Direction no longer means kind.** Each blip gets its own fixed spot anywhere on the circle, from its CVE number or gang name, inside its day's band; overlapping blips push each other apart. The three sector lines go.
  - **Kind is shown by colour and shape:** exploited a filled red dot, **not yet exploited a hollow orange ring** (also in the legend), gangs green dots sized by claims. So it reads without colour too.
  - Hover labels, links, counts, the three looks and the 20-per-kind cap stay.
- **Check:** this week's real data (20 exploited of one day, 4 not yet exploited, 6 gangs) has no overlapping blips, all inside the scope, newer closer to the centre; the same input gives the same picture; browser in all three looks.
- **Verified 2026-12-17:** `tests/radar.test.mjs` (A3: distance grows with age and gives the recent days more room; a heavy week (19 of one day, 1 older, 4 not yet exploited, 6 gangs) has no overlaps, stays inside the scope, uses all four quarters, keeps newer closer, and gives the same picture twice; a lone blip keeps its own spot). [`a3-check.py`](a3-check.py) with this week's real data (20 exploited, 4 not yet exploited from the Sitrep's own flagged items, 6 gangs): no sector lines, no overlapping blips, all inside the scope, exploited blips in all four quarters, hollow rings and a hollow legend key for "not yet exploited", legend counts match; light, dark and Terminal at 1280 and 360 px; 54 checks, all pass. The original 025 check (113) and all 281 JS tests pass.
