# Feature spec: The Sitrep as a front page

| | |
|---|---|
| **Spec ID** | 027-sitrep-front-page |
| **Status** | Approved 2026-12-14 ("go", 09:11). Built; AC-4 is the owner's live check |
| **Owner** | smashytech |
| **Builds on** | [002](../002-sitrep-section/spec.md) (the Sitrep page and its data), [007](../007-briefing-redesign/spec.md) (current look), [017] (ransomware tag), [026](../026-risk-scores/spec.md) (CVSS scores) |
| **Created** | 2026-12-14, from "im not sure i like the estetics of this anymore" (11 Dec) and the owner's pick of mockup S1 on the design canvas: "S1 is definatly the winner" (14 Dec, 09:09), plus "Yes, a small flag tag" for Nordic items |

---

## 1. Summary

Redesign the Sitrep page (`/sitrep/`) as mockup **S1 · Sitrep as a front page**: a big date headline with
the week's issues as day tabs, the TL;DR as the lead paragraph beside a red "Action needed today" box,
the emerging threats as a strip, and the top 10 as a two-column grid of cards with chips.

Only the page changes. The data (`site/data/sitrep/*.json`), the `add_sitrep.py` gatekeeper, the
publisher task, the Atom feed and the Today page's Sitrep teaser stay as they are.

## 2. Why

The current page is a long single column with a tall archive beside it. A visitor has to read
everything to find what to do. S1 puts "what happened" and "what do I do today" side by side at the
top, and makes each item scannable with its chips.

## 3. Decisions (proposals; the owner confirms or changes them with "go")

| Question | Proposal | Why |
|---|---|---|
| Header | "CYBER SITREP · WEEK 51" (ISO week) above the long date ("Monday, 14 December") | As in the mockup |
| Day tabs | Five tabs, Mon–Fri of the shown issue's week. A day with an issue is a link (`?d=YYYY-MM-DD`); a day without one is greyed and not clickable; the shown day is highlighted. Small "‹ Previous week" / "Next week ›" links at the ends when such issues exist | Replaces the tall archive column; most visits are this week |
| Archive | The full archive (spec 002/H8, grouped by month) moves below the issue, full width, collapsed behind "Archive (N issues)". The "Archive →" link next to the tabs opens and jumps to it | Nothing is lost, it's just out of the way |
| Lead | The TL;DR as a large lead paragraph (left, about 60%) | As in the mockup |
| Action box | Right of the lead (below it on phones). The Sitrep's action text is split into a numbered list when it's written as "(1) … (2) …", which the bulletin already does; otherwise shown as one paragraph. No invented headings: the mockup's bold titles ("IIS / ASP.NET") aren't in the data. "Nothing requiring action" days get a calm, muted box titled "No action needed" | Shows only what the email says |
| Emerging threats | A strip with one column per item (two at most, stacked on phones): "EMERGING · source · date", the title, **the full description**, and the link | The owner noticed the mockup showed titles only |
| Top 10 cards | Two columns (one on phones). Each card: number, source and date on one line; the title; the description; then chips; then the "Mentions <vendor>" tags for your stack (as today) | As in the mockup. The mockup's vendor label ("Microsoft") is dropped: it isn't in the data |
| Chips | CVE chips as today (In KEV, Ransomware, Your stack, links unchanged). Plus a **"Not yet exploited"** chip when the title starts with that marker; the marker is then removed from the shown title. Plus a **severity chip** ("critical 9.8") with the highest CVSS among the item's CVEs, from `scores.json` (spec 026), when there is one | The marker is for the watch list's parser (023); on the page a chip reads better |
| Nordic flag tag | When a title starts with 🇸🇪, 🇳🇴, 🇩🇰, 🇫🇮 or 🇮🇸, the flag moves from the title into a chip with the country name ("🇸🇪 Sweden") | The owner's choice. The bulletin already writes the flag; see the prompt line below |
| Bulletin prompt | One added line for the owner to paste into "Daily cybersecurity bulletin": "Start the title of every Swedish or Nordic incident with the country's flag emoji (🇸🇪 🇳🇴 🇩🇰 🇫🇮 🇮🇸) and a space." | Today it does this unprompted; the line makes it a rule |
| Looks | Light, dark and Terminal, with the site's existing colour tokens; 360 px to wide screens | As every page |
| Not now | Any change to the data, gatekeeper, feed or Today teaser; a calendar beyond the week tabs; per-item "what to do" boxes (S3) | Keep it to the page |

## 4. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Logic tests: the week's five days for any date (incl. a Monday and a Friday, and across a year end); which tabs are links; previous/next week targets; splitting "(1) … (2) …" action text (and leaving other text whole); the "Not yet exploited" marker and the Nordic flags detected and removed from titles (any case and spacing for the marker, only the five flags); the highest CVSS among an item's CVEs |
| **AC-2** | Browser check on today's and an older issue: header, tabs (links, greyed days, current), lead and action box (numbered and "no action" cases), emerging strip with descriptions, the card grid with all chip kinds, the Nordic chip, the archive opening from "Archive →"; no console errors; light, dark and Terminal; 360 and 1280 px with no sideways scrolling |
| **AC-3** | Unchanged: the data files, `add_sitrep.py --check`, the Atom feed and the Today teaser; all existing tests pass |
| **AC-4** | Live on zelin.se after the deploy (the owner's check) |
