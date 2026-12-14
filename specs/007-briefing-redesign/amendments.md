# Amendments: Morning-briefing redesign (spec 007)

Small changes to the areas spec 007 owns: the Today page, the shared header and
footer, page headings and the overall look. Format: request, decision, acceptance
check, verification.

## A1 · "Overdue" explained with an (i) tooltip (2026-11-18)

*Recorded after the fact; also added to the spec as AC-11.*

- **Request:** "can we add like a small (i) … to explain this?"
- **Decision:** an (i) button next to each "Overdue" tag explains CISA's deadline; it opens on hover, keyboard focus and tap; the due tag moved just outside the entry's link (a button inside a link is invalid HTML).
- **Check:** AC-11 in the browser check.
- **Verified:** browser check AC-11 (2026-11-18); since 2026-11-24 the check brings its own overdue entries so it doesn't depend on the day's data.

## A2 · Coffee cup on "buy me a coffee" (2026-11-24)

*Recorded after the fact; first logged in spec 009's "changes during build".*

- **Request:** "add a coffee-symbol to the buy me coffee sentence … so it pops out a little bit".
- **Decision:** a small outline cup in the warm accent colour, as an inline icon rather than an emoji; on the Today page and in every footer; the link in bold.
- **Check:** the cup shows in both places and both themes; no layout shift on phones.
- **Verified:** screenshots in [spec 009 evidence](../009-previews-and-speed/evidence/coffee-line.png); spec 007 browser check 15/15.

## A3 · "Connect with me on LinkedIn" in the footer (2026-11-24)

*Recorded after the fact.*

- **Request:** add "connect with me on LinkedIn" linking to the owner's profile; owner chose the footer.
- **Decision:** its own footer line on every page with "How this site works ↗"; a small outline "in" icon in the link colour; opens in a new tab with `rel="noopener noreferrer"`. Not on the Today page itself (one personal touch there is enough). The owner was told the link ties the site to their name.
- **Check:** present on all five pages via `scripts/site_chrome.py`; correct address, target and rel; no sideways scroll at 360 px.
- **Verified:** browser look (2026-11-24): address, `_blank`, `noopener noreferrer`, 0 px overflow, 0 errors; site-chrome test keeps pages in sync.

## A4 · Page headings follow the menu (2026-11-24)

*Recorded after the fact. Built, then partly reversed the same evening; this
amendment records the final decision.*

- **Request:** "Breach Wire" as the Breaches page heading felt redundant; "Sitrep" in the menu versus "Cyber Sitrep" as the heading felt inconsistent.
- **First build:** headings "Breaches" and "Sitrep".
- **Final decision:** menu labels stay short (`Sitrep`, `Breaches`) because a sixth word doesn't fit a phone menu; page headings may say more. Breaches page heading **"Breaches"**, with "Breach Wire №N" kept in the issue line as the digest's name. Sitrep page heading **"Cyber Sitrep"**. Browser-tab titles and link previews follow the headings.
- **Check:** headings, tab titles and preview titles as above; the issue line names the digest.
- **Verified:** browser look (2026-11-24): "Breaches · Breach Wire №93 · …", "Cyber Sitrep"; spec 005 browser check 10/10.
- **Lesson:** this is why choices with several reasonable answers are settled in writing first (now a rule in `CLAUDE.md`).

## A5 · Phone menu fits at 360 px (2026-11-24)

*Recorded after the fact.*

- **Finding:** on a 360 px phone the menu needed 345 px of 328, so "Feeds" was cut off.
- **Decision:** gaps between menu items on phones 16 px → 11 px.
- **Check:** all five items visible at 360 px and 390 px.
- **Verified:** measured 328 / 328 px at 360 px and 358 / 358 px at 390 px.

## A6 · "Exploited ▾" dropdown with CVE lookup (2026-12-03)

