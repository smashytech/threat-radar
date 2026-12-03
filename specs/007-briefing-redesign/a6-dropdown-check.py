"""007 A6 browser check: python3 specs/007-briefing-redesign/a6-dropdown-check.py (needs Playwright)."""
import subprocess, time, sys, pathlib
SITE = str(pathlib.Path(__file__).resolve().parents[2] / "site")
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8720", "-d", SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); B = "http://localhost:8720/"; res = []
def ok(n, c): res.append(("PASS " if c else "FAIL ") + n)
PAGES = ["", "exploited/", "sitrep/?d=2026-12-03", "breaches/", "feeds/", "cve/", "404.html"]
with sync_playwright() as p:
    br = p.chromium.launch()
    for w, theme in [(360, "dark"), (390, "light"), (1280, "dark")]:
        ctx = br.new_context(viewport={"width": w, "height": 800}, color_scheme=theme); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for path in PAGES:
            pg.goto(B + path, wait_until="commit"); pg.wait_for_load_state("load"); time.sleep(.3); pg.wait_for_selector(".site-nav__toggle")
            tops = pg.eval_on_selector_all(".site-nav > *", "els => els.map(e => Math.round(e.getBoundingClientRect().top))")
            ok(f"[{w}] /{path} menu on one line", len(set(tops)) == 1)
            ok(f"[{w}] /{path} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            pg.click(".site-nav__toggle")
            ok(f"[{w}] /{path} opens", pg.is_visible(".site-nav__menu"))
            box = pg.eval_on_selector(".site-nav__menu", "e => { const r = e.getBoundingClientRect(); return [r.left, r.right] }")
            ok(f"[{w}] /{path} menu inside screen", box[0] >= 0 and box[1] <= w)
            # is the top item in the menu really clickable (not covered)?
            ok(f"[{w}] /{path} menu on top", pg.evaluate("""(() => { const a = document.querySelector('.site-nav__menu-link:last-child'); const r = a.getBoundingClientRect();
                return document.elementFromPoint(r.left + r.width/2, r.top + r.height/2)?.closest('.site-nav__menu-link') === a })()"""))
            if path == "exploited/" and w == 360: pg.screenshot(path=f"/tmp/nav-open-{w}.png", clip={"x":0,"y":0,"width":w,"height":260})
            if path == "cve/" and w == 1280: pg.screenshot(path=f"/tmp/nav-open-{w}.png", clip={"x":0,"y":0,"width":900,"height":240})
            pg.keyboard.press("Escape"); ok(f"[{w}] /{path} Escape closes", pg.is_hidden(".site-nav__menu"))
            pg.click(".site-nav__toggle"); pg.mouse.click(w // 2, 3); ok(f"[{w}] /{path} outside click closes", pg.is_hidden(".site-nav__menu"))
        pg.goto(B + "exploited/"); pg.click(".site-nav__toggle"); pg.click("text=CVE lookup"); pg.wait_for_url("**/cve/")
        ok(f"[{w}] CVE lookup link works", pg.locator('.site-nav__link--section').count() == 1)
        pg.click(".site-nav__toggle"); pg.click("text=All exploited"); pg.wait_for_url("**/exploited/")
        ok(f"[{w}] All exploited link works", True)
        pg.goto(B); pg.click(".site-nav__link >> text=Exploited"); pg.wait_for_url("**/exploited/")
        ok(f"[{w}] Exploited still one tap", True)
        if w == 390: pg.goto(B+"cve/"); pg.screenshot(path="/tmp/nav-cve-390.png", clip={"x":0,"y":0,"width":390,"height":130})
        ok(f"[{w}] no page errors", not errs); ctx.close()
    ctx = br.new_context(java_script_enabled=False, viewport={"width": 390, "height": 800}); pg = ctx.new_page(); pg.goto(B + "feeds/")
    pg.click(".site-nav__toggle"); ok("no-JS: menu opens", pg.is_visible(".site-nav__menu"))
    ctx = br.new_context(viewport={"width": 320, "height": 700}); pg = ctx.new_page(); pg.goto(B)
    ok("320px: no sideways scroll (may wrap)", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    pg.click(".site-nav__toggle"); ok("320px: menu inside screen", pg.eval_on_selector(".site-nav__menu", "e => e.getBoundingClientRect().right <= innerWidth"))
    pg.screenshot(path="/tmp/nav-320.png", clip={"x":0,"y":0,"width":320,"height":260})
    br.close()
srv.terminate()
f = [r for r in res if r.startswith("FAIL")]; print(len(res) - len(f), "pass;", len(f), "fail"); print("\n".join(f))
