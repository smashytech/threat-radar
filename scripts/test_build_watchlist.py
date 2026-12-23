"""Tests for build_watchlist.py (spec 023 AC-1).
Run: python3 -m unittest scripts/test_build_watchlist.py"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402
import build_watchlist as wl  # noqa: E402

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
VALID = json.loads((FIXTURES / "sitrep_valid.json").read_text("utf-8"))


def sitrep(day, titles=(), descriptions=(), emerging_titles=()):
    """A stored Sitrep for `day`; item n gets titles[n] and descriptions[n] (when given)."""
    i = copy.deepcopy(VALID)
    i["date"] = day
    for entry in i["items"] + i["emerging"]:
        for field in ("title", "description"):
            entry[field] = add_sitrep.CVE_RE.sub("a flaw", entry[field])
    for item, title in zip(i["items"], titles):
        item["title"] = title
    for item, text in zip(i["items"], descriptions):
        item["description"] = text
    for item, title in zip(i["emerging"], emerging_titles):
        item["title"] = title
    return add_sitrep.validate_issue(i)


def record(cve, vendor="Microsoft", product=".NET Framework", state="PUBLISHED"):
    return {"cveMetadata": {"cveId": cve, "state": state},
            "containers": {"cna": {"affected": [{"vendor": vendor, "product": product}]}}}


def build(issues, kev=(), records=None):
    records = records or {}
    return wl.build({i["date"]: i for i in issues}, list(kev), lambda cve: records.get(cve))


class Marker(unittest.TestCase):
    def test_only_marked_items_with_a_cve_become_entries(self):
        out = build([sitrep("2026-12-10", [
            "Not yet exploited: NemesIIS RCE in IIS (CVE-2026-142748)",
            "Exchange zero-day exploited (CVE-2026-145693)",
            "Not yet exploited: a flaw with no number",
        ])])
        self.assertEqual([e["cve"] for e in out["entries"]], ["CVE-2026-142748"])
        self.assertEqual(out["entries"][0]["title"], "NemesIIS RCE in IIS (CVE-2026-142748)")

    def test_marker_ignores_case_and_extra_spaces(self):
        out = build([sitrep("2026-12-10", ["not yet exploited :  Flaw CVE-2026-1111"])])
        self.assertEqual(out["entries"][0]["title"], "Flaw CVE-2026-1111")

    def test_cve_in_the_description_counts(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: NemesIIS"], ["Tracked as CVE-2026-142748."])])
        self.assertEqual([e["cve"] for e in out["entries"]], ["CVE-2026-142748"])

    def test_emerging_threats_never_count(self):
        out = build([sitrep("2026-12-10", emerging_titles=["Not yet exploited: CVE-2026-1111"])])
        self.assertEqual(out["entries"], [])

    def test_one_entry_per_cve(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111 and CVE-2026-2222"])])
        self.assertEqual(sorted(e["cve"] for e in out["entries"]), ["CVE-2026-1111", "CVE-2026-2222"])


class Dates(unittest.TestCase):
    def test_first_date_stays_and_newest_mention_wins(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: Old title CVE-2026-1111"]),
                     sitrep("2026-12-11", ["Not yet exploited: New title CVE-2026-1111"])])
        entry = out["entries"][0]
        self.assertEqual((entry["since"], entry["latest"]), ("2026-12-10", "2026-12-11"))
        self.assertEqual(entry["title"], "New title CVE-2026-1111")

    def test_newest_first(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"]),
                     sitrep("2026-12-12", ["Not yet exploited: CVE-2026-2222"])])
        self.assertEqual([e["cve"] for e in out["entries"]], ["CVE-2026-2222", "CVE-2026-1111"])


class Kev(unittest.TestCase):
    def test_a_cve_in_kev_leaves_with_its_head_start(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])],
                    kev=[{"cveID": "CVE-2026-1111", "dateAdded": "2026-12-15"}])
        self.assertEqual(out["entries"], [])
        self.assertEqual(out["graduated"], {"CVE-2026-1111": {"since": "2026-12-10", "kevAdded": "2026-12-15", "days": 5}})

    def test_already_in_kev_before_it_was_marked_is_not_a_head_start(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])],
                    kev=[{"cveID": "CVE-2026-1111", "dateAdded": "2026-12-01"}])
        self.assertEqual((out["entries"], out["graduated"]), ([], {}))


class Records(unittest.TestCase):
    def test_vendor_and_product_from_the_record(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])],
                    records={"CVE-2026-1111": record("CVE-2026-1111")})
        self.assertEqual((out["entries"][0]["vendor"], out["entries"][0]["product"]), ("Microsoft", ".NET Framework"))

    def test_missing_wrong_or_odd_records_give_no_vendor(self):
        cases = [None, record("CVE-2026-9999"), record("CVE-2026-1111", state="REJECTED"),
                 record("CVE-2026-1111", vendor="n/a"), record("CVE-2026-1111", vendor="x" * 81),
                 record("CVE-2026-1111", vendor="<b>Evil</b>"), {"cveMetadata": "nonsense"}, "not json"]
        for case in cases:
            with self.subTest(case=case):
                out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])],
                            records={"CVE-2026-1111": case})
                self.assertIsNone(out["entries"][0]["vendor"])

    def test_affected_of_the_wrong_kind_never_crashes(self):
        """Housekeeping H10: an odd record means "no vendor", not a stopped deploy."""
        for affected in (["x"], "zz", [None], [["a"]], {}, [], 5):
            rec = {"cveMetadata": {"cveId": "CVE-2026-1000", "state": "PUBLISHED"}, "containers": {"cna": {"affected": affected}}}
            self.assertEqual(wl.vendor_product(rec, "CVE-2026-1000"), (None, None), affected)

    def test_vendor_merge_like_the_stack(self):
        out = build([sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])],
                    records={"CVE-2026-1111": record("CVE-2026-1111", vendor="VMware Tanzu", product="Spring")})
        self.assertEqual((out["entries"][0]["vendor"], out["entries"][0]["product"]), ("VMware", "Tanzu Spring"))

    def test_record_address(self):
        self.assertEqual(wl.record_url("CVE-2026-142748"),
                         "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2026/142xxx/CVE-2026-142748.json")
        self.assertEqual(wl.record_url("CVE-2024-0012"),
                         "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2024/0xxx/CVE-2024-0012.json")

    def test_graduated_cves_are_not_looked_up(self):
        asked = []
        wl.build({"2026-12-10": sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])},
                 [{"cveID": "CVE-2026-1111", "dateAdded": "2026-12-15"}], lambda cve: asked.append(cve))
        self.assertEqual(asked, [])


class Main(unittest.TestCase):
    def test_writes_the_file_and_a_failed_lookup_does_not_stop_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "sitrep").mkdir()
            issue = sitrep("2026-12-10", ["Not yet exploited: CVE-2026-1111"])
            (data / "sitrep" / "2026-12-10.json").write_text(json.dumps(issue), "utf-8")
            (data / "kev.json").write_text("[]", "utf-8")

            def broken(cve):
                raise OSError("no network")

            self.assertEqual(wl.main(["--data", tmp], fetch=broken), 0)
            out = json.loads((data / wl.OUT_NAME).read_text("utf-8"))
            self.assertEqual(out["entries"][0]["cve"], "CVE-2026-1111")
            self.assertIsNone(out["entries"][0]["vendor"])


if __name__ == "__main__":
    unittest.main()
