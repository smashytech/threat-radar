"""Tests for notify_slack.py, the Slack alerts (spec 005 FR-10 to FR-17).

Run from the repo root:
    python3 -m unittest discover -s scripts -p "test_*.py" -v

No real Slack is involved: a tiny local web server plays Slack's part.
The victim names used here are INVENTED (spec 003 FR-2).
"""

import io
import json
from datetime import date
import contextlib
import re
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notify_slack  # noqa: E402

BASE = "https://example.test/"
SECRET_PART = "T0000SECRET/B0000SECRET/xyzSUPERSECRETxyz"


def kev(cve, date, vendor="Acme", product="Widget", ransomware=False, name=None):
    return {"cveID": cve, "vendorProject": vendor, "product": product, "dateAdded": date, "dueDate": "2026-12-01",
            "vulnerabilityName": name or f"{vendor} {product} Remote Code Execution Vulnerability",
            "shortDescription": "Lets an attacker run code.", "requiredAction": "Patch.", "notes": "", "cwes": [],
            "knownRansomwareCampaignUse": "Known" if ransomware else "Unknown"}


def sitrep(date, action=False):
    return {"date": date, "tldr": f"Summary for {date}.", "items": 8, "emerging": 2, "actionNeeded": action}


def breachwire(issue, date, sweden=0):
    return {"date": date, "issue": issue, "window": date, "victims": 21, "groups": 11, "countries": 9, "sweden": sweden}


def texts(payload):
    """Every piece of text Slack will show, as one string."""
    out = [payload["text"]]
    for block in payload["blocks"]:
        if "text" in block:
            out.append(block["text"]["text"])
        for element in block.get("elements", []):
            out.append(element["text"])
    return "\n".join(out)


def our_links_only(test, payload):
    """In Slack text, '<' starts a link or mention. The only ones allowed are links we built to the site."""
    for match in re.finditer(r"<([^>]*)>", texts(payload)):
        test.assertTrue(match.group(1).startswith(BASE), f"unexpected Slack markup: {match.group(0)}")


class Escaping(unittest.TestCase):
    def test_mentions_links_and_ampersands_become_plain_text(self):
        self.assertEqual(notify_slack.slack_escape("<!channel> & <https://evil.example|click>"),
                         "&lt;!channel&gt; &amp; &lt;https://evil.example|click&gt;")

    def test_control_characters_removed_and_long_text_shortened(self):
        self.assertEqual(notify_slack.slack_escape("a\x00b\x1bc"), "abc")
        self.assertEqual(len(notify_slack.slack_escape("x" * 1000, limit=300)), 300)
        self.assertTrue(notify_slack.slack_escape("x" * 1000, limit=300).endswith("…"))


class WhatsNew(unittest.TestCase):
    def test_new_kev_entries_newest_first(self):
        old = [kev("CVE-2026-0001", "2026-11-01"), kev("CVE-2026-0002", "2026-11-02")]
        new = old[1:] + [kev("CVE-2026-0003", "2026-11-05"), kev("CVE-2026-0004", "2026-11-06"), kev("CVE-2026-10000", "2026-11-06")]
        self.assertEqual([e["cveID"] for e in notify_slack.new_kev(old, new)], ["CVE-2026-10000", "CVE-2026-0004", "CVE-2026-0003"])
        self.assertEqual(notify_slack.new_kev(new, new), [])

    def test_new_issues_by_date(self):
        old = {"issues": [sitrep("2026-11-05")]}
        new = {"issues": [sitrep("2026-11-06"), sitrep("2026-11-05")]}
        self.assertEqual([i["date"] for i in notify_slack.new_issues(old, new, notify_slack.SITREP_FIELDS)], ["2026-11-06"])


