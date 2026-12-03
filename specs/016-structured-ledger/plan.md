# Plan: A structured threat actor ledger

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Draft v1, waiting for "go" |

```
 publisher input (unchanged)  ──► name guard (full input, notes included)
                                     │
                                     ▼
                         clean: countries → list (must match the issue's regions)
                                sectors   → fixed 17 (+ Other)
                                note      → dropped
                                     │
                                     ▼
                  stored issue {name, hits, countries[], sectors[]}
                                     │
               ledger card: brief · facts · chips        Trends, feeds: unchanged
```

| Step | What |
|---|---|
| T01 | Tests, then the gatekeeper's new stored format and cleaning |
| T02 | Rebuild the 57 issues; prove totals, statistics and feeds are unchanged |
| T03 | Tests, then the new ledger cards; remove the ledger (i) |
| T04 | Browser check; push; owner runs "accept rule change"; verification; specs index |
