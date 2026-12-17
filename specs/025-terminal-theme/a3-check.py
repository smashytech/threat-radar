"""Spec 025 A3 browser check: python3 specs/025-terminal-theme/a3-check.py (needs Playwright).

Today's radar uses the whole circle. watchlist.json is built at deploy, so a stand-in is written from the Sitrep's
own "Not yet exploited:" items of the last 7 days (real data; removed afterwards). Checks, in light, dark and
Terminal at 1280 and 360 px: no sector lines, blips around the whole circle, none overlapping, all inside the
scope, "not yet exploited" drawn as a hollow ring (and in the legend), the legend counts match the blips.
"""
import datetime, glob, json, pathlib, re, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2] / "site"
watch_path = SITE / "data/watchlist.json"
made_watch = not watch_path.exists()
if made_watch:
    kev = {e["cveID"] for e in json.loads((SITE / "data/kev.json").read_text())}
    today = datetime.date.today(); seen = {}
    for f in sorted(glob.glob(str(SITE / "data/sitrep/2*.json"))):
        d = json.loads(pathlib.Path(f).read_text())
        if (today - datetime.date.fromisoformat(d["date"])).days > 6:
            continue
        for it in d["items"]:
            if re.match(r"\s*not\s+yet\s+exploited\s*:", it["title"], re.I):
                for c in [c for c in it.get("cves", []) if c not in kev][:1]:
                    seen.setdefault(c, {"cve": c, "since": d["date"], "latest": d["date"], "title": it["title"]})["latest"] = d["date"]
    watch_path.write_text(json.dumps({"entries": sorted(seen.values(), key=lambda e: e["since"], reverse=True), "graduated": {}}))

srv = subprocess.Popen([sys.executable, "-m", "http.server", "8797", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)
DEPLOY_ONLY = ("/data/scores.json", "/data/status.json", "/feeds/vendors.json")

try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for width in (1280, 360):
            for scheme, look in (("dark", None), ("light", None), ("dark", "terminal")):
                tag = f"[{width} {scheme}{' terminal' if look else ''}]"
                ctx = br.new_context(viewport={"width": width, "height": 1000}, color_scheme=scheme)
                if look:
                    ctx.add_init_script("try{localStorage.setItem('threat-radar.look.v1','terminal')}catch(e){}")
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(DEPLOY_ONLY) and errs.append(f"{r.status} {r.url}"))
                pg.goto("http://localhost:8797/"); pg.wait_for_selector("#crt-radar-scope .crt-radar__dot"); time.sleep(0.6)
                dots = pg.evaluate("""[...document.querySelectorAll('#crt-radar-scope .crt-radar__blip')].map(b => {
                    const c = b.querySelector('.crt-radar__dot'); const cs = getComputedStyle(c);
                    return { kind: [...b.classList].find(k => k.startsWith('crt-radar__blip--')).slice(17),
                             x: +c.getAttribute('cx'), y: +c.getAttribute('cy'), r: +c.getAttribute('r'),
                             fill: cs.fill, stroke: cs.stroke }; })""")
                ok(f"{tag} no sector lines", pg.locator("#crt-radar-scope .crt-radar__spoke").count() == 0)
                ok(f"{tag} blips drawn ({len(dots)})", len(dots) > 0)
                over = [(a, b) for i, a in enumerate(dots) for b in dots[i + 1:] if ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5 < a["r"] + b["r"]]
                ok(f"{tag} no overlapping blips", not over)
                ok(f"{tag} all inside the scope", all((d["x"] ** 2 + d["y"] ** 2) ** 0.5 + d["r"] <= 100.01 for d in dots))
                kev = [d for d in dots if d["kind"] == "kev"]
                if len(kev) >= 8:
                    ok(f"{tag} exploited blips use the whole circle", len({(d["x"] > 0, d["y"] > 0) for d in kev}) == 4)
                watch = [d for d in dots if d["kind"] == "watch"]
                ok(f"{tag} not yet exploited = hollow rings ({len(watch)})", watch and all(d["fill"] != d["stroke"] for d in watch))
                ok(f"{tag} legend: hollow ring for not yet exploited",
                   pg.evaluate("getComputedStyle(document.querySelector('.crt-radar__key--watch'), '::before').content").startswith('"○"'))
                counts = pg.locator("#crt-radar-legend .crt-radar__count").all_inner_texts()
                ok(f"{tag} legend counts match the blips", counts == [str(len(kev)), str(len(watch)), str(len([d for d in dots if d['kind'] == 'gang']))])
                ok(f"{tag} no errors", not errs)
                if errs: print(tag, errs[:3])
                if width == 1280:
                    box = pg.locator(".crt-radar").first.bounding_box()
                    pg.screenshot(path=f"/tmp/025a3-{scheme}{'-terminal' if look else ''}.png",
                                  clip={"x": box["x"] - 10, "y": box["y"] - 10, "width": box["width"] + 20, "height": box["height"] + 20})
                ctx.close()
        br.close()
finally:
    srv.terminate()
    if made_watch:
        watch_path.unlink(missing_ok=True)

fails = [r for r in res if r.startswith("FAIL")]
print(len(res) - len(fails), "pass;", len(fails), "fail"); print("\n".join(fails))
