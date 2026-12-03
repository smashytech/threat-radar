# Plan: The curator

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Built 2026-12-03 ("go", 19:17); first real run Sunday 6 Dec 01:41 |

```
Sunday 01:41 ─► curator task (scheduled)
                 ├─ reads: Trends ranks, briefs, curated file, CISA/MITRE pages
                 ├─ gang briefs, gang CVEs/techniques ──► commit "curator: …" ──► push to main
                 │                                              │
                 │                         deploy gate: curator lane + check_curator.py
                 │                         + victim-name check (now incl. briefs) ──► deploy
                 └─ state-backed groups ──► pull request on curator/YYYY-MM-DD ──► owner merges
```

| Step | What |
|---|---|
| T01 | Tests, then the `curator:` lane in `deploy_gate.py` |
| T02 | Tests, then `scripts/check_curator.py` (compares with the last deployed version) and its step in the workflow |
| T03 | Tests, then brief and curated text in `check_victim_names.py` |
| T04 | The scheduled task's instructions (`docs/curator.md`, versioned) and the task itself |
| T05 | Dry run on a throwaway branch; verification; `specs/README.md` |
