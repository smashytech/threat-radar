# Amendments: Cyber Sitrep (spec 002)

Small changes to the areas spec 002 owns: the Sitrep page and the `add_sitrep.py` gatekeeper.
Format: request, decision, acceptance check, verification.

## A1 · Quiet days: at least 4 items, not 6 (2026-11-30)

- **Request:** the 2026-11-30 Sitrep was refused ("items must have 6-10 entries (got 4)") although the email itself had only 4 verified incidents on a quiet day. Owner: "can we update the .py to at least 4? this is not good", then "go".
- **Decision:** `add_sitrep.py` accepts **4–10** items (was 6–10). Emerging stays 0–3. The minimum still catches a badly truncated copy; the email decides how many items there are, and the publisher never pads.
- **Check:** a test publishes an issue with 4 items (accepted) and one with 3 (refused).
- **Verified:** 2026-11-30. `test_add_sitrep.py` (`test_quiet_day_with_four_items_is_accepted`, `test_too_few_items` now with 3) and the full suite (230 tests) pass; the 2026-11-30 issue was then published with 4 items.
