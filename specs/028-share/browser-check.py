"""Spec 028 browser check: python3 specs/028-share/browser-check.py (needs Playwright).

The Share button in the Exploited dialog, on the CVE lookup (in KEV and not), on a Sitrep card and for the whole
issue; on a computer (copies), on a touch screen with a share sheet (a stub records what it was given), and with
the clipboard blocked (the manual-copy box). Plus: #item-3 scrolls to card 3. Light, dark, Terminal; 360 and 1280 px.
"""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2] / "site"
kev = json.loads((SITE / "data/kev.json").read_text())
entry = sorted(kev if isinstance(kev, list) else kev["vulnerabilities"], key=lambda v: v["dateAdded"])[-1]
CVE = entry["cveID"]
newest = json.loads((SITE / "data/sitrep/index.json").read_text())["issues"][0]["date"]
issue = json.loads((SITE / f"data/sitrep/{newest}.json").read_text())
DEPLOY_ONLY = ("/data/scores.json", "/data/status.json", "/data/watchlist.json", "/feeds/vendors.json")

srv = subprocess.Popen([sys.executable, "-m", "http.server", "8781", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
B = "http://localhost:8781/"
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)

SHARE_STUB = "window.__shared = []; navigator.share = (d) => { window.__shared.push(d); return Promise.resolve(); };"
BLOCK_CLIP = "Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('blocked')) } });"


def page(br, width, scheme, look=None, touch=False, init=None):
    ctx = br.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                         has_touch=touch, is_mobile=touch)
    if not touch:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=B.rstrip("/"))
    if look:
        ctx.add_init_script("try{localStorage.setItem('threat-radar.look.v1','terminal')}catch(e){}")
    if init:
        ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource") and pg.errs.append(m.text))
    pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(DEPLOY_ONLY) and pg.errs.append(f"{r.status} {r.url}"))
    return ctx, pg


def go(pg, url, sel):
    pg.goto(B + url, wait_until="commit"); pg.wait_for_load_state("load"); pg.wait_for_selector(sel)


def places(pg):
    """Each place: (name, url, selector of the button). Yields after the button is ready."""
    yield "Exploited dialog", f"exploited/#{CVE}", "#detail-share .share-button"
    yield "CVE lookup (in KEV)", f"cve/?id={CVE}", "#cve-answer .share-button"
    yield "CVE lookup (not in KEV)", "cve/?id=CVE-1999-0001", "#cve-answer .share-button"
    yield "Sitrep card 1", "sitrep/", "#item-1 .share-button"
    yield "Sitrep issue", "sitrep/", "#issue-share .share-button"


def expect(name, text):
    if name == "Exploited dialog" or name == "CVE lookup (in KEV)":
        return text.startswith(f"{CVE} · {entry['vulnerabilityName']}") and "Exploited (CISA KEV, added" in text \
            and "Fix by: " in text and text.endswith(f"https://zelin.se/cve/?id={CVE}")
    if name == "CVE lookup (not in KEV)":
        return text.startswith("CVE-1999-0001\n") and text.endswith("https://zelin.se/cve/?id=CVE-1999-0001")
    if name == "Sitrep card 1":
        return issue["items"][0]["description"] in text and text.endswith(f"https://zelin.se/sitrep/?d={newest}#item-1")
    if name == "Sitrep issue":
        return text.startswith("Cyber Sitrep · ") and issue["tldr"] in text and text.endswith(f"https://zelin.se/sitrep/?d={newest}")
    return False


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for width, scheme, look in ((1280, "dark", None), (1280, "light", None), (360, "dark", "terminal"), (360, "light", None)):
            tag = f"[{width} {scheme}{' terminal' if look else ''}]"
            # 1. A computer: copies, says so
            ctx, pg = page(br, width, scheme, look)
            for name, url, sel in places(pg):
                go(pg, url, sel)
                pg.locator(sel).click()
                time.sleep(0.3)
                text = pg.evaluate("navigator.clipboard.readText()")
                ok(f"{tag} {name}: copies the summary", expect(name, text) and "undefined" not in text and "\n\n" not in text)
                ok(f"{tag} {name}: says Copied ✓", "Copied ✓" in pg.locator(sel).inner_text())
                ok(f"{tag} {name}: no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                if width == 1280 and scheme == "dark" and name in ("Exploited dialog", "Sitrep card 1"):
                    pg.screenshot(path=f"/tmp/028-{name.split()[0].lower()}.png")
            ok(f"{tag} no page errors (copy)", not pg.errs)
            if pg.errs: print(tag, pg.errs[:3])
            ctx.close()
            # 2. A touch screen with a share sheet
            ctx, pg = page(br, width, scheme, look, touch=True, init=SHARE_STUB)
            for name, url, sel in places(pg):
                go(pg, url, sel)
                pg.locator(sel).click()
                time.sleep(0.2)
                shared = pg.evaluate("window.__shared")
                ok(f"{tag} {name}: share sheet gets the summary", len(shared) == 1 and expect(name, shared[0]["text"]) and shared[0].get("title"))
            ok(f"{tag} no page errors (share sheet)", not pg.errs)
            ctx.close()
            # 3. The clipboard blocked: the manual-copy box
            ctx, pg = page(br, width, scheme, look, init=BLOCK_CLIP)
            go(pg, "sitrep/", "#item-2 .share-button")
            pg.locator("#item-2 .share-button").click()
            box = pg.locator("#item-2 .share-box__text")
            ok(f"{tag} clipboard blocked: box with the text, selected", box.is_visible() and issue["items"][1]["description"] in box.input_value()
               and box.input_value().endswith("#item-2") and pg.evaluate("document.activeElement.classList.contains('share-box__text')"))
            pg.locator("#item-2 .share-box__close").click()
            ok(f"{tag} the box closes", pg.locator("#item-2 .share-box").count() == 0)
            ok(f"{tag} no sideways scroll with the box", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            # 4. A shared link to a card
            go(pg, f"sitrep/?d={newest}#item-3", "#item-3")
            time.sleep(0.3)
            ok(f"{tag} #item-3 scrolls to card 3 and marks it",
               pg.evaluate("(() => { const r = document.getElementById('item-3').getBoundingClientRect(); return r.top >= 0 && r.top < innerHeight; })()")
               and "sf-card--target" in pg.get_attribute("#item-3", "class"))
            ok(f"{tag} no page errors (blocked, link)", not pg.errs)
            if pg.errs: print(tag, pg.errs[:3])
            ctx.close()
        br.close()
finally:
    srv.terminate()

fails = [r for r in res if r.startswith("FAIL")]
print(len(res) - len(fails), "pass;", len(fails), "fail")
print("\n".join(fails))
