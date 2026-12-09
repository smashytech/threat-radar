# Feature spec: Watch list of critical flaws not yet exploited

| | |
|---|---|
| **Spec ID** | 023-watch-list |
| **Status** | Approved 2026-12-09 ("go", 11:03). Built; AC-5 waits for the first marked Sitrep |
| **Owner** | smashytech |
| **Builds on** | [002](../002-sitrep-section/spec.md) (Sitrep), [004](../004-my-stack/spec.md) (My stack), [005](../005-feeds-and-alerts/spec.md) (Slack alerts), [019](../019-cve-lookup/spec.md) (CVE lookup), [022](../022-cve-description/spec.md) (the CVE list as a source) |
| **Created** | 2026-12-09, from "why we didn't find todays iis/.net vulnurability" (10:51), the owner's "Yes, go ahead with this" (10:53) and the owner's choices (source: the Sitrep; leaves: when it enters KEV; shown: a Today box, an "Exploited ▾" page, stack match and Slack alert) |

---

## 1. Summary

A **watch list** of critical vulnerabilities that are not yet known to be exploited but should
be patched now, such as NemesIIS (CVE-2026-142748, unauthenticated RCE in IIS with classic
ASP.NET). Entries come from the daily Sitrep. An entry stays until CISA adds the CVE to its
catalog of exploited vulnerabilities (KEV). Then it moves to the Exploited pages, which say
how long it had been on the watch list.

## 2. Why

The site only tracks KEV, which by design lists a flaw **after** someone exploits it. The most
useful warning comes earlier: a default-configuration, pre-auth RCE in Windows Server is a
patch-now story the day it's disclosed. On 2026-12-09 the Sitrep missed NemesIIS because its
ranking had no slot for "critical but not yet exploited". The bulletin's instructions now get
that slot (priority 2, changed by the owner in the task's settings). This spec makes those items
visible on the site.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| How an item is marked | The bulletin starts the **title** of every priority-2 item with exactly `Not yet exploited: ` (for example "Not yet exploited: NemesIIS pre-auth RCE in IIS and ASP.NET"). A fifth edit to the bulletin's instructions adds this rule | The Sitrep publisher copies titles word for word, so the email format, the publisher's task and `add_sitrep.py`'s fields stay unchanged; readers of the email see the same words |
| Which items count | Items (not emerging threats) whose title starts with the marker **and** that name at least one CVE. An item naming several CVEs gives one entry per CVE | A watch-list entry is a CVE; without a number there's nothing to track or to match against KEV |
| What an entry shows | CVE number, the Sitrep title without the marker, the date it first appeared, the source link, a link to the Sitrep issue, and the vendor and product (below) | Enough to act on; the Sitrep text stays the source |
| Seen on several days | One entry per CVE: the **first** Sitrep date is "on the watch list since"; the newest mention's link is shown | Stable date, freshest coverage |
| Vendor and product | Read at deploy from the CVE's official record (the CVE list on GitHub, as in 022): the record's `affected` vendor and product. If the record can't be read, the entry shows no vendor and has no stack match, and the deploy carries on | Needed for the stack match; the Sitrep text has no structured vendor |
| Stack match | An entry matches a visitor's saved stack when its vendor equals a stack vendor (case-insensitive, after the same vendor merges as 004 A1). The match is worked out in the browser; the stack never leaves it | Same privacy as 004. Product names in CVE records and KEV often differ, so vendor level is the honest match |
| Leaves the list | When the CVE appears in KEV. It then shows on the Exploited pages and the CVE lookup as "On the watch list since <date>, <n> days before CISA listed it". No time limit (owner's choice) | The point of the list is the head start |
| Today page | A box **"Patch before it's exploited"** next to the newest KEV entries: the 5 newest entries, stack matches marked, and "See all (N)". Hidden when the list is empty | Visible where people start |
| Its own page | `/watch/`, in the "Exploited ▾" menu as **"Not yet exploited"**: all entries, newest first, with a "Matches my stack" filter | Room for the whole list |
| CVE lookup | A CVE on the watch list answers "On the watch list since <date>: not known to be exploited yet" with the Sitrep link | One place to ask about any CVE |
| Slack alert | One message per deploy when entries are new: up to 10 (CVE, title, first Sitrep date), then "and N more", with a link to `/watch/`. (Built without the vendor: the alert step compares the committed data at the last alert with the new data, and the vendor lives only in the derived file.) Silent otherwise; the first run only records the starting point (as 005 FR-13) | Same rules as the KEV alert |
| Feed | Not in this spec (could be a later amendment) | Keep it small |
| Built when | At deploy, like `cve-news.json`: `scripts/build_watchlist.py` reads the stored Sitreps and KEV and writes `site/data/watchlist.json` (gitignored) | Derived data, never hand-edited |
| Old Sitreps | Not scanned for anything but the marker, so the list starts empty and fills from the first marked Sitrep (NemesIIS could still appear in tomorrow's, as it's inside the 48-hour window) | No guessing at old items |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Build tests: only marked items with a CVE become entries; one entry per CVE; first date and newest link; a CVE in KEV leaves the list and is reported with its watch-list date and days; a missing or malformed CVE record gives no vendor and doesn't fail the build; the record's text is treated as untrusted (length limits, text only) |
| **AC-2** | Logic tests (browser side): stack matching by vendor with merges; the Today box picks the 5 newest; the empty list hides the box; the lookup answer for a watch-list CVE and for a former one |
| **AC-3** | Browser check: the Today box, `/watch/` with its filter, the menu link, the lookup answers and the Exploited note, on desktop and phone, light and dark; no request leaves the site from these pages |
| **AC-4** | Alert tests: new entries send one message (up to 10, then "and N more"); nothing new sends nothing; the first run sends nothing |
| **AC-5** | Live: after the first Sitrep with a marked item, the entry shows on zelin.se and the Slack alert arrives (the owner's check) |

## 5. Out of scope

- Finding these flaws anywhere other than the Sitrep (no scanning of all CVEs with CVSS 9+)
- An Atom feed for the watch list
- Removing entries after a set time

## 6. Risks

| Risk | Mitigation |
|---|---|
| The bulletin forgets the marker | The entry is simply missing, as today; the bulletin's verification step checks the marker for priority-2 items |
| The bulletin marks something that is already exploited | The KEV check removes it as soon as CISA lists it; until then the title says "not yet exploited", which the bulletin's own rule makes it verify |
| The list grows without a time limit | Expected to be a handful a month; the Today box shows only 5; a time limit can be added later as an amendment |
| The CVE list is unreachable at deploy | Entries show without vendor and without stack match; nothing fails |
