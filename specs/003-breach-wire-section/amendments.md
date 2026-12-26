# Amendments: Breach Wire section (spec 003)

Small changes to the areas spec 003 owns: the Breaches page and how Breach Wire
issues are published. Format: request, decision, acceptance check, verification.

## A1 · The Breaches page moves to /breaches/ (2026-11-25)

- **Request:** "maybe we should also rename "/ransomware/" to breaches? its not always ransomware". Owner: "go ahead" on the proposal below.
- **Decision:**
  - New address `zelin.se/breaches/` (and `/breaches/#trends`). The page files move from `site/ransomware/` to `site/breaches/`.
  - `/ransomware/` stays **permanently** as a small forwarding page that keeps `?d=` and `#trends` (an external script, so the security policy is unchanged; a plain refresh tag for browsers without JavaScript; a canonical link for search engines).
  - Feed links point to the new address; feed entry IDs (`tag:` URIs) are unchanged, so feed readers don't show old issues as new.
  - Slack, the Today page, the Exploited teaser, the menu and link previews use `/breaches/`.
  - The label above the heading: "Daily ransomware digest" → **"Daily breach and extortion digest"**. "Known ransomware use" keeps its name (CISA's term).
  - Old spec documents stay as written; current docs, the specs index and the browser checks are updated.
  - Supersedes spec 005's note that "the address stays /ransomware/".
- **Check:** `/breaches/` works; `/ransomware/`, `/ransomware/?d=…` and `/ransomware/#trends` land on the same issue or tab under `/breaches/`; feed IDs unchanged; all browser checks pass.
- **Verified:** 2026-11-25. [`forward-check.cjs`](forward-check.cjs) 5/5: `/ransomware/`, `?d=`, `#trends` and both together land on the same issue and tab under `/breaches/`, also without JavaScript. Browser checks of specs 004 (24), 005 (10), 007 (15) and 010 (19) pass on the new address. All Python and Node tests pass; feed entry IDs are unchanged (`tag:` URIs). Spec 009's speed check only had its page list updated and was not re-run.

## A2 · The gang (i) in the daily ledger (2026-12-03)

- **Request:** owner noticed "No profile yet." on N0n in the Threat actor ledger, and pointed to the (i) in Trends. Cause: the publisher removes every sentence that names a victim; when that was the whole note, nothing is left (4 of 18 gangs on 3 December). Owner chose option B over "fill the gap with the brief".
- **Decision:**
  - Every gang in the ledger gets the same (i) as in Trends (spec 015): written brief if any, "In Breach Wire since …", and the latest-issue link. Gangs are matched by the same group key as Trends, so spelling variants find their brief.
  - The card keeps showing that day's note. An empty note reads **"No notes on this gang today."** instead of "No profile yet."
  - `breachwire-groups.json` is now fetched once after the issue is on screen (instead of only when Trends opens), and shared with Trends; the statistics file is still fetched only when Trends opens. The file gains `from` (the first day of our records) so the "since our records began" wording works without the statistics.
- **Check:** today's issue: N0n and INC Ransom show their brief in the (i); every gang has an (i); empty notes say "No notes on this gang today."; the issue appears before the groups file loads; Trends still works.
- **Verified:** 2026-12-03. [`ledger-tip-check.cjs`](ledger-tip-check.cjs) 8/8 on issue №102: the issue shows before the gang file arrives; 18 of 18 gangs have an (i); the 4 empty notes (N0n, Whitearmor, Falcon, INC Ransom) say "No notes on this gang today."; N0n's (i) shows its brief and "In Breach Wire since our records began (1 Oct 2026)"; the bubble opens 6 px under the name and stays on screen at 390 and 1280 px; only the gang file loads on the issue tab, and Trends reuses it. Builder and logic tests pass (records start in the file; JS group key matches the Python one). Spec 015's check (10/10) now expects the gang file with the issue; spec 010's check still 19/19. Screenshots: [desktop](evidence/ledger-tip-desktop.png) · [phone](evidence/ledger-tip-phone.png)

> **A2 superseded (2026-12-03):** spec 016 replaced the ledger (i) with the brief on the card itself; `ledger-tip-check.cjs` no longer applies.

## A3 · Longer gang sector and country lists from the publisher (2026-12-26)

- **Request:** Issue №125 (26 Dec) was refused: The Gentlemen posted 12 victims in 11 sectors, and the ledger's sector line was 376 characters against a 200-character limit. Owner: "they operate in all these. That shouldn't be an issue?", then "Yes pls" to the proposal below.
- **Decision:**
  - The publisher's raw `sectors` and `countries` text per gang may be up to **600** characters (was 200). Only the cleaned lists are stored (spec 016), so the site is unchanged; stored lists keep their own limits (up to 20 sectors).
  - The victim-name guard still reads the whole input first, so longer text gives no way around it. Text over 600 characters is still refused.
- **Check:** a 376-character sector line is accepted and cleaned into the fixed list; a line over 600 characters is still refused; Issue №125 passes the gatekeeper.
- **Verified:** 2026-12-26. New tests in `scripts/test_add_breachwire.py` (`StructuredGroups`): an 11-label, 376-character sector line is accepted and stored as 10 fixed sectors; a 40-entry country line is accepted; sector and country lines over 600 characters are refused. Before the change the first test failed. All Python (436) and Node (284) tests pass; `add_breachwire.py --check` OK on all 79 stored issues. Issue №125 passed the gatekeeper on a scratch copy, then was published the normal way.
