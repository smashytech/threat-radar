# Verification: Adversaries, step 1

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · [plan.md](./plan.md) · [tasks.md](./tasks.md) |
| **Date** | 2026-12-03 |
| **Result** | Step 1 done. Curated entries (Akira, Play, Rhysida incl. Zerologon, INC Ransom, N0n as extortion) approved by the owner 2026-12-03 15:38 ("approved") |

| AC | How it was checked | Result |
|---|---|---|
| **AC-1** | `scripts/test_build_adversaries.py`: claims per month, days, first/last seen, issues, "listed on N days" without placeholders ("Country not disclosed", "Not disclosed"), last 30 / previous 30 days, the Rising rule and its edges, spelling variants under one key, allowed fields only, same bytes twice. Real data: 114 groups, 13 rising | ✅ |
| **AC-2** | Same file: a CVE not in CISA's catalog, a malformed CVE or technique, a non-https or `javascript:` link, over-long text, markup or web addresses in text, an unknown field, a bad ATT&CK ID, facts without a source, and a step-2 type each stop the build with the group and field named; the deploy refuses and writes nothing. All 14 drafted CVEs are in the catalog | ✅ |
| **AC-3** | `tests/adversaries.test.mjs` (sort, filters, "Targets your stack" by vendor or exact product, overview split, month bars, key lookup). Sitrep matching tested in the builder (whole words, capitals, aliases, ransomware/extortion context) | ✅ |
| **AC-4** | [`browser-check.py`](./browser-check.py): a card per gang with a brief and every other gang listed; busiest first with numbers matching the file; A–Z sort; "Targets your stack" with and without a stack; Akira's profile (name, brief, ATT&CK, a bar per month, 8 flaws with only the SonicWall one marked yours, techniques linking to MITRE, https sources, sectors and countries in days, issue links, Rising badge as in the file); "Look up" opens the CVE lookup; a gang without curated facts hides "How it gets in"; a key in other capitals works; an unknown key shows the message; Trends names, Breach Wire card names and the "Breaches ▾" menu lead to the right pages | ✅ |
| **AC-5** | Same script at 360 px dark, 390 px light and 1280 px dark and light: menu on one line, no sideways scroll, no console errors, no requests to other sites; with JavaScript off the note shows; with the data file missing the page says so; the security policy is identical to the other pages'. 108 checks, all pass | ✅ |

**Changes during the build**

1. *Sitrep matching tightened* (spec §3 updated): on real data the first rule matched vendor and product news ("Barracuda", "Falcon", "Storm"). A name now counts only in an item that also says ransom(ware), extortion or leak site. Result on real data: 3 correct mentions, no false ones.
2. *Matching runs in the build, not the browser*, so visitors don't download every Sitrep issue (AC-3 wording updated).
3. *Chart size*: the monthly chart first stretched to the full width (three huge bars); it is now drawn at its natural size and only shrinks on small screens.
4. *Two existing tests generalised*: the menu link check ignores `#trends`, and the no-JavaScript test handles pages two folders deep.
5. *Phone menu*: 14 px text and 8 px gaps (spec §3), all five items on one line at 360 px.

## Step 2: state-backed groups (2026-12-03)

| AC | How it was checked | Result |
|---|---|---|
| **AC-6** | Builder tests: a state entry needs name, brief (≤160), attribution (`to` and `by`) and a source; the key must be the name's key; gangs may not carry these fields; a state key may not clash with a gang; state groups get no activity fields; Sitrep matching needs no ransomware context and skips aliases under 5 characters. Page-logic tests: State-backed filter, gangs filter without them, state groups after the gangs. Browser check (390 and 1280 px): the filter shows exactly the six; cards say who attributed them; profiles show the attribution line and hide the leak-site sections; flaws, techniques, sources and news match the file. All 12 CVEs are in CISA's catalog; the 6 Sitrep matches were checked by hand and are genuine. 126 checks in total, all pass | ✅ |

Owner approved the six state-backed entries 2026-12-03 15:53 ("approved").

Volt Typhoon has no CVEs: the advisory's own CVE list couldn't be read from the official source, so none were taken from secondary write-ups. CyberAv3ngers has no ATT&CK group ID (not confirmed).
