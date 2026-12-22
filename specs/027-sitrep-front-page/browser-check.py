"""Spec 027 browser check: python3 specs/027-sitrep-front-page/browser-check.py (needs Playwright).

Serves site/ locally and checks the Sitrep front page on the newest and an older issue, in light,
dark and Terminal, at 360 and 1280 px. scores.json is built at deploy, so when it's missing locally
a clearly fake test file is written for the severity-chip check and removed afterwards.
"""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[2] / "site"
sys.path.insert(0, str(SITE.parent / "scripts"))
idx = json.loads((SITE / "data/sitrep/index.json").read_text())["issues"]
dates = [i["date"] for i in idx]
newest, older = dates[0], dates[-1]
issue = json.loads((SITE / f"data/sitrep/{newest}.json").read_text())

scores_path = SITE / "data/scores.json"
fake_scores = not scores_path.exists()
cves = [c for item in issue["items"] for c in item.get("cves", [])]
if fake_scores:  # test-only values, never committed (scores.json is gitignored)
    scores_path.write_text(json.dumps({"epssDate": "2000-01-01", "scores": {c: {"epss": 0.5, "pct": 0.9, "cvss": 9.9, "sev": "critical"} for c in cves[:1]}}))

srv = subprocess.Popen([sys.executable, "-m", "http.server", "8772", "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
B = "http://localhost:8772/sitrep/"
res = []
ok = lambda n, c: res.append(("PASS " if c else "FAIL ") + n)


def load(pg, url):
    pg.goto(url, wait_until="commit"); pg.wait_for_load_state("load")
    pg.wait_for_selector("#items .sf-card")
    for _ in range(40):  # strict CSP: poll from Python, not wait_for_function
        if pg.locator(".cve-chip--kev").count() or not cves:
            break
        time.sleep(0.1)


def rect(pg, el_id):
    """Position on the page (not the viewport), so scrolling doesn't matter."""
    return pg.evaluate("""id => { const r = document.getElementById(id).getBoundingClientRect();
      return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height }; }""", el_id)


try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        for width in (360, 1280):
            for scheme, look in (("light", None), ("dark", None), ("dark", "terminal")):
                ctx = br.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
                if look:
                    ctx.add_init_script("try{localStorage.setItem('threat-radar.look.v1','terminal')}catch(e){}")
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "404" not in m.text else None)
                tag = f"[{width} {scheme}{' terminal' if look else ''}]"
                load(pg, B)
                ok(f"{tag} week eyebrow", pg.locator("#sf-week").inner_text().upper().startswith("CYBER SITREP · WEEK "))
                ok(f"{tag} date headline has no year", newest[:4] not in pg.locator("#issue-heading").inner_text())
                tabs = pg.locator("#day-tabs .sf-day")
                ok(f"{tag} 5+ day tabs", tabs.count() >= 5)
                ok(f"{tag} exactly one current tab, for the newest issue",
                   pg.locator("#day-tabs [aria-current=page]").count() == 1
                   and pg.locator("#day-tabs [aria-current=page]").get_attribute("href") == f"?d={newest}")
                ok(f"{tag} empty days aren't links", all(pg.locator("#day-tabs .sf-day--empty").nth(i).evaluate("e => e.tagName") == "SPAN"
                                                          for i in range(pg.locator("#day-tabs .sf-day--empty").count())))
                ok(f"{tag} lead TL;DR shown", pg.locator("#tldr").inner_text().strip() == issue["tldr"].strip())
                n_steps = pg.locator("#action .sf-action__list li").count()
                ok(f"{tag} action box numbered ({n_steps} steps)", n_steps >= 2 and pg.locator("#action-box.sf-action--needed").count() == 1)
                em = pg.locator("#emerging .sf-emerging__item")
                ok(f"{tag} emerging items have descriptions", em.count() == len(issue["emerging"])
                   and all(pg.locator("#emerging .sf-emerging__desc").nth(i).inner_text().strip() for i in range(em.count())))
                ok(f"{tag} {len(issue['items'])} cards", pg.locator("#items .sf-card").count() == len(issue["items"]))
                titles = pg.locator(".sf-card__title").all_inner_texts()
                ok(f"{tag} no marker or flag left in titles", not any(t.lower().startswith("not yet exploited") or t.startswith("🇸🇪") for t in titles))
                n_notyet = sum(1 for i in issue["items"] if i["title"].lower().startswith("not yet exploited"))
                n_nordic = sum(1 for i in issue["items"] if i["title"][:2] in ("🇸🇪", "🇳🇴", "🇩🇰", "🇫🇮", "🇮🇸"))
                ok(f"{tag} {n_notyet} 'Not yet exploited' chips", pg.locator(".badge--notyet").count() == n_notyet)
                ok(f"{tag} {n_nordic} Nordic chips", pg.locator(".badge--nordic").count() == n_nordic)
                ok(f"{tag} In KEV chips", not cves or pg.locator(".cve-chip--kev").count() >= 1)
                ok(f"{tag} severity chip from scores", pg.locator(".sf-card__tags .score").count() >= (1 if cves else 0))
                ok(f"{tag} archive starts closed", not pg.locator("#archive-box").evaluate("e => e.open"))
                pg.locator("#archive-link").click(); time.sleep(0.2)
                ok(f"{tag} 'Archive →' opens it", pg.locator("#archive-box").evaluate("e => e.open") and pg.locator("#archive .archive__item").first.is_visible())
                ok(f"{tag} no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                box_new, head_new, lead_y = rect(pg, "sf-days"), rect(pg, "issue-heading"), rect(pg, "tldr-box")["y"]
                # A1 (owner, 22 Dec): a visible "TL;DR" label, styled like "Action needed today", accent colour.
                tl, act = rect(pg, "tldr-h"), rect(pg, "action-h")
                tl_css = pg.evaluate("""() => { const a = getComputedStyle(document.getElementById('tldr-h')),
                  b = getComputedStyle(document.getElementById('action-h')), h = document.querySelector('.sf-head__kicker, .sf-head__eyebrow, .sf-kicker');
                  return { text: document.getElementById('tldr-h').innerText.trim(), size: a.fontSize, b_size: b.fontSize,
                           family: a.fontFamily === b.fontFamily, color: a.color, b_color: b.color, accent: getComputedStyle(document.body).getPropertyValue('--accent') }; }""")
                ok(f"{tag} A1: TL;DR label visible", pg.locator("#tldr-h").is_visible() and tl["width"] > 10 and tl_css["text"].upper() == "TL;DR")
                ok(f"{tag} A1: same size and face as the action label", tl_css["size"] == tl_css["b_size"] and tl_css["family"])
                ok(f"{tag} A1: not red (accent, not the alert colour)", tl_css["color"] != tl_css["b_color"])
                ok(f"{tag} A1: label sits above the summary", tl["y"] + tl["height"] <= rect(pg, "tldr")["y"] + 1)
                if width >= 1280:
                    ok(f"{tag} A1: top-aligned with 'Action needed today'", abs(tl["y"] - act["y"]) < 3)
                if not look and scheme == "dark":
                    pg.evaluate("document.getElementById('archive-box').open = false"); pg.evaluate("scrollTo(0,0)")
                    pg.screenshot(path=f"/tmp/027-{width}-dark.png", full_page=True)
                if look:
                    pg.screenshot(path=f"/tmp/027-{width}-terminal.png", full_page=False)
                if scheme == "light":
                    pg.screenshot(path=f"/tmp/027-{width}-light.png", full_page=False)
                # an older issue
                load(pg, B + f"?d={older}")
                ok(f"{tag} older issue {older}: its tab is current", pg.locator("#day-tabs [aria-current=page]").get_attribute("href") == f"?d={older}")
                ok(f"{tag} older issue: archive open and marked", pg.locator("#archive-box").evaluate("e => e.open")
                   and pg.locator("#archive [aria-current=page]").is_visible())
                ok(f"{tag} next-week link shown for an old issue", pg.locator("#next-week").is_visible())
                # Owner, 14 Dec: the header mustn't change layout when you go back a week.
                box_old, head_old = rect(pg, "sf-days"), rect(pg, "issue-heading")
                if width >= 1280:
                    ok(f"{tag} day tabs stay put on an old issue (same height, same right edge, beside the date)",
                       abs(box_old["y"] - box_new["y"]) < 2 and box_old["x"] > head_old["x"] + head_old["width"]
                       and abs((box_old["x"] + box_old["width"]) - (box_new["x"] + box_new["width"])) < 2)
                lead_new_y = lead_y
                ok(f"{tag} the lead starts at the same height", abs(rect(pg, "tldr-box")["y"] - lead_new_y) < 2)
                ok(f"{tag} date headline starts at the same place", abs(head_old["y"] - head_new["y"]) < 2)
                ok(f"{tag} no page errors", not errs)
                if errs: print(tag, errs[:3])
                ctx.close()
        br.close()
finally:
    srv.terminate()
    if fake_scores:
        scores_path.unlink(missing_ok=True)

fails = [r for r in res if r.startswith("FAIL")]
print(len(res) - len(fails), "pass;", len(fails), "fail")
print("\n".join(fails))
