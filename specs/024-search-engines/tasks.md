# Tasks: Findable in Google (basics)

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · **Plan** | [plan.md](./plan.md) |
| **Rule** | Tests before code. Done = tests pass. Build only after the owner's "go". |

- [ ] **T00** The owner adds a Domain property `zelin.se` in Search Console and puts Google's TXT record at the domain registrar (can be done any time; DNS may take a while to update). **→ AC-5**
- [ ] **T01** Tests, then `build_sitemap.py` and its deploy step. **→ AC-1**
- [ ] **T02** Tests, then `robots.txt`, canonical tags, the home page's structured data. **→ AC-2**
- [ ] **T03** Tests, then the script-set canonical on the three issue/profile pages; browser check. **→ AC-3**
- [ ] **T04** Deploy; check the live files and the Rich Results Test. **→ AC-4**
- [ ] **T05** The owner submits the sitemap; verification.md; specs/README.md. **→ AC-5**
