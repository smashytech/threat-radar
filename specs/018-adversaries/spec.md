# Feature spec: Adversaries

| | |
|---|---|
| **Spec ID** | 018-adversaries (was 018-gang-pages) |
| **Status** | Step 1 done 2026-12-03 ("go" 15:27; curated entries approved 15:38). Step 2 done ("go" 15:46; entries approved 15:53) |
| **Owner** | smashytech |
| **Builds on** | [010](../010-breach-statistics/spec.md) (Trends), [015](../015-group-briefs/spec.md) (briefs), [016](../016-structured-ledger/spec.md) (clean per-gang lists), [019](../019-cve-lookup/spec.md) (CVE lookup), [007 A6](../007-briefing-redesign/amendments.md) (dropdown menu) |
| **Created** | 2026-12-03 · rescoped 2026-12-03 15:10 from the mockup ("this is very very cool, i want this!") |
| **Mockup** | [Adversaries mockup](https://claude.ai/artifact/6zEnPtdZ5rXmajnfCWxSrk): overview and an Akira profile |

---

## 1. Summary

An **Adversaries** section: an overview of the groups behind attacks, and a profile page per
group. A profile says who they are, how active they are, what they hit, how they get in (flaws
and ATT&CK techniques), and whether those flaws are in **your stack**.

Built in **two steps** (owner, 15:10), each shipped and verified on its own:

- **Step 1: ransomware and extortion gangs.** Overview and profiles built from data the site
  already has (Breach Wire, approved briefs), plus a curated file for flaws and techniques.
- **Step 2: state-backed groups** (for example Volt Typhoon, APT29, Lazarus), from the same
  curated file. The "State-backed" filter appears only then.

## 2. Why

Trends answers "who is busiest"; the next question is "who are they, and should I worry?".
Spec 016 made each gang's countries and sectors clean lists, and spec 019 gives every CVE a
page, so a profile can connect a group to the flaws in a visitor's own stack.

## 3. Decisions

Owner's choices (15:10): two steps; curated file the owner approves; under a "Breaches ▾" menu.
The rest are proposals the owner confirms with "go".

| Question | Decision | Why |
|---|---|---|
| Addresses | `/adversaries/` (overview) and `/adversaries/group/?g=akira` (profile; `g` is the gang's key, the same key Trends uses) | Two static pages serve every group; no page generation. Not under `/breaches/`, because state-backed groups (step 2) aren't breaches |
| Menu | "Breaches ▾", like "Exploited ▾" (007 A6): "Breaches" stays one tap; the ▾ opens **Breach Wire**, **Trends**, **Adversaries**. On the two Adversaries pages "Breaches" is underlined as the section | Owner's choice. Keeps five top items |
| Phone menu | With two ▾ buttons the menu needs 344 px at 360 px (room: 328). On phones the menu text becomes 14 px (now 15) with 8 px gaps, so all items still fit on one line; the ▾ buttons stay 22 px wide (tap target unchanged). Under 360 px it wraps as today | Keeps 007 A5's one-line rule without shrinking tap targets |
| Who is in the overview | Gangs with an approved brief as cards (23 today), busiest in the last 30 days first; every other gang in a compact "Other groups" list (name, claims, link) | Cards only where there's something to say; nobody is left out |
| Sort | Most active (last 30 days) · Rising · Newest · A–Z | As in the mockup |
| Filters | All · Ransomware &amp; extortion · Targets your stack (step 2 adds State-backed) | As in the mockup |
| "Rising" badge | At least 20 claims in the last 30 days **and** at least 1.5 × the 30 days before | A clear rule; small gangs don't flicker on and off |
| "Targets your stack" | At least one of the group's curated CVEs is in CISA's catalog under a vendor in My stack | Uses the curated list (below) and the existing My stack matching |
| Profile: activity | Claims per month (bar chart, the current month marked "so far"), claims since Breach Wire began, days active, last seen | From stored issues |
| Profile: countries and sectors | Top 5 each, worded **"listed on N days"**, never "N victims" | The data records on which days a country or sector was named for a gang, not victim counts |
| Profile: Breach Wire issues | The issues it appeared in, newest first, linking to each issue | Lets visitors see the source |
| Curated file | `content/adversaries.json`, keyed by the gang's key: `aliases`, `attack_id` (MITRE ATT&CK group ID), `cves`, `techniques` (ATT&CK IDs with names), `sources` (links). I draft entries **only from a solid public source** (CISA #StopRansomware advisories, MITRE ATT&CK); the owner approves them, as with the briefs. A group without an entry simply has no "How it gets in" section | Owner's choice. Accurate and sourced over complete |
| Guards on the curated file | At deploy: every CVE must match the CVE format and be in CISA's catalog, every technique must look like `T1234` or `T1234.001`, every link must be `https://`, no field over its length limit. Any failure stops the deploy with a clear message | A typo can't reach the site |
| Profile: "How it gets in" | Each CVE with its vendor/product from CISA's catalog, "Your stack" if it matches, and "Look up →" to the CVE lookup page (019); then the techniques, each linking to its MITRE ATT&CK page | Connects the profile to the rest of the site |
| Profile: in the news | Cyber Sitrep issues with an item that mentions the group by name or one of its curated aliases, as whole words with the same capitals, **and** that says ransom(ware), extortion or leak site. *Tightened during T01:* the first rule (only short or common names needed "ransomware") matched vendor and product news on real data ("Barracuda", "Falcon", "Storm") | Avoids false matches |
| Victim names | Never shown, stored or logged, as everywhere else in Breach Wire | Standing rule |
| Link previews | The shared Breaches card, not one per group | Per-group cards would need generated pages; possible later |
| Links in | Gang names in Trends → Top groups and on the Breach Wire cards become links to the profile | Natural ways in |
| Unknown `?g=` | "No group by that name", with a link to the overview | No dead end |
| No JavaScript | The site's usual note (spec 014) | Same as the other data pages |

### Step 2 decisions (owner's "go", 15:46; entries approved before deploy, as in step 1)

| Question | Decision | Why |
|---|---|---|
| Which groups | Only groups with a **joint government advisory** (CISA and partners) that names them, plus their MITRE ATT&CK page | Attribution is a serious claim; only governments' public attributions are repeated |
| Fields | As gangs, plus `type: "state"`, `name`, a `brief` (≤160 characters, written by me, approved by the owner) and `attribution`: `to` (state and agency, e.g. "Russia (SVR)") and `by` (who said so, e.g. "US, UK and partners"). Required for state groups; the deploy refuses an entry without them or without a source | The profile says "attributed by … to …", never "is" |
| Activity | State groups have no leak site, so no claims, chart, sectors, countries or Breach Wire issues. Cards and profiles show attribution, ATT&CK ID, flaws, techniques and Sitrep mentions instead | Only what is known |
| Overview | A "State-backed" filter; state groups sort after the gangs under "Most active" and "Rising" (no claims), by name under A–Z | Gangs' activity still leads |
| Sitrep mentions | Whole names and aliases with the same capitals; **no** ransomware/extortion context needed (state groups aren't ransomware). Aliases shorter than 5 characters are not matched | Names like "Volt Typhoon" or "Midnight Blizzard" aren't ordinary words |

## 4. Acceptance criteria

**Step 1**

| AC | Criterion |
|---|---|
| **AC-1** | Builder tests: per-gang claims per day and month, days active, last seen, countries and sectors ("listed on N days"), issues, 30-day counts and the Rising rule are right; spelling variants merge (same key as Trends); only names, numbers, dates, fixed-list values and curated fields reach the file; the same input gives the same bytes |
| **AC-2** | Curated-file tests: a valid file passes; a CVE not in CISA's catalog, a malformed technique, a non-https link or an over-long field each stop the build with a message naming the group and field |
| **AC-3** | Tests: sorting, filters, "Targets your stack" (page logic); Sitrep matching: whole words, capitals, aliases, the ransomware/extortion rule (builder, so the browser never downloads every Sitrep issue) |
| **AC-4** | Browser: the overview shows cards and the Other groups list matching the file; sort and filters work; a profile shows brief, facts, chart, countries, sectors, flaws, techniques, news and issue links that match the data; links from Trends, Breach Wire and the menu land on the right page; an unknown key shows the message |
| **AC-5** | Phone (360 and 390 px) and desktop, both themes: no sideways scroll, the menu on one line at 360 px, CSP unchanged, no requests to other sites, the no-JavaScript note, shared header and footer |

**Step 2** (its own "go", after step 1 is live)

| AC | Criterion |
|---|---|
| **AC-6** | State-backed groups from the approved curated file appear with type, attribution ("attributed by … to …", with its source), ATT&CK ID, brief, flaws and techniques; the State-backed filter works; the same guards as AC-2 apply |
