# Amendments: Breach Wire without the email hop

Small changes to [spec 029](./spec.md), each agreed with the owner before it was built.

## A1 · Placeholder titles count as masked, not as non-victims (2026-12-22)

| | |
|---|---|
| **Request** | Shadow comparison of 21 Dec: the collector counted 20 postings as non-victims and 2 as masked; the email counted 0 non-victims and 22 masked. All 20 were titles made only of placeholder words ("Company #12"-style), listed by both sources. Proposed by me; owner: "ok" (22 Dec, 09:06) |
| **Status** | Approved. Built and live |

**Decision**

- A title made only of placeholder words and numbers ("Company #12", "Victim 7", "Name upcoming") is a **masked** victim: a real posting whose name is hidden. FR-5's `masked` now covers it.
- Still **non-victims**: a title that is just a country, sector, region or gang name, a description ("An independent … firm in …"), or empty.
- A masked posting is counted on the day it appears. The same masked title on both sources that day is one posting. Masked titles are never matched across days (two gangs can both post "Company 1"), so they are never reposts.
- Victim totals don't change: masked postings were never victims.

**Acceptance check**: tests: a placeholder title is masked; the same one on both sources counts once; one from another gang on an earlier day doesn't hide it; a description-like title stays a non-victim. Live: the next shadow summary shows the 21 Dec masked count near the email's 22 and non-victims near 0.

**Verified** 22 Dec: 5 new tests pass; live shadow run 51007139660 shows 21 Dec masked 22 (email 22) and non-victims 0 (email 0), with the 20 placeholder titles merged across the two sources.
