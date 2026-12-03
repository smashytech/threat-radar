# Plan: A page per threat group

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | On hold (owner, 2026-12-03: "its pretty heavy so im not in the mood for that right now") |

```
 stored issues (clean lists, spec 016) + briefs (spec 015)
        └─► build_breach_stats.py ─► breachwire-gangs.json (deploy)
                                         │
   /breaches/group/?g=key  ◄─────────────┤   brief · facts · chart · countries · sectors · issues
   /breaches/group/        ◄─────────────┘   all groups, busiest first
   Trends + ledger names ─► links
```

| Step | What |
|---|---|
| T01 | Tests, then `breachwire-gangs.json` in `build_breach_stats.py`; `.gitignore` |
| T02 | Tests, then `gang-logic.js` and the page (`site/breaches/group/`), added to the shared header/footer list |
| T03 | Links from Trends, the ledger and the Breaches page |
| T04 | Browser check; deploy; verification; specs index |
