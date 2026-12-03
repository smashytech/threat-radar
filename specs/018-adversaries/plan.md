# Plan: Adversaries

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Done 2026-12-03: step 1 ("go" 15:27, entries approved 15:38), step 2 ("go" 15:46, entries approved 15:53) |

```
 stored Breach Wire issues ─┐
 content/group-briefs.json ─┼─► build_adversaries.py (deploy) ─► adversaries.json
 content/adversaries.json ──┤      (guards: CVEs in KEV, IDs,     │
   (curated, owner-approved)│       https links, lengths)         │
 kev.json ──────────────────┘                                     │
 sitrep issues ─► matched in the page ◄──────────────────────────┤
                                                                  ▼
            /adversaries/  overview (cards + Other groups)   /adversaries/group/?g=key  profile
                     ▲                                                   ▲
   menu "Breaches ▾" ┘            Trends + Breach Wire gang names ───────┘
```

| Step | What |
|---|---|
| T01 | Tests, then `scripts/build_adversaries.py` → `site/data/adversaries.json` (gitignored), run in the deploy workflow |
| T02 | Tests, then the curated-file guards; draft `content/adversaries.json` entries (only with solid sources) for the owner to approve |
| T03 | Tests, then `site/adversaries-logic.js` (sort, filters, Rising, your stack, Sitrep matching) |
| T04 | The two pages (`site/adversaries/`, `site/adversaries/group/`), added to `site_chrome.py`; "Breaches ▾" menu and the phone-menu sizes |
| T05 | Links from Trends and Breach Wire |
| T06 | Browser check, deploy, `verification.md`, `specs/README.md` (step 1 done) |
| T07 | Step 2 (own "go"): state-backed entries, filter, AC-6 |

**Undo:** each step is its own commits; the deploy can be rolled back by reverting them. The site
keeps working without `adversaries.json` (the pages say the data couldn't load).
