# Specs

Every feature of Threat Radar was built the same way: a **spec** (what and why),
a **plan** (how), a **task list** (tests first), and a **verification** report
(proof that each acceptance criterion is met, with screenshots). Specs are kept as
a record of what was decided at the time; when a later spec changed something,
the table says so.

| Spec | What it added | Later changed by |
|---|---|---|
| [001 Threat Radar](001-threat-radar) | The KEV catalog page: live radar, trends, search and filters, twice-daily refresh | 006 (vendor chart period), 007 (moved to `/exploited/`, new look) |
| [002 Cyber Sitrep](002-sitrep-section) | The daily Sitrep with an archive; CVEs checked against KEV; the `add_sitrep.py` gatekeeper | 007 (new look); 027 (front-page layout, archive folded below) |
| [003 Breach Wire](003-breach-wire-section) | Ransomware leak-site statistics and group profiles; the `add_breachwire.py` gatekeeper with its victim-name guard | 007 (new look; page heading "Breaches"); 010 (fixed sector list, group names); amendment A1 (address `/breaches/`) |
| [004 My stack](004-my-stack) | Tick the software you run; named presets; stays in the browser | 007 (picker lives on `/exploited/`) |
| [005 Feeds and Slack alerts](005-feeds-and-alerts) | Atom feeds (KEV, Sitrep, Breach Wire, one per vendor), the Feeds page, OPML export, Slack alerts | 007 (feed links point to `/exploited/`) |
| [006 Vendor chart period](006-vendor-period) | 7d / 30d / 90d / 1y / All switch on the most-exploited-vendors chart | |
| [007 Briefing redesign](007-briefing-redesign) | The Today front page, light and dark mode, self-hosted fonts, shared header and footer | 009 (faster Today page); amendments A1–A8 (A8: the Today headline skips an edition label) |
| [008 Security hardening](008-security-hardening) | The deploy gate, https-only links, `security.txt`, `SECURITY.md`, protected `main` | |
| [009 Previews and speed](009-previews-and-speed) | Link previews for Slack, LinkedIn and Teams; Today page 9.9 s → 2.2 s on a slow phone | |
| [010 Breach statistics](010-breach-statistics) | A fixed list of 17 sectors, one name per gang, and a Trends tab (per month, sectors over time, top groups) on the Breaches page | amendment A1 (Trends in its own tab) |
| [011 Victim-name check](011-victim-name-check) | An independent check of each new Breach Wire issue against the public victim list; Breach Wire waits if the list is unreachable | |
| [012 October import](012-october-import) | 26 Breach Wire issues from 1 October – 1 November imported from the email archive; "new groups" can be "not recorded" | |
| [013 Group info](013-group-info) | An (i) on each gang in Trends with its latest published profile and the issue it came from | 015 (popup content) |
| [014 First impressions](014-first-impressions) | A note for visitors with JavaScript off; a "Page not found" page in the site's own look | |
| [015 Group briefs](015-group-briefs) | Short written briefs per gang (reviewed by the owner) plus facts computed from the data, in the Trends (i) | |
| [016 Structured ledger](016-structured-ledger) | Ledger cards built only from data we control (brief, facts, country and sector chips); the newsletter's notes are no longer stored | |
| [017 CVE links](017-cve-links) | "In the news" on KEV entries (Exploited, Today) linking to the Sitrep; a "Ransomware" tag on the Sitrep's KEV chips | |
| [019 CVE lookup](019-cve-lookup) | A `/cve/` page that answers any CVE number (in CISA's catalog or not, fix-by date, ransomware, your stack, Sitrep mentions); reached from the "Exploited ▾" menu, a box on Today and Exploited's search | |
| [018 Adversaries](018-adversaries) | `/adversaries/` overview and `/adversaries/group/?g=…` profiles for ransomware gangs and government-attributed state-backed groups (activity, sectors and countries as days listed, flaws and ATT&CK techniques from owner-approved sources, your stack, Sitrep mentions); in the "Breaches ▾" menu; gang names in Trends and Breach Wire link to them | Steps 1 (gangs) and 2 (state-backed groups) done; [A2](018-adversaries/amendments.md): class names ad blockers don't hide |
| [020 Profiles worth the click](020-profile-depth) | A gang profile leads with its rank and share this month and last (same rule as Trends) and a 60-day daily chart; the monthly chart stays on the card | |
| [021 The curator](021-curator) | A weekly scheduled task (Sundays 01:41) writes gang briefs and gangs' CVEs/techniques itself (CISA/MITRE only, limits and rules enforced at deploy) and proposes state-backed groups as a pull request | First run 6 Dec: 2 briefs, Qilin's ATT&CK facts |
| [022 CVE description on request](022-cve-description) | Draft: a button on the CVE lookup that, only when clicked, fetches the official CVE record's description for CVEs not in CISA's catalog | Waiting for "go" |
| [023 Watch list](023-watch-list) | Critical flaws not yet exploited, marked in the Sitrep, on a Today box and a `/watch/` page, matched to your stack and alerted in Slack; they leave the list when CISA adds them to KEV | Live; fills from the first marked Sitrep |
| [024 Search engines](024-search-engines) | `robots.txt`, a sitemap built at deploy, canonical addresses and structured data, so Google can find and understand the site | Live; Search Console set-up by the owner |
| [025 Terminal theme](025-terminal-theme) | A third look (green CRT terminal) behind a `>_` button, with a live radar of the week's threats on Today (A1: a tidy list and legend; A2: the radar in every look, and the same radar, smaller, on Exploited; A3: Today's radar uses the whole circle, distance = age) | Live; owner's check |
| [026 Risk scores](026-risk-scores) | EPSS (chance of exploitation) and CVSS (severity) on every CVE: chips and a "Most likely exploited" sort on Exploited, chips on the watch list, scores in the lookup ([A1](026-risk-scores/amendments.md): (i) tips that explain them; A2: a "Likely exploited (EPSS 10%+)" filter; A3: "Not scored" says why in the lookup) | Live; owner's check |
| [027 Sitrep as a front page](027-sitrep-front-page) | The Sitrep page laid out as a front page: week day tabs, the TL;DR beside a numbered "Action needed today" box, emerging threats with descriptions, a two-column card grid with "Not yet exploited", severity and 🇸🇪-style Nordic chips; the archive folds below ([A1](027-sitrep-front-page/amendments.md): a visible "TL;DR" label) | Live; owner's check |
| [028 Share](028-share) | A Share button in the Exploited CVE dialog, on the CVE lookup, on each Sitrep card and for the whole issue: a ready-to-paste summary plus link, via the phone's share sheet or copied on a computer; no third-party share buttons | Live; owner's check |
| [029 Breach Wire without the email hop](029-breachwire-collector) | A script in the site's workflow counts the previous day's leak-site postings from Ransomware.live and RansomLook and publishes the statistics directly; the private email stays, but is no longer the site's source. First step of the data-first remodel (030 Sitrep, 031 Nordic press releases) | In shadow mode from 22 Dec: compares counts, publishes nothing |

