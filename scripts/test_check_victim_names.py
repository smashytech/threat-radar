"""Tests for check_victim_names.py (spec 011). No network: the source is a fake.
Run: python3 -m unittest scripts/test_check_victim_names.py"""
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire  # noqa: E402
import check_victim_names as cvn  # noqa: E402

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
VALID = json.loads((FIXTURES / "breachwire_valid.json").read_text("utf-8"))
SECRET = "Zyxwvut Holdings"   # a made-up victim name; must never be printed


def issue(window="2026-11-10", plant=None):
    """`plant` puts text into a field that is still stored after spec 016 (a run-health source name)."""
    i = copy.deepcopy(VALID)
    i["window"] = window
    i["date"] = (date.fromisoformat(window).replace(day=date.fromisoformat(window).day + 1)).isoformat()
    if plant:
        i["health"]["sources"][0]["source"] = plant
    return add_breachwire.validate_issue(i)


def victims(day, n=40, extra=()):
    """A month listing in the source's shape."""
    rows = [{"victim": f"Filler Company {k:03}", "discovered": f"{day} 10:00:00.000000", "group": "akira",
             "domain": f"filler{k:03}.example"} for k in range(n)]
    rows += [{"victim": name, "discovered": f"{d} 09:00:00", "group": "qilin", "domain": ""} for name, d in extra]
    return rows


class FakeSource:
    def __init__(self, months, fail=None):
        self.months, self.fail, self.calls = months, fail, []

    def __call__(self, url):
        self.calls.append(url)
        if self.fail:
            raise cvn.SourceError(self.fail)
        # Spec 029: the API PRO address, …/victims/?year=2026&month=11, answers {"victims": [...]}.
        key = url.split("year=")[1].replace("&month=", "-")
        return {"client": {}, "count": 0, "filters": {}, "victims": self.months.get(key, [])}


class ApiPro(unittest.TestCase):
    """Spec 029: the check uses Ransomware.live's API PRO with the owner's token."""

    def test_pro_answer_and_website_as_domain(self):
        rows = cvn.parse_source({"victims": [{"victim": "Woodgrove Bank", "discovered": "2026-11-05 10:00:00",
                                               "website": "https://www.woodgrove.example/"}]})
        self.assertEqual(rows, [("Woodgrove Bank", "woodgrove.example", "2026-11-05")])

    def test_old_list_answer_still_understood(self):
        self.assertEqual(cvn.parse_source([{"victim": "Woodgrove Bank", "discovered": "2026-11-05", "domain": "w.example"}]),
                         [("Woodgrove Bank", "w.example", "2026-11-05")])

    def test_token_goes_in_a_header_never_the_address(self):
        seen = {}

        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return b'{"victims": []}'

        def opener(request, timeout):
            seen["url"], seen["key"] = request.full_url, request.get_header("X-api-key")
            return Answer()

        with mock.patch.dict(os.environ, {"RANSOMWARE_LIVE_TOKEN": "test-token-not-real"}), \
                mock.patch.object(cvn.urllib.request, "urlopen", opener):
            cvn.fetch_json(cvn.SOURCE.format(year=2026, month="11"))
        self.assertEqual(seen["key"], "test-token-not-real")
        self.assertNotIn("test-token", seen["url"])

    def test_missing_token_holds_the_check(self):
        with mock.patch.dict(os.environ, {"RANSOMWARE_LIVE_TOKEN": ""}):
            with self.assertRaises(cvn.SourceError) as caught:
                cvn.fetch_json(cvn.SOURCE.format(year=2026, month="11"))
        self.assertIn("token", str(caught.exception))


class Days(unittest.TestCase):
    def test_range_is_two_days_before_and_one_after(self):
        self.assertEqual(cvn.day_range("2026-11-10"), (date(2026, 11, 8), date(2026, 11, 11)))

    def test_months_cover_a_boundary(self):
        self.assertEqual(cvn.months_for(*cvn.day_range("2026-11-01")), [(2026, 10), (2026, 11)])
        self.assertEqual(cvn.months_for(*cvn.day_range("2026-11-30")), [(2026, 11), (2026, 12)])
        self.assertEqual(cvn.months_for(*cvn.day_range("2026-11-15")), [(2026, 11)])


