# Feature spec: Profiles worth the click

| | |
|---|---|
| **Spec ID** | 020-profile-depth |
| **Status** | Approved 2026-12-03 ("go", 16:05). In progress |
| **Owner** | smashytech |
| **Builds on** | [018](../018-adversaries/spec.md) (Adversaries), [010](../010-breach-statistics/spec.md) (Trends ranking) |
| **Created** | 2026-12-03, from the owner's question "what do we gain here?" (16:01) and choice "1 and 2" (16:03) |

---

## 1. Summary

A gang's profile repeats most of its overview card. This adds two things the card can't show,
and stops repeating the card's numbers:

1. **Daily activity:** claims per day for the last 60 days, so bursts are visible.
2. **Where it ranks:** its rank among all gangs this month and last month, and its share of all claims.

## 2. Why

The owner opened a profile and found "just the same information as … the preview card".
Both additions use data the site already stores; nothing new is fetched.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| Daily chart: which days | The 60 days ending on the newest day in Breach Wire, one bar per day; days without claims show as an empty slot, not left out | Gaps are information: a gang that posts in bursts looks different from a steady one |
| Daily chart: labels | A date under the first, middle and last bar; the peak day's number above its bar; a summary for screen readers ("60 days: 168 claims on 19 days, most on Thu 19 Nov: 41") | Readable without hovering, also on a phone |
| Which day a claim belongs to | The day the claims were posted (the issue's window day), as Trends does | Same basis as the rest of Breach Wire |
| Rank | "Rank this month: #2 of 61 gangs" and "Last month: #1", using **exactly** Trends' rule (claims in the month, ties by name). A gang with no claims in a month shows "not active" | The profile and Trends must never disagree |
| Share | "14.2 % of all claims this month", one decimal, as Trends shows it | Same as Trends |
| "This month" | The month of the newest day in Breach Wire, marked "so far" | The month isn't over |
| What the profile stops repeating | The monthly bar chart and "claims since…" move off the profile (they stay on the card). The Activity box becomes: rank this month, rank last month, share, days with claims, first and last seen, then the daily chart | Lead with what's new |
| State-backed groups | Unchanged (no leak site, no claims) | Nothing to rank |
| Data | `adversaries.json` gains, per gang: `daily` (date → claims, only days with claims, within the 60 days) and `ranks` (month → rank, count of gangs, share) for the last two months | Small: at most 60 + 2 entries per gang |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Builder tests: daily claims per window day within the 60 days, nothing outside it; rank, gang count and share per month equal Trends' ranking for the same data (checked against `build_breach_stats`); a month without claims gives no rank; same bytes twice |
| **AC-2** | Page-logic tests: 60 day slots with zeros filled in, peak day, the screen-reader summary; rank lines ("#2 of 61", "not active", "so far") |
| **AC-3** | Browser: a gang's profile shows the rank lines and share matching Trends' Top groups for the same month; the daily chart has 60 slots and its peak matches the file; the monthly chart and "claims since" are gone from the profile but still on the card; state profiles unchanged; phone and desktop, both themes, no sideways scroll, no errors, no requests to other sites |
