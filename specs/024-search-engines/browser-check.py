"""Spec 024 browser check (AC-3, and the files of AC-2 as served). Run: python3 specs/024-search-engines/browser-check.py
status.json, watchlist.json, scores.json and feeds/vendors.json are built at deploy, so a local 404 for them is expected."""
import json, pathlib, subprocess, sys, time
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
for script in ("build_recent.py", "build_breach_stats.py", "build_cve_news.py", "build_adversaries.py", "build_sitemap.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, stdout=subprocess.DEVNULL)
sit = json.loads((SITE / "data/sitrep/index.json").read_text())["issues"]
bw = json.loads((SITE / "data/breachwire/index.json").read_text())["issues"]
group = json.loads((SITE / "data/adversaries.json").read_text())["groups"][0]["key"]
PORT = 8735
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
canon = lambda pg: pg.eval_on_selector_all('link[rel="canonical"]', "ls => ls.map(l => l.href)")


def wait_canon(pg, test, seconds=10):
    """Poll from here: the site's CSP (no eval) blocks Playwright's wait_for_function."""
    end = time.time() + seconds
    while time.time() < end:
        found = canon(pg)
        if len(found) == 1 and test(found[0]):
            return
        time.sleep(0.1)
try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(("/data/status.json", "/data/watchlist.json", "/feeds/vendors.json", "/data/scores.json")) and errs.append(f"{r.status} {r.url}"))

        ok("robots.txt served", pg.goto(B + "robots.txt").status == 200 and "Sitemap: https://zelin.se/sitemap.xml" in pg.inner_text("body"))
        r = pg.request.get(B + "sitemap.xml")
        locs = [e.text for e in ET.fromstring(r.text()).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        ok(f"sitemap.xml served with {len(locs)} addresses", r.status == 200 and len(locs) == 8 + len(sit) + len(bw) + len(json.loads((SITE / 'data/adversaries.json').read_text())['groups']))

        pg.goto(B); pg.wait_for_load_state("load")
        ld = json.loads(pg.eval_on_selector('script[type="application/ld+json"]', "s => s.textContent"))
        ok("home: structured data parses", ld["name"] == "Threat Radar")
        ok("home: one canonical", canon(pg) == ["https://zelin.se/"])

        for path, key, first, second in [("sitrep/", "d", sit[0]["date"], sit[1]["date"]), ("breaches/", "d", bw[0]["date"], bw[1]["date"])]:
            pg.goto(B + path); wait_canon(pg, lambda h: True)
            ok(f"{path}: bare page canonical is the bare page", canon(pg) == [f"https://zelin.se/{path}"])
            pg.goto(f"{B}{path}?{key}={second}"); wait_canon(pg, lambda h: h.endswith(second))
            ok(f"{path}: an older issue points at itself", canon(pg) == [f"https://zelin.se/{path}?{key}={second}"])
            pg.click(f'a.archive__item[href="?{key}={first}"]'); wait_canon(pg, lambda h: h.endswith(first))
            ok(f"{path}: opening another issue changes it", canon(pg) == [f"https://zelin.se/{path}?{key}={first}"])
            pg.goto(f"{B}{path}?{key}=1999-01-01"); wait_canon(pg, lambda h: True)
            ok(f"{path}: an unknown issue falls back to the bare page", canon(pg) == [f"https://zelin.se/{path}"])

        pg.goto(f"{B}adversaries/group/?g={group}"); wait_canon(pg, lambda h: True)
        ok("group profile: canonical is its own address", canon(pg) == [f"https://zelin.se/adversaries/group/?g={group}"])
        for path in ["exploited/", "cve/", "watch/", "adversaries/", "feeds/"]:
            pg.goto(B + path); pg.wait_for_load_state("load")
            ok(f"{path}: one canonical", canon(pg) == [f"https://zelin.se/{path}"])
        ok("no errors", not errs) or print(errs[:3])
        br.close()
finally:
    srv.terminate()
print("\n".join(res))
fails = [r for r in res if r.startswith("FAIL")]
print(f"\n{len(res) - len(fails)} passed, {len(fails)} failed")
sys.exit(1 if fails else 0)
