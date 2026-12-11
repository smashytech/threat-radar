"""Tests for build_scores.py (spec 026 AC-1). Run: python3 -m unittest scripts/test_build_scores.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_scores as bs  # noqa: E402

TODAY = "2026-12-11"


def record(cve, cna=(), adp=(), state="PUBLISHED", by="microsoft"):
    return {"cveMetadata": {"cveId": cve, "state": state},
            "containers": {"cna": {"providerMetadata": {"shortName": by}, "metrics": list(cna)},
                           "adp": [{"providerMetadata": {"shortName": "CISA-ADP"}, "metrics": list(adp)}]}}


def v31(score, sev):
    return {"cvssV3_1": {"version": "3.1", "baseScore": score, "baseSeverity": sev}}


def v40(score, sev):
    return {"cvssV4_0": {"version": "4.0", "baseScore": score, "baseSeverity": sev}}


def epss_answer(*rows):
    return {"status": "OK", "data": [{"cve": c, "epss": e, "percentile": p, "date": "2026-12-11"} for c, e, p in rows]}


class Cvss(unittest.TestCase):
    def test_newest_version_from_the_vendor(self):
        rec = record("CVE-2026-1001", cna=[v31(9.8, "CRITICAL"), v40(9.3, "CRITICAL")])
        self.assertEqual(bs.cvss_from_record(rec, "CVE-2026-1001"),
                         {"cvss": 9.3, "sev": "critical", "v": "4.0", "by": "microsoft"})

    def test_cisa_when_the_vendor_gives_none(self):
        rec = record("CVE-2026-1001", adp=[v31(7.5, "HIGH")])
        self.assertEqual(bs.cvss_from_record(rec, "CVE-2026-1001"),
                         {"cvss": 7.5, "sev": "high", "v": "3.1", "by": "CISA-ADP"})

    def test_bad_or_missing_gives_none(self):
        for rec in (None, "x", record("CVE-2026-9999", cna=[v31(9.8, "CRITICAL")]),
                    record("CVE-2026-1001", state="REJECTED", cna=[v31(9.8, "CRITICAL")]),
                    record("CVE-2026-1001", cna=[v31(11, "CRITICAL")]), record("CVE-2026-1001", cna=[v31(9.8, "SEVERE")]),
                    record("CVE-2026-1001", cna=[{"cvssV2_0": {"version": "2.0", "baseScore": 9.8}}]),
                    record("CVE-2026-1001")):
            with self.subTest(rec=str(rec)[:60]):
                self.assertIsNone(bs.cvss_from_record(rec, "CVE-2026-1001"))

    def test_odd_scorer_name_is_dropped_not_the_score(self):
        rec = record("CVE-2026-1001", cna=[v31(5.0, "MEDIUM")], by="<b>x</b>")
        self.assertEqual(bs.cvss_from_record(rec, "CVE-2026-1001")["by"], None)


class Epss(unittest.TestCase):
    def test_parse_and_range_check(self):
        got = bs.parse_epss(epss_answer(("CVE-2026-1001", "0.943210000", "0.998700000"),
                                        ("CVE-2026-1002", "1.5", "0.5"), ("bad", "0.1", "0.1"), ("CVE-2026-1003", "x", "0.1")))
        self.assertEqual(got, {"CVE-2026-1001": (0.9432, 0.9987)})

    def test_batches_of_at_most_100_and_under_2000_characters(self):
        cves = [f"CVE-2026-{100000 + n}" for n in range(250)]
        batches = list(bs.batches(cves))
        self.assertEqual([len(b) for b in batches], [100, 100, 50])
        self.assertTrue(all(len(",".join(b)) < 2000 for b in batches))


class CveSet(unittest.TestCase):
    def test_kev_watch_and_sitrep(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "kev.json").write_text(json.dumps([{"cveID": "CVE-2026-1001"}, {"cveID": "bad"}]), "utf-8")
            (data / "watchlist.json").write_text(json.dumps({"entries": [{"cve": "CVE-2026-2002"}]}), "utf-8")
            sitreps = {"2026-12-10": {"items": [{"cves": ["CVE-2026-3003", "CVE-2026-1001"]}], "emerging": [{"cves": ["CVE-2026-4004"]}]}}
            self.assertEqual(bs.cve_set(data, sitreps), ["CVE-2026-1001", "CVE-2026-2002", "CVE-2026-3003", "CVE-2026-4004"])


class Build(unittest.TestCase):
    def run_build(self, previous=None, epss=None, records=None, epss_fails=False):
        asked_records = []

        def fetch_epss(batch):
            if epss_fails:
                raise OSError("down")
            return epss or epss_answer(*[(c, "0.01", "0.5") for c in batch])

        def fetch_record(cve):
            asked_records.append(cve)
            if records is None:
                return record(cve, cna=[v31(8.8, "HIGH")])
            return records.get(cve)

        out = bs.build(["CVE-2026-1001", "CVE-2026-1002"], previous, fetch_epss, fetch_record, TODAY)
        return out, asked_records

    def test_first_run_fetches_everything(self):
        out, asked = self.run_build()
        self.assertEqual(sorted(asked), ["CVE-2026-1001", "CVE-2026-1002"])
        self.assertEqual(out["scores"]["CVE-2026-1001"],
                         {"epss": 0.01, "pct": 0.5, "cvss": 8.8, "sev": "high", "v": "3.1", "by": "microsoft", "checked": TODAY})

    def test_known_cvss_is_reused_and_only_new_cves_are_fetched(self):
        prev = {"scores": {"CVE-2026-1001": {"epss": 0.2, "pct": 0.9, "cvss": 5.0, "sev": "medium", "v": "3.1", "by": "x", "checked": "2026-12-01"}}}
        out, asked = self.run_build(previous=prev)
        self.assertEqual(asked, ["CVE-2026-1002"])
        self.assertEqual(out["scores"]["CVE-2026-1001"]["cvss"], 5.0)
        self.assertEqual(out["scores"]["CVE-2026-1001"]["epss"], 0.01, "EPSS is always fresh")

    def test_unscored_records_are_asked_again_after_3_days_scored_after_90(self):
        prev = {"scores": {
            "CVE-2026-1001": {"cvss": None, "checked": "2026-12-09"},
            "CVE-2026-1002": {"cvss": 9.8, "sev": "critical", "v": "3.1", "by": "x", "checked": "2026-08-01"},
        }}
        _, asked = self.run_build(previous=prev)
        self.assertEqual(asked, ["CVE-2026-1002"])
        prev["scores"]["CVE-2026-1001"]["checked"] = "2026-12-07"
        _, asked = self.run_build(previous=prev)
        self.assertEqual(sorted(asked), ["CVE-2026-1001", "CVE-2026-1002"])

    def test_epss_failure_keeps_the_last_good_scores(self):
        prev = {"epssDate": "2026-12-10", "scores": {"CVE-2026-1001": {"epss": 0.2, "pct": 0.9, "cvss": None, "checked": TODAY}}}
        out, _ = self.run_build(previous=prev, epss_fails=True)
        self.assertEqual(out["scores"]["CVE-2026-1001"]["epss"], 0.2)
        self.assertEqual(out["epssDate"], "2026-12-10")

    def test_a_failed_record_read_is_retried_next_time_not_cached(self):
        def boom(cve):
            raise OSError("down")
        out = bs.build(["CVE-2026-1001"], None, lambda b: epss_answer(), boom, TODAY)
        self.assertNotIn("checked", out["scores"].get("CVE-2026-1001", {}))

    def test_cves_no_longer_listed_are_dropped(self):
        prev = {"scores": {"CVE-2026-9999": {"epss": 0.5, "pct": 0.5, "cvss": None, "checked": TODAY}}}
        out, _ = self.run_build(previous=prev)
        self.assertNotIn("CVE-2026-9999", out["scores"])

    def test_previous_file_is_checked_too(self):
        prev = {"scores": {"CVE-2026-1001": {"epss": 5, "cvss": "x", "checked": TODAY}}}
        out, asked = self.run_build(previous=prev)
        self.assertIn("CVE-2026-1001", asked, "a bad cached entry is fetched again")
        self.assertEqual(out["scores"]["CVE-2026-1001"]["epss"], 0.01)


class Main(unittest.TestCase):
    def test_writes_the_file_and_survives_everything_failing(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "sitrep").mkdir()
            (data / "kev.json").write_text(json.dumps([{"cveID": "CVE-2026-1001"}]), "utf-8")

            def down(*_):
                raise OSError("down")

            self.assertEqual(bs.main(["--data", tmp], fetch_epss=down, fetch_record=down, fetch_previous=down), 0)
            out = json.loads((data / bs.OUT_NAME).read_text("utf-8"))
            self.assertEqual(out["scores"], {})


if __name__ == "__main__":
    unittest.main()
