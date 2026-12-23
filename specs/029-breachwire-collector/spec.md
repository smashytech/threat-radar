# Feature spec: Breach Wire without the email hop

| | |
|---|---|
| **Spec ID** | 029-breachwire-collector |
| **Status** | Approved 2026-12-22 ("go", 07:58). Token added by the owner. Built T01–T09; in **shadow mode** from 22 Dec (T10: the shadow week) |
| **Owner** | smashytech |
| **Builds on** | [003](../003-breach-wire-section/spec.md) (Breach Wire, the gatekeeper), [008](../008-security-hardening/spec.md) (deploy gate lanes), [010](../010-breach-statistics/spec.md) (fixed sectors, one name per gang), [011](../011-victim-name-check/spec.md) (independent victim-name check) |
| **Created** | 2026-12-17, from "lets revisit the remodel of the feeds, to skip mail and that flow" (the data-first idea discussed in November and parked) |
| **Part of** | The data-first remodel: **029 Breach Wire** → 030 Sitrep (the bulletin task publishes its own JSON) → 031 Nordic press releases. Each gets its own spec and "go" |

---

## 1. Summary

Today the site's Breach Wire numbers travel a long way: an AI task reads two leak-site
aggregators, writes an email with victim names, and a second AI task reads that email
back from Gmail, recounts it, strips the names and commits the statistics.

This spec replaces that path for the **site** with a small script that runs inside the
site's own GitHub workflow. It fetches the previous UTC day's postings from
Ransomware.live and RansomLook, counts them by fixed rules, and hands only the numbers
to the existing gatekeeper. Victim names exist only in the script's memory for the
length of the run.

**The private email is not touched.** It keeps coming from the existing task, names
and all. It simply stops being the site's source.

```mermaid
flowchart LR
  subgraph today["Today"]
    A1["Ransomware task (AI)"] --> E1["Email with names"] --> P1["Publisher task (AI)<br/>reads Gmail"] --> G1["Gatekeeper"]
  end
  subgraph after["After 029"]
    S["Ransomware.live + RansomLook"] --> C["Collector script<br/>in the workflow"] --> G2["Gatekeeper"] --> R["Repo, site, feed, Slack"]
    A2["Ransomware task (AI)"] --> E2["Email with names<br/>(unchanged, private)"]
  end
  style E1 fill:#FAECE7,stroke:#993C1D,color:#712B13
  style P1 fill:#FAECE7,stroke:#993C1D,color:#712B13
  style C fill:#E1F5EE,stroke:#0F6E56,color:#085041
  style E2 fill:#EFEFEF,stroke:#5E5E5E,color:#444444
```

## 2. Why

| Problem today | After |
|---|---|
| Two AI steps and a mailbox between the source and the site. Any of them can fail quietly (a resend, a split email, a changed subject, a Gmail hiccup) | One script, one log, same input gives the same output |
| The numbers are an AI's recount of an AI's email: not reproducible, and the 5 Nov issue needed four parts and a correction stitched together | Every number follows a written rule (§5) that a test checks |
| The publisher task needs read access to the owner's Gmail | No mailbox access at all for the site |
| Victim names pass through two AI sessions on the way to a stats-only page | Names never leave the runner's memory; nothing with a name is written, logged or uploaded |
| The site waits for the 08:45 publisher | Published by the 06:17 UTC run, before the bulletin goes out |

## 3. Decisions (owner, 2026-12-17)

| Question | Decision |
|---|---|
| The private Breach Wire email | **Unchanged.** The ransomware task keeps emailing; the site stops depending on it |
| Order of the remodel | **Breach Wire first**, then the Sitrep (030), then Nordic press releases (031) |
| Sitrep (for 030) | The bulletin task will write the Sitrep JSON, publish it itself, and email the version made from it |

Settled in this spec (say so if any should change):

