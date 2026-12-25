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

## A2 · Six fixes and a reliable start time, before the switch (2026-12-23)

| | |
|---|---|
| **Request** | Code review (owner, 23 Dec), findings 1–6 and 8. All are in the collector, which is in shadow mode, so no published number is affected |
| **Class** | Small change: rules inside this spec change; no new source or page |
| **Status** | Approved by the owner 23 Dec (08:55), start time option **A**. Built, in shadow mode |

**Decision: counting**

1. **Web addresses as names.** For endings in two parts (`.com.au`, `.co.uk`, `.com.br`, `.org.uk` …) the name is the part before them. Today `alpha.com.au` and `gamma.com.br` both become "com" and count as one victim.
2. **The same victim again.** Today a victim posted earlier by *another* gang is dropped without being counted anywhere. New rules, looking back 30 days:

| Earlier posting | Counts as |
|---|---|
| Same gang, on the same source, or on the other source more than 3 days ago | Repost |
| On the other source only, at most 3 days ago | The same posting, counted on the first day |
| Another gang, on the same source, or on the other source more than 3 days ago | **A new victim** |
| Same day, same source, two gangs | **Two victims** (as FR-5 says) |
| Same day, one gang per source | One victim, "sources disagree" |

**Decision: publishing**

3. **A missing day is retried.** Each run tries every missing day of the last **7** (was 3), not only days after the newest issue. Later days still publish. The issue number follows the day, so a late issue gets the number it should have had.
   The name guard and the independent check (011) compare names with the issue's **contents**, no longer with our own field names. A victim called "Health" was refused because the file has a field called `health`. Field names are fixed, so no name can hide there.
4. **An outage never becomes permanent.** Without Ransomware.live, no issue is published; the day waits. Without RansomLook, the day waits 24 hours, then publishes marked "low coverage". Replaces "one source is enough" in FR-8.
5. **All or nothing.** If the collector fails, everything it wrote in that run is thrown away before the next step. The independent check also looks at files that aren't committed, and holds Breach Wire back if it finds any.
6. **Not too early.** A day is built from **06:00 UTC** the day after (07:00 Stockholm, 08:00 in summer), so late postings are included. Before that, a run leaves Breach Wire alone.

If a day is refused, or still missing at 12:00 UTC, the next run says so in Slack once: date and reason, never a name.

**Decision: start time.** Spec 029 promised the 06:17 UTC run. In practice GitHub starts scheduled runs hours late (22 Dec: 14:06 and 23:09 UTC) and on several December days only one ran. Options:

| | Option | For | Against |
|---|---|---|---|
| **A** (recommended) | A small daily scheduled Claude task starts the workflow at 08:15 Stockholm. It replaces the old publisher at the switch. GitHub's schedule stays as backup | The current tasks have landed around 08:47 every day; no Gmail, no names, one action | Depends on that task running. That it may start the workflow has to be tested first |
| **B** | More GitHub schedule times (06:17, 08:17, 10:17, 12:17, 18:17 UTC) | Nothing new | Still unpredictable, often afternoon |

**Shadow week.** Restarts at 7 days once this is live, since 1 and 2 change the counts.

**Acceptance check**: tests for every rule above, including: three different `.com.au`/`.com.br` addresses are 3 victims; a refused day is retried and later days publish; a Ransomware.live outage publishes nothing and the day is filled afterwards; a crash midway leaves no files; a victim called "Health" doesn't stop an issue, while a real name in a gang field still does. Live: a shadow run shows the new counts; the chosen trigger starts a run within 15 minutes of its time on 3 days in a row.

**Verified so far** 23 Dec: tests for every rule above. Live shadow run on commit 762e04a (published, from the email / collector): 20 Dec 18 / 18 victims, 21 Dec 60 / 62 (56 before A2), 22 Dec 110 / 108. Open: 22 Dec has 2 / 25 reposts and 117 / 137 merged records, to be explained in the shadow week. A Claude session started the workflow by hand and it began within seconds (run 51282267340). The daily task "Start the Threat Radar workflow (daily)", 08:15 Stockholm, was created and test-fired: its run 51283179437 started 11 seconds later. Still to verify: the daily start on 3 days in a row, and publish mode after the switch.

