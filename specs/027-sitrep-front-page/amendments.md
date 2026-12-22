# Amendments: Sitrep as a front page

Small changes to [spec 027](./spec.md), each agreed with the owner before it was built.

## A1 · A visible "TL;DR" label above the summary (2026-12-22)

| | |
|---|---|
| **Request** | "maybe this should be titled 'TLDR' or something?" (owner, 22 Dec, with a screenshot of Monday 21 December: the summary paragraph has no label, while the box beside it says "Action needed today") |
| **Status** | Approved ("go", 22 Dec 08:43). Built and live |

**Decision**

- The summary gets a visible label, **"TL;DR"**, above the paragraph. The heading already exists for screen readers (`#tldr-h`, hidden); it is simply made visible, so there is no second heading.
- It looks like the "Action needed today" label beside it (same small, spaced letters and size, so the two line up as a pair) but in the page's **accent colour** (the teal of "Cyber Sitrep · Week 52"), not red: red stays reserved for action.
- Same in light, dark and Terminal looks; nothing else on the page moves.

Alternatives considered: "In short" and "Today in brief". "TL;DR" was the owner's word and matches the field name; it's understood by the audience.

**Acceptance check**: on `/sitrep/`, a "TL;DR" label sits above the summary, top-aligned with "Action needed today", in the accent colour, in all three looks at 360 and 1280 px; the 027 browser check still passes.

**Verified** 22 Dec: the 027 browser check has 5 new A1 checks per view (visible, same size and face as the action label, not the alert colour, above the summary, top-aligned at 1280 px); 168 of 168 pass in light, dark and Terminal at 360 and 1280 px. Screenshots checked at 1280 px dark and 390 px light.
