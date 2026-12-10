"""H9 browser check: the LinkedIn button in the header. Run: python3 specs/h9-header-check.py"""
import pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[1] / "site"
PAGES = ["", "exploited/", "cve/", "watch/", "sitrep/", "breaches/", "adversaries/", "feeds/"]
PORT = 8734
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for w, theme in [(320, "light"), (360, "dark"), (390, "light"), (1280, "dark")]:
            ctx = br.new_context(viewport={"width": w, "height": 800}, color_scheme=theme)
            pg = ctx.new_page()
            outside = []
            pg.on("request", lambda r: not r.url.startswith(B) and outside.append(r.url))
            for path in PAGES:
                tag = f"[{w} {theme}] /{path}"
                pg.goto(B + path)
                pg.wait_for_load_state("load")
                a, t = pg.locator(".header-linkedin"), pg.locator("[data-theme-toggle]")
                ok(f"{tag} one visible button", a.count() == 1 and a.is_visible())
                ab, tb = a.bounding_box(), t.bounding_box()
                ok(f"{tag} 44x44, left of the toggle, same row", round(ab["width"]) == 44 and round(ab["height"]) == 44
                   and ab["x"] + ab["width"] <= tb["x"] and abs(ab["y"] - tb["y"]) < 2)
                ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                if path == "" and w in (360, 1280):
                    pg.locator(".site-header").screenshot(path=f"/tmp/h9-header-{w}.png")
            ok(f"[{w} {theme}] no request to LinkedIn or elsewhere on load", not outside)
            ctx.close()
        br.close()
finally:
    srv.terminate()
print("\n".join(r for r in res if r.startswith("FAIL")))
print(f"{sum(r.startswith('PASS') for r in res)} passed, {sum(r.startswith('FAIL') for r in res)} failed")
sys.exit(1 if any(r.startswith("FAIL") for r in res) else 0)