- **Request:** "under 'exploited' ribbon it could be a dropdown where we can add cve lookup" (13:07).
- **Decision** (owner picked option "Split: link + ▾", 13:10):
  - "Exploited" stays a plain link to the list (one tap, as before). A small ▾ button next to it opens a menu with **All exploited** and **CVE lookup** (spec 019).
  - Built with a native `<details>` element: works with mouse, keyboard, touch and with JavaScript off; no change to the security policy. `theme.js` (already on every page) adds the extras: Escape or a click elsewhere closes it.
  - On `/cve/`, "Exploited" is underlined as the current section and "CVE lookup" is marked as the current page inside the menu.
  - Phones: the menu must still fit on one line at 360 px (A5). Below that it may wrap to a second line instead of scrolling sideways, so the open menu is never clipped.
- **Check:** the ▾ opens the menu and both links work, on every page; Escape and an outside click close it; all items visible on one line at 360 px and 390 px; no sideways scroll; with JavaScript off the menu still opens.
- **Phone fit:** the ▾ made the menu 351 px wide on a 360 px phone (room: 328). On phones the menu text is now 15 px (was 16), gaps 9 px (was 11) and the ▾ 22 px wide: 322 / 328 px. Below 360 px "Feeds" wraps to a second line.
- **Verified 2026-12-03:** [`a6-dropdown-check.py`](./a6-dropdown-check.py), 162 checks, all pass: on all 7 pages at 360 px dark, 390 px light and 1280 px dark: one line, no sideways scroll, ▾ opens a menu that stays on screen and isn't covered, Escape and an outside click close it, both links work, "Exploited" is still one tap; with JavaScript off the menu opens; at 320 px no sideways scroll and the menu stays on screen. Unit test `test_exploited_dropdown`.

## A7 · The stack button says what you'll do (2026-12-12)

- **Request:** the owner, with a screenshot of Today's hero: "that is kinda misleading, 'your stack' would be better wording?" (09:27); then "'Tick your stack' maybe is even better, what do you think?" (09:32), and "i like your recommendation" (09:32) for the advice: "Tick your stack" invites first-time visitors but reads like an unfinished setup step once a stack is saved, so let the button follow the visitor. "Check my stack" could read as if the site scans your systems.
- **Decision:** Today's second hero button reads **"Tick your stack"** when no stack is saved, and **"Your stack · N matches this week"** once one is ("1 match", "no matches this week"), counted the same way as the stack line above it. Same link (`exploited/#mystack`) and look.
- **Check:** both wordings, the count matching the stack line, and the button fitting on a phone.
- **Verified 2026-12-12:** `tests/today.test.mjs` (`stackButtonText`: no stack, 0, 1 and 3 matches). Browser at 1280 and 360 px: "Tick your stack" without a stack; with a Microsoft stack "Your stack · 3 matches this week", matching the line "3 of this week's 12 new entries"; no sideways scroll. All tests pass.

## A8 · The headline skips an edition label (2026-12-14)

- **Request:** the owner, with a screenshot of Today showing the headline "Monday edition.": "feels like this dashboard now broke when we changed sitrep?" (09:29). Cause: the bulletin's new Monday 72-hour rule (13 Dec) made it open the TL;DR with "Monday edition (72-hour window).", and the headline is the TL;DR's first sentence. The owner OK'd this fix plus a prompt line ("yes do that", 09:30).
- **Decision:** when the TL;DR's first sentence is only an edition label (a weekday, "weekend", "daily" or "morning" followed by "edition", with or without a time window in brackets), the headline uses the next sentence instead. The bulletin prompt also gets a line: never open the TL;DR with the edition or window.
- **Check:** this morning's real TL;DR gives "NemesIIS exploitation of IIS/ASP.NET servers has escalated to ransomware, and Vite and PAN-OS SAML flaws are now in CISA KEV." as the headline; ordinary TL;DRs, and ones that merely mention an edition later on, are unchanged.
- **Verified 2026-12-14:** `tests/today.test.mjs` (A8 test: this morning's TL;DR, five label forms, a later mention, a TL;DR that is only a label, and a look-alike). All 271 JS tests pass; this morning's real TL;DR now gives the NemesIIS sentence.
