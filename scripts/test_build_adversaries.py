"""Tests for build_adversaries.py (spec 018, step 1: AC-1, AC-2 and the Sitrep matching rule)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_adversaries as ba  # noqa: E402


def issue(date, window, groups):
    return {"date": date, "window": window, "groups": [
        {"name": n, "hits": h, "countries": c, "sectors": s} for n, h, c, s in groups]}


ISSUES = {
    "2026-10-02": issue("2026-10-02", "2026-10-01", [
        ("Akira", 3, ["United States", "Country not disclosed"], ["Manufacturing & industrial"]),
        ("Qilin", 10, ["Germany"], ["Healthcare & life sciences"])]),
    "2026-11-20": issue("2026-11-20", "2026-11-19", [
        ("AKIRA", 4, ["United States", "Italy"], ["Professional services", "Not disclosed"]),
        ("Qilin", 12, ["Germany", "France"], ["Healthcare & life sciences"])]),
    "2026-11-30": issue("2026-11-30", "2026-11-29", [
        ("Akira", 2, ["Italy"], ["Professional services"]),
        ("Qilin", 15, ["Germany"], ["Education"])]),
}
BRIEFS = {"akira": {"name": "Akira", "brief": "Ransomware group active since March 2023."}}
KEV = [
    {"cveID": "CVE-2024-40766", "vendorProject": "SonicWall", "product": "SonicOS", "knownRansomwareCampaignUse": "Known"},
    {"cveID": "CVE-2023-20269", "vendorProject": "Cisco", "product": "ASA and FTD", "knownRansomwareCampaignUse": "Unknown"},
]
CURATED = {
    "akira": {
        "aliases": ["Akira_v2"],
        "attackId": "G1024",
        "cves": ["CVE-2024-40766", "CVE-2023-20269"],
        "techniques": [{"id": "T1133", "name": "External Remote Services"}, {"id": "T1003.001", "name": "LSASS Memory"}],
        "sources": [{"title": "CISA #StopRansomware: Akira", "url": "https://www.cisa.gov/example"}],
    },
}
SITREP = {
    "2026-11-21": {"items": [{"title": "Akira ransomware hits SonicWall VPNs", "description": "..."}], "emerging": []},
    "2026-11-25": {"items": [{"title": "Kids play outside", "description": "Qilin? no. akira lowercase."}], "emerging": []},
    "2026-11-28": {"items": [], "emerging": [{"title": "Qilin claims a hospital", "description": "The Qilin ransomware leak site ..."}]},
}


def by_key(out):
    return {g["key"]: g for g in out["groups"]}


class Build(unittest.TestCase):
    def setUp(self):
        self.out = ba.build(ISSUES, BRIEFS, ba.validate_curated(CURATED, ba.kev_index(KEV)), ba.kev_index(KEV), SITREP)
        self.g = by_key(self.out)

    def test_spellings_merge_under_one_key(self):
        self.assertEqual(sorted(self.g), ["akira", "qilin"])
        self.assertEqual(self.g["akira"]["name"], "Akira")

    def test_activity(self):
        a = self.g["akira"]
        self.assertEqual(a["claims"], 9)
        self.assertEqual(a["days"], 3)
        self.assertEqual(a["months"], {"2026-10": 3, "2026-11": 6})
        self.assertEqual(a["firstSeen"], "2026-10-01")
        self.assertEqual(a["lastSeen"], "2026-11-29")
        self.assertEqual(a["issues"], ["2026-11-30", "2026-11-20", "2026-10-02"])
        self.assertEqual(self.out["from"], "2026-10-01")
        self.assertEqual(self.out["to"], "2026-11-29")

    def test_countries_and_sectors_are_days_listed_without_placeholders(self):
        a = self.g["akira"]
        self.assertEqual(a["countries"], [{"name": "Italy", "days": 2}, {"name": "United States", "days": 2}])
        self.assertEqual(a["sectors"], [{"name": "Professional services", "days": 2}, {"name": "Manufacturing & industrial", "days": 1}])

    def test_last_30_days_and_rising(self):
        q = self.g["qilin"]  # window 2026-11-29: last 30 = 31 Oct..29 Nov
        self.assertEqual((q["last30"], q["prev30"]), (27, 10))
        self.assertTrue(q["rising"])  # 27 >= 20 and 27 >= 15
        self.assertFalse(self.g["akira"]["rising"])  # under 20 claims

    def test_rising_rule_edges(self):
        self.assertTrue(ba.is_rising(20, 13))
        self.assertFalse(ba.is_rising(20, 14))   # 20 < 21
        self.assertFalse(ba.is_rising(19, 0))
        self.assertTrue(ba.is_rising(30, 20))    # exactly 1.5 ×

    def test_brief_type_and_curated(self):
        a = self.g["akira"]
        self.assertEqual(a["brief"], "Ransomware group active since March 2023.")
        self.assertEqual(a["type"], "ransomware")
        self.assertNotIn("brief", self.g["qilin"])
        self.assertEqual(a["attackId"], "G1024")
        self.assertEqual(a["cves"][0], {"id": "CVE-2024-40766", "vendor": "SonicWall", "product": "SonicOS", "ransomware": True})
        self.assertEqual(a["techniques"][1], {"id": "T1003.001", "name": "LSASS Memory"})
        self.assertEqual(a["sources"][0]["url"], "https://www.cisa.gov/example")
        self.assertNotIn("cves", self.g["qilin"])

    def test_sitrep_news(self):
        self.assertEqual(self.g["akira"]["news"], ["2026-11-21"])  # lowercase "akira" doesn't count
        self.assertEqual(self.g["qilin"]["news"], ["2026-11-28"])  # 2026-11-25 says neither "Qilin" with "ransom" nor "Akira"

    def test_same_bytes(self):
        again = ba.build(ISSUES, BRIEFS, ba.validate_curated(CURATED, ba.kev_index(KEV)), ba.kev_index(KEV), SITREP)
        self.assertEqual(ba.to_text(self.out), ba.to_text(again))

    def test_only_allowed_fields_reach_the_file(self):
        allowed = {"key", "name", "type", "brief", "claims", "days", "months", "firstSeen", "lastSeen", "last30", "prev30",
                   "rising", "countries", "sectors", "issues", "news", "aliases", "attackId", "cves", "techniques", "sources",
                   "attribution"}
        for g in self.out["groups"]:
            self.assertLessEqual(set(g), allowed)


class Matcher(unittest.TestCase):
    def test_whole_words_case_sensitive(self):
        self.assertTrue(ba.mentions("Akira ransomware is back", "Akira"))
        self.assertFalse(ba.mentions("akira ransomware", "Akira"))
        self.assertFalse(ba.mentions("Akiravirus ransomware", "Akira"))

    def test_every_name_needs_ransom_extortion_or_leak_context(self):
        # Gang names can be vendors or products too (found on real data: "Barracuda", "Falcon").
        self.assertFalse(ba.mentions("Barracuda patches ESG flaw chain", "Barracuda"))
        self.assertFalse(ba.mentions('CERT-In flags "Crafty Falcon" attack chains', "Falcon"))
        self.assertTrue(ba.mentions('FIFA confirms breach after "Handsome Boy Hacking Club" extortion attempt', "Handsome Boy Hacking Club"))
        self.assertTrue(ba.mentions("The group added 12 firms to its leak site: Medusa", "Medusa"))

    def test_short_or_common_names_need_ransom(self):
        self.assertFalse(ba.mentions("Play the new trailer", "Play"))
        self.assertTrue(ba.mentions("Play ransomware gang hits a city", "Play"))
        self.assertFalse(ba.mentions("Qilin? no.", "Qilin"))
        self.assertTrue(ba.mentions("The Qilin leak site lists a ransom note", "Qilin"))

    def test_long_names_need_context_too(self):
        self.assertTrue(ba.mentions("Researchers tie INC Ransom to …", "INC Ransom"))  # its own name says ransom
        self.assertFalse(ba.mentions("The Gentlemen posted new claims", "The Gentlemen"))
        self.assertTrue(ba.mentions("The Gentlemen ransomware posted new claims", "The Gentlemen"))


class Curated(unittest.TestCase):
    KEVI = ba.kev_index(KEV)

    def bad(self, entry, field):
        with self.assertRaises(ba.CuratedError) as ctx:
            ba.validate_curated({"akira": entry}, self.KEVI)
        self.assertIn("akira", str(ctx.exception))
        self.assertIn(field, str(ctx.exception))

    def good(self, **over):
        e = json.loads(json.dumps(CURATED["akira"]))
        e.update(over)
        return e

    def test_valid_file_passes(self):
        self.assertEqual(ba.validate_curated(CURATED, self.KEVI)["akira"]["attackId"], "G1024")

    def test_cve_not_in_catalog(self):
        self.bad(self.good(cves=["CVE-2099-0001"]), "cves")

    def test_malformed_cve(self):
        self.bad(self.good(cves=["cve 2024 1"]), "cves")

    def test_malformed_technique(self):
        self.bad(self.good(techniques=[{"id": "TA0001", "name": "Initial Access"}]), "techniques")

    def test_non_https_link(self):
        self.bad(self.good(sources=[{"title": "x", "url": "http://www.cisa.gov/a"}]), "sources")
        self.bad(self.good(sources=[{"title": "x", "url": "javascript:alert(1)"}]), "sources")

    def test_too_long(self):
        self.bad(self.good(aliases=["x" * 41]), "aliases")
        self.bad(self.good(techniques=[{"id": "T1133", "name": "n" * 61}]), "techniques")

    def test_unknown_field_and_bad_attack_id(self):
        self.bad(self.good(notes="hi"), "notes")
        self.bad(self.good(attackId="1024"), "attackId")

    def test_markup_or_links_in_text(self):
        self.bad(self.good(aliases=["<b>x</b>"]), "aliases")
        self.bad(self.good(techniques=[{"id": "T1133", "name": "see www.example.com"}]), "techniques")

    def test_facts_need_a_source(self):
        e = self.good()
        del e["sources"]
        self.bad(e, "sources")

    def test_type_only_entry_needs_no_source(self):
        self.assertEqual(ba.validate_curated({"n0n": {"type": "extortion"}}, self.KEVI)["n0n"]["type"], "extortion")
        self.bad({"type": "spy"}, "type")


STATE = {
    "volttyphoon": {
        "type": "state", "name": "Volt Typhoon", "brief": "Hides in critical-infrastructure networks using built-in tools.",
        "attribution": {"to": "China", "by": "US and partners"},
        "aliases": ["Vanguard Panda", "VT"], "attackId": "G1017",
        "cves": ["CVE-2023-20269"],
        "techniques": [{"id": "T1190", "name": "Exploit Public-Facing Application"}],
        "sources": [{"title": "CISA AA24-038A", "url": "https://www.cisa.gov/example-vt"}],
    },
}


class StateBacked(unittest.TestCase):
    """Spec 018 step 2 (AC-6)."""
    KEVI = ba.kev_index(KEV)

    def bad(self, over, field, drop=()):
        e = json.loads(json.dumps(STATE["volttyphoon"]))
        e.update(over)
        for d in drop:
            del e[d]
        with self.assertRaises(ba.CuratedError) as ctx:
            ba.validate_curated({"volttyphoon": e}, self.KEVI)
        self.assertIn("volttyphoon", str(ctx.exception))
        self.assertIn(field, str(ctx.exception))

    def test_valid_state_entry(self):
        self.assertEqual(ba.validate_curated(STATE, self.KEVI)["volttyphoon"]["attribution"], {"to": "China", "by": "US and partners"})

    def test_state_entries_need_name_brief_attribution_and_source(self):
        for field in ("name", "brief", "attribution", "sources"):
            self.bad({}, field, drop=(field,))

    def test_state_field_rules(self):
        self.bad({"brief": "b" * 161}, "brief")
        self.bad({"brief": "See www.example.com for more about them."}, "brief")
        self.bad({"attribution": {"to": "China"}}, "attribution")
        self.bad({"attribution": {"to": "China", "by": "US", "when": "2024"}}, "attribution")
        self.bad({"name": "Volt Typhoon Two"}, "name")  # the key must be the name's key

    def test_gangs_may_not_carry_state_fields(self):
        with self.assertRaises(ba.CuratedError) as ctx:
            ba.validate_curated({"akira": {"brief": "A brief that belongs in group-briefs.json."}}, self.KEVI)
        self.assertIn("brief", str(ctx.exception))

    def test_state_key_may_not_clash_with_a_gang(self):
        curated = ba.validate_curated({"akira": {"type": "state", "name": "Akira", "brief": "Not a state group at all, really.",
                                                 "attribution": {"to": "Nowhere", "by": "Nobody"},
                                                 "sources": [{"title": "x source", "url": "https://a.example.org/x"}]}}, self.KEVI)
        with self.assertRaises(ba.CuratedError):
            ba.build(ISSUES, BRIEFS, curated, self.KEVI, SITREP)

    def test_build_adds_state_groups_without_activity(self):
        sitrep = dict(SITREP)
        sitrep["2026-11-27"] = {"items": [{"title": "Volt Typhoon back in US utilities", "description": "No ransom here."}], "emerging": []}
        sitrep["2026-11-26"] = {"items": [{"title": "VT and Vanguard Panda", "description": "Vanguard Panda probes routers."}], "emerging": []}
        sitrep["2026-11-24"] = {"items": [{"title": "volt typhoon in lower case", "description": ""}], "emerging": []}
        sitrep["2026-11-23"] = {"items": [{"title": "VT only", "description": "VT again"}], "emerging": []}
        out = ba.build(ISSUES, BRIEFS, ba.validate_curated({**CURATED, **STATE}, self.KEVI), self.KEVI, sitrep)
        g = by_key(out)["volttyphoon"]
        self.assertEqual(g["type"], "state")
        self.assertEqual(g["name"], "Volt Typhoon")
        self.assertEqual(g["attribution"], {"to": "China", "by": "US and partners"})
        self.assertEqual(g["cves"][0]["vendor"], "Cisco")
        self.assertEqual(g["news"], ["2026-11-27", "2026-11-26"])  # no ransomware needed; 2-letter alias never matches
        for field in ("claims", "months", "issues", "countries", "sectors", "last30", "rising"):
            self.assertNotIn(field, g)
        self.assertEqual(len(out["groups"]), 3)


class Main(unittest.TestCase):
    def test_refuses_a_bad_curated_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "breachwire").mkdir()
            (tmp / "sitrep").mkdir()
            (tmp / "kev.json").write_text(json.dumps(KEV))
            curated = tmp / "curated.json"
            curated.write_text(json.dumps({"akira": {"cves": ["CVE-2099-0001"], "sources": [{"title": "x", "url": "https://a.b"}]}}))
            briefs = tmp / "briefs.json"
            briefs.write_text("{}")
            code = ba.main(["--data", str(tmp), "--curated", str(curated), "--briefs", str(briefs)])
            self.assertEqual(code, 1)
            self.assertFalse((tmp / ba.OUT_NAME).exists())


if __name__ == "__main__":
    unittest.main()
