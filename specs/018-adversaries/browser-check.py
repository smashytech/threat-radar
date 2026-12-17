"""Spec 018 (Adversaries) step 1, browser check for AC-4 and AC-5.
Run: python3 specs/018-adversaries/browser-check.py (needs Playwright; builds the derived data first)."""
import json, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
for script in ("build_recent.py", "build_breach_stats.py", "build_cve_news.py", "build_adversaries.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], check=True, stdout=subprocess.DEVNULL)
DATA = json.loads((SITE / "data" / "adversaries.json").read_text())
BY = {g["key"]: g for g in DATA["groups"]}
BY_NAME = {g["name"]: g for g in DATA["groups"]}
# Read expectations from the data: the weekly curator keeps adding facts (Qilin on 6 Dec, SafePay on 13 Dec 2026),
# so hard-coded names go stale.
SONICWALL = sorted(g["name"] for g in DATA["groups"] if any(c.get("vendor") == "SonicWall" for c in g.get("cves", [])))
BARE = next(g for g in DATA["groups"] if not g.get("cves") and not g.get("techniques") and g.get("type") != "state")
DEPLOY_ONLY = ("/data/scores.json", "/data/status.json", "/data/watchlist.json", "/feeds/vendors.json")
(fy, fm), (ty, tm) = (map(int, DATA[k][:7].split("-")) for k in ("from", "to"))
N_MONTHS = (ty - fy) * 12 + tm - fm + 1
STACK = json.dumps({"v": 1, "active": "My stack", "lastSeen": None,
                    "presets": [{"name": "My stack", "myStackOnly": False, "vendors": {"SonicWall": []}}]})
PORT = 8731
B = f"http://localhost:{PORT}/"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
res = []


def ok(name, cond):
    res.append(("PASS " if cond else "FAIL ") + name)


def settle(pg, url, sel):
    pg.goto(url, wait_until="commit")
    pg.wait_for_load_state("load")
    pg.wait_for_selector(sel)


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, theme in [(360, "dark"), (390, "light"), (1280, "dark"), (1280, "light")]:
        tag = f"[{w} {theme}]"
        ctx = br.new_context(viewport={"width": w, "height": 900}, color_scheme=theme)
        pg = ctx.new_page()
        errs, ext = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and not m.text.startswith("Failed to load resource") and errs.append(m.text))
        pg.on("response", lambda r: r.status >= 400 and not r.url.endswith(DEPLOY_ONLY) and errs.append(f"{r.status} {r.url}"))
        pg.on("request", lambda r: not r.url.startswith(B) and not r.url.startswith("data:") and ext.append(r.url))

        # Overview
        settle(pg, B + "adversaries/", "#actor-cards li")
        with_brief = [g for g in DATA["groups"] if g.get("brief")]
        ok(f"{tag} overview: a card per gang with a brief", pg.locator("#actor-cards > li").count() == len(with_brief))
        ok(f"{tag} overview: every other gang listed", pg.locator("#actor-others li").count() == len(DATA["groups"]) - len(with_brief))
        first = max((g for g in with_brief if g["type"] != "state"), key=lambda g: (g["last30"], g["claims"]))
        ok(f"{tag} overview: busiest first, numbers match the file",
           pg.inner_text("#actor-cards > li:first-child .actor-card__name") == first["name"]
           and pg.inner_text("#actor-cards > li:first-child .actor-card__total strong").replace(" ", "").replace("\xa0", "").replace(",", "").replace(" ", "") == str(first["last30"]))
        # Amendment A1: the big number is the sort key, so it never increases down the page
        nums = [int("".join(ch for ch in t if ch.isdigit())) for t in pg.locator("#actor-cards .actor-card__total strong").all_inner_texts()]
        ok(f"{tag} A1: Most active numbers never increase", nums == sorted(nums, reverse=True) and len(nums) > 5)
        pg.select_option("#actor-sort", "newest")
        gangs = [x for x in pg.locator("#actor-cards .actor-card__foot span").all_inner_texts() if "since" in x]
        starts = [("since records began" in x) for x in gangs]
        ok(f"{tag} A1: Newest: day-one gangs after the dated ones", starts == sorted(starts) and any(starts) and not all(starts))
        dated = [g["firstSeen"] for g in sorted((g for g in DATA["groups"] if g.get("brief") and g["type"] != "state" and g["firstSeen"] != DATA["from"]), key=lambda g: g["firstSeen"], reverse=True)]
        shown = [n for n in pg.locator("#actor-cards .actor-card__name").all_inner_texts()][:len(dated)]
        ok(f"{tag} A1: Newest: dates never increase", [BY_NAME[n]["firstSeen"] for n in shown] == dated)
        pg.select_option("#actor-sort", "az")
        names = pg.locator("#actor-cards .actor-card__name").all_inner_texts()
        ok(f"{tag} sort A–Z", names == sorted(names, key=str.lower))
        pg.select_option("#actor-sort", "active")
        pg.click(".actor-filter[data-filter=mine]")
        ok(f"{tag} 'Targets your stack' with no stack: link to My stack", pg.is_visible("#actor-empty a[href='../exploited/#mystack']"))
        pg.evaluate(f"localStorage.setItem('threat-radar.presets.v1', {json.dumps(STACK)})")
        settle(pg, B + "adversaries/", "#actor-cards li")
        pg.click(".actor-filter[data-filter=mine]")
        ok(f"{tag} 'Targets your stack' (SonicWall) shows exactly the gangs with a SonicWall flaw ({', '.join(SONICWALL)})",
           sorted(pg.locator("#actor-cards .actor-card__name").all_inner_texts()) == SONICWALL and "Akira" in SONICWALL)
        ok(f"{tag} filter button state", pg.get_attribute(".actor-filter[data-filter=mine]", "aria-pressed") == "true")
        if w == 1280 and theme == "dark":
            pg.click(".actor-filter[data-filter=all]")
            pg.screenshot(path="/tmp/actor-overview-1280.png", full_page=False)
        ok(f"{tag} overview: no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        tops = pg.eval_on_selector_all(".site-nav > *", "els => els.map(e => Math.round(e.getBoundingClientRect().top))")
        ok(f"{tag} menu on one line", len(set(tops)) == 1)

        # Profile: Akira
        a = BY["akira"]
        settle(pg, B + "adversaries/group/?g=akira", "#g-profile:not([hidden])")
        ok(f"{tag} profile: name, brief, ATT&CK", pg.inner_text("#g-name") == "Akira" and pg.inner_text("#g-brief") == a["brief"]
           and "G1024" in pg.inner_text("#g-aka"))
        # Spec 020: daily chart (60 slots, peak matches the file) and rank lines instead of the monthly chart
        slots = pg.locator("#g-chart rect.actor-bar").count() + pg.locator("#g-chart rect.actor-daily__empty").count()
        ok(f"{tag} 020: daily chart has 60 day slots", slots == 60)
        ok(f"{tag} 020: peak label matches the file", pg.text_content("#g-chart text.actor-chart__value") == str(max(a["daily"].values())))
        ok(f"{tag} 020: chart has a summary for screen readers", pg.get_attribute("#g-chart svg", "aria-label").startswith("Last 60 days:"))
        now = DATA["to"][:7]
        ok(f"{tag} 020: rank this month matches the file", f"#{a['ranks'][now]['rank']} of {a['ranks'][now]['of']}" in pg.inner_text("#g-facts"))
        ok(f"{tag} 020: no 'claims since' on the profile", "Claims since" not in pg.inner_text("#g-facts"))
        ok(f"{tag} profile: 8 flaws, SonicWall marked yours", pg.locator("#g-cves li").count() == len(a["cves"])
           and pg.locator("#g-cves li:has-text('CVE-2024-40766') .badge--mine").count() == 1
           and pg.locator("#g-cves .badge--mine").count() == 1)
        ok(f"{tag} profile: techniques link to MITRE", pg.locator("#g-tech a[href^='https://attack.mitre.org/techniques/']").count() == len(a["techniques"]))
        ok(f"{tag} profile: sources are https links", pg.locator("#g-sources a").count() == len(a["sources"])
           and all(h.startswith("https://") for h in pg.eval_on_selector_all("#g-sources a", "els => els.map(e => e.href)")))
        ok(f"{tag} profile: sectors and countries as days", pg.locator("#g-sectors .actor-row").count() == len(a["sectors"])
           and pg.locator("#g-countries .actor-row").count() == len(a["countries"]) and "day" in pg.inner_text("#g-sectors"))
        ok(f"{tag} profile: issue links", pg.locator("#g-issues a").count() == min(12, len(a["issues"])))
        ok(f"{tag} profile: Rising badge matches the file", (pg.locator("#g-tags .badge--new").count() == 1) == a["rising"])
        if w == 1280 and theme == "dark":
            pg.screenshot(path="/tmp/actor-profile-1280.png", full_page=True)
        if w == 390:
            pg.screenshot(path="/tmp/actor-profile-390.png", full_page=True)
        ok(f"{tag} profile: no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        pg.click("#g-cves li:has-text('CVE-2024-40766') a")
        pg.wait_for_url("**/cve/?id=CVE-2024-40766")
        pg.wait_for_selector("#cve-answer:not([hidden])")
        ok(f"{tag} 'Look up' opens the CVE lookup", "Known to be exploited" in pg.inner_text("#cve-answer"))

        # A gang without curated facts, a key in other capitals, and an unknown key
        settle(pg, B + f"adversaries/group/?g={BARE['key'].upper()}", "#g-profile:not([hidden])")
        ok(f"{tag} profile without curated facts ({BARE['name']}) hides 'How it gets in'", pg.is_hidden("#g-howin") and pg.inner_text("#g-name") == BARE["name"])
        settle(pg, B + "adversaries/group/?g=nobody-here", "#g-missing:not([hidden])")
        ok(f"{tag} unknown key: message and link", pg.is_visible("#g-missing a[href='../']") and pg.is_hidden("#g-profile"))

        # Spec 020: Trends' #1 this month says "#1" on its profile, with the same share
        settle(pg, B + "breaches/#trends", "#top-groups li")
        top = pg.locator("#top-groups li:first-child")
        tname = top.locator(".top-groups__name a.group-link").inner_text()
        tshare = top.locator(".top-groups__hits").inner_text().split("·")[1].strip().replace(" %", "").replace("\u202f%", "").replace("%", "").strip()
        top.locator(".top-groups__name a.group-link").click()
        pg.wait_for_selector("#g-profile:not([hidden])")
        facts = pg.inner_text("#g-facts")
        ok(f"{tag} 020: Trends #1 ({tname}) is #1 on its profile, same share", "#1 of" in facts and tshare.replace(",", ".") in facts.replace(",", "."))

        # Ways in: Trends, Breach Wire, menu
        settle(pg, B + "breaches/#trends", "#top-groups li")
        link = pg.locator("#top-groups li:first-child .top-groups__name a.group-link")
        want = link.inner_text()
        link.click()
        pg.wait_for_selector("#g-profile:not([hidden])")
        ok(f"{tag} Trends name opens its profile", pg.inner_text("#g-name").lower() == want.lower())
        settle(pg, B + "breaches/", ".ledger__card")
        card = pg.locator(".ledger__card .ledger__name a").first
        want = card.inner_text()
        card.click()
        pg.wait_for_selector("#g-profile:not([hidden]), #g-missing:not([hidden])")
        ok(f"{tag} Breach Wire card name opens its profile", pg.is_visible("#g-profile") and pg.inner_text("#g-name").lower().replace(" ", "") == want.lower().replace(" ", ""))
        settle(pg, B + "sitrep/", ".site-nav__toggle")
        pg.locator(".site-nav__toggle").nth(1).click()
        pg.click(".site-nav__menu-link:has-text('Adversaries')")
        pg.wait_for_selector("#actor-cards li")
        ok(f"{tag} menu: Breaches ▾ → Adversaries; Breaches marked as the section",
           pg.locator(".site-nav__link--section").inner_text().startswith("Breaches"))

        ok(f"{tag} no console errors", not errs)
        ok(f"{tag} no requests to other sites", not ext)
        if errs:
            print(errs[:3])
        if ext:
            print(ext[:3])
        ctx.close()

    # Step 2 (AC-6): state-backed groups
    states = [g for g in DATA["groups"] if g["type"] == "state"]
    for w in (390, 1280):
        ctx = br.new_context(viewport={"width": w, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        settle(pg, B + "adversaries/", "#actor-cards li")
        pg.click(".actor-filter[data-filter=state]")
        names = pg.locator("#actor-cards .actor-card__name").all_inner_texts()
        ok(f"[{w}] State-backed filter shows exactly the state groups", sorted(names) == sorted(g["name"] for g in states))
        ok(f"[{w}] state cards say who attributed them", pg.locator("#actor-cards .actor-card__attr").count() == len(states)
           and "Attributed by" in pg.inner_text("#actor-cards .actor-card__attr >> nth=0"))
        pg.click(".actor-filter[data-filter=ransom]")
        ok(f"[{w}] gang filter leaves state groups out", not set(pg.locator("#actor-cards .actor-card__name").all_inner_texts()) & {g["name"] for g in states})
        pg.click(".actor-filter[data-filter=all]")
        cards = pg.locator("#actor-cards .actor-card__name").all_inner_texts()
        ok(f"[{w}] Most active: state groups after the gangs", cards[-len(states):] == sorted((g["name"] for g in states), key=str.lower))
        g = BY["apt29"]
        settle(pg, B + "adversaries/group/?g=apt29", "#g-profile:not([hidden])")
        ok(f"[{w}] state profile: attribution line", pg.inner_text("#g-attr") == f"Attributed by {g['attribution']['by']} to {g['attribution']['to']}.")
        ok(f"[{w}] state profile: no leak-site sections", all(pg.is_hidden(f"#{i}") for i in ("g-activity", "g-sectors-box", "g-countries-box", "g-issues-box")))
        ok(f"[{w}] state profile: flaws, techniques, sources, news", pg.locator("#g-cves li").count() == len(g.get("cves", []))
           and pg.locator("#g-tech a").count() == len(g["techniques"]) and pg.locator("#g-sources a").count() == len(g["sources"])
           and pg.locator("#g-news a").count() == len(g["news"]))
        ok(f"[{w}] state profile: no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        if w == 1280:
            pg.screenshot(path="/tmp/actor-state-1280.png", full_page=True)
            settle(pg, B + "adversaries/", "#actor-cards li")
            pg.click(".actor-filter[data-filter=state]")
            pg.screenshot(path="/tmp/actor-state-cards-1280.png")
        ok(f"[{w}] step 2: no page errors", not errs)
        ctx.close()

    # Without JavaScript: the note, nothing broken
    ctx = br.new_context(java_script_enabled=False)
    pg = ctx.new_page()
    for path in ("adversaries/", "adversaries/group/?g=akira"):
        pg.goto(B + path)
        ok(f"no JS: /{path} shows the note and hides the JS parts", pg.is_visible(".noscript-note") and pg.is_hidden("main.needs-js"))
    # Data file missing: a clear message
    ctx = br.new_context()
    pg = ctx.new_page()
    pg.route("**/adversaries.json", lambda r: r.fulfill(status=404))
    pg.goto(B + "adversaries/")
    pg.wait_for_selector("#actor-error:not([hidden])")
    ok("data missing: overview says so", "Couldn't load" in pg.inner_text("#actor-error"))
    br.close()
srv.terminate()

# The page's security policy is the same as everywhere else
csp = lambda f: next(l for l in (SITE / f).read_text().splitlines() if "default-src" in l).strip()
ok("security policy unchanged", csp("adversaries/index.html") == csp("feeds/index.html") == csp("adversaries/group/index.html"))
fails = [r for r in res if r.startswith("FAIL")]
print(f"{len(res) - len(fails)} pass; {len(fails)} fail")
print("\n".join(fails))
sys.exit(1 if fails else 0)
