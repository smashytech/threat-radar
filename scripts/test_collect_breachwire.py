"""Tests for collect_breachwire.py, the Breach Wire collector (spec 029).

Every victim name here is INVENTED. The tests plant them in fake source answers and
check that none of them reaches stdout, the step summary, the outputs file or the
stored issue (AC-3), and that the counting rules give the expected numbers (AC-4).
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402
import collect_breachwire as cb  # noqa: E402
import countries  # noqa: E402

TODAY = date(2026, 12, 22)
W = "2026-12-21"   # yesterday: the day the issue is about

PLANTED = ["Northwind Traders", "Contoso Pharmaceuticals", "Fabrikam Logistics", "Tailspin Toys AB",
           "Woodgrove Bank", "Litware Inc", "Lucerne Publishing", "Coho Winery", "Proseware Legal"]
DOMAINS = ["northwindtraders.example", "contoso-pharma.example"]


def rl(name, group, day, country="US", activity="Healthcare", website=""):
    return {"victim": name, "group": group, "discovered": f"{day} 10:00:00.000000", "country": country,
            "activity": activity, "website": website, "description": f"{name} is a company", "id": "x"}


def rk(name, group, day, private=False):
    return {"post_title": name, "group_name": group, "discovered": f"{day} 11:00:00", "private": private,
            "description": "", "link": None, "magnet": None, "misp_uuid": "u", "screen": None}


RL_GROUPS = {"client": {}, "count": 4, "groups": [
    {"group": "akira", "altname": "Akira", "victims": 1}, {"group": "qilin", "altname": "", "victims": 1},
    {"group": "thegentlemen", "altname": "The Gentlemen", "victims": 1}, {"group": "play", "altname": "", "victims": 1}]}
RK_GROUPS = ["akira", "qilin", "thegentlemen", "play", "safepay"]


def standard_day():
    """Yesterday as the sources report it, plus history for reposts and lateness."""
    rl_v = [
        rl("Northwind Traders", "akira", W, "US", "Manufacturing", "https://www.northwindtraders.example"),
        rl("Contoso Pharmaceuticals", "qilin", W, "DE", "Healthcare", "contoso-pharma.example"),
        rl("Fabrikam Logistics", "qilin", W, "SE", "Transportation"),
        rl("Tailspin Toys AB", "thegentlemen", W, "SE", "Retail & E-Commerce"),
        rl("Woodgrove Bank", "akira", W, "", "Not Found"),
        rl("Lit****c", "akira", W, "US", "Technology"),                     # masked
        rl("Company #243", "play", W, "US", "Other"),                       # placeholder, not a victim
        rl("Lucerne Publishing", "akira", "2026-12-10", "GB", "Other"),     # first post …
        rl("Lucerne Publishing", "akira", W, "GB", "Other"),                # … posted again: a repost
        rl("Coho Winery", "qilin", "2026-12-20", "FR", "Agriculture and Food Production"),
    ]
    rk_v = [
        rk("Northwind Traders", "akira", W),                # on both: merged, not single-sourced
        rk("Contoso Pharmaceuticals", "lockbit5", W),       # on both, different gang: sources disagree
        rk("Proseware Legal", "safepay", W),                # RansomLook only: no country, no sector
        rk("Coho Winery", "qilin", W),                      # seen on the 20th by Ransomware.live: counted there
        rk("Private Victim Example", "akira", W, private=True),
    ]
    return rl_v, rk_v


class FakeSources:
    def __init__(self, rl_victims, rk_posts, rl_up=True, rk_up=True):
        self.rl, self.rk, self.rl_up, self.rk_up, self.urls = rl_victims, rk_posts, rl_up, rk_up, []

    def __call__(self, url, keyed):
        self.urls.append((url, keyed))
        if url.startswith(cb.RL_BASE):
            if not self.rl_up:
                raise cb.SourceError("a source could not be reached")
            if "/groups" in url:
                return RL_GROUPS
            ym = url.split("year=")[1]
            y, m = ym.split("&month=")
            return {"client": {}, "count": 0, "filters": {},
                    "victims": [v for v in self.rl if v["discovered"].startswith(f"{y}-{m}")]}
        if not self.rk_up:
            raise cb.SourceError("a source could not be reached")
        if url.endswith("/groups"):
            return RK_GROUPS
        return self.rk


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.out, self.summary, self.outputs = root / "breachwire", root / "summary.md", root / "outputs.txt"
        self.out.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_collector(self, mode="shadow", sources=None):
        sources = sources or FakeSources(*standard_day())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cb.run(self.out, TODAY, mode, sources, self.summary, self.outputs)
        self.printed = buf.getvalue()
        return code

    def built(self):
        rl_v, rk_v = standard_day()
        recs = cb.parse_rl({"victims": rl_v}) + cb.parse_rk(rk_v)
        groups = cb.Groups({**cb.parse_groups(RL_GROUPS), **cb.parse_groups(RK_GROUPS)}, {})
        return cb.build(W, recs, {cb.RL_NAME: True, cb.RK_NAME: True}, groups, {}, 117)

    def everything_written(self):
        text = self.printed
        for p in (self.summary, self.outputs):
            text += p.read_text("utf-8") if p.exists() else ""
        for p in self.out.iterdir():
            text += p.read_text("utf-8")
        return text


class CountingRules(Base):
    """FR-5 to FR-8 on a known day (AC-4)."""

    def test_reconciliation_and_categories(self):
        h = self.built().issue["health"]
        # Victims: Northwind, Contoso, Fabrikam, Tailspin, Woodgrove, Proseware = 6.
        self.assertEqual(self.built().issue["stats"]["victims"], 6)
        # A1: "Company #243" is a masked victim, like "Lit****c".
        self.assertEqual((h["masked"], h["nonVictims"], h["reposts"]), (2, 0, 1))
        self.assertEqual(h["merged"], 9)

    def test_first_seen_on_an_earlier_day_is_not_counted_again(self):
        # Coho Winery: Ransomware.live on the 20th, RansomLook on the 21st → the 20th's issue.
        issue = self.built().issue
        self.assertNotIn("France", [c["country"] for r in issue["regions"] for c in r["countries"]])

    def test_countries_regions_and_sweden(self):
        issue = self.built().issue
        flat = {c["country"]: (r["region"], c["flag"], c["count"]) for r in issue["regions"] for c in r["countries"]}
        self.assertEqual(flat["Sweden"], ("Europe", "🇸🇪", 2))
        self.assertEqual(flat["Germany"][2], 1)
        self.assertEqual(flat[countries.UNATTRIBUTED_NAME][2], 2)    # Woodgrove (no code), Proseware (RansomLook only)
        self.assertEqual(issue["sweden"], 2)
        self.assertEqual(issue["stats"]["countries"], 3)
        self.assertEqual(issue["regions"][-1]["region"], bw.UNATTRIBUTED)

    def test_sectors_use_the_site_list(self):
        sectors = {s["sector"]: s["count"] for s in self.built().issue["sectors"]}
        self.assertEqual(sectors, {"Manufacturing & industrial": 1, "Healthcare & life sciences": 1,
                                   "Transportation & logistics": 1, "Retail & e-commerce": 1, "Not disclosed": 2})

    def test_every_source_sector_maps_onto_the_site_list(self):
        for label, sector in cb.RL_SECTORS.items():
            self.assertIn(sector, bw.SECTORS + [bw.OTHER_SECTOR], label)

    def test_quality(self):
        q = self.built().issue["quality"]
        # Single-sourced: Fabrikam, Tailspin, Woodgrove (RL only), Proseware (RK only).
        self.assertEqual(q, {"singleSourced": 4, "claimOnly": None, "sourcesDisagree": 1, "newGroups": 4})

    def test_gang_names(self):
        groups = {g["name"]: g["hits"] for g in self.built().issue["groups"]}
        self.assertEqual(groups, {"Akira": 2, "Qilin": 2, "Thegentlemen": 1, "Safepay": 1})

    def test_published_spelling_wins(self):
        stored = {"x": {"window": "2026-12-01", "groups": [{"name": "The Gentlemen"}, {"name": "SafePay"}]}}
        g = cb.Groups({**cb.parse_groups(RL_GROUPS), **cb.parse_groups(RK_GROUPS)}, cb.stored_group_names(stored))
        self.assertEqual((g.name("thegentlemen"), g.name("safepay")), ("The Gentlemen", "SafePay"))

    def test_gatekeeper_accepts_it(self):
        b = self.built()
        issue = bw.validate_issue(b.issue)
        bw.name_guard(issue, b.names)
        self.assertEqual(issue["method"], "collector")

    def test_low_coverage_when_a_source_failed(self):
        rl_v, rk_v = standard_day()
        recs = cb.parse_rl({"victims": rl_v})
        groups = cb.Groups(cb.parse_groups(RL_GROUPS), {})
        issue = cb.build(W, recs, {cb.RL_NAME: True, cb.RK_NAME: False}, groups, {}, 1).issue
        self.assertTrue(issue["health"]["lowCoverage"])
        bw.validate_issue(issue)

    def test_late_to_press_counts_only(self):
        rl_v, rk_v = standard_day()
        recs = cb.parse_rl({"victims": rl_v}) + cb.parse_rk(rk_v)
        groups = cb.Groups({**cb.parse_groups(RL_GROUPS), **cb.parse_groups(RK_GROUPS)}, {})
        ok = {cb.RL_NAME: True, cb.RK_NAME: True}
        stored = {"2026-12-20": {"health": {"merged": 0}}}   # the 20th's issue had nothing; Coho arrived late
        self.assertEqual(cb.late_to_press(W, recs, ok, groups, stored), 1)


def build_day(rl_v, rk_v):
    recs = cb.parse_rl({"victims": rl_v}) + cb.parse_rk(rk_v)
    groups = cb.Groups({**cb.parse_groups(RL_GROUPS), **cb.parse_groups(RK_GROUPS)}, {})
    return cb.build(W, recs, {cb.RL_NAME: True, cb.RK_NAME: True}, groups, {}, 1)


class NonVictimRules(Base):
    """Amendment A1: placeholder titles are masked victims; other non-victims stay non-victims."""

    def test_rule_labels_are_reported_by_count(self):
        b = build_day([rl("Company #243", "play", W), rl("An independent accounting firm in Ohio", "akira", W),
                       rl("Healthcare", "qilin", W)], [])
        self.assertEqual(b.issue["health"]["nonVictims"], 2)
        self.assertEqual(b.issue["health"]["masked"], 1)
        self.assertEqual(dict(b.why_not_victim), {"reads like a description (a/an + 4 words) (Ransomware.live)": 1,
                                                  "same as a country, sector, region or gang name (Ransomware.live)": 1,
                                                  "placeholder words only, counted as masked (Ransomware.live)": 1})

    def test_same_placeholder_on_both_sources_counts_once(self):
        b = build_day([rl("Company #12", "play", W)], [rk("Company #12", "play", W)])
        self.assertEqual((b.issue["health"]["masked"], b.issue["health"]["merged"]), (1, 1))

    def test_placeholder_from_an_earlier_day_does_not_hide_a_new_one(self):
        b = build_day([rl("Company 1", "akira", "2026-12-15"), rl("Company 1", "qilin", W)], [])
        self.assertEqual(b.issue["health"]["masked"], 1)

    def test_masked_titles_are_never_reposts(self):
        b = build_day([rl("Ne*****h", "akira", "2026-12-15"), rl("Ne*****h", "akira", W)], [])
        self.assertEqual((b.issue["health"]["masked"], b.issue["health"]["reposts"]), (1, 0))

    def test_shadow_summary_lists_the_rules_without_names(self):
        self.run_collector("shadow")
        self.assertIn("Hidden or not a victim, by rule (counts only)", self.summary.read_text("utf-8"))
        self.assertNotIn("company #243", self.summary.read_text("utf-8").lower())


class NoNamesAnywhere(Base):
    """FR-2 / AC-3: planted names never leave memory."""

    def assert_clean(self):
        text = self.everything_written().lower()
        for secret in PLANTED + DOMAINS + ["lit****c", "private victim example"]:
            self.assertNotIn(secret.lower(), text, "a victim name or domain leaked")
        self.assertNotIn("contoso", text)
        self.assertNotIn("northwind", text)

    def test_shadow_run_prints_counts_only(self):
        self.assertEqual(self.run_collector("shadow"), 0)
        self.assertIn("| Victims |", self.summary.read_text("utf-8"))
        self.assert_clean()

    def test_publish_run_stores_counts_only(self):
        self.assertEqual(self.run_collector("publish"), 0)
        self.assertTrue(any(p.name.endswith(".json") and p.name != "index.json" for p in self.out.iterdir()))
        self.assert_clean()

    def test_a_victim_posing_as_a_gang_is_not_published(self):
        rl_v, rk_v = standard_day()
        rk_v.append(rk("Hijacked Example", "Woodgrove Bank", W))   # gang field holds a victim name
        self.run_collector("publish", FakeSources(rl_v, rk_v))
        self.assert_clean()
        stored = [json.loads(p.read_text("utf-8")) for p in self.out.iterdir() if p.name != "index.json"]
        self.assertTrue(any(g["name"] == cb.UNLISTED for i in stored for g in i["groups"]))

    def test_unexpected_errors_print_only_their_kind(self):
        def broken(url, keyed):
            raise ValueError("Contoso Pharmaceuticals")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf), \
                unittest.mock.patch.object(cb, "Fetcher", lambda token: broken):
            code = cb.main(["--out", str(self.out), "--today", TODAY.isoformat()])
        self.assertEqual(code, 1)
        self.assertNotIn("Contoso", buf.getvalue())

    def test_source_errors_are_fixed_wording(self):
        with self.assertRaises(cb.SourceError) as caught:
            cb.parse_rl({"victims": [{"victim": "Woodgrove Bank"}] * 4})
        self.assertNotIn("Woodgrove", str(caught.exception))


class Publishing(Base):
    """FR-1, FR-8, FR-9, FR-10 (AC-1, AC-6, AC-7)."""

    def stored(self):
        return {p.name: json.loads(p.read_text("utf-8")) for p in self.out.iterdir() if p.name != "index.json"}

    def test_shadow_writes_nothing(self):
        self.run_collector("shadow")
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertFalse(self.outputs.exists())

    def test_publish_fills_the_last_three_days_in_order(self):
        self.run_collector("publish")
        issues = self.stored()
        self.assertEqual(sorted(issues), ["2026-12-20.json", "2026-12-21.json", "2026-12-22.json"])
        self.assertEqual([issues[k]["issue"] for k in sorted(issues)], [1, 2, 3])
        self.assertIn("published=2026-12-20 2026-12-21 2026-12-22", self.outputs.read_text("utf-8"))

    def test_publish_starts_after_the_latest_stored_day_and_never_overwrites(self):
        self.run_collector("publish")
        before = {k: json.dumps(v) for k, v in self.stored().items()}
        self.outputs.unlink()
        self.run_collector("publish")
        self.assertEqual({k: json.dumps(v) for k, v in self.stored().items()}, before)
        self.assertIn("Nothing to build", self.printed)
        self.assertFalse(self.outputs.exists())

    def test_both_sources_down(self):
        rl_v, rk_v = standard_day()
        self.run_collector("publish", FakeSources(rl_v, rk_v, rl_up=False, rk_up=False))
        self.assertEqual(self.stored(), {})
        self.assertIn("Both sources failed", self.printed)

    def test_one_source_down_still_publishes_with_low_coverage(self):
        rl_v, rk_v = standard_day()
        self.run_collector("publish", FakeSources(rl_v, rk_v, rk_up=False))
        issue = self.stored()["2026-12-22.json"]
        self.assertTrue(issue["health"]["lowCoverage"])
        self.assertEqual([s["ok"] for s in issue["health"]["sources"]], [True, False])

    def test_calls_stay_few_and_only_ransomware_live_gets_the_key(self):
        sources = FakeSources(*standard_day())
        self.run_collector("shadow", sources)
        self.assertLessEqual(len(sources.urls), cb.MAX_CALLS)
        for url, keyed in sources.urls:
            self.assertEqual(keyed, url.startswith(cb.RL_BASE), url)
            self.assertTrue(url.startswith((cb.RL_BASE, cb.RK_BASE)), url)

    def test_missing_token_is_a_source_problem(self):
        with self.assertRaises(cb.SourceError):
            cb.Fetcher("")("https://api-pro.ransomware.live/groups", True)


class Countries(unittest.TestCase):
    def test_table(self):
        for code in countries.codes():
            name, flag, region = countries.lookup(code)
            self.assertIn(region, bw.REGIONS - {bw.UNATTRIBUTED}, code)
            self.assertEqual(len(flag), 2, code)
            self.assertTrue(2 <= len(name) <= 60, code)
        self.assertEqual(countries.lookup("se"), ("Sweden", "🇸🇪", "Europe"))
        self.assertIsNone(countries.lookup("ZZ"))
        self.assertIsNone(countries.lookup(None))

    def test_names_match_the_published_ones(self):
        for code, name in (("US", "United States"), ("GB", "United Kingdom"), ("CZ", "Czechia"), ("CD", "DR Congo"),
                           ("KR", "South Korea"), ("CI", "Côte d'Ivoire")):
            self.assertEqual(countries.lookup(code)[0], name)


import unittest.mock  # noqa: E402

if __name__ == "__main__":
    unittest.main()
