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