class KevMessage(unittest.TestCase):
    def test_nothing_new_means_no_message(self):
        self.assertIsNone(notify_slack.kev_message([], BASE))

    def test_three_new_entries(self):
        entries = [kev("CVE-2026-0003", "2026-11-06", ransomware=True), kev("CVE-2026-0002", "2026-11-06"), kev("CVE-2026-0001", "2026-11-05")]
        payload = notify_slack.kev_message(entries, BASE)
        shown = texts(payload)
        self.assertIn("3 new exploited vulnerabilities", shown)
        for cve in ("CVE-2026-0001", "CVE-2026-0002", "CVE-2026-0003"):
            self.assertIn(f"<{BASE}exploited/#{cve}|{cve}>", shown, "each CVE links to its entry on the Exploited page (spec 007)")
        self.assertEqual(shown.count("Known ransomware use"), 1)
        self.assertIn("Acme · Widget · CISA due 2026-12-01", shown)
        self.assertFalse(payload["unfurl_links"])
        self.assertFalse(payload["unfurl_media"])
        self.assertNotIn("more", shown.split("\n")[-1].split("Open Threat Radar")[0])

    def test_twenty_five_new_lists_ten_and_says_how_many_more(self):
        entries = [kev(f"CVE-2026-{1000 + i}", "2026-11-06") for i in range(25)]
        shown = texts(notify_slack.kev_message(entries, BASE))
        self.assertIn("25 new exploited vulnerabilities", shown)
        self.assertEqual(len(re.findall(r"\|CVE-2026-\d+>", shown)), 10)
        self.assertIn("and 15 more", shown)
        self.assertLessEqual(len(notify_slack.kev_message(entries, BASE)["blocks"]), 50, "Slack allows 50 blocks")

    def test_hostile_text_shows_literally(self):
        nasty = kev("CVE-2026-0001", "2026-11-06", vendor="Evil & Co", name="<!channel> look <https://evil.example|here>")
        payload = notify_slack.kev_message([nasty], BASE)
        our_links_only(self, payload)
        self.assertIn("&lt;!channel&gt; look &lt;https://evil.example|here&gt;", texts(payload))
        self.assertIn("Evil &amp; Co", texts(payload))

    def test_odd_cve_id_is_not_made_into_a_link(self):
        payload = notify_slack.kev_message([kev("CVE-2026-0001|x>", "2026-11-06")], BASE)
        our_links_only(self, payload)


class IssueMessages(unittest.TestCase):
    def test_sitrep(self):
        payload = notify_slack.sitrep_message([sitrep("2026-11-06", action=True)], BASE)
        shown = texts(payload)
        for part in ("Cyber Sitrep, Fri 6 Nov 2026", "Action needed", "Summary for 2026-11-06.", "8 items, 2 emerging threats",
                     f"<{BASE}sitrep/?d=2026-11-06|"):
            self.assertIn(part, shown)
        self.assertIsNone(notify_slack.sitrep_message([], BASE))

    def test_breachwire_alert_credits_its_sources(self):
        """Spec 005 amendment A1: the alert names Ransomware.live and RansomLook, linked."""
        msg = notify_slack.breachwire_message([breachwire(76, "2026-11-07")], BASE)
        last = msg["blocks"][-1]
        self.assertEqual(last["type"], "context")
        self.assertEqual(last["elements"][0]["text"],
                         "Source: <https://www.ransomware.live/|Ransomware.live> and <https://www.ransomlook.io/|RansomLook>")

    def test_breachwire_with_sweden_hit_and_no_names(self):
        issue = breachwire(73, "2026-11-04", sweden=1)
        issue["victimNames"] = ["Northwind Traders"]  # planted: must never be sent
        issue["notes"] = "Contoso Pharmaceuticals"
        new = notify_slack.new_issues({"issues": []}, {"issues": [issue]}, notify_slack.BREACHWIRE_FIELDS)
        payload = notify_slack.breachwire_message(new, BASE)
        raw = json.dumps(payload)
        self.assertNotIn("Northwind", raw)
        self.assertNotIn("Contoso", raw)
        shown = texts(payload)
        for part in ("Breach Wire №73", "21 claimed victims in 9 countries, posted by 11 groups", "Sweden hit: 1 organisation claimed",
                     f"<{BASE}breaches/?d=2026-11-04|"):
            self.assertIn(part, shown)
        self.assertNotIn("Sweden hit", texts(notify_slack.breachwire_message([breachwire(76, "2026-11-07")], BASE)))


