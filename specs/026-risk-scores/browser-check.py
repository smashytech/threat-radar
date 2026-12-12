"""Spec 026 browser check (AC-3). Run: python3 specs/026-risk-scores/browser-check.py
scores.json is built at deploy (it needs FIRST.org and GitHub), so a fixture is written here (gitignored)
and removed afterwards. The lookup's button requests are answered by the check itself (Playwright routes)."""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
for script in ("build_recent.py", "build_breach_stats.py", "build_cve_news.py", "build_adversaries.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, stdout=subprocess.DEVNULL)
KEV = json.loads((SITE / "data/kev.json").read_text())
OLD, NEW = KEV[-1]["cveID"], KEV[0]["cveID"]  # oldest and newest in the catalog
TODAY = time.strftime("%Y-%m-%d")
scores = {e["cveID"]: {"epss": 0.0042, "pct": 0.3} for e in KEV}
scores[OLD] = {"epss": 0.9721, "pct": 0.9994, "cvss": 9.8, "sev": "critical", "v": "3.1", "by": "microsoft", "checked": TODAY}
scores[NEW] = {"epss": 0.034, "pct": 0.87, "cvss": 5.3, "sev": "medium", "v": "4.0", "by": "CISA-ADP", "checked": TODAY}
scores["CVE-2099-9001"] = {"epss": 0.15, "pct": 0.95, "cvss": 8.1, "sev": "high", "v": "3.1", "by": "acme", "checked": TODAY}
(SITE / "data/scores.json").write_text(json.dumps({"epssDate": TODAY, "scores": scores}))
(SITE / "data/watchlist.json").write_text(json.dumps({"entries": [
    {"cve": "CVE-2099-9001", "since": TODAY, "latest": TODAY, "title": "Invented flaw", "source": "X", "url": "https://example.com/", "vendor": "Acme", "product": "Box"}], "graduated": {}}))
UNLISTED = "CVE-2099-7777"
RECORD = {"cveMetadata": {"cveId": UNLISTED, "state": "PUBLISHED", "datePublished": "2099-01-01T00:00:00"},
          "containers": {"cna": {"providerMetadata": {"shortName": "acme"}, "descriptions": [{"lang": "en", "value": "An invented flaw."}],
                                 "metrics": [{"cvssV3_1": {"version": "3.1", "baseScore": 7.5, "baseSeverity": "HIGH"}}]}}}
PORT = 8743
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
EXPECTED_404 = ("/data/status.json", "/feeds/vendors.json")


def until(fn, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if fn():
            return True
        time.sleep(0.1)
    return False


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for w, theme, look in ((1280, "light", None), (360, "dark", None), (1280, "dark", "terminal")):
            tag = f"[{w} {look or theme}]"
            ctx = br.new_context(viewport={"width": w, "height": 900}, color_scheme=theme)
            outside, errs = [], []
            ctx.route("https://api.first.org/**", lambda r: (outside.append(r.request.url), r.fulfill(status=200, content_type="application/json",
                body=json.dumps({"status": "OK", "data": [{"cve": UNLISTED, "epss": "0.211000000", "percentile": "0.962000000", "date": TODAY}]}))))
            ctx.route("https://raw.githubusercontent.com/**", lambda r: (outside.append(r.request.url), r.fulfill(status=200, content_type="application/json", body=json.dumps(RECORD))))
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(EXPECTED_404) and errs.append(f"{r.status} {r.url}"))
            pg.on("request", lambda r: not r.url.startswith(B) and not r.url.startswith(("https://api.first.org", "https://raw.githubusercontent.com")) and outside.append(r.url))
            pg.goto(B)
            if look: pg.evaluate("localStorage.setItem('threat-radar.look.v1', 'terminal')")

            # Exploited: chips, sort, details
            pg.goto(B + "exploited/"); pg.wait_for_load_state("load")
            ok(f"{tag} Exploited: chips on rows", until(lambda: pg.locator("#entries .score").count() > 0))
            # A1: the (i) next to Sort opens on click (phones have no hover) and explains both scores
            # Only the (i) opens it: hovering or clicking the menu itself must not.
            pg.hover("#sort")
            ok(f"{tag} A1: hovering the Sort menu doesn't open the tip", not pg.locator("#sort-tip").is_visible())
            ok(f"{tag} A1: the (i) is not inside the menu's label", pg.locator("label:has(#sort-label .info-tip), label:has(.info-tip) >> nth=0").count() == 0
               or pg.locator("label .info-tip").count() == 0)
            pg.click("#sort-label .info-tip")
            sb, sa, menu = pg.locator("#sort-tip").bounding_box(), pg.locator("#sort-label").bounding_box(), pg.locator("#sort").bounding_box()
            ok(f"{tag} A1: Sort bubble above its label, on screen, never over the menu", sb and sb["y"] + sb["height"] <= sa["y"]
               and sb["x"] >= 0 and sb["x"] + sb["width"] <= w and sb["y"] + sb["height"] <= menu["y"])
            ok(f"{tag} A1: Sort (i) explains EPSS and CVSS", until(lambda: pg.locator("#sort-tip").is_visible())
               and "chance that attackers will exploit" in pg.inner_text("#sort-tip") and "0 (minor) to 10" in pg.inner_text("#sort-tip"))
            pg.keyboard.press("Escape")
            ok(f"{tag} A1: chips explain themselves on hover", pg.get_attribute("#entries .score >> nth=0", "title").startswith("EPSS is the chance"))
            # A2: "Likely exploited (EPSS 10%+)": the fixture has two CVEs at 10%+ in KEV (OLD 97%); the rest are below
            total = pg.inner_text("#result-count")
            pg.hover("#likely")
            ok(f"{tag} A2: hovering the checkbox doesn't open its tip", not pg.locator("#likely-tip").is_visible())
            pg.check("#likely")
            ok(f"{tag} A2: only EPSS 10%+ left", until(lambda: pg.locator("#entries > li").count() == 1)
               and OLD in pg.inner_text("#entries li:first-child .entry__cve"))
            pg.click("#likely-tip-slot .info-tip")
            lb, lw = pg.locator("#likely-tip").bounding_box(), pg.locator(".toggle-tip").bounding_box()
            ok(f"{tag} A2: its (i) explains the 10% line, on screen", "10% or more" in pg.inner_text("#likely-tip") and lb["x"] >= 0 and lb["x"] + lb["width"] <= w)
            pg.keyboard.press("Escape")
            pg.fill("#q", "zzzz-nothing-matches")  # "Clear filters" shows when nothing matches
            until(lambda: pg.locator("#clear").is_visible())
            pg.click("#clear")
            ok(f"{tag} A2: Clear filters unticks it", until(lambda: not pg.is_checked("#likely")) and until(lambda: pg.inner_text("#result-count") == total))
            pg.select_option("#sort", "epss")
            ok(f"{tag} Exploited: Most likely exploited puts the 97% one first", until(lambda: OLD in pg.inner_text("#entries li:first-child .entry__cve"))
               and "EPSS 97%" in pg.inner_text("#entries li:first-child") and "critical 9.8" in pg.inner_text("#entries li:first-child")
               and "most likely exploited first" in pg.inner_text("#result-count"))
            ok(f"{tag} Exploited: band colours", pg.locator("#entries li:first-child .score--high").count() == 2)
            pg.click("#entries li:first-child button")
            ok(f"{tag} Exploited: details show the scores in full", until(lambda: "97% in the next 30 days" in pg.inner_text("#detail-epss"))
               and "higher than 99% of all CVEs" in pg.inner_text("#detail-epss")
               and pg.inner_text("#detail-cvss") == "critical 9.8 · CVSS 3.1, scored by microsoft")
            # Hover first: opening the tip must not resize or scroll the details panel, and the bubble must be on screen.
            before = pg.evaluate("(() => { const d = document.getElementById('detail'); return [d.clientWidth, d.scrollHeight]; })()")
            pg.hover("#detail-epss-label .info-tip")
            after = pg.evaluate("(() => { const d = document.getElementById('detail'); return [d.clientWidth, d.scrollHeight]; })()")
            bub = pg.locator("#detail-epss-tip").bounding_box()
            dlg = pg.locator("#detail").bounding_box()
            ok(f"{tag} A1: hovering the details (i) doesn't resize the panel ({before} → {after})", before == after)
            ok(f"{tag} A1: its bubble shows inside the panel, under its label", pg.locator("#detail-epss-tip").is_visible() and bub
               and bub["x"] >= dlg["x"] and bub["x"] + bub["width"] <= dlg["x"] + dlg["width"]
               and abs(bub["y"] - pg.locator("#detail-epss-label").bounding_box()["y"]) < 60)
            pg.mouse.move(0, 0)
            pg.click("#detail-epss-label .info-tip")
            ok(f"{tag} A1: details (i) for EPSS opens on click", until(lambda: pg.locator("#detail-epss-tip").is_visible()))
            pg.keyboard.press("Escape")
            pg.keyboard.press("Escape")
            pg.select_option("#sort", "new")
            ok(f"{tag} Exploited: newest first again", until(lambda: NEW in pg.inner_text("#entries li:first-child .entry__cve")))
            if w == 1280: pg.locator("#entries").screenshot(path=f"/tmp/scores-list-{look or theme}.png")

            # Watch list and Today
            pg.goto(B + "watch/"); pg.wait_for_load_state("load")
            ok(f"{tag} watch list: chips", until(lambda: "EPSS 15%" in pg.inner_text("#watch-list") and "high 8.1" in pg.inner_text("#watch-list")))
            pg.click("#watch-list .info-tip >> nth=0")
            ok(f"{tag} A1: watch list (i) next to the chips", until(lambda: pg.locator("[id^='score-tip-']").first.is_visible()))
            pg.keyboard.press("Escape")
            pg.goto(B); pg.wait_for_load_state("load")
            ok(f"{tag} Today box: chips", until(lambda: "EPSS 15%" in pg.inner_text("#today-watch-list")))

            # Lookup: a listed CVE at once, nothing outside
            n_out = len(outside)
            pg.goto(f"{B}cve/?id={OLD}"); pg.wait_for_load_state("load")
            ok(f"{tag} lookup (listed): scores at once", until(lambda: "97% in the next 30 days" in pg.inner_text("#cve-answer")) and len(outside) == n_out)
            pg.click(".cve-scores dt .info-tip >> nth=1")
            ok(f"{tag} A1: lookup (i) for CVSS", until(lambda: pg.locator("#cve-cvss-tip").is_visible()) and "0 (minor) to 10" in pg.inner_text("#cve-cvss-tip"))
            if w == 1280: pg.screenshot(path=f"/tmp/scores-tip-{look or theme}.png")
            tipbox, anchor = pg.locator("#cve-cvss-tip").bounding_box(), pg.locator(".cve-scores dt .info-tip >> nth=1").bounding_box()
            ok(f"{tag} A1: lookup bubble right under its (i)", 0 <= tipbox["y"] - (anchor["y"] + anchor["height"]) < 30
               and tipbox["x"] + tipbox["width"] <= w)
            pg.keyboard.press("Escape")
            pg.goto(f"{B}cve/?id=CVE-2099-9001"); pg.wait_for_load_state("load")
            ok(f"{tag} lookup (watch list, not in KEV): scores at once, plain button", until(lambda: "high 8.1" in pg.inner_text("#cve-answer"))
               and pg.inner_text(".cve-record button").lower() == "get the description from the cve list")  # Terminal shows it in lower case
            # Lookup: an unlisted CVE gets them only from the button
            pg.goto(f"{B}cve/?id={UNLISTED}"); pg.wait_for_load_state("load")
            until(lambda: pg.locator(".cve-record button").count() == 1)
            ok(f"{tag} lookup (unlisted): nothing sent before the click", len(outside) == n_out
               and pg.inner_text(".cve-record button").lower() == "get the description and risk scores")
            pg.click(".cve-record button")
            ok(f"{tag} lookup (unlisted): EPSS from FIRST and CVSS from the record after the click",
               until(lambda: "21% in the next 30 days" in pg.inner_text("#cve-answer")) and "high 7.5 · CVSS 3.1, scored by acme" in pg.inner_text("#cve-answer")
               and "An invented flaw." in pg.inner_text("#cve-answer"))
            ok(f"{tag} lookup: only FIRST and the CVE list were asked", all(u.startswith(("https://api.first.org/data/v1/epss?cve=", "https://raw.githubusercontent.com/CVEProject/")) for u in outside))
            if w == 1280: pg.locator("#cve-answer").screenshot(path=f"/tmp/scores-lookup-{look or theme}.png")
            ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            ok(f"{tag} no errors", not errs) or print(tag, errs[:3])
            ctx.close()
        br.close()
finally:
    srv.terminate()
    for f in ("scores.json", "watchlist.json"):
        (SITE / "data" / f).unlink(missing_ok=True)
print("\n".join(r for r in res if r.startswith("FAIL")))
print(f"{sum(r.startswith('PASS') for r in res)} passed, {sum(r.startswith('FAIL') for r in res)} failed")
sys.exit(1 if any(r.startswith("FAIL") for r in res) else 0)
