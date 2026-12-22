# Threat Radar

**Which software flaws are attackers exploiting right now?** A daily cyber threat
briefing at **[zelin.se](https://zelin.se)**, built on CISA's
[Known Exploited Vulnerabilities catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)
and updated automatically, with no human in the loop.

![Threat Radar: the Today page](specs/007-briefing-redesign/evidence/today-light.png)

| Page | What it shows |
|---|---|
| **Today** | A morning briefing: the day's headline, key numbers, newest exploited flaws, Sitrep highlights, ransomware activity |
| **Exploited** | The full catalog with a live radar, trends, search and filters, and EPSS and CVSS scores on every flaw |
| **CVE lookup** | Any CVE number: in CISA's catalog or not, fix-by date, ransomware use, scores, your stack, Sitrep mentions |
| **Not yet exploited** | The watch list: critical flaws the Sitrep flagged that CISA hasn't marked as exploited yet |
| **Sitrep** | The daily Cyber Sitrep laid out as a front page, with its CVEs checked against the catalog and Nordic incidents flagged |
| **Breaches** | Ransomware leak-site activity as statistics and trends, never victim names |
| **Adversaries** | Profiles of ransomware gangs and state-backed groups: activity, sectors, countries, exploited flaws and ATT&CK techniques |
| **Feeds** | Atom feeds for readers, Slack and automation tools, including one per vendor |

Also: **My stack** (tick the software you run and every page highlights what affects
you; it never leaves your browser), a **Share** button that copies a ready-to-paste
summary for your team, light, dark and terminal looks, and no ads, trackers,
cookies or third-party code.

## How it works

```mermaid
flowchart LR
    CISA[(CISA catalog)] --> A
    E[(Daily email digests)] --> B[Publisher bots]
    B -->|data only, checked by gatekeepers| R
    C[Weekly curator] -->|gang briefs and facts, checked at deploy| R
    S[(FIRST EPSS, CVE records)] --> D
    subgraph GitHub
        A[Actions: fetch twice a day] --> R[(This repo)]
        R --> G[Deploy gate + tests] --> D[Build scores, watch list, adversaries] --> P[GitHub Pages]
    end
    P --> V([Your browser])
```

- **CISA data** is fetched and validated twice a day by [GitHub Actions](.github/workflows/refresh-and-deploy.yml).
- **The Sitrep and Breach Wire** are mirrored from daily emails by scheduled publisher bots. Gatekeeper scripts ([`add_sitrep.py`](scripts/add_sitrep.py), [`add_breachwire.py`](scripts/add_breachwire.py)) refuse anything malformed, and any victim name.
- **A weekly curator** (a scheduled Claude task) writes short gang briefs and facts from CISA, FBI IC3 and MITRE ATT&CK only; the deploy refuses anything outside those rules.
- **At every deploy**, scores (EPSS from FIRST.org, CVSS from the official CVE records), the watch list and the adversary profiles are rebuilt from the data; these derived files are never committed.
- **Before every deploy**, a [deploy gate](scripts/deploy_gate.py) checks that the bots only changed their own data, and all tests run. If anything fails, nothing is published.
- **The site** is plain HTML, CSS and JavaScript in [`site/`](site): no framework, no build step.

## Security

The page code runs under a strict Content Security Policy, shows all data as plain
text, and loads nothing from other servers. The automation uses pinned actions with
minimal permissions, and the deploy gate keeps the bots in their lane.

Found a problem? Please report it privately: see [SECURITY.md](SECURITY.md).
Taking part in issues or pull requests? See the [code of conduct](CODE_OF_CONDUCT.md).

## Run it yourself

Python 3 and Node.js are enough; nothing to install.

```bash
npm test                                              # page tests
python3 -m unittest discover -s scripts -p "test_*.py"   # script tests
python3 scripts/fetch_kev.py                           # refresh the data from CISA
python3 -m http.server 8000 --directory site           # preview at http://localhost:8000
```

## Project layout

```
site/        the website and its data
scripts/     fetching, gatekeepers, feeds, deploy gate, Slack alerts (with tests)
tests/       page tests
specs/       how each feature was specified, planned and verified
.github/     the automation
```

## How it was built

Every feature started as a written spec, then a plan, tests, the code, and a
verification report. [`specs/`](specs) lists them all, with what each one changed.

---

Data: CISA KEV catalog (US government work, public domain); leak-site statistics via
[Ransomware.live](https://www.ransomware.live/) and [RansomLook](https://www.ransomlook.io/);
EPSS by [FIRST.org](https://www.first.org/epss/); CVSS and vendor data from the
[CVE Program](https://www.cve.org/)'s records (© The MITRE Corporation, under the
[CVE Terms of Use](https://www.cve.org/Legal/TermsOfUse)); techniques from
[MITRE ATT&CK®](https://attack.mitre.org/). Not affiliated with CISA, FIRST or MITRE.

## Licence

The code and documentation are released under the [MIT licence](LICENSE).

The data in `site/data/` is **not** covered by it. It comes from the sources
named above (the CISA Known Exploited Vulnerabilities catalog, Ransomware.live,
RansomLook, FIRST, the CVE Program and MITRE ATT&CK) and stays under their own terms; Ransomware.live's
data, for example, is free for non-commercial use with attribution.

