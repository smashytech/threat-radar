"""Spec 023 (watch list), browser check for AC-3.
Run: python3 specs/023-watch-list/browser-check.py (needs Playwright).

Builds the derived data, then puts a FIXTURE watchlist.json in site/data (gitignored; the real one
is built at deploy) with invented entries and one CVE from the real catalog as "since listed by CISA"."""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
for script in ("build_recent.py", "build_breach_stats.py", "build_cve_news.py", "build_adversaries.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, stdout=subprocess.DEVNULL)
KEV = json.loads((SITE / "data" / "kev.json").read_text())
GRAD = KEV[-1]["cveID"] if KEV[-1]["dateAdded"] >= KEV[0]["dateAdded"] else KEV[0]["cveID"]
GRAD_ADDED = next(e["dateAdded"] for e in KEV if e["cveID"] == GRAD)


def entry(cve, since, vendor, product, title):
    return {"cve": cve, "since": since, "latest": since, "title": title, "source": "Example Research",
            "url": "https://example.com/advisory", "vendor": vendor, "product": product}


ENTRIES = [entry(f"CVE-2099-{9000 + n}", f"2099-12-{10 - n:02d}", "Microsoft" if n % 2 == 0 else "Acme Corp", "IIS",
                 f"Invented flaw number {n} for the browser check") for n in range(7)]
FIXTURE = {"entries": ENTRIES, "graduated": {GRAD: {"since": "2026-01-01", "kevAdded": GRAD_ADDED, "days": 4}}}
(SITE / "data" / "watchlist.json").write_text(json.dumps(FIXTURE))
STACK = json.dumps({"v": 1, "active": "My stack", "lastSeen": None,
                    "presets": [{"name": "My stack", "myStackOnly": False, "vendors": {"Microsoft": []}}]})
PORT = 8732
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []


def ok(name, cond):
    res.append(("PASS " if cond else "FAIL ") + name)


def settle(pg, url, sel):
    pg.goto(url, wait_until="commit")
    pg.wait_for_load_state("load")
    pg.wait_for_selector(sel)


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for w, theme in [(360, "dark"), (390, "light"), (1280, "dark"), (1280, "light")]:
            tag = f"[{w} {theme}]"
            ctx = br.new_context(viewport={"width": w, "height": 900}, color_scheme=theme)
            pg = ctx.new_page()
            errs, ext = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            # status.json and scores.json (spec 026) are built at deploy, so they are missing locally (not part of this spec)
            pg.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource") and errs.append(m.text))
            pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(("/data/status.json", "/data/scores.json")) and errs.append(f"{r.status} {r.url}"))
            pg.on("request", lambda r: not r.url.startswith(B) and not r.url.startswith("data:") and ext.append(r.url))
            pg.goto(B, wait_until="commit")
            pg.evaluate(f"localStorage.setItem('threat-radar.presets.v1', {json.dumps(STACK)})")

            # Today box
            settle(pg, B, "#today-watch:not([hidden]) #today-watch-list li")
            ok(f"{tag} Today: box shows the 5 newest", pg.locator("#today-watch-list li").count() == 5
               and pg.inner_text("#today-watch-list li:first-child .today-item__code") == "CVE-2099-9000")
            ok(f"{tag} Today: stack matches marked", pg.locator("#today-watch-list .badge--mine").count() == 3)
            ok(f"{tag} Today: 'See all 7'", "See all 7" in pg.inner_text("#today-watch-more"))
            ok(f"{tag} Today: links to the entry", pg.get_attribute("#today-watch-list li:first-child a", "href") == "watch/#CVE-2099-9000")
            if w in (390, 1280) and theme == "light":
                pg.locator("#today-watch").screenshot(path=f"/tmp/watch-today-{w}.png")

            # The watch page
            settle(pg, B + "watch/", "#watch-list li")
            ok(f"{tag} page: all 7, newest first", pg.locator("#watch-list > li").count() == 7
               and pg.get_attribute("#watch-list > li:first-child", "id") == "CVE-2099-9000")
            ok(f"{tag} page: menu marks it", pg.locator('a[href="../watch/"][aria-current="page"]').count() == 1)
            pg.check("#watch-filter")
            ok(f"{tag} page: stack filter", pg.locator("#watch-list > li").count() == 4 and "4 of 7" in pg.inner_text("#watch-count"))
            pg.uncheck("#watch-filter")
            ok(f"{tag} page: moved to Exploited section", pg.locator("#watch-moved:not([hidden]) li").count() == 1
               and "4 days before CISA listed it" in pg.inner_text("#watch-moved"))
            ok(f"{tag} page: source link is external and safe", pg.get_attribute("#watch-list > li:first-child a[target=_blank]", "rel") == "noopener noreferrer")
            if w in (390, 1280) and theme == "dark":
                pg.screenshot(path=f"/tmp/watch-page-{w}.png", full_page=True)
            settle(pg, B + "watch/#CVE-2099-9003", ".watch-item--target")
            ok(f"{tag} page: #CVE link highlights its entry", pg.get_attribute(".watch-item--target", "id") == "CVE-2099-9003")

            # CVE lookup
            settle(pg, B + "cve/?id=CVE-2099-9000", "#cve-answer:not([hidden])")
            ok(f"{tag} lookup: on the watch list", "On the watch list:" in pg.inner_text("#cve-answer")
               and "matches a vendor in your stack" in pg.inner_text("#cve-answer"))
            settle(pg, B + f"cve/?id={GRAD}", "#cve-answer:not([hidden])")
            ok(f"{tag} lookup: since listed by CISA", "4 days before CISA listed it" in pg.inner_text("#cve-answer"))
            settle(pg, B + "cve/?id=CVE-2099-1234", "#cve-answer:not([hidden])")
            ok(f"{tag} lookup: no note for other CVEs", "watch list" not in pg.inner_text("#cve-answer"))

            # Exploited detail
            settle(pg, B + f"exploited/#{GRAD}", "#detail[open]")
            pg.wait_for_function("!document.getElementById('detail-watch').hidden")
            ok(f"{tag} Exploited: detail note", "4 days before CISA listed it" in pg.inner_text("#detail-watch"))

            ok(f"{tag} no errors", not errs) or print(tag, errs[:3])
            ok(f"{tag} no requests leave the site", not ext)
            ctx.close()

        # An empty list hides the Today box and says so on the page
        (SITE / "data" / "watchlist.json").write_text(json.dumps({"entries": [], "graduated": {}}))
        ctx = br.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        settle(pg, B, "#today-kev li")
        pg.wait_for_timeout(500)
        ok("[empty] Today: box hidden", pg.locator("#today-watch").is_hidden())
        settle(pg, B + "watch/", "#watch-count")
        pg.wait_for_function("!document.getElementById('watch-count').textContent.startsWith('Loading')")
        ok("[empty] page: says nothing is on the list", pg.inner_text("#watch-count").startswith("Nothing on the watch list"))
        br.close()
finally:
    srv.terminate()
    (SITE / "data" / "watchlist.json").unlink(missing_ok=True)

print("\n".join(res))
fails = [r for r in res if r.startswith("FAIL")]
print(f"\n{len(res) - len(fails)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
