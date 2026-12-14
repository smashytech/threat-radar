"""Housekeeping H8 browser check: python3 specs/h8-archive-check.py (needs Playwright; build the derived data first)."""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path(__file__).resolve().parents[1] / "site"
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8771", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
B = "http://localhost:8771/"; res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
PAGES = {"breaches/": "breachwire", "sitrep/": "sitrep"}
with sync_playwright() as p:
    br = p.chromium.launch()
    for w, theme in [(390, "dark"), (1280, "light")]:
        ctx = br.new_context(viewport={"width": w, "height": 900}, color_scheme=theme); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for path, folder in PAGES.items():
            idx = json.loads((SITE / "data" / folder / "index.json").read_text())["issues"]
            tag = f"[{w} {theme} {folder}]"
            pg.goto(B + path, wait_until="commit"); pg.wait_for_load_state("load"); pg.wait_for_selector("#archive li", state="attached")
            # Spec 027: the Sitrep's archive sits folded below the issue; open it as "Archive →" does.
            if pg.locator("#archive-box").count(): pg.evaluate("document.getElementById('archive-box').open = true")
            flat = pg.locator("#archive > li:not(.archive__group)").count()
            nested = pg.locator("#archive .archive__list--nested .archive__item").count()
            ok(f"{tag} 7 flat rows", flat == min(7, len(idx)))
            ok(f"{tag} flat + grouped = all {len(idx)} issues", flat + nested == len(idx))
            months = sorted({i["date"][:7] for i in idx[7:]}, reverse=True)
            ok(f"{tag} one closed group per older month, newest first", pg.locator("#archive > li.archive__group").count() == len(months)
               and pg.locator("#archive details[open]").count() == 0)
            first_summary = pg.locator("#archive .archive__summary").first.inner_text()
            ok(f"{tag} month summary", "issue" in first_summary)
            pg.locator("#archive .archive__summary").first.click()
            ok(f"{tag} a month opens by click", pg.locator("#archive details[open]").count() == 1)
            pg.locator("#archive .archive__summary").first.focus(); pg.keyboard.press("Enter")
            ok(f"{tag} and closes by keyboard", pg.locator("#archive details[open]").count() == 0)
            old = idx[-1]["date"]
            pg.goto(B + path + f"?d={old}", wait_until="commit"); pg.wait_for_load_state("load"); pg.wait_for_selector("#archive li", state="attached")
            cur = pg.locator("#archive [aria-current=page]")
            ok(f"{tag} an old issue ({old}) opens its month and is marked", cur.count() == 1 and cur.is_visible()
               and pg.locator("#archive details[open]").count() == 1)
            ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            if w == 390 and folder == "breachwire":
                pg.goto(B + path, wait_until="commit"); pg.wait_for_load_state("load"); pg.wait_for_selector("#archive li")
                pg.locator("#archive").screenshot(path="/tmp/h8-bw-390.png")
            if w == 1280 and folder == "sitrep":
                pg.locator("#archive").screenshot(path="/tmp/h8-sitrep-1280.png")
        ok(f"[{w}] no page errors", not errs); print(errs[:2]); ctx.close()
    ctx = br.new_context(java_script_enabled=False); pg = ctx.new_page(); pg.goto(B + "breaches/")
    ok("no JS: page still shows its note", pg.locator(".noscript-note").count() >= 1)
    br.close()
srv.terminate()
f = [r for r in res if r.startswith("FAIL")]; print(len(res) - len(f), "pass;", len(f), "fail"); print("\n".join(f))
