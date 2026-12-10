# Plan: Findable in Google (basics)

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) · **Tasks** | [tasks.md](./tasks.md) |

- `site/robots.txt` (new, static).
- `scripts/build_sitemap.py` (new): reads `site/data/sitrep/index.json`, `site/data/breachwire/index.json`, `site/data/adversaries.json` and `site/data/kev.json`; writes `site/sitemap.xml`. Workflow step after "Build the Adversaries data"; `sitemap.xml` in `.gitignore`.
- `scripts/site_chrome.py`: writes the canonical tag next to `og:url` for single-view pages (a `CANONICAL_BY_SCRIPT` set names the three that don't get one), and the JSON-LD block on the home page.
- `site/sitrep/sitrep.js`, `site/breaches/breachwire.js`, `site/adversaries/group/group.js`: a shared `setCanonical(url)` in `ui.js`, called where each already sets `document.title`.
- `tests/site.test.mjs`: the JSON-LD exception to "no inline script", canonical and robots checks.
- Ownership: a DNS TXT record at the registrar (the owner; nothing in the repo).
