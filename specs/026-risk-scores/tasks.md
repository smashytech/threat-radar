# Tasks: Risk scores on every CVE (EPSS and CVSS)

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Rule** | Tests before code. Done = tests pass. Build only after the owner's "go". |

- [ ] **T01** Tests, then `build_scores.py` (EPSS batches, CVSS from records with a cache) and its deploy step. **→ AC-1**
- [ ] **T02** Tests, then the browser logic (chips, bands, sort, lookup answer). **→ AC-2**
- [ ] **T03** Exploited chips, sort and details; watch list and Today chips; the lookup (listed CVEs at once, others via the button). **→ AC-3**
- [ ] **T04** Browser check, deploy. **→ AC-3**
- [ ] **T05** Live check; verification.md; specs/README.md. **→ AC-4**