class Source(unittest.TestCase):
    def test_names_outside_the_days_are_dropped(self):
        rows = victims("2026-11-10", 2, extra=[("Early Bird Ltd", "2026-11-07"), ("Late Owl Ltd", "2026-11-12"), ("Inside Co", "2026-11-08")])
        names = cvn.names_in_range(cvn.parse_source(rows), *cvn.day_range("2026-11-10"))
        self.assertIn("Inside Co", names)
        self.assertNotIn("Early Bird Ltd", names)
        self.assertNotIn("Late Owl Ltd", names)
        self.assertIn("filler000.example", names, "the domain is checked too")

    def test_something_that_is_not_a_victim_list_is_refused(self):
        for bad in ({"data": []}, {"victims": "x"}, "oops", [1, 2], [{"nope": 1}] * 10):
            with self.assertRaises(cvn.SourceError):
                cvn.parse_source(bad)

    def test_an_empty_month_is_fine(self):
        self.assertEqual(cvn.parse_source([]), [])


class Matching(unittest.TestCase):
    def test_a_name_missing_from_the_bots_list_is_caught(self):
        """AC-1: the bot leaked a name into a profile and left it off its own list."""
        src = FakeSource({"2026-11": victims("2026-11-10", extra=[(SECRET, "2026-11-10")])})
        report = cvn.run([issue(plant=SECRET)], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "found")
        found = report["issues"][0]
        self.assertEqual(found["outcome"], "found")
        self.assertIsInstance(found["line"], int)
        self.assertEqual(found["details"][0]["where"], ["health.sources[0].source"])
        self.assertEqual((found["details"][0]["words"], found["details"][0]["chars"]), (2, len("zyxwvut holdings")))
        self.assertNotIn("Zyxwvut", json.dumps(report))

    def test_a_match_says_how_common_the_word_is(self):
        src = FakeSource({"2026-11": victims("2026-11-10", extra=[(SECRET, "2026-11-10")])})
        corpus = {"2026-11-01": " zyxwvut holdings ", "2026-11-02": " nothing "}
        report = cvn.run([issue(plant=SECRET)], src, sleep=lambda s: None, corpus=corpus)
        self.assertEqual(report["issues"][0]["details"][0]["inOtherIssues"], 1)

    def test_a_clean_issue_passes_and_reports_how_many_names_were_checked(self):
        src = FakeSource({"2026-11": victims("2026-11-10", extra=[(SECRET, "2026-11-10")])})
        report = cvn.run([issue()], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "pass")
        self.assertEqual(report["issues"][0]["checked"], 40 * 2 + 1)

    def test_issue_words_are_skipped_not_matched(self):
        """AC-3: a victim called like a gang, country, region or sector in the issue."""
        words = [("Akira", "2026-11-10"), ("Canada", "2026-11-10"), ("North America", "2026-11-10"), ("Technology & telecom", "2026-11-10")]
        src = FakeSource({"2026-11": victims("2026-11-10", extra=words)})
        report = cvn.run([issue()], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "pass")
        self.assertEqual(report["issues"][0]["skipped"], 4)

    def test_placeholders_are_skipped(self):
        """Owner's decision 2026-11-25: the source lists masked posts and descriptions as 'victims'."""
        cases = ["Disclosed", "Company #243", "COMPANY 12", "Name upcoming", "Coming soon", "unknown",
                 "An independent asset management firm in Casablanca", "A mid-sized logistics company in Ohio"]
        for text in cases:
            self.assertTrue(cvn.placeholder(add_breachwire.normalize(text), set()), text)
        self.assertTrue(cvn.placeholder("america", {"north america"}), "part of an issue word")

    def test_real_looking_names_are_not_placeholders(self):
        for text in ("Zyxwvut Holdings", "A Plus Roofing", "Company Shop Group", "Acme 2000", "Casablanca Finance"):
            self.assertFalse(cvn.placeholder(add_breachwire.normalize(text), {"north america", "not disclosed"}), text)

    def test_placeholders_in_the_issue_text_pass(self):
        profile = "Uses titles (An independent asset management firm in Casablanca) and Name upcoming; Company #242 masked."
        words = [("An independent asset management firm in Casablanca", "2026-11-10"), ("Name upcoming", "2026-11-10"),
                 ("Company #242", "2026-11-10"), ("Disclosed", "2026-11-10")]
        i = issue()
        i["sectors"][0]["sector"] = "Not disclosed"
        src = FakeSource({"2026-11": victims("2026-11-10", extra=words)})
        report = cvn.run([i], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "pass")
        self.assertEqual(report["issues"][0]["placeholders"], 4)

    def test_a_victim_named_like_a_field_is_not_a_match(self):
        """029 A2: names are compared with the contents, not with our own field names."""
        words = [("Health", "2026-11-10"), ("Groups", "2026-11-10"), ("Quality", "2026-11-10")]
        src = FakeSource({"2026-11": victims("2026-11-10", extra=words)})
        self.assertEqual(cvn.run([issue()], src, sleep=lambda s: None)["outcome"], "pass")

    def test_short_names_are_ignored(self):
        src = FakeSource({"2026-11": victims("2026-11-10", extra=[("GB", "2026-11-10")])})
        self.assertEqual(cvn.run([issue()], src, sleep=lambda s: None)["outcome"], "pass")


