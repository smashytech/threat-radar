# Verification: Share with your team

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Date** | 2026-12-17 |

| AC | Result | Evidence |
|---|---|---|
| **AC-1** | Pass | `tests/share.test.mjs`, 6 tests: a KEV entry with scores; ransomware only when "Known"; partial and missing scores; a watch-list CVE (title without the marker, no fix-by); a CVE outside KEV (also one that left the watch list); a Sitrep item with flag and marker turned into words, and one without a date; the issue with 3, 1 and no actions. No "undefined", no empty lines, links always `https://zelin.se/…`. All 279 JS tests pass |
| **AC-2** | Pass | `browser-check.py`, 108 checks at 1280 px (dark, light) and 360 px (Terminal, light): in the Exploited dialog, the CVE lookup (in KEV and not), a Sitrep card and the whole issue, the button copies exactly the summary and shows "Copied ✓"; on a touch screen the share sheet gets the summary and a title; with the clipboard blocked the box appears with the text selected and closes; `?d=…#item-3` scrolls to card 3 and marks it; no sideways scroll; no errors |
| **AC-3** | Pass | No new outside requests (security policy unchanged; share sheet and clipboard are the browser's own). Python tests OK. 027 (141), 026 (87), 025 (113), H9 (100) and 023 (66) checks pass. 023 needed `scores.json` added to its deploy-only list: it had failed since spec 026, without this change |
| **AC-4** | Owner | Live: e.g. share a CVE to Teams from a phone |
