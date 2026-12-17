"""Spec 026 A3 browser check: python3 specs/026-risk-scores/a3-check.py (needs Playwright).

The lookup's button asks GitHub (the CVE record) and FIRST.org (EPSS). Here both answers are served by the test:
the real record of CVE-2026-145930 (Linux, no CVSS) saved at /tmp/rec-145930.json, and FIRST's answer for an
unscored CVE. Then: a fresh CVE says why, an old one says plain "Not scored", and a FIRST failure isn't blamed on age.
"""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2] / "site"
REC = json.loads(pathlib.Path("/tmp/rec-145930.json").read_text())
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8791", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)


CVSS = [{"cvssV3_1": {"version": "3.1", "baseScore": 7.8, "baseSeverity": "HIGH", "vectorString": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"}}]


def run(pg, published, first_ok=True, cvss=False, wait=".cve-scores"):
    rec = json.loads(json.dumps(REC)); rec["cveMetadata"]["datePublished"] = published
    if cvss: rec["containers"]["cna"]["metrics"] = CVSS  # test-only score, to reach the "FIRST failed" path
    pg.route("https://raw.githubusercontent.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(rec)))
    pg.route("https://api.first.org/**", (lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"status": "OK", "data": []})))
             if first_ok else (lambda r: r.fulfill(status=503, body="")))
    pg.goto("http://localhost:8791/cve/?id=CVE-2026-145930"); pg.wait_for_selector("#cve-answer .cve-record button")
    pg.locator("#cve-answer .cve-record button").click(); pg.wait_for_selector(f"#cve-answer {wait}")
    pg.wait_for_selector("#cve-answer .cve-record__title")
    return pg.locator("#cve-answer .cve-scores dd").all_inner_texts()


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for w, scheme in ((1280, "dark"), (360, "light")):
            tag = f"[{w} {scheme}]"
            today = time.strftime("%Y-%m-%d", time.gmtime())
            pg = br.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme)
            dd = run(pg, f"{today}T08:00:00.000Z")
            ok(f"{tag} fresh CVE: EPSS says it's too new", dd[0] == "Not scored yet: FIRST scores new CVEs within a day or two")
            ok(f"{tag} no CVSS: names the publisher", dd[1] == "Not scored: the publisher (Linux) gave no CVSS score")
            ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            if w == 1280: pg.screenshot(path="/tmp/026a3.png", full_page=True)
            pg.close()
            pg = br.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme)
            dd = run(pg, "2025-01-01T08:00:00.000Z")
            ok(f"{tag} old CVE: plain 'Not scored' for EPSS", dd[0] == "Not scored")
            pg.close()
            pg = br.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme)
            dd = run(pg, f"{today}T08:00:00.000Z", first_ok=False, cvss=True)
            ok(f"{tag} FIRST failed: EPSS not blamed on age; CVSS shown", dd[0] == "Not scored" and dd[1].startswith("high 7.8"))
            pg.close()
            pg = br.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme)
            run(pg, f"{today}T08:00:00.000Z", first_ok=False, wait=".cve-scores-slot p")
            ok(f"{tag} FIRST failed and no CVSS: 'Couldn't get the risk scores' (unchanged)",
               "Couldn't get the risk scores right now" in pg.inner_text("#cve-answer .cve-scores-slot"))
            pg.close()
        br.close()
finally:
    srv.terminate()
fails = [r for r in res if r.startswith("FAIL")]
print(len(res) - len(fails), "pass;", len(fails), "fail"); print("\n".join(fails))