class GateMessages(unittest.TestCase):
    """Spec 008: deploy gate messages (blocked deploy, code heads-up)."""
    BLOCKED = {"ok": False, "first_run": False, "base": "aaaaaaa", "head": "bbbbbbb", "accepted_rule_change": False,
               "lane_violations": [{"sha": "ccccccc", "subject": "breachwire: <!channel> fold & go", "lane": "breachwire",
                                    "files": ["scripts/add_breachwire.py"]}],
               "rules_changed": ["breachwire"], "rule_failures": [{"gatekeeper": "breachwire"}],
               "code_changes": {"files": ["scripts/add_breachwire.py"], "commits": ["breachwire: <!channel> fold & go"]}}
    RUN = "https://github.com/smashytech/threat-radar/actions/runs/123"

    def text(self, payload):
        return json.dumps(payload, ensure_ascii=False)

    def test_blocked_message_names_the_reason_and_links_the_run(self):
        shown = self.text(notify_slack.gate_message(self.BLOCKED, "blocked", BASE, self.RUN))
        self.assertIn("Deploy stopped", shown)
        self.assertIn("scripts/add_breachwire.py", shown)
        self.assertIn("accept rule change", shown)
        self.assertIn(f"<{self.RUN}|", shown)
        self.assertNotIn("<!channel>", shown, "commit titles are escaped")
        self.assertIn("&lt;!channel&gt; fold &amp; go", shown)

    def test_heads_up_lists_code_changes(self):
        report = dict(self.BLOCKED, ok=True, lane_violations=[], rule_failures=[],
                      code_changes={"files": ["site/today.js"], "commits": ["Today: tooltip"], "more_files": 3})
        shown = self.text(notify_slack.gate_message(report, "heads-up", BASE, self.RUN))
        self.assertIn("Code changed", shown)
        self.assertIn("site/today.js", shown)
        self.assertIn("Today: tooltip", shown)
        self.assertIn("3 more", shown)

    def test_no_heads_up_for_data_only_or_first_run(self):
        quiet = dict(self.BLOCKED, ok=True, lane_violations=[], rule_failures=[], code_changes={"files": [], "commits": []})
        self.assertIsNone(notify_slack.gate_message(quiet, "heads-up", BASE, self.RUN))
        self.assertIsNone(notify_slack.gate_message(dict(quiet, first_run=True), "heads-up", BASE, self.RUN))

    def test_heads_up_after_a_manual_approval_even_without_code(self):
        report = dict(self.BLOCKED, ok=True, rule_failures=[], approved_publisher_commits=True,
                      code_changes={"files": [], "commits": []})
        shown = self.text(notify_slack.gate_message(report, "heads-up", BASE, self.RUN))
        self.assertIn("manual approval", shown)
        self.assertIn("approved by a manual run", shown)

    def test_only_github_run_links(self):
        shown = self.text(notify_slack.gate_message(self.BLOCKED, "blocked", BASE, "https://evil.example/run"))
        self.assertNotIn("evil.example", shown)

    def test_cli_dry_run_with_a_gate_report(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = notify_slack.main(["--site-url", BASE, "--gate-report", json.dumps(self.BLOCKED), "--gate-kind", "blocked",
                                "--run-url", self.RUN, "--dry-run"], env={})
        self.assertEqual(code, 0)
        self.assertIn("Deploy stopped", out.getvalue())

    def test_cli_rejects_a_broken_report(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(notify_slack.main(["--site-url", BASE, "--gate-report", "{not json", "--gate-kind", "blocked"], env={}), 2)


class OldIssues(unittest.TestCase):
    """Spec 012 FR-5: issues imported from the archive (or any catch-up) older than 3 days aren't announced."""

    def test_only_recent_breach_wire_issues_are_announced(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "old", Path(tmp) / "new"
            for root, issues in ((old, [breachwire(75, "2026-11-06")]),
                                 (new, [breachwire(77, "2026-11-08"), breachwire(76, "2026-11-04"), breachwire(75, "2026-11-06"),
                                        breachwire(40, "2026-10-02")])):
                (root / "breachwire").mkdir(parents=True)
                (root / "breachwire" / "index.json").write_text(json.dumps({"issues": issues}), "utf-8")
            alerts, notes = notify_slack.messages_for(old, new, BASE, today=date(2026, 11, 8))
            self.assertEqual([a.count for a in alerts], [1], "only №77; №76 (4 days old) and №40 are not announced")
            self.assertIn("Breach Wire: 2 older issue(s) not announced", notes)
            alerts, _ = notify_slack.messages_for(old, new, BASE, today=date(2026, 11, 7))
            self.assertEqual([a.count for a in alerts], [2], "on 7 Nov, №76 from the 4th is still within 3 days")


class NameCheckMessages(unittest.TestCase):
    """Spec 011: the independent victim-name check held Breach Wire back."""
    RUN = "https://github.com/smashytech/threat-radar/actions/runs/123"

    def test_found_gives_issue_and_line_and_the_removal_steps(self):
        report = {"source": "Ransomware.live", "outcome": "found", "reason": None,
                  "issues": [{"date": "2026-11-26", "outcome": "found", "checked": 120, "skipped": 1, "line": 42}]}
        shown = json.dumps(notify_slack.name_check_message(report, BASE, self.RUN))
        self.assertIn("2026-11-26", shown)
        self.assertIn("line 42", shown)
        self.assertIn("SECURITY.md", shown)

    def test_held_says_why_and_which_issues_wait(self):
        report = {"source": "Ransomware.live", "outcome": "held", "reason": "the source answered HTTP 429",
                  "issues": [{"date": "2026-11-26", "outcome": "held"}]}
        shown = json.dumps(notify_slack.name_check_message(report, BASE, self.RUN))
        self.assertIn("held back", shown)
        self.assertIn("HTTP 429", shown)
        self.assertIn("2026-11-26", shown)

    def test_pass_sends_nothing(self):
        self.assertIsNone(notify_slack.name_check_message({"outcome": "pass", "issues": []}, BASE))


class MissingDays(unittest.TestCase):
    """Spec 029 A2: dates and fixed wording only."""

    def test_message(self):
        report = {"missing": [{"day": "2026-12-21", "reason": "Ransomware.live couldn't be used"}, {"day": "<!channel>", "reason": "x"}]}
        text = json.dumps(notify_slack.missing_message(report, BASE))
        self.assertIn("missing 1 day.", text)
        self.assertIn("Mon 21 Dec 2026", text)
        self.assertNotIn("<!channel>", text)

    def test_nothing_missing_says_nothing(self):
        self.assertIsNone(notify_slack.missing_message({"missing": []}, BASE))


class FromData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old, self.new = Path(self.tmp.name) / "old", Path(self.tmp.name) / "new"

    def write(self, root, kev_entries=None, sitreps=None, issues=None):
        if kev_entries is not None:
            root.mkdir(parents=True, exist_ok=True)
            (root / "kev.json").write_text(json.dumps(kev_entries), "utf-8")
        if sitreps is not None:
            (root / "sitrep").mkdir(parents=True, exist_ok=True)
            (root / "sitrep" / "index.json").write_text(json.dumps({"issues": sitreps}), "utf-8")
        if issues is not None:
            (root / "breachwire").mkdir(parents=True, exist_ok=True)
            (root / "breachwire" / "index.json").write_text(json.dumps({"issues": issues}), "utf-8")

    def test_one_message_per_kind_in_order(self):
        self.write(self.old, [kev("CVE-2026-0001", "2026-11-05")], [sitrep("2026-11-05")], [breachwire(75, "2026-11-06")])
        self.write(self.new, [kev("CVE-2026-0001", "2026-11-05"), kev("CVE-2026-0002", "2026-11-06")],
                   [sitrep("2026-11-06"), sitrep("2026-11-05")], [breachwire(76, "2026-11-07"), breachwire(75, "2026-11-06")])
        messages, notes = notify_slack.messages_for(self.old, self.new, BASE)
        self.assertEqual([m.kind for m in messages], ["KEV", "Sitrep", "Breach Wire"])
        self.assertEqual([m.count for m in messages], [1, 1, 1])
        self.assertEqual(notes, [])

    def test_nothing_new_nothing_sent(self):
        self.write(self.old, [kev("CVE-2026-0001", "2026-11-05")], [sitrep("2026-11-05")], [breachwire(75, "2026-11-06")])
        self.write(self.new, [kev("CVE-2026-0001", "2026-11-05")], [sitrep("2026-11-05")], [breachwire(75, "2026-11-06")])
        self.assertEqual(notify_slack.messages_for(self.old, self.new, BASE)[0], [])

    def test_missing_old_data_is_no_baseline_not_a_flood(self):
        self.write(self.old, [kev("CVE-2026-0001", "2026-11-05")])
        self.write(self.new, [kev("CVE-2026-0001", "2026-11-05")], [sitrep("2026-11-06")], [breachwire(76, "2026-11-07")])
        messages, notes = notify_slack.messages_for(self.old, self.new, BASE)
        self.assertEqual(messages, [])
        self.assertEqual(len(notes), 2)

    def test_empty_or_broken_old_file_is_skipped_not_a_crash(self):
        self.write(self.old, [kev("CVE-2026-0001", "2026-11-05")], [sitrep("2026-11-05")])
        (self.old / "sitrep" / "index.json").write_text("", "utf-8")
        self.write(self.new, [kev("CVE-2026-0001", "2026-11-05"), kev("CVE-2026-0002", "2026-11-06")], [sitrep("2026-11-06")])
        messages, notes = notify_slack.messages_for(self.old, self.new, BASE)
        self.assertEqual([m.kind for m in messages], ["KEV"])
        self.assertEqual(notes, ["Sitrep: couldn't read sitrep/index.json; skipped this time"])


class WatchList(unittest.TestCase):
    """Spec 023 AC-4: new watch-list entries, worked out from the stored Sitreps and KEV in each folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old, self.new = Path(self.tmp.name) / "old", Path(self.tmp.name) / "new"

    def write(self, root, issues, kev_entries=()):
        import test_build_watchlist as twl
        (root / "sitrep").mkdir(parents=True, exist_ok=True)
        (root / "kev.json").write_text(json.dumps(list(kev_entries)), "utf-8")
        for day, titles in issues.items():
            (root / "sitrep" / f"{day}.json").write_text(json.dumps(twl.sitrep(day, titles)), "utf-8")

    def watch(self):
        return [m for m in notify_slack.messages_for(self.old, self.new, BASE)[0] if m.kind == "Watch list"]

    def test_new_entries_send_one_message(self):
        self.write(self.old, {"2026-12-10": ["Not yet exploited: Old flaw CVE-2026-1111"]})
        self.write(self.new, {"2026-12-10": ["Not yet exploited: Old flaw CVE-2026-1111"],
                              "2026-12-11": ["Not yet exploited: NemesIIS <!channel> CVE-2026-142748"]})
        [m] = self.watch()
        self.assertEqual(m.count, 1)
        text = texts(m.payload)
        self.assertIn("CVE-2026-142748", text)
        self.assertNotIn("CVE-2026-1111", text)
        self.assertIn("&lt;!channel&gt;", text)
        self.assertIn(f"{BASE}watch/#CVE-2026-142748", text)
        our_links_only(self, m.payload)

    def test_twelve_new_lists_ten_and_says_how_many_more(self):
        self.write(self.old, {})
        titles = [f"Not yet exploited: Flaw CVE-2026-{1000 + n} and CVE-2026-{2000 + n}" for n in range(6)]
        self.write(self.new, {"2026-12-11": titles})
        [m] = self.watch()
        self.assertEqual(m.count, 12)
        self.assertIn("and 2 more", texts(m.payload))

    def test_nothing_new_or_already_in_kev_sends_nothing(self):
        self.write(self.old, {"2026-12-10": ["Not yet exploited: CVE-2026-1111"]})
        self.write(self.new, {"2026-12-10": ["Not yet exploited: CVE-2026-1111"],
                              "2026-12-11": ["Not yet exploited: CVE-2026-2222"]},
                   [kev("CVE-2026-2222", "2026-12-11")])
        self.assertEqual(self.watch(), [])

    def test_no_earlier_sitreps_is_no_baseline_not_a_flood(self):
        self.write(self.new, {"2026-12-11": ["Not yet exploited: CVE-2026-2222"]})
        messages, notes = notify_slack.messages_for(self.old, self.new, BASE)
        self.assertEqual([m.kind for m in messages], [])
        self.assertIn("Watch list: no earlier data to compare with; skipped this time", notes)


class FakeSlack(BaseHTTPRequestHandler):
    """Plays Slack: /ok → 200 ok, /bad → 400 invalid_payload, /gone → 404 no_service, /slow → too slow."""
    requests = []

    def do_POST(self):  # noqa: N802 (name required by http.server)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        FakeSlack.requests.append({"path": self.path, "type": self.headers["Content-Type"], "body": json.loads(body)})
        status, reply = {"ok": (200, "ok"), "bad": (400, "invalid_payload"), "gone": (404, "no_service")}.get(self.path.split("/")[-1], (200, "ok"))
        if self.path.endswith("/slow"):
            time.sleep(1.5)
        try:
            self.send_response(status)
            self.end_headers()
            self.wfile.write(reply.encode())
        except OSError:
            pass  # the "too slow" client has already hung up

    def log_message(self, *args):
        pass


class Sending(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeSlack)  # one slow request mustn't block the next test
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.root = f"http://127.0.0.1:{cls.server.server_port}/services/{SECRET_PART}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        FakeSlack.requests = []
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old, self.new = Path(self.tmp.name) / "old", Path(self.tmp.name) / "new"
        for root, entries in ((self.old, [kev("CVE-2026-0001", "2026-11-05")]),
                              (self.new, [kev("CVE-2026-0001", "2026-11-05"), kev("CVE-2026-0002", "2026-11-06")])):
            root.mkdir()
            (root / "kev.json").write_text(json.dumps(entries), "utf-8")
            (root / "sitrep").mkdir()
            (root / "breachwire").mkdir()
        (self.old / "sitrep" / "index.json").write_text(json.dumps({"issues": [sitrep("2026-11-05")]}), "utf-8")
        (self.new / "sitrep" / "index.json").write_text(json.dumps({"issues": [sitrep("2026-11-06"), sitrep("2026-11-05")]}), "utf-8")
        for root in (self.old, self.new):
            (root / "breachwire" / "index.json").write_text(json.dumps({"issues": [breachwire(75, "2026-11-06")]}), "utf-8")
        self.sleeps = []

    def run_main(self, *args, url=None, allow_local=True):
        env = {} if url is None else {"SLACK_WEBHOOK_URL": url}
        out, err = io.StringIO(), io.StringIO()
        prefixes = ("https://hooks.slack.com/", "http://127.0.0.1:") if allow_local else notify_slack.WEBHOOK_PREFIXES
        with mock.patch.object(notify_slack, "WEBHOOK_PREFIXES", prefixes), mock.patch.object(notify_slack, "TIMEOUT", 0.5), \
                redirect_stdout(out), redirect_stderr(err):
            code = notify_slack.main(["--old", str(self.old), "--new", str(self.new), "--site-url", BASE, *args],
                                     env=env, sleep=self.sleeps.append)
        output = out.getvalue() + err.getvalue()
        self.assertNotIn("SECRET", output, "the webhook address must never be printed")
        return code, output

    def test_sends_json_and_reports_without_the_address(self):
        code, output = self.run_main(url=self.root + "/ok")
        self.assertEqual(code, 0)
        self.assertEqual(len(FakeSlack.requests), 2, "KEV + Sitrep; Breach Wire had nothing new")
        self.assertEqual(FakeSlack.requests[0]["type"], "application/json")
        self.assertIn("1 new exploited vulnerability", FakeSlack.requests[0]["body"]["text"])
        self.assertEqual(self.sleeps, [notify_slack.PAUSE], "a pause between messages (Slack allows about one per second)")
        self.assertIn("KEV: 1 new → sent", output)
        self.assertIn("Breach Wire: nothing new", output)

    def test_refused_or_unreachable_is_a_failure_with_slacks_reason(self):
        for path, reason in (("/bad", "invalid_payload"), ("/gone", "no_service"), ("/slow", "timed out")):
            code, output = self.run_main(url=self.root + path)
            self.assertEqual(code, 1, path)
            self.assertIn(reason, output)

    def test_no_secret_means_skip_quietly(self):
        code, output = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("aren't set up", output)
        self.assertEqual(FakeSlack.requests, [])

    def test_only_slack_addresses_are_accepted(self):
        code, output = self.run_main(url=self.root + "/ok", allow_local=False)
        self.assertEqual(code, 2)
        self.assertIn("doesn't look like a Slack webhook", output)
        self.assertEqual(FakeSlack.requests, [])

    def test_test_message(self):
        code, output = self.run_main("--test-message", url=self.root + "/ok")
        self.assertEqual(code, 0)
        self.assertEqual(len(FakeSlack.requests), 1)
        self.assertIn("Threat Radar alerts are set up", FakeSlack.requests[0]["body"]["text"])

    def test_dry_run_shows_messages_and_sends_nothing(self):
        code, output = self.run_main("--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(FakeSlack.requests, [])
        self.assertIn('"unfurl_links": false', output)


if __name__ == "__main__":
    unittest.main()