class Outcomes(unittest.TestCase):
    def test_unreachable_source_holds_breach_wire(self):
        src = FakeSource({}, fail="the source could not be reached")
        report = cvn.run([issue("2026-11-10"), issue("2026-11-11")], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "held")
        self.assertEqual(report["reason"], "the source could not be reached")
        self.assertEqual(len(src.calls), 1, "after one failure, no more calls")

    def test_too_few_names_holds_breach_wire(self):
        src = FakeSource({"2026-11": victims("2026-11-10", n=2)})
        report = cvn.run([issue()], src, sleep=lambda s: None)
        self.assertEqual(report["outcome"], "held")
        self.assertIn("too few", report["reason"])

    def test_a_found_name_wins_over_a_held_issue(self):
        src = FakeSource({"2026-11": victims("2026-11-10", extra=[(SECRET, "2026-11-10")])})
        report = cvn.run([issue(plant=SECRET), issue("2026-11-25")], src, sleep=lambda s: None)
        self.assertEqual([i["outcome"] for i in report["issues"]], ["found", "held"])
        self.assertEqual(report["outcome"], "found")

    def test_one_call_per_month_and_a_pause_between_calls(self):
        src = FakeSource({"2026-10": victims("2026-10-31"), "2026-11": victims("2026-11-01")})
        pauses = []
        report = cvn.run([issue("2026-11-01"), issue("2026-11-02")], src, sleep=pauses.append)
        self.assertEqual(report["outcome"], "pass")
        self.assertEqual(len(src.calls), 2)
        self.assertEqual(pauses, [cvn.PAUSE])
        self.assertTrue(all(u.startswith("https://api-pro.ransomware.live/victims/?year=2026&month=") for u in src.calls))

    def test_nothing_to_check(self):
        self.assertEqual(cvn.run([], FakeSource({}), sleep=lambda s: None)["outcome"], "none")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