| Question | Decision | Why |
|---|---|---|
| Where it runs | A step in the existing `refresh-and-deploy` workflow, in the 06:17 UTC run (catch-up in every run) | The workflow already fetches from Ransomware.live (011), already pushes data commits, and has no new permissions to grant |
| Who commits | `github-actions[bot]`, title `breachwire: YYYY-MM-DD (collector)`, like the KEV `data:` commits | Same lane (`site/data/breachwire/` only), so the deploy gate needs no change |
| The issue format | **Kept**, so the Breaches page, Trends, feed, Slack, adversaries and the 011 check all work unchanged. One change: `quality.claimOnly` may be `null` ("not recorded"), as `newGroups` already may (012) | The sources don't reliably say whether proof was posted; a guessed number is worse than "not recorded" |
| Ransomware.live access | The free **API PRO** endpoint with a personal token, stored as the GitHub secret `RANSOMWARE_LIVE_TOKEN`. The 011 check moves to it too | Their terms (updated 14 Dec 2026) call the old keyless API "compatibility only"; PRO is free and allows 3,000 calls a day. We need about 5 |
| RansomLook | Second source, keyless, for cross-checking (single-sourced, disagreements). If its API can't be confirmed in T01, v1 runs on Ransomware.live alone and the cross-check fields say "not recorded" | It is a cross-check, not the backbone |
| Numbers vs the email | They **will differ** a little from the private email. The site's numbers are the reference from the switch date; issues before it stay as they are | Two different counters; the script's is the one we can test and explain |
| Rollout | **7 days in shadow** (counts compared, nothing published), then the switch | See §6 |
| Victims only RansomLook lists (it gives no country or sector) | **"Country not disclosed" and "Not disclosed"** (owner, 22 Dec, option A). Not guessed from the post text | Honest; nothing guessed. RansomLook's per-post details may be checked for a country or sector later |

## 4. User stories

**P1: Hands-off, earlier.** As the owner, the day's Breach Wire appears on the site from
the 06:17 UTC run with no email in the loop, and a missed day is caught up within 3 days.

**P1: No names, still.** As the owner, I can be sure no victim name reaches the repository,
the site, the Actions logs (the repo is public), artifacts, caches, feeds or Slack.

**P2: Numbers I can explain.** As a visitor, each number on the Breaches page follows a
rule written in this spec, and the page says how the issue was counted.

**P2: A safe switch.** As the owner, I see a week of side-by-side counts before the
collector takes over, and I decide when the old publisher task stops.

## 5. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | The collector builds the issue for the previous UTC day (`window`), dated the run's day (`date`), numbered one after the latest stored issue. It runs in every workflow run and fills any of the last 7 days that has no issue, from 06:00 UTC the day after ([A2](amendments.md)). A day that already has an issue is **never** overwritten. |
| FR-2 | **Victim names and domains are never written** to disk, git, the run log, the step summary, artifacts, caches, outputs or Slack. Error messages are fixed wording plus counts and field paths, never source text (the 011 pattern). |
| FR-3 | The names held in memory are passed straight to the gatekeeper's name guard (`add_breachwire.py`), which refuses the issue if any of them appears in it. The independent 011 check still runs before deploy. |
| FR-4 | Group names are only published if they are on the sources' own group list (after the 010 aliases), 1–60 characters, with no digits-only, URL or domain shape. Anything else counts toward the totals as "Unlisted group" and is reported by count. |
| FR-5 | **Counting rules.** Records from both sources are merged by (group, normalised victim name or domain). `merged` = records after merging. `masked` = names that are mostly asterisks or otherwise redacted, or titles made only of placeholder words ([A1](amendments.md)). `nonVictims` = placeholder or announcement posts (the 011 `placeholder` rule). `reposts` = same group and victim already posted in the previous 30 days; another gang's later posting is a new victim (table in [A2](amendments.md)). `victims` = merged − masked − reposts − nonVictims. |
| FR-6 | **Classification.** Country: the source's ISO code mapped by a fixed table to name, flag and region; none or unknown → Unattributed. Sector: the source's sector label through the existing 010 `map_sector`; none → Not disclosed. |
| FR-7 | **Quality.** `singleSourced` = victims seen on only one source. `sourcesDisagree` = victims on both whose group or country differ. `newGroups` = groups never seen in any stored Breach Wire issue. `claimOnly` = `null`. `lateToPress` = postings for the two days before the window that were not counted in their own issue (difference of per-day counts, no names stored). |
| FR-8 | **Health.** One `sources` row per source with ok/records. `lowCoverage` is true when a source failed, or the day's records are under a quarter of the 30-day daily average. Without Ransomware.live no issue is written; without RansomLook the day waits 24 hours, then publishes as low coverage ([A2](amendments.md)). |
| FR-9 | **Shadow mode** (switch `BREACHWIRE_COLLECTOR=shadow`, the default until the switch): the collector builds the issue in the runner's temp folder, runs the gatekeeper on it, and writes only a comparison of counts (victims, groups, countries, Sweden, top 5 sectors) against the stored issue for the same window to the step summary. Nothing is committed. |
| FR-10 | **Publish mode** (`BREACHWIRE_COLLECTOR=publish`, set at the switch): the issue is committed with `breachwire:` and deployed in the same run. |
| FR-11 | The Breaches page's data-quality box says "Counted automatically from Ransomware.live and RansomLook" for collector issues, and "Claim only: not recorded" when it is null. Issues before the switch show as today. |
| FR-12 | The collector only contacts the two sources, with timeouts, a fixed user agent, at most 10 calls a run, and stays within their published limits. |

