# Feature spec: The curator (keeping Adversaries up to date)

| | |
|---|---|
| **Spec ID** | 021-curator |
| **Status** | Built 2026-12-03 ("go", 19:17); first real run Sunday 6 Dec 01:41 |
| **Owner** | smashytech |
| **Builds on** | [015](../015-group-briefs/spec.md) (briefs), [018](../018-adversaries/spec.md) (curated facts), [008](../008-security-hardening/spec.md) (deploy gate, lanes), [011](../011-victim-name-check/spec.md) (independent name check) |
| **Created** | 2026-12-03, from "my goal is to make this site so autonomous as possible" (19:12) and the owner's choice of level 2, "mixed" (19:13) |

---

## 1. Summary

A weekly scheduled task, the **curator**, keeps the hand-made parts of Adversaries up to date:
gang briefs, gangs' CVEs and techniques, and the state-backed groups. Following the owner's
choice (level 2):

| Part | What the curator does |
|---|---|
| **Gang briefs** | Writes and publishes them itself |
| **Gangs' CVEs and techniques** | Adds and updates them itself, only from CISA or MITRE ATT&CK |
| **State-backed groups** | Drafts them as a pull request; the owner merges it (or not) |

## 2. Why

Briefs go stale as new gangs climb the rankings, and CISA updates its advisories (Akira's
was updated in November 2025). The owner wants the site as autonomous as possible, while a
claim that a country is behind a group keeps a human check.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| Schedule | **Sundays 01:41** (Stockholm). Owner (19:17): "sunday at 02:00, or when a new token-window opens so we always start fresh". A scheduled task can't follow a usage-limit reset, so a quiet night slot stands in for it; 01:41 rather than 02:00 because on-the-hour runs queue | A fresh start each week, nothing else running |
| Which gangs get a brief | Gangs in Trends' top 15 this month or last month without a brief; at most **5 per week**, busiest first | The gangs people actually see |
| Brief rules | As spec 015: ≤160 characters, plain text, no addresses, in the curator's own words from at least two public sources (never copied: Ransomware.live's terms forbid republishing its descriptions); the sources are recorded in the commit message | Same standard as the 23 approved briefs |
| Gangs' CVEs and techniques | Added or updated only from a CISA advisory or MITRE ATT&CK page that names the gang; every CVE must be in CISA's catalog; source links must be on `cisa.gov`, `ic3.gov` or `attack.mitre.org`. At most **3 gangs per week** | Only sources the owner already trusts |
| What the curator never does on its own | Delete or shorten an approved entry; change a brief the owner approved; add, change or remove a **state-backed** group (those always go to a pull request) | Removal and attribution stay human decisions |
| State-backed groups | When a new joint government advisory names a group, or an existing one is updated, the curator opens a pull request on a `curator/…` branch, with the advisory quoted, and sends a push notification with the link | One tap to approve in the GitHub app |
| Commit lane | The curator's commits start with **`curator:`** and may only change `content/group-briefs.json` and `content/adversaries.json`. The deploy gate (spec 008) gets a new lane for it: anything else stops the deploy | Same fence as the publishers |
| Checks in the deploy | A curator commit must also pass a new check: no state-backed entry changed, nothing removed, auto sources only on the three allowed sites, at most 5 new briefs and 3 gang updates. The existing guards (CVE in CISA's catalog, lengths, https, no markup) still apply | Enforced by code, not only by the task's instructions |
| Victim names | Brief and curated text is added to the independent victim-name check (spec 011): a name found there stops the deploy | The standing rule covers every new text |
| Weekly summary | A push notification only when something changed or a pull request is waiting: what was added, for which gangs, with sources. A quiet week sends nothing | No noise |
| Undo | Each run is one commit; reverting it undoes the week. The summary names the commit | Easy rollback |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Deploy-gate tests: a `curator:` commit changing only the two content files passes; touching anything else stops the deploy; other commits may not start with `curator:` |
| **AC-2** | Check tests (`scripts/check_curator.py`): passes for new briefs and new or extended gang entries within the limits; refuses a changed or removed state-backed entry, a removed or shortened approved entry, a changed approved brief, a source outside the three sites, more than 5 briefs or 3 gang updates, with a message naming the group and rule |
| **AC-3** | Name check: a victim name placed in a brief or curated text is found and stops the deploy (test with a fixture) |
| **AC-4** | The scheduled task exists with its instructions; a manual dry run on a throwaway branch writes valid drafts, passes all checks and opens no pull request when there is nothing state-backed to propose; it never pushes outside its lane |
| **AC-5** | After the first real run: the summary matches the commit; the new briefs show on Adversaries; `specs/README.md` updated |
