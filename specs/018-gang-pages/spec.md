# Feature spec: A page per threat group

| | |
|---|---|
| **Spec ID** | 018-gang-pages |
| **Status** | On hold (owner, 2026-12-03: "its pretty heavy so im not in the mood for that right now") |
| **Owner** | smashytech |
| **Builds on** | [010](../010-breach-statistics/spec.md) (Trends), [015](../015-group-briefs/spec.md) (briefs), [016](../016-structured-ledger/spec.md) (clean per-gang lists) |
| **Created** | 2026-12-03 |

---

## 1. Summary

Every gang gets its own page: the brief, its claims day by day, where and in which
sectors it shows up, and every issue it appeared in. Gang names in Trends and in the
daily ledger link to it, and an "All groups" list links to every page.

## 2. Why

Trends answers "who is busiest this month"; a visitor's next question is "tell me
more about this one". Spec 016 made each gang's countries and sectors clean lists,
so a history can now be built from data we control.

## 3. Decisions (proposals; the owner confirms or changes them before "go")

| Question | Proposal | Why |
|---|---|---|
| Address | One page, `/breaches/group/?g=akira` (the gang's key), plus `/breaches/group/` listing all groups | One static page serves all 114 gangs; no page generation step |
| Link previews | The shared Breaches preview card, not one per gang | Per-gang cards would need a page per gang generated at deploy; possible later |
| Data | A file built at deploy, `breachwire-gangs.json`: per gang, claims per day, the days each country and sector was listed, and the issues it appeared in | Only names, numbers, dates and the fixed lists; ~114 gangs × ~770 rows, small |
| What the page shows | Name and brief; facts (in Breach Wire since, days active, total claims, rank this month); a bar chart of claims per day (last 60 days); top countries and top sectors as "listed on N days"; the issues it appeared in, newest first, each linking to that issue | All from the file and the briefs |
| Wording for countries and sectors | "Listed on N days", not "N victims" | The data says on which days a country or sector was named for that gang, not how many victims each had |
| Links in | Gang names in Trends → Top groups and on the ledger cards become links; the Breaches page gets an "All groups" link | Natural ways in |
| Unknown or misspelt `?g=` | "No group by that name" and the All groups list | No dead end |
| Menu | No new menu item; the pages sit under Breaches | Keeps the menu at five |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Builder tests: per-gang days, claims, countries, sectors and issues are right; spelling variants merge (same key as Trends); only names, numbers, dates and fixed-list values reach the file; same bytes |
| **AC-2** | Browser: a gang page shows brief, facts, chart, countries, sectors and issue links that match the file; links from Trends and the ledger land on the right page; All groups lists every gang; an unknown key shows the message |
| **AC-3** | Phone and desktop, both themes, no sideways scroll, CSP unchanged, works with JavaScript off (the site's note), shared header and footer |
