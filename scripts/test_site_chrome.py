"""Every page carries the same header and footer (spec 007). Run: python3 -m unittest scripts/test_site_chrome.py"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_chrome  # noqa: E402


class SiteChromeTest(unittest.TestCase):
    def test_every_page_is_up_to_date(self):
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(site_chrome.render(path, html), html, f"site/{path} is out of date: run python3 scripts/site_chrome.py")

    def test_every_page_in_the_site_is_listed(self):
        pages = {str(p.relative_to(site_chrome.ROOT)) for p in site_chrome.ROOT.rglob("*.html")}
        self.assertEqual(pages, set(site_chrome.PAGES) | set(site_chrome.FORWARDS))

    def test_old_addresses_forward_and_keep_the_details(self):
        """Spec 003 amendment A1: /ransomware/ forwards to /breaches/, keeping ?d= and #trends."""
        self.assertEqual(site_chrome.FORWARDS, {"ransomware/index.html": "breaches/"})
        for path, target in site_chrome.FORWARDS.items():
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            self.assertTrue((site_chrome.ROOT / target / "index.html").exists())
            self.assertIn(f'<meta http-equiv="refresh" content="0; url=../{target}">', html)
            self.assertIn(f'<link rel="canonical" href="../{target}">', html)
            self.assertIn('<meta name="robots" content="noindex">', html)
            self.assertIn('<script src="forward.js"></script>', html)
            script = (site_chrome.ROOT / path).with_name("forward.js").read_text(encoding="utf-8")
            self.assertIn(f'"../{target}"', script)
            self.assertIn("location.search", script)
            self.assertIn("location.hash", script)

    def test_navigation_marks_exactly_one_current_page_and_links_resolve(self):
        for path, (root, current, _note) in site_chrome.PAGES.items():
            block = site_chrome.header(root, current)
            self.assertEqual(block.count('aria-current="page"'), 0 if current is None else 1, path)
            for href in re.findall(r'href="([^"]+)"', block):
                if href == site_chrome.LINKEDIN_URL:
                    continue  # H9: the one outside link in the header
                href = href.split("#")[0] or "./"  # "breaches/#trends" is the Breaches page (spec 018)
                target = site_chrome.ROOT / href.lstrip("/") if href.startswith("/") else (site_chrome.ROOT / path).parent / href
                self.assertTrue((target / "index.html").exists() if href.endswith("/") or href == "./" else target.exists(), f"{path}: {href}")

    def test_exploited_dropdown(self):
        """007 A6: "Exploited" stays a link; a <details> menu next to it holds All exploited and CVE lookup."""
        for path, (root, current, _note) in site_chrome.PAGES.items():
            block = site_chrome.header(root, current)
            self.assertEqual(block.count('<details class="site-nav__more"'), 2, path)  # Exploited ▾ and Breaches ▾ (018)
            start = block.index('aria-label="More in Exploited"')
            menu = block[start:block.index('</details>', start)]
            self.assertIn('>All exploited</a>', menu, path)
            self.assertIn('>CVE lookup</a>', menu, path)
            self.assertIn('>Not yet exploited</a>', menu, path)  # spec 023
            self.assertIn('aria-label="More in Exploited"', menu, path)
        cve = site_chrome.header("../", "CVE lookup")
        self.assertIn('class="site-nav__link site-nav__link--section"', cve, "Exploited underlined as the section")
        self.assertRegex(cve, r'href="\.\./cve/" aria-current="page">CVE lookup<')
        self.assertEqual(site_chrome.PAGES["cve/index.html"][1], "CVE lookup")
        watch = site_chrome.header("../", "Not yet exploited")  # spec 023
        self.assertIn('class="site-nav__link site-nav__link--section"', watch)
        self.assertRegex(watch, r'href="\.\./watch/" aria-current="page">Not yet exploited<')

    def test_breaches_dropdown(self):
        """Spec 018: "Breaches ▾" holds Breach Wire, Trends and Adversaries; the Adversaries pages sit in that section."""
        for path, (root, current, _note) in site_chrome.PAGES.items():
            block = site_chrome.header(root, current)
            start = block.index('aria-label="More in Breaches"')
            menu = block[start:block.index('</details>', start)]
            for name in ("Breach Wire", "Trends", "Adversaries"):
                self.assertIn(f'>{name}</a>', menu, path)
            self.assertIn('breaches/#trends"', menu, path)
        for page in ("adversaries/index.html", "adversaries/group/index.html"):
            root, current, _ = site_chrome.PAGES[page]
            block = site_chrome.header(root, current)
            self.assertIn('site-nav__link--section" href="' + root + 'breaches/"', block, page)
            self.assertRegex(block, r'adversaries/" aria-current="page">Adversaries<', page)

    def test_page_not_found(self):
        """Spec 014: GitHub Pages serves site/404.html for any missing address, at any depth,
        so every address in it starts at the site root."""
        self.assertEqual(site_chrome.PAGES["404.html"][:2], ("/", None))
        html = (site_chrome.ROOT / "404.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Page not found</h1>", html)
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertIn("Content-Security-Policy", html)
        body = re.sub(r"<!--.*?-->", "", html, flags=re.S)
        for ref in re.findall(r'(?:href|src)="([^"]+)"', body):
            self.assertTrue(ref.startswith(("/", "https://", "#")), f"404.html: {ref} must start at the site root")
        main = body[body.index("<main"):body.index("</main>")]
        for _name, href in site_chrome.NAV:
            self.assertIn(f'href="/{href}"', main, f"404.html links to /{href}")
        self.assertNotIn('type="module"', body, "no page scripts: works without JavaScript")

    def test_linkedin_button_in_every_header(self):
        """H9: one LinkedIn button in each page's header, before the theme toggle; a plain link."""
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            head = html[html.index("<header"):html.index("</header>")]
            buttons = re.findall(r'<a class="header-linkedin"[^>]*>', head)
            self.assertEqual(len(buttons), 1, path)
            a = buttons[0]
            self.assertIn('href="https://www.linkedin.com/in/rikardzelin/"', a, path)
            self.assertIn('aria-label="Connect with me on LinkedIn"', a, path)
            self.assertIn('title="Connect with me on LinkedIn"', a, path)
            self.assertIn('target="_blank"', a, path)
            self.assertIn('rel="noopener noreferrer"', a, path)
            self.assertLess(head.index("header-linkedin"), head.index("data-theme-toggle"), path)
            self.assertNotIn("linkedin.com/", html.replace(site_chrome.LINKEDIN_URL, ""), f"{path}: no other LinkedIn address (no scripts or badges)")

    def test_robots_txt(self):
        """Spec 024 AC-2: allow everything (the data folder too: Google fills pages from it) and name the sitemap."""
        text = (site_chrome.ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertEqual(text, "User-agent: *\nAllow: /\n\nSitemap: https://zelin.se/sitemap.xml\n")

    def test_canonical_addresses(self):
        """Spec 024 AC-2: one absolute canonical matching the page's path; none where the script sets it, or on the 404."""
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            found = re.findall(r'<link rel="canonical" href="([^"]+)">', html)
            if path in site_chrome.CANONICAL_BY_SCRIPT or path == "404.html":
                self.assertEqual(found, [], path)
            else:
                self.assertEqual(found, ["https://zelin.se/" + path.removesuffix("index.html")], path)
        self.assertEqual(site_chrome.CANONICAL_BY_SCRIPT,
                         {"sitrep/index.html", "breaches/index.html", "adversaries/group/index.html"})

    def test_structured_data_on_the_home_page_only(self):
        """Spec 024 AC-2: a JSON-LD data block (never run by browsers) with the site's name, address and author."""
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
            if path != "index.html":
                self.assertEqual(blocks, [], path)
                continue
            self.assertEqual(len(blocks), 1)
            data = json.loads(blocks[0])
            self.assertEqual((data["@type"], data["name"], data["url"]), ("WebSite", "Threat Radar", "https://zelin.se/"))
            self.assertEqual(data["author"]["name"], "Rikard Zelin")
            self.assertEqual(data["author"]["sameAs"], [site_chrome.LINKEDIN_URL])
            self.assertLess(html.index("application/ld+json"), html.index("</head>"))

    def test_terminal_button_in_every_header(self):
        """Spec 025 AC-2: one >_ button per header, after light/dark, named for screen readers."""
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            head = html[html.index("<header"):html.index("</header>")]
            self.assertEqual(head.count("data-look-toggle"), 1, path)
            button = re.search(r'<button[^>]*data-look-toggle[^>]*>', head).group(0)
            self.assertIn('type="button"', button)
            self.assertIn('aria-pressed="false"', button)
            self.assertIn('aria-label="Terminal look"', button)
            self.assertIn('title="Terminal look"', button)
            self.assertLess(head.index("data-theme-toggle"), head.index("data-look-toggle"), path)

    def test_one_toggle_and_one_banner(self):
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(html.count("data-theme-toggle"), 1, path)
            self.assertEqual(html.count("<header"), 1, f"{path}: one banner landmark")
            self.assertIn('theme.js"></script>', html, f"{path}: theme script in the head")
            self.assertLess(html.index('theme.js"></script>'), html.index("</head>"), path)


    def test_social_preview_tags_on_every_page(self):
        """Spec 009 AC-5: link previews in Slack, LinkedIn, Teams."""
        for path in site_chrome.PAGES:
            html = (site_chrome.ROOT / path).read_text(encoding="utf-8")
            tags = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[a-z:_]+)" content="([^"]*)">', html))
            for name in ("og:title", "og:description", "og:url", "og:site_name", "og:type", "og:image", "og:image:alt", "twitter:card"):
                self.assertTrue(tags.get(name), f"{path}: {name}")
            title = re.search(r"<title>([^<]*)</title>", html).group(1)
            self.assertEqual(tags["og:title"], title, f"{path}: preview title follows the page title")
            for name in ("og:url", "og:image"):
                self.assertTrue(tags[name].startswith("https://zelin.se/"), f"{path}: {name} must be absolute")
            expected_url = "https://zelin.se/" + path.removesuffix("index.html")
            self.assertEqual(tags["og:url"], expected_url, path)
            self.assertEqual(tags["twitter:card"], "summary_large_image")

    def test_preview_image_is_a_1200x630_png_under_300_kb(self):
        image = site_chrome.ROOT / "social-card.png"
        data = image.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        self.assertEqual((width, height), (1200, 630))
        self.assertLess(len(data), 300 * 1024)

if __name__ == "__main__":
    unittest.main()
