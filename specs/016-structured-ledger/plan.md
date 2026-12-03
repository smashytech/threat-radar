# Plan: A structured threat actor ledger

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Approved 2026-12-03 ("lets try this, but lets be able to revert if needed", 12:16). Done, see [verification.md](./verification.md) |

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

## How to undo it (owner asked for a way back)

Commit **`99e82e3`** ("spec 016: … (draft)") is the last commit before any spec 016 change. To go back:

1. `git revert --no-edit 99e82e3..<last spec 016 commit>` (or ask Claude to "revert spec 016"), then push. That restores the old gatekeeper, the old stored format **with the notes**, and the old ledger cards, because the rebuilt data files are part of the reverted commits.
2. The deploy gate stops that deploy too (the stored format changes back): run the workflow once with "accept rule change".
3. Issues published *after* spec 016 went live never had their notes stored, so there is nothing to restore for them; their cards would show "No notes on this gang today.".
