# Verification: The curator

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · [plan.md](./plan.md) · [tasks.md](./tasks.md) |
| **Date** | 2026-12-03 (AC-1 to AC-4); 2026-12-07 (AC-5, first real run) |

| AC | How it was checked | Result |
|---|---|---|
| **AC-1** | `scripts/test_deploy_gate.py`: a `curator:` commit with only the two content files passes; one touching a script or escaping with `..` is a lane violation; the content files no longer count as code (no weekly heads-up) | ✅ |
| **AC-2** | `scripts/test_check_curator.py` (13 tests): new briefs (≤5), extended and new gang entries (≤3), a new ATT&CK ID pass; a changed, removed or added state-backed group, a gang turned "state", removed or replaced CVEs/techniques/sources, a changed ATT&CK ID, a removed entry, a changed or removed approved brief, a source on another site or a look-alike domain (`cisa.gov.evil.example`), 6 briefs, 4 gang updates and a too-long brief are refused, each naming the group and rule. End to end in a throwaway git repo: owner commits aren't checked, curator commits are, each against its parent. Runs in the deploy (`Check the curator's commits`) | ✅ |
| **AC-3** | `scripts/test_check_victim_names.py` (class `ContentCheck`): a victim name in a brief or an alias is found, reported by field and line, never by name; links and gang words are skipped; the source being down holds the text back; months across a year end. **First real run in GitHub (commit 9b27986): pass, 1,767 names checked against the current briefs and curated text**; `content-checked` tag set | ✅ |
| **AC-4** | Scheduled task "Curator → Threat Radar (weekly)" created (Sundays 01:41 Stockholm, automatic approval, push notifications); its prompt points to `docs/curator.md` and repeats the hard rules. Dry run on a throwaway local branch (never pushed): `curator_candidates.py` listed Inception, Kotik, Netrunner, Lamashtu, HYFLOCK; an Inception brief (133 characters, two sources) built cleanly and the curator check said OK; a deliberate curator edit to APT29 was refused | ✅ |
| **AC-5** | First real run, Sunday 6 Dec 2026 01:54 (commit 13d0beb, `curator: week 49 — briefs: Inception, Lamashtu; facts: Qilin`): changed only the two content files; 2 new briefs (it skipped the other 3 candidates rather than write from thin sources), each with two sources in the commit body; Qilin gained aliases, ATT&CK G1050 and 3 techniques, sourced only from attack.mitre.org; no state-backed change, no pull request. Its deploy passed the lane, `check_curator.py` and the name check (2,005 names checked, no match) | ✅ |

**Changes during the build**

1. *A candidate list in code* (`scripts/curator_candidates.py`, tested): which gangs need a brief is worked out by code from Trends' top 15, not left to the task's judgement.
2. *The name check pauses a minute* before its first call: the source allows about one call a minute and the Breach Wire check runs just before it.
3. *Connectors:* the scheduled task was created with this chat's connectors attached (Gmail, Drive, Calendar and others), which it doesn't need. They can't be removed from here; the owner was asked to remove them in the task's settings (least privilege: the curator reads untrusted web pages).
