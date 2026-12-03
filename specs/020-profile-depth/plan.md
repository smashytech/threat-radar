# Plan: Profiles worth the click

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Approved 2026-12-03 ("go", 16:05). In progress |

```
stored Breach Wire issues ─► build_adversaries.py ─► adversaries.json
                               + daily (60 days)        │
                               + ranks (Trends' rule)   ▼
                                          profile: rank · share · daily chart
```

| Step | What |
|---|---|
| T01 | Tests, then `daily` and `ranks` in `build_adversaries.py` (ranking shared with, and checked against, `build_breach_stats.py`) |
| T02 | Tests, then `dailySlots`, `peak`, `dailySummary` and `rankLine` in `adversaries-logic.js` |
| T03 | Profile: new Activity box, daily chart (SVG), monthly chart removed |
| T04 | Browser check, deploy, `verification.md`, `specs/README.md` |
