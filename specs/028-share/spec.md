# Feature spec: Share with your team

| | |
|---|---|
| **Spec ID** | 028-share |
| **Status** | Approved 2026-12-17 ("go", 08:46). Built; AC-4 is the owner's live check |
| **Owner** | smashytech |
| **Builds on** | [001](../001-kev-dashboard/spec.md) (Exploited detail dialog), [019] (CVE lookup), [026](../026-risk-scores/spec.md) (EPSS, CVSS), [027](../027-sitrep-front-page/spec.md) (Sitrep cards) |
| **Created** | 2026-12-17, from "wouldn't it be nice to have some sort of share button? to share with your team for example" (08:42); the owner picked "Summary + link" and asked where I recommend |

---

## 1. Summary

A **Share** button that hands a short, ready-to-paste summary plus a link to your team. On phones it opens the
phone's own share sheet (Teams, Slack, Mail, Messages…); on computers it copies the text and says so.

## 2. Where (recommendation, confirmed with "go")

| Place | What's shared |
|---|---|
| Exploited: the CVE detail dialog, next to "Open on NVD" | The CVE summary below |
| CVE lookup (`/cve/`): under the answer | The same CVE summary, for any CVE, in KEV or not (covers watch-list entries, which link here) |
| Sitrep: each card | The item summary below |
| Sitrep: the whole issue, under the TL;DR | The issue summary below |

Not now: gang profiles, Breach Wire, Today. The button is built so they can be added later.

## 3. What's shared (only data already on the page; nothing invented)

**CVE** (lines left out when the data isn't there):
```
CVE-2022-0342 · Zyxel Multiple Firewalls Improper Authentication Vulnerability
Exploited (CISA KEV, added 16 Dec 2026) · used in ransomware · critical 9.8 · EPSS 95%
Fix by: 19 Dec 2026
https://zelin.se/cve/?id=CVE-2022-0342
```
- Status: "Exploited (CISA KEV, added …)", or "Not yet exploited (on the Threat Radar watch list)", or "Not in CISA KEV".
- "used in ransomware" only when CISA says "Known".
- Severity and EPSS as the chips show them (spec 026); "Fix by" only for KEV entries.

**Sitrep item:**
```
<title, without the "Not yet exploited:" marker or flag> (Not yet exploited / 🇸🇪 Sweden when tagged)
<the item's description>
Source: <source>, <date> <url>
From the Cyber Sitrep, <date>: https://zelin.se/sitrep/?d=<date>#item-<n>
```
Sitrep cards get ids `item-1` … so the link scrolls to the card.

**Sitrep issue:**
```
Cyber Sitrep · <weekday date>
<TL;DR>
<N> actions needed today (or: No action needed)
https://zelin.se/sitrep/?d=<date>
```

## 4. How it behaves

| Question | Decision | Why |
|---|---|---|
| Phones | The browser's built-in share sheet (Web Share), on touch screens | Reaches Teams/Slack/Mail directly; no third-party code |
| Computers | Copy to the clipboard; the button reads "Copied ✓" for 2 seconds | Desktop share sheets are patchy; paste is what people do on a computer |
| If copying isn't allowed | A small box opens with the text selected, to copy by hand | Never a dead button |
| Third-party share buttons (LinkedIn, X…) | None | "No trackers, no third-party code" stays |
| Label and look | A small "Share" button with an arrow icon, in the site's style | |
| Links | Always `https://zelin.se/…`, the canonical address (spec 024) | Same link whoever shares it |

## 5. Acceptance criteria

| AC | Criterion |
|---|---|
| **AC-1** | Logic tests: the CVE summary for a KEV entry (with and without ransomware, scores, fix-by), a watch-list CVE and a CVE outside KEV; the Sitrep item summary (with marker and flag removed but noted, without a date); the issue summary (numbered actions counted, "no action" day); links are canonical; nothing shows "undefined" or empty lines |
| **AC-2** | Browser check: the button in all four places; on a desktop browser it copies exactly the summary and shows "Copied ✓"; with the share sheet available it's used instead; with the clipboard blocked the manual-copy box appears; `#item-3` scrolls to card 3; light, dark, Terminal; 360 and 1280 px; no errors |
| **AC-3** | No new outside requests (security policy unchanged); all existing tests pass |
| **AC-4** | Live check by the owner, e.g. sharing a CVE to Teams from a phone |
