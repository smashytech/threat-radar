# Tasks: Watch list of critical flaws not yet exploited

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · **Plan** | [plan.md](./plan.md) |
| **Rule** | Tests before code. Done = tests pass. Build only after the owner's "go". |

- [ ] **T00** The owner adds the marker rule to the bulletin's instructions (edit 5). **→ AC-5**
- [ ] **T01** Tests, then `build_watchlist.py` (marker, one entry per CVE, KEV split, CVE-record vendor) and its deploy step. **→ AC-1**
- [ ] **T02** Tests, then the Slack watch-list message. **→ AC-4**
- [ ] **T03** Tests, then `watch-logic.js`; the `/watch/` page and menu link; the Today box; the lookup answer and Exploited note. **→ AC-2**
- [ ] **T04** Browser check (desktop, phone, light, dark), deploy. **→ AC-3**
- [ ] **T05** Live check after the first marked Sitrep; verification.md; specs/README.md. **→ AC-5**
