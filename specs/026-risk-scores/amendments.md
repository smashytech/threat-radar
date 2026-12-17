# Amendments: Risk scores on every CVE (EPSS and CVSS)

## A1 · (i) tips that explain EPSS and CVSS (2026-12-11)

- **Request:** "i dont think it managers know what epss is, can we have a mouseover feature or something that explains it in like one sentence?" (07:59), then "can we have the same as we did with adversiers, like a small (i) next to it?" (07:59): the owner's OK for the proposal, with the site's existing (i) tips (the ones used for gangs in the ledger and for "Overdue").
- **Decision:**
  - One plain sentence each. **EPSS:** "EPSS is the chance that attackers will exploit this flaw in the next 30 days, recalculated every day by FIRST.org from real attack data." **CVSS:** "CVSS is how much damage this flaw could do if exploited, from 0 (minor) to 10 (worst case), as rated by the vendor or CISA."
  - **Hover:** every chip, everywhere, shows its sentence.
  - **(i) tips** (open on hover, click or tap, close with Escape or a click elsewhere): next to the chips on each watch-list entry; next to "Chance of exploitation (EPSS)" and "Severity (CVSS)" in an Exploited entry's details and in the lookup; and one next to **Sort** on Exploited, explaining "Most likely exploited" and both scores.
  - Not inside the Exploited list's rows or Today's box: each row there is one link or button, and a button inside a button breaks keyboard and screen-reader use. Hover still works on those chips.
- **Check:** each tip opens on click and shows its sentence; chips carry the sentence on hover.
- **Verified 2026-12-11:** `tests/scores.test.mjs` (the sentences, one each). [`browser-check.py`](browser-check.py): 57 checks in light, dark (360 px) and Terminal, including each (i) opening on click with the right text and the chips' hover text; all pass.
- **Fixed 2026-12-11 (owner's check, 08:04, two screenshots: "when i hover over it, something happens to the window. it resizes"):** in the details panel the bubble was positioned against the whole panel, not its label, so it opened out of sight at the panel's bottom edge; that grew the panel's scroll area, flipped its scrollbar and re-wrapped the text. The bubbles in the new places (details, lookup, Sort, watch list) are now anchored to their own label, kept inside the panel or the screen (the Sort bubble lines up to the right, near the page edge). The browser check now hovers the details (i) and checks the panel keeps its size and the bubble shows inside it, under its label, and that the Sort and lookup bubbles stay on screen: 69 checks, all pass.
- **Fixed 2026-12-11 (owner, 08:10: "if i just hover over 'newest first' text i get a bubble. but i cant click the toggle since the bubble is active. it should only be active on the (i)"):** the Sort (i) sat inside the menu's `<label>`, and a browser treats the first button inside a label as what the label belongs to, so hovering or clicking anywhere on the field counted as the (i). The (i) now sits outside the label (`<label for="sort">` beside it), and its bubble opens above the field so it never covers the menu. Browser check: hovering the menu doesn't open the tip, no (i) is inside a label, the bubble sits above the label and the menu, on screen; 75 checks, all pass.

## A2 · "Likely exploited (EPSS 10%+)" filter on Exploited (2026-12-12)

- **Request:** "would it be beneficial to have a epss toggle here as well? or is it to cluttered then?" (09:40), with a screenshot of the filters. Advice: worth it and not cluttered (the second row had room), and different from the sort: a filter that combines with My stack gives "flaws in my software likely to be hit soon". The owner: "yeah go for it" (09:41).
- **Decision:**
  - A checkbox **"Likely exploited (EPSS 10%+)"** after "Ransomware only", with an (i): "Shows only flaws with an EPSS of 10% or more, which puts them among the riskiest few percent of all CVEs." plus the EPSS sentence from A1.
  - 10% is the same line that turns the EPSS chip red (`LIKELY_EPSS`, shared). CVEs without a score yet are left out while it's ticked.
  - It combines with search, vendor, time range, Ransomware only and My stack, and "Clear filters" unticks it.
  - Its (i) sits outside the checkbox's label (see A1's fix), so only the (i) opens it.
- **Check:** only 10%+ entries stay; the combinations; Clear filters; the tip opens only from its (i) and stays on screen.
- **Verified 2026-12-12:** `tests/scores.test.mjs` (`likelyExploited`: 10% in, 9.99% out, unscored out; the same line as the red chip). [`browser-check.py`](browser-check.py): hovering the checkbox doesn't open the tip; ticking it leaves only the fixture's 10%+ entry; its (i) explains the 10% line and stays on screen at 360 px; "Clear filters" unticks it and restores the count; 87 checks in light, dark and Terminal, all pass.

## A3 · "Not scored" says why, on the CVE lookup (2026-12-17)

- **Request:** the owner looked up CVE-2026-145930 (a Linux kernel bug published the day before) and asked "it didn't show in the cve lookup. Why? am i missing some source?" (09:20). The lookup worked, but both scores read "Not scored", which looked broken. Advice: say why. The owner: "yeah go ahead" (09:26) to the two wordings below.
- **Decision** (on the CVE lookup, after the visitor fetches the record; elsewhere "Not scored" stays):
  - EPSS missing and the CVE published within the last 7 days: **"Not scored yet: FIRST scores new CVEs within a day or two"**.
  - CVSS missing from the record (neither the publisher nor CISA gave one): **"Not scored: the publisher (<assigner>) gave no CVSS score"**, with the record's own short name for the publisher (e.g. "Linux").
  - Otherwise, or when the publish date or publisher isn't known: "Not scored", as before.
- **Check:** a test for each wording and for the plain fallback; the browser shows the new wordings for a record like CVE-2026-145930.
- **Verified 2026-12-17:** `tests/scores.test.mjs` (`notScoredText`: published yesterday, 7 days, 8 days, a full timestamp, unknown date; publisher named, blank, missing, implausibly long). [`a3-check.py`](a3-check.py) serves the real CVE-2026-145930 record and FIRST's answers to the page: a fresh CVE shows both new wordings ("…(Linux) gave no CVSS score"); an old one shows "Not scored"; when FIRST fails, EPSS isn't blamed on age, and with no CVSS either the existing "Couldn't get the risk scores right now" stays; 1280 and 360 px; 12 checks, all pass. 026 (87) and 028 (108) checks pass; all 280 JS tests pass.
