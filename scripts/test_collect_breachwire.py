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
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402
import collect_breachwire as cb  # noqa: E402
import countries  # noqa: E402

NOW = datetime(2026, 12, 22, 8, 0, tzinfo=timezone.utc)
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

    def run_collector(self, mode="shadow", sources=None, now=NOW):
        sources = sources or FakeSources(*standard_day())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cb.run(self.out, now, mode, sources, self.summary, self.outputs)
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
            code = cb.main(["--out", str(self.out), "--now", "2026-12-22T08:00"])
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

    def test_publish_fills_the_last_seven_days_in_order(self):
        self.run_collector("publish")
        issues = self.stored()
        self.assertEqual(sorted(issues), [f"2026-12-{d}.json" for d in range(16, 23)])
        self.assertEqual([issues[k]["issue"] for k in sorted(issues)], list(range(1, 8)))
        self.assertIn("published=2026-12-16 ", self.outputs.read_text("utf-8"))

    def test_publish_never_overwrites(self):
        self.run_collector("publish")
        before = {k: json.dumps(v) for k, v in self.stored().items()}
        self.outputs.unlink()
        self.run_collector("publish")
        self.assertEqual({k: json.dumps(v) for k, v in self.stored().items()}, before)
        self.assertIn("Nothing to build", self.printed)
        self.assertFalse(self.outputs.exists())

    def test_calls_stay_few_and_only_ransomware_live_gets_the_key(self):
        for mode in ("shadow", "publish"):
            sources = FakeSources(*standard_day())
            self.run_collector(mode, sources)
            self.assertLessEqual(len(sources.urls), cb.MAX_CALLS)
            for url, keyed in sources.urls:
                self.assertEqual(keyed, url.startswith(cb.RL_BASE), url)
                self.assertTrue(url.startswith((cb.RL_BASE, cb.RK_BASE)), url)

    def test_missing_token_is_a_source_problem(self):
        with self.assertRaises(cb.SourceError):
            cb.Fetcher("")("https://api-pro.ransomware.live/groups", True)


def numbers(b):
    h = b.issue["health"]
    return {"victims": b.issue["stats"]["victims"], "reposts": h["reposts"], "merged": h["merged"],
            "disagree": b.issue["quality"]["sourcesDisagree"]}


class SameVictimAgain(unittest.TestCase):
    """Amendment A2, decisions 1 and 2."""

    def check(self, rl_v, rk_v, victims, reposts=0, disagree=0):
        b = build_day(rl_v, rk_v)
        self.assertEqual(numbers(b), {"victims": victims, "reposts": reposts, "merged": victims + reposts, "disagree": disagree})
        bw.validate_issue(b.issue)

    def test_two_part_endings_are_different_victims(self):
        self.check([rl("alpha.com.au", "akira", W), rl("beta.com.au", "akira", W), rl("gamma.com.br", "qilin", W),
                    rl("delta.org.uk", "qilin", W)], [], victims=4)

    def test_victim_keys(self):
        for name, key in (("alpha.com.au", "alpha"), ("www.delta.co.uk", "delta"), ("https://shop.acme.com/x", "acme"),
                          ("acme.se", "acme"), ("Alpha Ltd", "alpha"), ("J.Smith", "j smith"), ("co.uk", "co uk")):
            self.assertEqual(cb.victim_key(name), key, name)

    def test_address_and_name_still_meet_across_sources(self):
        self.check([rl("Alpha Pty Ltd", "akira", W)], [rk("alpha.com.au", "akira", W)], victims=1)

    def test_same_gang_again_is_a_repost(self):
        self.check([rl("Fabrikam", "akira", "2026-12-20"), rl("Fabrikam", "akira", W)], [], victims=0, reposts=1)

    def test_another_gang_later_is_a_new_victim(self):
        self.check([rl("Fabrikam", "akira", "2026-12-01"), rl("Fabrikam", "qilin", W)], [], victims=1)

    def test_the_other_source_up_to_three_days_later_is_the_same_posting(self):
        self.check([rl("Fabrikam", "akira", "2026-12-18")], [rk("Fabrikam", "akira", W)], victims=0)
        self.check([rl("Fabrikam", "akira", "2026-12-18")], [rk("Fabrikam", "qilin", W)], victims=0)

    def test_the_other_source_after_more_than_three_days(self):
        self.check([rl("Fabrikam", "akira", "2026-12-17")], [rk("Fabrikam", "akira", W)], victims=0, reposts=1)
        self.check([rl("Fabrikam", "akira", "2026-12-17")], [rk("Fabrikam", "qilin", W)], victims=1)

    def test_same_day_two_gangs_on_one_source_are_two_victims(self):
        self.check([rl("Fabrikam", "akira", W), rl("Fabrikam", "qilin", W)], [], victims=2)

    def test_same_day_one_gang_per_source_disagrees(self):
        self.check([rl("Fabrikam", "akira", W)], [rk("Fabrikam", "qilin", W)], victims=1, disagree=1)

    def test_two_gangs_on_both_sources(self):
        self.check([rl("Fabrikam", "akira", W), rl("Fabrikam", "qilin", W)],
                   [rk("Fabrikam", "qilin", W), rk("Fabrikam", "akira", W)], victims=2)


