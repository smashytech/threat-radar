# Housekeeping amendments

Repo-wide small changes that don't belong to one feature spec. Same format as a
spec's `amendments.md`: request, decision, acceptance check, verification.

## H1 · Commits in the owner's name (2026-11-24)

*Recorded after the fact.*

- **Request:** "for future commits … can we change so it looks like I've committed, not Claude".
- **Decision:** all Claude sessions commit as `smashytech <207307169+smashytech@users.noreply.github.com>` (GitHub's private no-reply address) without `Co-Authored-By:` / `Claude-Session:` lines, via a rule in `CLAUDE.md` that every session reads. The KEV workflow keeps `github-actions[bot]` (honest about automation; the deploy gate uses titles, not names). Old commits unchanged.
- **Check:** new commits show the owner's name and avatar; the publisher bots' next commits follow the rule.
- **Verified:** commit 6c4206d and later. Publisher bots: to be confirmed on their next run (2026-11-25, about 08:45).

## H2 · Shorter README and a specs index (2026-11-24)

*Recorded after the fact.*

- **Request:** "can we clean up readme? feels like we put too much information there".
- **Decision:** the README keeps what a visitor needs (what it is, pages, how it works, security in brief, how to run it); per-feature detail and the threats table move to `specs/README.md`, which also notes which later spec changed what.
- **Check:** no broken links to removed README sections.
- **Verified:** 188 → 79 lines; `SECURITY.md` and spec 008 links updated.

## H3 · The change-size rule (2026-11-24)

- **Request:** "have we drifted from spec driven development?" Owner approved the three classes: feature, small change, trivial.
- **Decision:** the rule is in `CLAUDE.md`; this file and the spec 007 amendments record the changes made without a spec before the rule existed.
- **Check:** future changes name their class before code is written.

## H4 · Code of conduct (2026-11-25)

- **Request:** "we need a code of conduct document as well. Don't know if it should be linked somewhere on the page as well or not?"
- **Decision:**
  - `CODE_OF_CONDUCT.md` in the repo root, using the **Contributor Covenant 2.1** (owner's choice), with its required credit line.
  - Reports go to the owner by **LinkedIn message** (owner's choice; the link is already public in the site footer). No email address is added.
  - It covers the repository (issues, pull requests, any future discussions). It is **not** linked from the website, which has no comments or accounts; the README gets one line pointing to it.
- **Check:** GitHub's community profile lists the code of conduct; no email address in the file; README links to it.
- **Verified:** 2026-11-25. GitHub's community profile recognises it as "Contributor Covenant" (community health 28 % → 42 %); no email address in the file; README links to it. Text checked against the official 2.1 wording (one word corrected: "email").


## H5 · Accepted scanner findings (2026-11-25)

- **Request:** "how do i fix these suggestions by web-check.xyz?" (missing CSP, HSTS, X-Frame-Options and X-Content-Type-Options headers; no DMARC record).
- **Decision:** owner chose option C, **accept and document** the four header findings (GitHub Pages can't set headers; Cloudflare in front, or moving hosting, were offered and declined). `SECURITY.md` gets "Scanner findings we accept", with the reason for each and when to revisit. The DMARC finding is not accepted: the owner adds SPF and DMARC records at the domain registrar (the domain sends no email, so both say "reject").
- **Check:** `SECURITY.md` explains each header finding; after the owner's DNS change, web-check no longer reports "No DMARC record".
- **Verified:** 2026-11-25. `SECURITY.md` has "Scanner findings we accept" with the reason for each header finding. The owner added the SPF and DMARC records at the registrar and confirmed web-check no longer reports "No DMARC record" (21:26).

## H6 · Licence (2026-11-25)

- **Request:** readiness check before sharing: "no licence". Owner: "What license do you recommend?", then chose MIT with the data excluded, copyright holder "smashytech".
- **Decision:** `LICENSE` holds the standard MIT text (so GitHub recognises it). The README's new "Licence" section says the data in `site/data/` is not covered: it stays under its sources' terms (CISA KEV, Ransomware.live, RansomLook).
- **Check:** GitHub's community profile shows the MIT licence; the README states the data exclusion.
- **Verified:** 2026-11-25. GitHub detects the licence as MIT; community health 42 % → 57 %; README states the data exclusion.

## H7 · GitHub runs every JavaScript test file (2026-12-03)

- **Request:** owner, 18:19: "yeah, do that", to the finding that GitHub's test runs only covered a hand-written list of test files, so the CVE lookup (019) and Adversaries (018, 020) tests ran locally but not before a deploy.
- **Decision:** both workflows (`tests.yml` and `refresh-and-deploy.yml`) run `node --test tests/*.test.mjs`, every file in `tests/`, instead of a list. A new test file can't be left out again. The Swedish-locale run of `ui.test.mjs` stays as it is.
- **Check:** on a fresh checkout (no files built at deploy) all test files pass; the next GitHub runs report the same count as a local run.
- **Verified 2026-12-03:** a fresh checkout passes all 203 tests in 15 files; GitHub's deploy run for commit 4c97d57 reported 203 tests, 203 passed (before: 13 of the 15 files), and the Swedish-locale run 5 of 5.

## H8 · Archives grouped by month (2026-12-07)

- **Request:** "the 'archive' on the breaches and sitrep shouldn't be neverending list. We need to have a stop-point at some point … should we group it like to month, year or something else?" (12:07).
- **Decision** (owner picked the recommended options, 14:22):
  - Both archives (Breach Wire on Breaches, and the Sitrep) show the **7 newest issues** as today, then every older issue in **month groups**, newest first, all **closed** by default. Months of earlier years are grouped under their **year** (a year group appears only once the archive reaches back past the newest issue's year).
  - A closed month shows a one-line summary: Breach Wire "N issues · X victims" (plus "Sweden: S" when above 0); Sitrep "N issues · M with action needed".
  - Opening an older issue (`?d=…`) opens its month (and year) and marks the issue as now. Every issue keeps its own address; no data is moved or deleted.
  - Built on `<details>` (as the menu dropdowns, 007 A6): works with keyboard, touch and JavaScript off; no change to the security policy. Breach Wire's 30-day chart is unchanged.
- **Check:** with 61 Breach Wire issues, 7 rows plus month groups (December, November, October) that add up to 61; an issue from October opens October and is marked; the same for the Sitrep.
- **Verified 2026-12-07:** `tests/archive.test.mjs` (7 flat, months newest first, the rest of the newest month as its own group, a year level only for earlier years, the open issue opens its month and year, few or no issues). Browser ([`h8-archive-check.py`](h8-archive-check.py), 390 px dark and 1280 px light, both pages): 7 flat rows, flat plus grouped equals every issue in the index (61 Breach Wire, 25 Sitrep), one closed group per older month, a month opens by click and closes by keyboard, the oldest issue opens its month and is marked, no sideways scroll, no errors; 35 checks, all pass.

## H9 · LinkedIn link in the header (2026-12-10)

- **Request:** "Wouldn't it be a good idea to have a connect with me link somewhere a little more visible?" (20:34). The owner picked the header icon (the recommended option), not a byline on Today or a line after each Sitrep.
- **Decision** (owner's OK with his wording, 20:38: "Not connect with Rikard, Connect with me, sounds better?"):
  - A **LinkedIn icon button** in the header of every page, directly left of the light/dark toggle, in the same style and size (44 × 44 px, a round outline button), on phone and desktop. It uses the footer's existing LinkedIn icon and address.
  - Its accessible name and tooltip: **"Connect with me on LinkedIn"**, the same words as the footer link. It opens in a new tab with `rel="noopener noreferrer"`, like the footer link.
  - It's a plain link: no LinkedIn script, badge or picture is loaded, so no request goes to LinkedIn until someone clicks, and the security policy doesn't change.
  - The footer link stays as it is.
- **Check:** every page's header has exactly one such link, with that name, address and `rel`, before the theme toggle; at 360 px the header still fits without sideways scrolling; no request leaves the site on page load.
- **Verified 2026-12-10:** `scripts/test_site_chrome.py` (`test_linkedin_button_in_every_header`): every page's header has exactly one button with that name, tooltip, address, new tab and `rel`, before the theme toggle, and no other LinkedIn address anywhere on the page. Browser ([`h9-header-check.py`](h9-header-check.py), 8 pages at 320 px light, 360 px dark, 390 px light and 1280 px dark): the button is visible, 44 × 44 px, on the same row left of the toggle, no sideways scroll, and no request leaves the site on load; 100 checks, all pass.

## H10 · Small fixes from the code review (2026-12-23)

- **Request:** code review (owner, 23 Dec), "Smaller things". Approved 23 Dec (08:55).
- **Decision:**
  - **Slack:** a Breach Wire issue held back by the name check is announced when it is released. Today the "already announced" mark moves past it while it is held, so it never is. Breach Wire gets its own mark, which only moves when nothing is held. The 3-day age limit (012) still applies.
  - **`npm test`** runs every file in `tests/`, as GitHub does since H7 (today 12 of 21).
  - **Watch list:** a CVE record with an unexpected shape means "no vendor", as the workflow already promises, instead of stopping the deploy.
  - **Docs:** the two broken links (in specs 024 and 028) and an outdated comment about the source's call limit are corrected.
- **Check:** tests: a held, then released issue gives exactly one alert; malformed records give "no vendor"; `npm test` reports the same count as GitHub; no broken relative links in `README.md`, `SECURITY.md` or `specs/`.
- **Verified 2026-12-23:** `scripts/test_alert_marks.py` (a held, then released issue gives one alert, and only one), `test_build_watchlist.py` (seven odd record shapes give "no vendor"), `test_doc_links.py` (no broken relative links); `npm test` runs all 284 tests. The Slack part is not verified live: the `SLACK_WEBHOOK_URL` secret is not set, so nothing is sent.