class Changed(unittest.TestCase):
    """AC-4: only issue files changed since the last checked commit."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.email", "t@example.invalid")
        git(self.repo, "config", "user.name", "t")
        self.data = self.repo / cvn.DATA
        self.data.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, files, msg):
        for name, text in files.items():
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / name).write_text(text, "utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", msg)

    def test_without_the_tag_every_issue_is_checked(self):
        self.commit({f"{cvn.DATA}/2026-11-03.json": "{}", f"{cvn.DATA}/index.json": "{}"}, "a")
        self.assertEqual(cvn.changed_files(self.repo), ["2026-11-03.json"])

    def test_with_the_tag_only_new_or_changed_issues(self):
        self.commit({f"{cvn.DATA}/2026-11-03.json": "{}"}, "a")
        git(self.repo, "tag", cvn.CHECKED_TAG)
        self.commit({"site/data/kev.json": "[]"}, "data: KEV")
        self.assertEqual(cvn.changed_files(self.repo), [], "a KEV-only deploy checks nothing")
        self.commit({f"{cvn.DATA}/2026-11-04.json": "{}", f"{cvn.DATA}/index.json": "{}"}, "breachwire: 4")
        self.assertEqual(cvn.changed_files(self.repo), ["2026-11-04.json"])

    def test_files_never_committed_hold_breach_wire(self):
        """029 A2: this check compares commits, so an uncommitted file would slip past it."""
        i = issue()
        self.commit({f"{cvn.DATA}/{i['date']}.json": add_breachwire.to_json(i)}, "a")
        git(self.repo, "tag", cvn.CHECKED_TAG)
        self.assertFalse(cvn.uncommitted(self.repo))
        planted = issue("2026-11-11", plant=SECRET)
        (self.data / f"{planted['date']}.json").write_text(add_breachwire.to_json(planted), "utf-8")
        out = self.repo.parent / f"{self.repo.name}-out"
        with redirect_stdout(io.StringIO()):
            cvn.main(["--repo", str(self.repo)], fetch=FakeSource({}), sleep=lambda s: None, env={"GITHUB_OUTPUT": str(out)})
        text = out.read_text("utf-8")
        out.unlink()
        self.assertIn("name_check=held", text)
        self.assertIn("never committed", text)

    def test_restore_point(self):
        self.commit({"README": "x"}, "a")
        self.assertEqual(cvn.restore_point(self.repo), "")
        git(self.repo, "tag", "deployed")
        self.assertEqual(cvn.restore_point(self.repo), "deployed")
        git(self.repo, "tag", cvn.CHECKED_TAG)
        self.assertEqual(cvn.restore_point(self.repo), cvn.CHECKED_TAG)


class Cli(unittest.TestCase):
    def test_outputs_and_printout_never_carry_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q", "-b", "main")
            git(repo, "config", "user.email", "t@example.invalid")
            git(repo, "config", "user.name", "t")
            i = issue(plant=SECRET)
            (repo / cvn.DATA).mkdir(parents=True)
            (repo / cvn.DATA / f"{i['date']}.json").write_text(add_breachwire.to_json(i), "utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "a")
            out_file = repo / "gh_output"
            src = FakeSource({"2026-11": victims("2026-11-10", extra=[(SECRET, "2026-11-10")])})
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cvn.main(["--repo", str(repo)], fetch=src, sleep=lambda s: None, env={"GITHUB_OUTPUT": str(out_file)})
            self.assertEqual(code, 0, "the run continues; the workflow fails it after publishing the rest")
            outputs = out_file.read_text("utf-8")
            self.assertIn("name_check=found", outputs)
            self.assertIn("name_check_restore=", outputs)
            for text in (outputs, buf.getvalue()):
                self.assertNotIn("Zyxwvut", text)


if __name__ == "__main__":
    unittest.main()


class ContentCheck(unittest.TestCase):
    """Spec 021 (AC-3): gang briefs and curated text are checked against the source's recent victims."""

    BRIEFS = {"akira": {"name": "Akira", "brief": "Ransomware group active since March 2023, often via VPN weaknesses."}}
    CURATED = {"akira": {"aliases": ["GOLD SAHARA"], "techniques": [{"id": "T1133", "name": "External Remote Services"}],
                         "sources": [{"title": "CISA #StopRansomware: Akira", "url": "https://www.cisa.gov/a/glasshouse-industries"}]}}

    def months(self, extra=()):
        rows = [{"victim": f"Filler Company {k:03}", "discovered": "2026-11-20 10:00:00", "group": "akira"} for k in range(30)]
        rows += [{"victim": n, "discovered": "2026-11-21 10:00:00", "group": "qilin"} for n in extra]
        return lambda url: rows

    def check(self, briefs, curated, extra=(), fetch=None):
        return cvn.run_content(briefs, curated, ["Akira", "Qilin"], fetch or self.months(extra), sleep=lambda s: None,
                               today=date(2026, 12, 3))

    def test_clean_text_passes(self):
        r = self.check(self.BRIEFS, self.CURATED, extra=["Glasshouse Industries"])
        self.assertEqual(r["outcome"], "pass")
        self.assertGreater(r["checked"], 0)

    def test_victim_name_in_a_brief_is_found_without_printing_it(self):
        briefs = {"akira": {"name": "Akira", "brief": "Hit Glasshouse Industries in 2026 via VPN weaknesses."}}
        r = self.check(briefs, self.CURATED, extra=["Glasshouse Industries"])
        self.assertEqual(r["outcome"], "found")
        self.assertIn("briefs.akira.brief", r["details"][0]["where"])
        self.assertNotIn("Glasshouse", json.dumps(r))

    def test_victim_name_in_curated_text_is_found(self):
        curated = {"akira": dict(self.CURATED["akira"], aliases=["Glasshouse Industries"])}
        self.assertEqual(self.check(self.BRIEFS, curated, extra=["Glasshouse Industries"])["outcome"], "found")

    def test_links_and_gang_names_are_not_matched(self):
        # the source URL contains the name; a victim called "Akira" is a gang word here
        r = self.check(self.BRIEFS, self.CURATED, extra=["Glasshouse Industries", "Akira"])
        self.assertEqual(r["outcome"], "pass")
        self.assertGreaterEqual(r["skipped"], 1)

    def test_source_down_holds_the_text_back(self):
        def down(url):
            raise cvn.SourceError("the source could not be reached")
        r = self.check(self.BRIEFS, self.CURATED, fetch=down)
        self.assertEqual((r["outcome"], r["reason"]), ("held", "the source could not be reached"))

    def test_this_month_and_last(self):
        self.assertEqual(cvn.content_months(date(2026, 12, 3)), [(2026, 12), (2026, 11)])
        self.assertEqual(cvn.content_months(date(2027, 1, 2)), [(2027, 1), (2026, 12)])
