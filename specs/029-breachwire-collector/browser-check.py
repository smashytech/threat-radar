"""Spec 029 browser check (AC-8): python3 specs/029-breachwire-collector/browser-check.py (needs Playwright).

The Breaches page with the newest stored issue served twice: as it is (email-mirrored: no
"Counted automatically" line, Claim only as a number) and as the collector writes it
(method "collector", claimOnly null: the line shows, Claim only says "not recorded").
The collector version is made up in the browser only (a route), from the stored issue's
numbers; nothing is written. Light, dark and Terminal; 360 and 1280 px; no errors, no
horizontal scroll, no requests to other servers.
"""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2] / "site"
newest = json.loads((SITE / "data/breachwire/index.json").read_text())["issues"][0]["date"]
stored = json.loads((SITE / f"data/breachwire/{newest}.json").read_text())
collector = {**stored, "method": "collector", "quality": {**stored["quality"], "claimOnly": None}}
DEPLOY_ONLY = ("/data/breachwire-stats.json", "/data/breachwire-groups.json", "/data/status.json", "/data/scores.json")

srv = subprocess.Popen([sys.executable, "-m", "http.server", "8782", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
B = "http://localhost:8782/"
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)


def run_case(br, width, scheme, look, as_collector):
    ctx = br.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
    if look:
        ctx.add_init_script("try{localStorage.setItem('threat-radar.look.v1','terminal')}catch(e){}")
    pg = ctx.new_page()
    errs, outside = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource") and errs.append(m.text))
    pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(DEPLOY_ONLY) and errs.append(f"{r.status} {r.url}"))
    pg.on("request", lambda r: not r.url.startswith(B) and outside.append(r.url))
    if as_collector:
        pg.route(f"**/data/breachwire/{newest}.json",
                 lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(collector)))
    pg.goto(B + f"breaches/?d={newest}", wait_until="load")
    pg.wait_for_selector("#quality .quality__fact")
    time.sleep(0.3)
    label = f"{'collector' if as_collector else 'email'} {scheme}{' terminal' if look else ''} {width}px"
    line = pg.locator("#counted-by")
    claim = pg.locator("#quality .quality__fact").nth(1).locator("dd").inner_text()
    if as_collector:
        ok(f"{label}: counted-by line shown", line.is_visible() and "Counted automatically from Ransomware.live and RansomLook" in line.inner_text())
        ok(f"{label}: Claim only says not recorded", claim == "not recorded")
    else:
        ok(f"{label}: no counted-by line", not line.is_visible())
        ok(f"{label}: Claim only is a number", claim.replace(",", "").replace("\u202f", "").isdigit())
    ok(f"{label}: reconciliation still shown", pg.locator("#reconciliation").inner_text().startswith("Reconciliation: "))
    ok(f"{label}: no horizontal scroll", pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
    ok(f"{label}: no errors", not errs)
    ok(f"{label}: nothing from other servers", not outside)
    ctx.close()


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for width in (360, 1280):
            for scheme, look in (("light", False), ("dark", False), ("dark", True)):
                for as_collector in (False, True):
                    run_case(br, width, scheme, look, as_collector)
        br.close()
finally:
    srv.terminate()

print("\n".join(res))
failed = [r for r in res if r.startswith("FAIL")]
print(f"\n{len(res) - len(failed)}/{len(res)} checks passed")
sys.exit(1 if failed else 0)
