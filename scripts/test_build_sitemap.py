"""Tests for build_sitemap.py (spec 024 AC-1). Run: python3 -m unittest scripts/test_build_sitemap.py"""
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_sitemap as sm  # noqa: E402

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def data(sitrep=("2026-12-10", "2026-12-09"), breach=("2026-12-10",), groups=None, kev=("2026-12-08",)):
    groups = groups if groups is not None else [
        {"key": "akira", "type": "ransomware", "lastSeen": "2026-12-08"},
        {"key": "volttyphoon", "type": "state"},
    ]
    return {"sitrep": {"issues": [{"date": d} for d in sitrep]},
            "breachwire": {"issues": [{"date": d} for d in breach]},
            "adversaries": {"groups": groups},
            "kev": [{"cveID": f"CVE-2026-{n}", "dateAdded": d} for n, d in enumerate(kev, 1000)]}


def parse(xml: str) -> dict[str, str | None]:
    root = ET.fromstring(xml)
    out = {}
    for url in root.iter(NS + "url"):
        loc = url.find(NS + "loc").text
        assert loc not in out, f"duplicate {loc}"
        last = url.find(NS + "lastmod")
        out[loc] = None if last is None else last.text
    return out


class Sitemap(unittest.TestCase):
    def setUp(self):
        self.urls = parse(sm.build(**data()))

    def test_main_pages(self):
        for path in sm.MAIN_PAGES:
            self.assertIn("https://zelin.se/" + path, self.urls)
        self.assertEqual(len(sm.MAIN_PAGES), 8)

    def test_every_issue_and_profile(self):
        for loc in ("https://zelin.se/sitrep/?d=2026-12-10", "https://zelin.se/sitrep/?d=2026-12-09",
                    "https://zelin.se/breaches/?d=2026-12-10", "https://zelin.se/adversaries/group/?g=akira",
                    "https://zelin.se/adversaries/group/?g=volttyphoon"):
            self.assertIn(loc, self.urls)
        self.assertEqual(len(self.urls), 8 + 2 + 1 + 2)

    def test_left_out(self):
        for loc in self.urls:
            self.assertNotIn("404", loc)
            self.assertNotIn("/ransomware/", loc)
            self.assertNotIn("/cve/?", loc)
            self.assertNotIn("#", loc)

    def test_dates(self):
        self.assertEqual(self.urls["https://zelin.se/sitrep/?d=2026-12-09"], "2026-12-09")
        self.assertEqual(self.urls["https://zelin.se/adversaries/group/?g=akira"], "2026-12-08")
        self.assertIsNone(self.urls["https://zelin.se/adversaries/group/?g=volttyphoon"])
        self.assertEqual(self.urls["https://zelin.se/"], "2026-12-10")
        self.assertEqual(self.urls["https://zelin.se/exploited/"], "2026-12-08")
        self.assertEqual(self.urls["https://zelin.se/sitrep/"], "2026-12-10")

    def test_odd_values_are_skipped_or_escaped(self):
        xml = sm.build(**data(sitrep=("2026-12-10", "not a date"), groups=[{"key": "a&b"}, {"key": "<x>"}, {"key": 5}]))
        urls = parse(xml)
        self.assertNotIn("https://zelin.se/sitrep/?d=not a date", urls)
        self.assertIn("https://zelin.se/adversaries/group/?g=a%26b", urls)
        self.assertNotIn("<x>", xml.replace("<url>", "").replace("<urlset", ""))

    def test_empty_data(self):
        urls = parse(sm.build(sitrep={}, breachwire={}, adversaries={}, kev=[]))
        self.assertEqual(len(urls), 8)
        self.assertIsNone(urls["https://zelin.se/"])

    def test_limit(self):
        self.assertLess(len(self.urls), sm.MAX_URLS)


class Main(unittest.TestCase):
    def test_writes_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            d = data()
            for name in ("sitrep", "breachwire"):
                (site / "data" / name).mkdir(parents=True)
                (site / "data" / name / "index.json").write_text(json.dumps(d[name]), "utf-8")
            (site / "data" / "adversaries.json").write_text(json.dumps(d["adversaries"]), "utf-8")
            (site / "data" / "kev.json").write_text(json.dumps(d["kev"]), "utf-8")
            self.assertEqual(sm.main(["--site", tmp]), 0)
            self.assertEqual(len(parse((site / "sitemap.xml").read_text("utf-8"))), 13)

    def test_missing_adversaries_still_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "data").mkdir()
            (site / "data" / "kev.json").write_text("[]", "utf-8")
            self.assertEqual(sm.main(["--site", tmp]), 0)
            self.assertEqual(len(parse((site / "sitemap.xml").read_text("utf-8"))), 8)


if __name__ == "__main__":
    unittest.main()
