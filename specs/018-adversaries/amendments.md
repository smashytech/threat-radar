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

## A2 · Class names that ad blockers don't hide (2026-12-17)

- **Request:** the owner saw gang profiles show only the title and description on one desktop ("I cant get it to refresh with new design on adverseires"). Not the cache (hard refresh and cleared site data didn't help) and no errors; it worked in a private window, and the cause was the ad blocker: "lol it was adblock! how can that be treated as an ad?" (13:35). The pages' class and id names all start with `adv-` (for "adversaries"), which ad-blocker filter lists read as short for "advertisement" and hide (cosmetic rules such as `##.adv-300-250`, `##.hd-adv`). The owner OK'd the fix: "yeah do that" (13:42).
- **Decision:** rename the prefix `adv-` to `actor-` (as in threat actor) in both adversaries pages, their script and styles, and the checks. Nothing looks different. A site test now fails if any class or id starts with `ad-`, `ads`, `adv`, `advert`, `banner`, `sponsor` or `promo`, so it can't come back.
- **Check:** no `adv-` names left; the new test passes (and fails on the old names); the 018 browser check passes with the new names.
- **Verified 2026-12-17:** 60 `adv-` names renamed to `actor-` in `site/adversaries/` (both pages and script), `site/styles.css` and the 018 check; none left. New tests in `tests/site.test.mjs` scan every class and id in HTML, JS and CSS: the check failed on the 109 old names before the rename, passes after, and a second test pins what it catches (adv-box, ad-slot, ads, advert…, banner…, sponsored, promo_box) and what it must not (actor-box, adversaries, address, badge, header-linkedin…). All 283 JS tests pass; 018 (158), 024 (19), H9 (100) and 025 (113) checks pass.
