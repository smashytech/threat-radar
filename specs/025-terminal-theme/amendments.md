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
