# Tasks: Breach Wire without the email hop

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Rule** | Tests before code. Build only after the owner's "go". |

- [x] **T00** Owner: create the Ransomware.live API PRO token; add the secret `RANSOMWARE_LIVE_TOKEN`. **→ prerequisite**
- [x] **T01** Probe run in Actions: field names and types only, for both sources. Confirm the fields in plan §5. **→ plan §5** Done 22 Dec: key valid; Ransomware.live month listing has `discovered`, `country` (ISO, 90%), `activity` (their 14-sector list), `group`, `website`; RansomLook `/last/N` has `post_title`, `group_name`, `discovered`, `private` (no country or sector). Probe removed afterwards
- [x] **T02** Tests: fixtures with planted names; FR-5 to FR-8 rules; no names in any output. **→ AC-3, AC-4**
- [x] **T03** `countries.py` table and its test (every region valid, flags well-formed). **→ AC-4**
- [x] **T04** `collect_breachwire.py`: fetch, strict parse, merge, count, classify. **→ AC-4, AC-5**
- [x] **T05** Gatekeeper: `claimOnly` null, `publish_issue` entry point, `method` field; tests. **→ AC-4, AC-6**
- [x] **T06** Never-overwrite and 3-day catch-up; both-sources-down path. **→ AC-6, AC-7**
- [x] **T07** 011 check on API PRO with the token; tests. **→ AC-9**
- [x] **T08** Workflow step in shadow mode; deploy. **→ AC-1**
- [x] **T09** Breaches page: method line, "not recorded"; browser check. **→ AC-8**
- [ ] **T10** Shadow week: summarise 7 days of comparisons for the owner; tune rules by amendment if needed. **→ AC-1**
- [ ] **T11** Switch (owner's "switch"): `publish`; old publisher task paused by or with the owner. **→ AC-2, AC-10**
- [ ] **T12** Live checks of the first published issues; verification.md; 003/011 notes, README, specs/README. **→ AC-2, AC-3**
