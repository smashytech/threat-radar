# Feature spec: A structured threat actor ledger

| | |
|---|---|
| **Spec ID** | 016-structured-ledger |
| **Status** | Approved 2026-12-03 (owner: "lets try this, but lets be able to revert if needed"). Done, see [verification.md](./verification.md) |
| **Owner** | smashytech |
| **Changes** | [003](../003-breach-wire-section/spec.md) (what the gatekeeper stores per gang; the ledger cards), [003 A2](../003-breach-wire-section/amendments.md) (the ledger (i) is removed) |
| **Created** | 2026-12-03 |

---

## 1. Summary

The Threat actor ledger stops showing the newsletter's daily notes about each gang.
Each card is built only from data we control: the written brief (spec 015), a
facts line, and the gang's countries and sectors as clean lists. The gatekeeper
no longer **stores** the notes at all, so they also leave the public data files.

## 2. Why

- Most daily notes are newsletter bookkeeping ("five ingested 07:40 UTC, one a repost from №42"), not reader information; others repeat the brief.
- Countries and sectors are free text in a different style on every card, and the sectors don't use the 17 fixed names that Trends uses.
- Free text from the emails is the only place a victim name could still slip through, and it is where word-for-word copies of Ransomware.live's gang descriptions live (licence review, 26 Nov). Hiding the notes on the page wouldn't remove them from the public data files; not storing them does.

## 3. Decisions (proposals; the owner confirms or changes them before "go")

| Question | Proposal |
|---|---|
| What the gatekeeper stores per gang | `name`, `hits`, `countries` (a list), `sectors` (a list). The note (`profile`) is **not stored**. The publisher keeps sending it; the name guard still checks it first, then it is dropped |
| Countries | Taken from the gang's countries text, kept only if they match a country in that issue's own regions list (plus common short forms: US, USA, UK). Anything else ("1 unattributed", "postings span 19 countries") is dropped. Nothing left → "Not disclosed" |
| Sectors | Each label mapped onto the 17 fixed sectors with Trends' rules; duplicates removed; unknown labels → "Other" |
| The stored issues | All 57 rebuilt the same way, so the old notes leave the live data files (git history keeps them, as with the earlier history decision) |
| The card | Name · postings badge; the written brief if any; a facts line ("In Breach Wire since 1 Oct 2026 · active on 21 days in November"); Countries and Sectors as chips, up to 6 each, then "+N more" that expands on tap |
| The ledger (i) | Removed: the card shows the brief itself. Trends keeps its (i) |
| The publisher's instructions | Unchanged. Removing the note from its prompt later is optional tidying, only with the owner's OK |
| Deploy | The stored format changes, so the deploy gate's old-rules check will stop the first deploy, by design (spec 008). The owner then runs the workflow once with "accept rule change" |

## 4. Functional requirements

- **FR-1** `add_breachwire.py` stores per gang only `name`, `hits`, `countries: [str]`, `sectors: [str]`, and accepts the publisher's input format unchanged.
- **FR-2** The name guard checks the full input, notes included, before anything is dropped.
- **FR-3** Country and sector cleaning as in §3; the result is deterministic.
- **FR-4** `--rebuild` rewrites all stored issues in the new format; totals and statistics are unchanged.
- **FR-5** Ledger cards as in §3, with no email-derived text left on the page.

## 5. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Gatekeeper tests: notes never stored; a victim name planted in a note is still refused; country and sector cleaning cases (lists, parentheses, short forms, "not disclosed", unknown labels) |
| **AC-2** | After the rebuild: no stored issue has a `profile` field; all totals, Trends statistics and feeds are byte-identical to before |
| **AC-3** | Browser: cards show brief or facts only, chips, "+N more" works; no "No notes" text; no (i) on ledger cards; phone and desktop, both themes |
| **AC-4** | The first deploy is stopped by the old-rules check and passes after the owner's "accept rule change" run |
