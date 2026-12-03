# Amendments: Adversaries (spec 018)

## A1 · Sorting that explains itself (2026-12-03)

- **Request:** "how is it sorted? looks like it doesnt work as it should" (15:55).
- **Cause:** "Most active" sorted by claims in the last 30 days, as the spec says, but each card's big number was the total since records began, so the order looked wrong (N0n 209 above The Gentlemen 320). "Newest" sorted by the first day in Breach Wire, but 9 of the 23 gangs with briefs were there on day one and tied, and the date wasn't shown.
- **Decision** (owner picked both recommended options, 15:57):
  - Cards: the big number is **claims in the last 30 days**; the total ("N since 1 Oct 2026") moves to the small line. The "Other groups" list shows the last-30-day number too. Order and number always agree.
  - "Newest" becomes **"Newest in Breach Wire"**. Cards show "First seen 9 Nov 2026", or "Since records began (1 Oct 2026)" for gangs present from the start; those sort after the rest (busiest first among them).
- **Check:** under Most active, the big numbers never increase down the page; under Newest, the first-seen dates never increase, and every "since records began" card comes after the dated ones.
- **Wording:** the card line reads "209 since records began (Thu 1 Oct)" or "45 since first seen Mon 9 Nov": the total counts from that day, so one phrase carries both facts and the line fits beside "Profile →".
- **Verified 2026-12-03:** tests for the new Newest order and first-seen kinds; browser check: Most active numbers never increase, Newest dates never increase and day-one gangs come last; 138 checks, all pass.
