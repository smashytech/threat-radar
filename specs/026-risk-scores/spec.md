# Feature spec: Risk scores on every CVE (EPSS and CVSS)

| | |
|---|---|
| **Spec ID** | 026-risk-scores |
| **Status** | Approved 2026-12-11 ("go", 07:50). Built; AC-4 is the owner's live check |
| **Owner** | smashytech |
| **Builds on** | [001](../001-threat-radar/spec.md) (Exploited), [019](../019-cve-lookup/spec.md) and [022](../022-cve-description/spec.md) (CVE lookup and its button), [023](../023-watch-list/spec.md) (watch list) |
| **Created** | 2026-12-11, from "option 2 is really smart. Go with that" (07:45) and the owner's choices: the lookup gets scores through the existing button; the Exploited page gets chips on every row and a "Most likely exploited" sort |

---

## 1. Summary

Show two standard risk scores wherever the site shows a CVE:

- **EPSS** (Exploit Prediction Scoring System, by FIRST.org): the probability that a flaw will be
  exploited in the next 30 days, as a percentage, with its percentile ("higher than 98% of all CVEs").
- **CVSS** (Common Vulnerability Scoring System): how severe a flaw is, 0–10 and a word
  (low, medium, high, critical), from the CVE's official record.

## 2. Why

Today a CVE is either in CISA's catalog of exploited vulnerabilities or not. The scores add the
missing middle: "not in KEV yet, but EPSS 94% and CVSS 9.8: patch now", and they let a visitor sort
CISA's long list by what's most likely to be exploited next.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| Which CVEs get scores at deploy | Every CVE in CISA's catalog, on the watch list or mentioned in a stored Sitrep (about 2,000) | Every CVE the site lists; the lookup covers the rest (below) |
| EPSS: how | `scripts/build_scores.py` asks FIRST's API (`api.first.org/data/v1/epss`) at each deploy in batches of 100 (about 20 requests), and writes `site/data/scores.json` (derived, never committed) | FIRST's API is for "one CVE or a small batch"; this is a small batch, and EPSS changes daily |
| CVSS: how | From each CVE's official record (the CVE list on GitHub, as in 022/023): the newest CVSS version the vendor (CNA) gives, else the one CISA adds (its "ADP" container). Records rarely change, so CVSS is reused from the previous deploy's `scores.json`, read from the live site (no extra GitHub action needed), and only new CVEs are fetched; unscored ones are asked again after 3 days, scored ones after 90; the first run fetches all of them once | About 2,000 record reads once, then a handful per deploy |
| Failure | If FIRST or the CVE list can't be reached, the deploy carries on: the last scores stay, or none are shown. Never a guess | Same rule as the other sources |
| Untrusted data | Scores must be numbers in range (EPSS 0–1, CVSS 0–10), severities one of the four words, versions known; anything else is dropped | The data is from outside |
| Exploited page | Every row gets two small chips: **EPSS %** and **severity** (e.g. `EPSS 94%` `critical 9.8`). A new sort option, **"Most likely exploited"** (EPSS, highest first). The details show both scores in full, with percentile, CVSS version and who scored it | The owner's choice (chips + sort) |
| Watch list | Each entry shows the two chips; the Today box too | That's where "patch before it's exploited" needs them most |
| CVE lookup | For a listed CVE, the scores show at once (from `scores.json`). For any other CVE, the existing **"Get the description"** button (022) also fetches its EPSS from FIRST and reads CVSS from the record it already fetches; nothing leaves the browser before the click. The page's security policy adds `https://api.first.org` (lookup page only, like the CVE list in 022) | The owner's choice |
| Colours | Severity: critical and high in the alert colour, medium in the hot colour, low muted. EPSS: 10% or more in the alert colour (that's already in the top few percent), 1–10% hot, below 1% muted | Same colour meanings as the rest of the site, in light, dark and Terminal |
| Credit | "EPSS: FIRST.org (first.org/epss)" and "CVSS: from the CVE record" next to the scores, and on the Feeds/About text | FIRST asks for attribution |
| Not now | EPSS history graphs, scores in feeds or Slack | Keep it small |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Build tests: the CVE set; batches of at most 100; EPSS parsed and range-checked; CVSS picked in the right order (CNA newest version, else CISA ADP), range-checked; the cache reused and only new CVEs fetched; any outside failure keeps the deploy going with the last good or no scores |
| **AC-2** | Logic tests (browser side): chip text and colour bands; the "Most likely exploited" sort (no score last); the lookup's handling of FIRST's answer (score, not scored, error) |
| **AC-3** | Browser check: chips and sort on Exploited, full scores in the details, chips on the watch list and Today, lookup scores at once for a listed CVE and after the button for another; the lookup page's policy allows only FIRST and the CVE list as extras; no other page talks to anything new; light, dark and Terminal; 360 and 1280 px |
| **AC-4** | Live: scores appear on zelin.se after the deploy (the owner's check) |