class ShadowGaps(Base):
    """Amendment A3: one spelling per gang, and counts that explain a gap."""

    def names(self, published, sources):
        stored = {"x": {"window": "2026-12-01", "groups": [{"name": n} for n in published]}}
        return cb.Groups(cb.parse_groups(sources), cb.stored_group_names(stored))

    def test_generic_last_word_gets_the_published_name(self):
        g = self.names(["Vexy", "Lynx Ransomware", "n0n"], ["Vexy Ransomware", "lynx", "n0n", "newgang"])
        self.assertEqual([g.name(x) for x in ("Vexy Ransomware", "lynx", "n0n", "newgang")],
                         ["Vexy", "Lynx Ransomware", "n0n", "Newgang"])

    def test_exact_match_wins_and_doubt_merges_nothing(self):
        g = self.names(["Orca", "Orca Team"], ["orca", "Orca Team", "Orca Group"])
        self.assertEqual([g.name(x) for x in ("orca", "Orca Team", "Orca Group")], ["Orca", "Orca Team", "Orca Group"])
        self.assertEqual(cb.core_key("Group"), "group")

    def test_clock_moves_only_ransomlook_and_only_across_midnight(self):
        early = {**rk("Fabrikam", "akira", W), "discovered": f"{W} 00:30:00.123456"}
        recs = cb.hour_back(cb.parse_rl({"victims": [{**rl("Litware", "akira", W), "discovered": f"{W} 00:30:00"}]}) +
                            cb.parse_rk([early, rk("Coho", "akira", W), {**rk("Adatum", "akira", W), "discovered": W}]))
        self.assertEqual([r.day for r in recs], [W, "2026-12-20", W, W])

    def test_clock_line(self):
        recs = cb.parse_rk([{**rk("Fabrikam", "akira", W), "discovered": "2026-12-22 08:50:00"}])
        self.assertEqual(cb.clock_line(recs, NOW), "RansomLook's newest time stamp is 50 minutes ahead of UTC.")
        self.assertIsNone(cb.clock_line([], NOW))

    def test_repost_rules(self):
        b = build_day([rl("Fabrikam", "akira", "2026-12-20"), rl("Fabrikam", "akira", W), rl("Litware", "akira", "2026-12-01"),
                       rl("Litware", "akira", W), rl("Coho", "akira", "2026-12-10")], [rk("Coho", "akira", W)])
        self.assertEqual(dict(b.why_repost), {"same source, at most 3 days earlier": 1, "same source, more than 3 days earlier": 1,
                                              "other source, more than 3 days earlier": 1})
        self.assertEqual(sum(b.why_repost.values()), b.issue["health"]["reposts"])

    def test_near_matches(self):
        b = build_day([rl("Tailspin Toys International", "akira", W), rl("Wood Grove", "akira", W), rl("Fabrikam", "qilin", W)],
                      [rk("Tailspin Toys", "akira", W), rk("Woodgrove", "akira", W), rk("Fabrikan", "play", W)])
        self.assertEqual(b.near, 2)

    def test_summary_shows_the_counts_and_no_names(self):
        rl_v, rk_v = standard_day()
        rk_v.append(rk("Fabrikam Logistic", "qilin", W))
        rl_v.append(rl("Fabrikam Logistics", "qilin", "2026-12-20"))
        self.run_collector("shadow", FakeSources(rl_v, rk_v))
        text = self.summary.read_text("utf-8")
        for part in ("clock moved back 1 hour", "Near matches", "Reposts by rule", "newest time stamp"):
            self.assertIn(part, text)
        NoNamesAnywhere.assert_clean(self)
        self.assertNotIn("fabrikam", text.lower())