## 6. Rollout

| Step | What happens | Who |
|---|---|---|
| 1 | Owner creates a free Ransomware.live API PRO token at my.ransomware.live and adds it as the repo secret `RANSOMWARE_LIVE_TOKEN` | Owner (account and secret are yours to create) |
| 2 | Collector merged in **shadow** mode. The old publisher keeps publishing | Me, after "go" |
| 3 | 7 days of comparisons in the run summaries; I summarise them for you | Me |
| 4 | Switch: you say "switch", I set `publish`; you pause "Breach Wire → Threat Radar publisher" (or OK me pausing it) | Both |
| 5 | Docs: 003 FR-6/FR-10 and 011 notes updated, README pipeline section, specs/README | Me |

Rollback at any time: set the switch back to `shadow` and resume the old task. Nothing else changes.

## 7. Non-functional requirements

- Specs 003, 008 and 011 hold: text-only rendering, strict CSP, deploy gate lanes, $0.
- Python standard library only (no new dependencies), like the other scripts.
- The collector job keeps the workflow's existing permissions; the token is visible only to the collector and 011 steps.
- A collector failure never blocks the KEV refresh or the deploy of the rest of the site.

## 8. Out of scope

- Changing the private email or the ransomware task.
- The Sitrep (030) and Nordic press releases (031).
- New fields or new views on the Breaches page beyond FR-11.
- Backfilling or recounting issues before the switch.

## 9. Risks and open points

| Risk | Handling |
|---|---|
| **Ransomware.live's terms count "statistics" as their Data** and forbid re-serving it "as if via an API, … your own API or feed". The Breach Wire Atom feed (005) carries per-day counts. This is not new with 029 (today's pipeline publishes the same counts), but 029 makes the dependency direct | Recommended: the owner writes to ransomware.live/contact to confirm that daily aggregate counts on a personal, ad-free site and its feed are fine. Before the switch (step 4), not blocking the shadow week |
| RansomLook's data terms weren't found (its code is AGPL-3.0) | Already credited in the footer; counts only; noted in README |
| A source changes its format | Strict parsing; a changed format = that source "failed" (FR-8), never a guess |
| A crafted leak-site post tries to smuggle a name in as a group name | FR-4 (published group names must be on the sources' group list) plus FR-3 plus 011 |
| Shadow counts differ a lot from the email | That's what the shadow week is for; rules are tuned by amendment before the switch |

## 10. Acceptance criteria

- [ ] **AC-1** In shadow mode, a run writes a count comparison to the step summary and commits nothing (live run).
- [ ] **AC-2** In publish mode, the day's issue is committed as `breachwire:` by the 06:17 UTC run and shown on `/breaches/` with no email involved (live run after the switch).
- [ ] **AC-3** No victim name or domain in the repository, the run log, the step summary or any artifact: tests with planted names; a live check of the first published issues against the source list (011 report "pass").
- [ ] **AC-4** The counting and classification rules (FR-5 to FR-8, and amendment A1) give the expected numbers on fixture data, and the gatekeeper accepts the result (tests).
- [ ] **AC-5** A group name not on the sources' list, a URL or domain in any field, or a source in a changed format is never published (tests).
- [ ] **AC-6** An existing issue is never overwritten; missed days within 3 days are filled (tests).
- [ ] **AC-7** Both sources down: no issue, a clear run message, the rest of the site deploys (test + live log).
- [ ] **AC-8** The Breaches page shows the FR-11 line and handles `claimOnly: null` (browser check).
- [x] **AC-9** The 011 check runs on the PRO endpoint with the token and still reports pass/held/found correctly (tests + live run). Live 22 Dec: "pass (1 issue(s) to check)" on the 2026-12-22 issue, run 51003854297.
- [ ] **AC-10** The private email task is unchanged.
