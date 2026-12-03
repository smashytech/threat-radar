"""Tests for check_curator.py (spec 021, AC-2): what a curator commit may and may not change."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_curator as cc  # noqa: E402

SRC_CISA = {"title": "CISA #StopRansomware: Akira", "url": "https://www.cisa.gov/news-events/cybersecurity-advisories/aa24-109a"}
SRC_MITRE = {"title": "MITRE ATT&CK: Akira (G1024)", "url": "https://attack.mitre.org/groups/G1024/"}

BRIEFS = {"akira": {"name": "Akira", "brief": "Ransomware group active since March 2023."}}
CURATED = {
    "akira": {"attackId": "G1024", "cves": ["CVE-2024-40766"], "techniques": [{"id": "T1133", "name": "External Remote Services"}],
              "sources": [SRC_CISA]},
    "n0n": {"type": "extortion"},
    "apt29": {"type": "state", "name": "APT29", "brief": "Russian espionage group known for quiet intrusions.",
              "attribution": {"to": "Russia (SVR)", "by": "US, UK and Poland"}, "sources": [SRC_CISA]},
}


def brief(name):
    return {"name": name, "brief": f"{name} is a ransomware group active since 2025, per public reporting."}


class Allowed(unittest.TestCase):
    def ok(self, new_briefs, new_curated):
        self.assertEqual(cc.check(BRIEFS, new_briefs, CURATED, new_curated), [])

    def test_no_change(self):
        self.ok(BRIEFS, CURATED)

    def test_new_briefs_up_to_five(self):
        nb = dict(BRIEFS, **{k: brief(k.capitalize()) for k in ("qilin", "play", "lynx", "safepay", "medusa")})
        self.ok(nb, CURATED)

    def test_extend_a_gang_and_add_new_gangs(self):
        nc = copy.deepcopy(CURATED)
        nc["akira"]["cves"].append("CVE-2024-40711")
        nc["akira"]["techniques"].append({"id": "T1078", "name": "Valid Accounts"})
        nc["akira"]["sources"].append(SRC_MITRE)
        nc["play"] = {"attackId": "G1040", "techniques": [{"id": "T1190", "name": "Exploit Public-Facing Application"}],
                      "sources": [{"title": "CISA AA23-352A", "url": "https://www.cisa.gov/x"}]}
        nc["qilin"] = {"aliases": ["Agenda"], "sources": [{"title": "IC3 PSA", "url": "https://www.ic3.gov/y"}]}
        self.ok(BRIEFS, nc)

    def test_gang_may_gain_an_attack_id(self):
        nc = copy.deepcopy(CURATED)
        nc["n0n"] = {"type": "extortion", "attackId": "G1099", "sources": [SRC_MITRE]}
        self.ok(BRIEFS, nc)


class Refused(unittest.TestCase):
    def refused(self, new_briefs, new_curated, *words):
        problems = cc.check(BRIEFS, new_briefs, CURATED, new_curated)
        self.assertTrue(problems, "should be refused")
        text = " ".join(problems)
        for w in words:
            self.assertIn(w, text)

    def test_state_entry_changed_removed_or_added(self):
        nc = copy.deepcopy(CURATED)
        nc["apt29"]["brief"] = "Something else entirely about this group."
        self.refused(BRIEFS, nc, "apt29", "state-backed")
        nc = copy.deepcopy(CURATED)
        del nc["apt29"]
        self.refused(BRIEFS, nc, "apt29", "state-backed")
        nc = copy.deepcopy(CURATED)
        nc["volttyphoon"] = {"type": "state", "name": "Volt Typhoon", "brief": "x" * 30,
                             "attribution": {"to": "China", "by": "US"}, "sources": [SRC_CISA]}
        self.refused(BRIEFS, nc, "volttyphoon", "state-backed")

    def test_gang_turned_into_state(self):
        nc = copy.deepcopy(CURATED)
        nc["akira"]["type"] = "state"
        self.refused(BRIEFS, nc, "akira")

    def test_nothing_removed_or_replaced(self):
        for field, value in (("cves", []), ("techniques", []), ("sources", [SRC_MITRE])):
            nc = copy.deepcopy(CURATED)
            nc["akira"][field] = value
            self.refused(BRIEFS, nc, "akira", field)
        nc = copy.deepcopy(CURATED)
        nc["akira"]["attackId"] = "G9999"
        self.refused(BRIEFS, nc, "akira", "attackId")
        nc = copy.deepcopy(CURATED)
        del nc["n0n"]
        self.refused(BRIEFS, nc, "n0n", "removed")

    def test_approved_brief_changed_or_removed(self):
        self.refused({"akira": {"name": "Akira", "brief": "A different text."}}, CURATED, "akira", "brief")
        self.refused({}, CURATED, "akira", "removed")

    def test_source_outside_the_allowed_sites(self):
        nc = copy.deepcopy(CURATED)
        nc["akira"]["sources"].append({"title": "A vendor blog", "url": "https://blog.example.com/akira"})
        self.refused(BRIEFS, nc, "akira", "blog.example.com")
        nc = copy.deepcopy(CURATED)
        nc["akira"]["sources"].append({"title": "Look-alike", "url": "https://cisa.gov.evil.example/x"})
        self.refused(BRIEFS, nc, "akira", "cisa.gov.evil.example")

    def test_weekly_limits(self):
        nb = dict(BRIEFS, **{f"gang{i}": brief(f"Gang{i}") for i in range(6)})
        self.refused(nb, CURATED, "6 new briefs", "5")
        nc = copy.deepcopy(CURATED)
        for k in ("play", "qilin", "lynx", "safepay"):
            nc[k] = {"techniques": [{"id": "T1486", "name": "Data Encrypted for Impact"}], "sources": [SRC_MITRE]}
        self.refused(BRIEFS, nc, "4 gangs", "3")

    def test_new_brief_must_pass_the_brief_rules(self):
        self.refused(dict(BRIEFS, qilin={"name": "Qilin", "brief": "x" * 200}), CURATED, "qilin")


class OnlyCuratorCommitsAreChecked(unittest.TestCase):
    def test_subjects(self):
        self.assertTrue(cc.is_curator("curator: week 49"))
        self.assertFalse(cc.is_curator("Spec 018: curated entries approved"))


if __name__ == "__main__":
    unittest.main()


class EndToEnd(unittest.TestCase):
    """main() checks only curator commits since the 'deployed' tag, each against its parent."""

    def setUp(self):
        import tempfile, subprocess, json
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.sh = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True, text=True)
        self.sh("init", "-q")
        self.sh("config", "user.email", "t@example.org")
        self.sh("config", "user.name", "t")
        (self.repo / "content").mkdir()
        self.write = lambda b, c: ((self.repo / cc.BRIEFS).write_text(json.dumps(b)), (self.repo / cc.CURATED).write_text(json.dumps(c)))
        self.write(BRIEFS, CURATED)
        self.sh("add", "-A")
        self.sh("commit", "-qm", "start")
        self.sh("tag", "deployed")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, subject, briefs, curated):
        self.write(briefs, curated)
        self.sh("commit", "-qam", subject)

    def test_owner_may_change_anything_curator_may_not(self):
        nc = copy.deepcopy(CURATED)
        del nc["apt29"]
        self.commit("Spec 018: owner removes APT29", BRIEFS, nc)
        self.assertEqual(cc.main(["--repo", str(self.repo)]), 0)
        self.commit("curator: week 49", dict(BRIEFS, qilin=brief("Qilin")), nc)
        self.assertEqual(cc.main(["--repo", str(self.repo)]), 0)
        self.commit("curator: week 50", {}, nc)  # removes approved briefs
        self.assertEqual(cc.main(["--repo", str(self.repo)]), 1)