## A3 · Explain the shadow gaps; one spelling per gang (2026-12-25)

| | |
|---|---|
| **Request** | Status after 3 shadow days (owner, 25 Dec, 09:46: "ok"). Victims, email / collector: 22 Dec 110 / 108, 23 Dec 63 / 74, 24 Dec 47 / 48; reposts on 22 Dec 2 / 25; "Vexy Ransomware" where the site says "Vexy" |
| **Class** | Small change |
| **Status** | Approved 25 Dec. Built, in shadow mode |

**Found while writing this.** The email task moves every RansomLook time back one hour, because RansomLook's clock runs ahead of UTC (its own feed notes). The collector doesn't, so postings from the last hour of a UTC day count on the next day. It fits the gaps: RansomLook records differ by -5, +5 and -8 on the three days, and The Gentlemen by -5 and +6 on the first two. Late postings are ruled out: the collector's 74 for 23 Dec was the same in all runs.

**Decision**

1. **Gang names.** A spelling that differs from a published gang only by a last word "ransomware", "group", "team" or "gang" gets the published name. An exact match always wins, and if two published gangs would fit, nothing is merged. A published spelling is used exactly as published ("n0n", not "N0n").
2. **More counts in the shadow summary** (counts only, never names):
   - the same day counted with RansomLook's clock moved back one hour: victims, merged records, reposts, top gangs;
   - how far RansomLook's newest time stamp is ahead of UTC;
   - which rule marked each repost, and whether the earlier posting was at most 3 days old;
   - victims on one source that nearly match a victim of the same gang on the other source (possibly the same victim counted twice).
3. **The clock itself is not changed here.** If the measured numbers confirm it, moving RansomLook's times becomes its own proposal for the owner's OK. The offset must be checked again when summer time starts (28 March).

**Acceptance check**: tests for each point, including that no name reaches the summary. Live: the next shadow summary shows the extra lines.

**Verified** 25 Dec: 7 new tests. Live shadow run 51758060791: RansomLook's newest time stamp was 29 minutes *ahead* of UTC, which confirms the clock. Victims, email / collector / collector with the clock moved: 22 Dec 110 / 108 / 113, 23 Dec 63 / 74 / 68, 24 Dec 47 / 48 / 48. The Gentlemen then match: 56 / 57 and 4 / 4. All 25 reposts on 22 Dec are "other source, more than 3 days earlier". Near matches: 0 on all three days, so no sign of double counting. Decision 1 doesn't merge "Vexy Ransomware", because the site has published both spellings: see A4.

## A4 · RansomLook's clock, and three gangs listed twice (2026-12-25)

| | |
|---|---|
| **Request** | Follows from A3's measurements |
| **Class** | Small change |
| **Status** | Proposed, waiting for the owner's OK |

**Decision**

1. **The clock.** RansomLook's times are moved back one hour before the day is decided, as the email task does. If its newest time stamp is still ahead of UTC after that, the run says so in its summary (publish mode: also in Slack, once), because the offset may change with summer time on 28 March.
2. **Three gangs the site lists twice** become one each, using the existing alias list, which also joins their history in Trends and Adversaries. Issues already published are not rewritten.

| Published as | Becomes |
|---|---|
| Vexy (7 issues), Vexy Ransomware (5), VEXY RANSOMWARE, vexy, VEXY (1 each) | Vexy |
| Azur Group (3), Azur (1) | Azur Group |
| Booba Team (1), Booba (1) | Booba Team |

"Booba Project" is **not** merged: nothing here shows it is the same gang.

3. **The shadow week** counts from the first day with the new clock, since it changes the counts.

**Acceptance check**: tests for the shift across midnight, a stamp still in the future, and each alias. Live: the collector's counts equal A3's "clock moved" counts; each gang appears once in Trends and Adversaries.

**Verified**: (after building)
