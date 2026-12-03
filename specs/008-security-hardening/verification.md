# Verification: Security hardening

Date: 2026-11-24

## Automated tests

| Suite | Result |
|---|---|
| Node (`npm test`, incl. https-only links) | 144 / 144 |
| Python (incl. new `test_deploy_gate.py` 14, `test_security_txt.py` 4, gate messages in `test_notify_slack.py`) | 168 / 168 |

## Acceptance criteria

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | ✅ | Unit and end-to-end tests (temporary git repo). **Live:** commit ab3bde6 titled `breachwire: deploy gate live test` added a file outside `site/data/breachwire/`; the gate printed `STOP: ab3bde6 … changes: specs/008-security-hardening/evidence/live-test.md` and the run failed with *Publish to GitHub Pages = skipped* (run 45382009222). **Real history:** run against the range before 18 Nov, the gate stops both Breach Wire commits that edited `scripts/add_breachwire.py` |
| **AC-2** | ✅ | Unchanged: the tests step still runs both gatekeepers' `--check` before every deploy |
| **AC-3** | ✅ | End-to-end test: rules loosened in one commit + data needing them in the next → stopped; `--accept-rule-change` → passes; a rule change the data didn't need → passes with `rules_changed` noted; a planted `json.py` next to the scripts is never imported |
| **AC-4** | ✅ | Live: deploy 1b5e594 printed "Code changed: …" and passed; data-only ranges produce no heads-up (tests). The Slack post itself waits for the `SLACK_WEBHOOK_URL` secret (spec 005 T13): the step reported "Nothing to send (no Slack secret)" |
| **AC-5** | ✅ | Live: the stopped run left the site on the previous deploy (`deployed` tag stayed at 1b5e594) and the "Tell Slack the deploy was stopped" job ran. Messages are built from commit titles and file names only; escaping tested with `<!channel>` |
| **AC-6** | ✅ | Live first run (3152f57): "First run: no earlier deploy to compare with", tag `deployed` set after the deploy |
| **FR-7b** | ✅ | Live: a manual run with *approve publisher commits* printed `APPROVED: ab3bde6 …`, deployed, and moved `deployed` to ab3bde6 |
| **AC-7** | ✅ | Owner created ruleset "protect main" (2026-11-24 21:28): active on the default branch, rules `deletion` + `non_fast_forward`, no bypass. Normal pushes and the deploy's `deployed` tag still work (verified by the push recording this) |
| **AC-8** | ✅ | `tests/ui.test.mjs`: https → link; http, `javascript:`, `data:`, `user:pass@` → plain text |
| **AC-9** | ✅ | `site/.well-known/security.txt` (Contact, Expires 2027-11-24, Canonical, Policy) and `SECURITY.md` exist; the deploy log lists `./.well-known/security.txt` in the Pages package. **Owner confirmed 2026-11-24 12:16:** https://zelin.se/.well-known/security.txt serves the full file (all four fields) |
| **AC-10** | ✅ | Wiki off and `fonts` branch deleted by the owner (checked via the API). Publisher instructions already contain the rule (plan §4) |

## Owner's checklist (2026-11-24)

| Step | Status | How checked |
|---|---|---|
| Protect `main` | ✅ | API: ruleset active, deletion + force-push blocked |
| Private vulnerability reporting | ✅ | API: `enabled: true` |
| Dependabot alerts | ✅ owner | Not visible through the builder's connection |
| Two-step login | ✅ owner | Account setting, not visible to the builder |
| Verify zelin.se | ✅ owner | Not visible through the builder's connection |
| Wiki off, `fonts` branch deleted | ✅ | API and `git ls-remote` |

## Bug found and fixed (2026-12-03)

- **What:** in GitHub, the old-rules check never checked any data. The workflow runs `deploy_gate.py` with `--repo .`; the gate runs the old gatekeeper from a temporary folder and passed it the data folder as a *relative* path, which from there pointed at nothing, so the old gatekeeper checked an empty folder and always passed. The unit tests passed full paths, so they never saw it.
- **Found by:** spec 016 changed the stored Breach Wire format and expected the gate to stop its deploy; it didn't. Running the old gatekeeper by hand on the new data refused it, as it should.
- **Impact:** a gatekeeper change that loosened the rules would not have been stopped by this check (lane rules, the publisher-commit check and the code-change heads-up were not affected). Every gatekeeper change since spec 008 was made in reviewed, tested build sessions; no data was let through that the rules at the time would refuse.
- **Fix:** `run()` turns the repository path into a full path first. New test `test_old_rules_check_the_real_data_when_run_like_github` runs the gate from inside a repository with `"."`, exactly as GitHub does; it failed before the fix and passes after.