**Small changes** are recorded as amendments in the spec that owns the area:
[007 amendments](007-briefing-redesign/amendments.md) (tooltip, coffee cup, LinkedIn link,
page headings, phone menu, "Exploited ▾" dropdown with CVE lookup, stack button wording, edition label), [003 amendments](003-breach-wire-section/amendments.md) (`/breaches/` address; gang (i) in the ledger, since replaced by 016), [005 amendments](005-feeds-and-alerts/amendments.md) (source credit in feed and alerts), [010 amendments](010-breach-statistics/amendments.md) (Trends tab)
and [housekeeping](housekeeping.md) for repo-wide changes
(commit identity, README). How a change is sized (feature, small change, trivial) is
set out in [`CLAUDE.md`](../CLAUDE.md).

## Where things live

| Topic | Details in |
|---|---|
| How the Sitrep and Breach Wire are published, and the victim-name rule | 002, 003 |
| How My stack stores data (session vs. remembered, share links) | 004 §5 |
| Feeds, feed sizes, Slack alert behaviour and setup | 005 §5, §9 |
| Colours, themes, fonts, the header/footer tool (`scripts/site_chrome.py`) | 007 plan |
| The deploy gate: lanes, previous rules, manual approvals; a run only publishes what its own gate checked ([A1](008-security-hardening/amendments.md)) | 008 §3 |
| Threats and defences, all in one table | below |

## Threats and defences

| Threat | Defence | Spec |
|---|---|---|
| Malicious text in the data | Shown only as plain text (`textContent`); a test fails if HTML-injection methods appear in the code | 001 |
| Injected scripts anyway | A strict Content Security Policy: the browser refuses code not from this site | 001 |
| Broken or truncated CISA feed | Strict validation and a shrink guard (refuses a catalog that suddenly loses over 10%) | 001 |
| A victim name reaching the site | The Breach Wire gatekeeper checks every issue against that day's names; only allow-listed numeric fields are ever published | 003 |
| A tricked publisher bot leaving a leaked name off its own list | Every new issue is also checked against Ransomware.live's public victim list before publishing; held back if the list can't be fetched | 011 |
| Markup in feeds, `@channel` or fake links in Slack | Feeds written by an XML library after stripping forbidden characters; Slack text escaped, link previews off | 005 |
| The Slack webhook leaking | Only in a GitHub secret, visible to the alert steps, never printed | 005 |
| A visitor's software list | Kept only in their browser; shared stacks travel after `#`, which is never sent to a server | 004 |
| A publisher bot changing code or loosening its own rules | The deploy gate: bots may only change their data; loosened rules need a manual approval; code changes get a Slack heads-up | 008 |
| Links from data pointing somewhere unexpected | Only `https://` links without a user name or password become clickable | 008 |
| A hijacked GitHub Action | Pinned to exact commits; Dependabot proposes updates after a 7-day cooldown | 001 |
| Over-powered automation | Workflows start with no permissions; each job gets only what it needs | 001, 005, 008 |
| History rewritten or deleted | A ruleset on `main` blocks force-pushes and deletion | 008 |
