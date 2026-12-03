# Verification: A structured threat actor ledger

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · [plan.md](./plan.md) (with the undo steps) · [tasks.md](./tasks.md) |
| **Date** | 2026-12-03 |
| **Result** | AC-1 to AC-3 met. AC-4 did not happen as written, because it uncovered a bug in the deploy gate, now fixed (below) |

| AC | How it was checked | Result |
|---|---|---|
| **AC-1** | `test_add_breachwire.py`: only `name`, `hits`, `countries[]`, `sectors[]` are stored; a victim name or a link in a note is still refused; country cleaning (lists, parentheses, US/UK/USA, two-letter codes in capitals only, a code matching either spelling, free text never survives); sector mapping (parentheses dropped, duplicates removed, unknown → Other); stored lists re-checked strictly (`--check` refuses free text slipped into them) | ✅ |
| **AC-2** | All 57 stored issues rebuilt from the originals: no `profile` left; `breachwire-stats.json`, `breachwire-groups.json`, the Breach Wire feed and `index.json` are **byte-identical** to before. Cleaning: of 772 gang rows, 147 have no countries; all but one of those had none in the text ("not disclosed", "—"), and the one names countries that aren't in that day's issue. The deploy's independent name check passed all 57 rebuilt issues | ✅ |
| **AC-3** | [`browser-check.cjs`](./browser-check.cjs) 8/8: the issue shows before the gang file; no notes, no "No notes" text, no (i) on the ledger; brief where there is one (7 of 18 today) and a facts line for every gang; chips match the stored lists, empty lists say "Not disclosed"; "+3 more" expands to 9; chip contrast 5.35:1 light, 6.36:1 dark; no sideways scroll at 390 px. Earlier checks: 010 19/19, 015 10/10, crawl clean. [Desktop](evidence/card-desktop.png) · [phone, dark](evidence/card-phone-dark.png) | ✅ |
| **AC-4** | Expected the deploy gate to stop the first deploy until the owner ran "accept rule change". It **passed instead**. Cause: a bug in the gate's old-rules check (spec 008), which checked an empty folder in GitHub. Fixed and tested the same day; see [spec 008 verification](../008-security-hardening/verification.md#bug-found-and-fixed-2026-12-03). The owner's "go" was given before building, so no unapproved change went live | ⚠ changed |

## Changes during build

1. **Two-letter country codes** (e.g. "DE, FR, MX") are understood, but only in capitals and only if that issue lists the country. Without this, 27 gang rows lost real countries.
2. **The gatekeeper accepts two shapes:** the publisher's input (note and free text, checked then cleaned) and its own stored shape (lists only, each value checked against the fixed lists). Needed for `--check` and `--rebuild`.
3. The independent name check's tests now plant their test name in a field that is still stored (a run-health source name), since notes are no longer stored.
4. A restore **tag** could not be pushed from this session (the connection refuses tag pushes); the plan names commit `99e82e3` as the restore point instead.
5. Not related to this spec: spec 007's Today check failed its AC-1 here. The first explanation in this file (no new CISA entries this week) was wrong. The real cause: the check compared a stale local `kev-recent.json` (built 25 November) with today's catalog; the live site builds that file on every deploy and was correct. Fixed the same day: the check now rebuilds the file before comparing (15/15, also with deliberately stale data).