class PublishingRules(Base):
    """Amendment A2, decisions 3 to 6."""

    stored = Publishing.stored

    def day_issue(self, window):
        return next((i for i in self.stored().values() if i["window"] == window), None)

    def missing(self):
        text = self.outputs.read_text("utf-8") if self.outputs.exists() else ""
        lines = [line for line in text.splitlines() if line.startswith("missing=")]
        return json.loads(lines[-1].split("=", 1)[1]) if lines else []

    def refuse(self, day):
        """Make the gatekeeper refuse one day."""
        real = bw.name_guard

        def guard(issue, names, raw=None, **kwargs):
            if issue["window"] == day:
                raise bw.IssueError("a victim name (line 1 of the list) appears in the issue; refusing to publish")
            return real(issue, names, raw, **kwargs)
        return unittest.mock.patch.object(bw, "name_guard", guard)

    def test_a_refused_day_is_retried_with_its_own_number(self):
        with self.refuse("2026-12-20"):
            self.run_collector("publish")
        self.assertIsNone(self.day_issue("2026-12-20"))
        self.assertEqual(self.day_issue("2026-12-21")["issue"], 7)
        self.assertEqual(self.missing(), [{"day": "2026-12-20", "reason": "the gatekeeper refused it"}])
        self.run_collector("publish")
        self.assertEqual(self.day_issue("2026-12-20")["issue"], 6)
        self.assertEqual(bw.check(self.out), 7)

    def test_a_victim_named_like_a_field_does_not_stop_an_issue(self):
        rl_v, rk_v = standard_day()
        rl_v += [rl("Health", "akira", W), rl("Groups", "qilin", W), rl("Window", "qilin", W)]
        self.run_collector("publish", FakeSources(rl_v, rk_v))
        self.assertIsNotNone(self.day_issue(W))

    def test_a_real_name_in_a_gang_field_is_still_refused(self):
        groups = {**RL_GROUPS, "groups": RL_GROUPS["groups"] + [{"group": "woodgrove bank", "altname": ""}]}
        rl_v, rk_v = standard_day()
        rl_v.append(rl("Adatum", "woodgrove bank", W))
        with unittest.mock.patch.dict(RL_GROUPS, groups):
            recs = cb.parse_rl({"victims": rl_v})
            b = cb.build(W, recs, {cb.RL_NAME: True, cb.RK_NAME: True}, cb.Groups(cb.parse_groups(RL_GROUPS), {}), {}, 1)
        planted = next(g for g in b.issue["groups"] if g["name"].lower() == "woodgrove bank")
        self.assertEqual(planted["hits"], 1)
        with self.assertRaises(bw.IssueError):
            bw.name_guard(bw.validate_issue(b.issue), b.names + ["Woodgrove Bank"])

    def test_ransomware_live_down_publishes_nothing_and_the_days_fill_later(self):
        rl_v, rk_v = standard_day()
        self.run_collector("publish", FakeSources(rl_v, rk_v, rl_up=False))
        self.assertEqual(self.stored(), {})
        self.assertIn("Ransomware.live couldn't be used", self.missing()[0]["reason"])
        self.run_collector("publish")
        self.assertEqual(len(self.stored()), 7)
        self.assertFalse(self.day_issue(W)["health"]["lowCoverage"])

    def test_ransomlook_down_waits_a_day_then_publishes_low_coverage(self):
        rl_v, rk_v = standard_day()
        self.run_collector("publish", FakeSources(rl_v, rk_v, rk_up=False))
        self.assertIsNone(self.day_issue(W))
        self.assertTrue(self.day_issue("2026-12-20")["health"]["lowCoverage"])
        later = datetime(2026, 12, 23, 6, 0, tzinfo=timezone.utc)
        self.run_collector("publish", FakeSources(rl_v, rk_v, rk_up=False), now=later)
        issue = self.day_issue(W)
        self.assertTrue(issue["health"]["lowCoverage"])
        self.assertEqual([x["ok"] for x in issue["health"]["sources"]], [True, False])

    def test_not_before_six_utc(self):
        for hour, there in ((0, False), (5, False), (6, True)):
            self.run_collector("publish", now=datetime(2026, 12, 22, hour, 0, tzinfo=timezone.utc))
            self.assertEqual(self.day_issue(W) is not None, there, hour)
        self.assertEqual(cb.windows_for("shadow", datetime(2026, 12, 22, 0, 38, tzinfo=timezone.utc), {}), ["2026-12-19", "2026-12-20"])

    def test_gaps_are_filled_but_history_is_not_imported(self):
        self.run_collector("publish", now=datetime(2026, 12, 20, 8, 0, tzinfo=timezone.utc))
        for name in ("2026-12-14.json", "2026-12-15.json", "2026-12-16.json", "2026-12-17.json", "2026-12-19.json"):
            (self.out / name).unlink()
        bw.write_atomic(self.out / "index.json", bw.to_json(bw.build_index(bw.load_stored(self.out))))
        self.assertEqual(cb.windows_for("publish", NOW, bw.load_stored(self.out)), ["2026-12-18", "2026-12-20", "2026-12-21"])

    def test_a_crash_midway_leaves_nothing_behind(self):
        real = cb.build

        def crash(window, *args, **kwargs):
            if window == W:
                raise KeyError("Contoso Pharmaceuticals")
            return real(window, *args, **kwargs)
        buf = io.StringIO()
        env = {"BREACHWIRE_COLLECTOR": "publish", "GITHUB_OUTPUT": str(self.outputs), "GITHUB_STEP_SUMMARY": str(self.summary)}
        with contextlib.redirect_stdout(buf), unittest.mock.patch.dict("os.environ", env), \
                unittest.mock.patch.object(cb, "Fetcher", lambda token: FakeSources(*standard_day())), \
                unittest.mock.patch.object(cb, "build", crash):
            code = cb.main(["--out", str(self.out), "--now", "2026-12-22T13:00"])
        self.assertEqual(code, 1)
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertNotIn("published=", self.outputs.read_text("utf-8"))
        self.assertEqual(self.missing()[-1], {"day": W, "reason": "the collector stopped unexpectedly"})
        self.assertNotIn("Contoso", buf.getvalue() + self.outputs.read_text("utf-8") + self.summary.read_text("utf-8"))

    def test_missing_is_reported_from_noon(self):
        rl_v, rk_v = standard_day()
        self.run_collector("publish")
        (self.out / "2026-12-22.json").unlink()
        bw.write_atomic(self.out / "index.json", bw.to_json(bw.build_index(bw.load_stored(self.out))))
        down = FakeSources(rl_v, rk_v, rl_up=False)
        self.outputs.unlink()
        self.run_collector("publish", down, now=datetime(2026, 12, 22, 11, 59, tzinfo=timezone.utc))
        self.assertEqual(self.missing(), [])
        self.run_collector("publish", down, now=datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc))
        self.assertEqual([m["day"] for m in self.missing()], [W])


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
