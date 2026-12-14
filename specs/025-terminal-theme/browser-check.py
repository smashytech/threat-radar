"""Spec 025 browser check (AC-4). Run: python3 specs/025-terminal-theme/browser-check.py
status.json, watchlist.json, scores.json and feeds/vendors.json are built at deploy; a local 404 for them is expected,
so a fixture watch list is written here (gitignored) and removed afterwards."""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
for script in ("build_recent.py", "build_breach_stats.py", "build_cve_news.py", "build_adversaries.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, stdout=subprocess.DEVNULL)
KEV = json.loads((SITE / "data/kev-recent.json").read_text())
TODAY = time.strftime("%Y-%m-%d")
(SITE / "data/watchlist.json").write_text(json.dumps({"entries": [
    {"cve": "CVE-2099-9001", "since": TODAY, "latest": TODAY, "title": "Invented flaw", "source": "X", "url": "https://example.com/", "vendor": "Acme", "product": "Box"}], "graduated": {}}))
PAGES = ["", "exploited/", "cve/", "watch/", "sitrep/", "breaches/", "adversaries/", "feeds/"]
PORT = 8736
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
EXPECTED_404 = ("/data/status.json", "/feeds/vendors.json", "/data/scores.json")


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
        for w in (360, 1280):
            ctx = br.new_context(viewport={"width": w, "height": 900})
            pg = ctx.new_page()
            errs, ext = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource") and errs.append(m.text))
            pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(EXPECTED_404) and errs.append(f"{r.status} {r.url}"))
            pg.on("request", lambda r: not r.url.startswith(B) and ext.append(r.url))
            pg.goto(B); pg.wait_for_load_state("load")
            ok(f"[{w}] Terminal is off by default; the radar still shows (A2)", pg.get_attribute("html", "data-look") is None
               and until(lambda: pg.locator("#crt-radar .crt-radar__blip").count() > 0) and pg.locator("#crt-radar").is_visible())
            pg.click("[data-look-toggle]")
            ok(f"[{w}] >_ turns it on and is pressed", pg.get_attribute("html", "data-look") == "terminal"
               and pg.get_attribute("[data-look-toggle]", "aria-pressed") == "true")
            ok(f"[{w}] the radar draws after switching on", until(lambda: pg.locator("#crt-radar .crt-radar__blip").count() > 0))
            for path in PAGES:
                tag = f"[{w}] /{path}"
                pg.goto(B + path); pg.wait_for_load_state("load")
                ok(f"{tag} remembered: Terminal on", pg.get_attribute("html", "data-look") == "terminal")
                bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                font = pg.evaluate("getComputedStyle(document.body).fontFamily")
                ok(f"{tag} green-black background, monospace font", bg == "rgb(3, 17, 3)" and "JetBrains Mono" in font.split(",")[0])
                ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                # The scanline layer must not catch clicks: the element under the header's >_ button is the button.
                ok(f"{tag} scanlines don't block clicks", pg.evaluate(
                    "(() => { const b = document.querySelector('[data-look-toggle]').getBoundingClientRect();"
                    " const e = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2); return !!e.closest('[data-look-toggle]'); })()"))
            pg.goto(B); pg.wait_for_load_state("load")
            until(lambda: pg.locator("#crt-radar .crt-radar__blip").count() > 0)
            kinds = {k: pg.locator(f".crt-radar__blip--{k}").count() for k in ("kev", "watch", "gang")}
            week = sum(1 for e in KEV if (time.mktime(time.strptime(TODAY, "%Y-%m-%d")) - time.mktime(time.strptime(e["dateAdded"], "%Y-%m-%d"))) / 86400 <= 6)  # this week: today and the 6 days before
            ok(f"[{w}] radar: {kinds} (KEV this week: {week})", kinds["kev"] == min(week, 20) and kinds["watch"] == 1 and 1 <= kinds["gang"] <= 6)
            ok(f"[{w}] radar: legend and list match", pg.locator(".crt-radar__key--kev .crt-radar__count").inner_text() == str(kinds["kev"])
               and pg.locator("#crt-radar-list li").count() == sum(kinds.values()))
            first = pg.locator(".crt-radar__blip--kev").first
            ok(f"[{w}] radar: blips have names and links", (first.get_attribute("aria-label") or "").startswith("CVE-")
               and first.get_attribute("href").startswith("exploited/#CVE-"))
            pg.keyboard.press("Tab")
            first.focus()
            ok(f"[{w}] radar: keyboard focus shows the label", pg.locator(".crt-radar__label").is_visible()
               and first.get_attribute("href").split("#")[1] in pg.inner_text(".crt-radar__label"))
            box = pg.locator(".crt-radar__scope").bounding_box()
            ok(f"[{w}] radar: {round(box['width'])} px wide and square", round(box["width"]) == round(box["height"]) == (280 if w < 760 else 320))
            below = pg.locator(".glance").bounding_box()
            radar = pg.locator("#crt-radar").bounding_box()
            ok(f"[{w}] radar: nothing overlaps it", radar["height"] >= box["height"] and (w >= 760 or below["y"] >= radar["y"] + radar["height"]))
            pg.click("#crt-radar-more summary")
            rows = pg.locator(".crt-radar-list__row")
            ok(f"[{w}] list: one short line per item, full sentence kept as its name", rows.count() == sum(kinds.values())
               and all(round(rows.nth(n).bounding_box()["height"]) <= 30 for n in range(rows.count()))
               and (rows.first.get_attribute("aria-label") or "").startswith("CVE-"))
            ok(f"[{w}] list: spans the full width under the headline", pg.locator("#crt-radar-more").bounding_box()["width"] > (300 if w < 760 else 900))
            pg.locator("#crt-radar-more").screenshot(path=f"/tmp/radar-list-{w}.png")
            pg.click("#crt-radar-more summary")
            pg.screenshot(path=f"/tmp/terminal-today-{w}.png")
            href = pg.locator(".crt-radar__blip--gang").first.get_attribute("href")
            pg.locator(".crt-radar__blip--gang").first.click(force=True)  # a real click; dispatch_event does not follow SVG links
            ok(f"[{w}] radar: a gang blip opens its profile", until(lambda: "adversaries/group/?g=" in pg.url) and pg.url.endswith(href))
            pg.goto(B); pg.wait_for_load_state("load")
            pg.click("[data-theme-toggle]")
            ok(f"[{w}] light/dark turns Terminal off", pg.get_attribute("html", "data-look") is None)
            pg.goto(B + "exploited/"); pg.wait_for_load_state("load")
            ok(f"[{w}] Exploited: the shared radar, smaller", until(lambda: pg.locator("#radar .crt-radar__blip").count() > 0)
               and round(pg.locator("#radar").bounding_box()["width"]) == (160 if w < 760 else 200))
            ok(f"[{w}] no errors", not errs) or print(w, errs[:3])
            ok(f"[{w}] no request leaves the site", not ext) or print(ext[:3])
            ctx.close()
        # A2: the radar in light, dark and Terminal, on Today and Exploited; Exploited's blips open entries and ring the stack.
        STACK = json.dumps({"v": 1, "active": "My stack", "lastSeen": None, "presets": [{"name": "My stack", "myStackOnly": False, "vendors": {"Microsoft": []}}]})
        fills = {}
        for theme, look in (("light", None), ("dark", None), ("dark", "terminal")):
            name = look or theme
            ctx = br.new_context(viewport={"width": 1280, "height": 900}, color_scheme=theme)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(B)
            pg.evaluate(f"localStorage.setItem('threat-radar.presets.v1', {json.dumps(STACK)})")
            if look: pg.evaluate("localStorage.setItem('threat-radar.look.v1', 'terminal')")
            pg.goto(B); pg.wait_for_load_state("load")
            ok(f"[{name}] Today: radar drawn", until(lambda: pg.locator("#crt-radar .crt-radar__blip").count() > 0))
            fills[name] = pg.evaluate("getComputedStyle(document.querySelector('.crt-radar__glass')).fill")
            pg.locator("#crt-radar").screenshot(path=f"/tmp/a2-today-{name}.png")
            pg.goto(B + "exploited/"); pg.wait_for_load_state("load")
            ok(f"[{name}] Exploited: radar drawn", until(lambda: pg.locator("#radar .crt-radar__blip").count() > 0))
            ringed = pg.locator("#radar .crt-radar__mine").count()
            ms = pg.locator("#radar .crt-radar__blip--mine").count()
            ok(f"[{name}] Exploited: stack blips ringed ({ringed})", ringed == ms)
            pg.locator(".masthead__inner").screenshot(path=f"/tmp/a2-exploited-{name}.png")
            blip = pg.locator("#radar .crt-radar__blip").first
            cve = blip.get_attribute("href")[1:]
            blip.focus(); pg.keyboard.press("Enter")  # exact: a click at a crowded spot can land on a neighbour
            ok(f"[{name}] Exploited: a blip opens its entry", until(lambda: pg.locator("#detail[open]").count() == 1)
               and pg.inner_text("#detail-cve") == cve)
            ok(f"[{name}] no errors", not errs) or print(name, errs[:3])
            ctx.close()
        ok(f"the radar's colours follow the look: {fills}", len(set(fills.values())) == 3)

        ctx = br.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.goto(B); pg.evaluate("localStorage.setItem('threat-radar.look.v1', 'terminal')"); pg.goto(B)
        until(lambda: pg.locator(".crt-radar__sweep").count() > 0)
        ok("reduced motion: the arm stands still", pg.evaluate("getComputedStyle(document.querySelector('.crt-radar__sweep')).animationName") == "none")
        br.close()
finally:
    srv.terminate()
    (SITE / "data/watchlist.json").unlink(missing_ok=True)
print("\n".join(r for r in res if r.startswith("FAIL")))
print(f"{sum(r.startswith('PASS') for r in res)} passed, {sum(r.startswith('FAIL') for r in res)} failed")
sys.exit(1 if any(r.startswith("FAIL") for r in res) else 0)
