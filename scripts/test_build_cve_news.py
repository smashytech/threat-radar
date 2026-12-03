"""Tests for build_cve_news.py (spec 017 AC-1).
Run: python3 -m unittest scripts/test_build_cve_news.py"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402
import build_cve_news as news  # noqa: E402

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
VALID = json.loads((FIXTURES / "sitrep_valid.json").read_text("utf-8"))


def sitrep(day, mentions=(), emerging=()):
    """A stored Sitrep issue for `day`; item n's description mentions mentions[n]."""
    i = copy.deepcopy(VALID)
    i["date"] = day
    for entry in i["items"] + i["emerging"]:  # start from text without CVEs, so each test controls them
        for field in ("title", "description"):
            entry[field] = add_sitrep.CVE_RE.sub("a flaw", entry[field])
    for item, text in zip(i["items"], mentions):
        item["description"] = f"{item['description']} {text}"
    for item, text in zip(i["emerging"], emerging):
        item["description"] = f"{item['description']} {text}"
    return add_sitrep.validate_issue(i)


class Build(unittest.TestCase):
    def build(self, issues):
        return news.build({i["date"]: i for i in issues})

    def test_dates_per_cve_newest_first_without_duplicates(self):
        out = self.build([sitrep("2026-11-06", ["Exploits CVE-2026-1111.", "Also CVE-2026-1111 and CVE-2025-22222."]),
                          sitrep("2026-11-09", ["Back: cve-2026-1111."])])
        self.assertEqual(out, {"CVE-2025-22222": ["2026-11-06"], "CVE-2026-1111": ["2026-11-09", "2026-11-06"]})

    def test_emerging_threats_count_too(self):
        out = self.build([sitrep("2026-11-06", emerging=["New: CVE-2026-3333."])])
        self.assertEqual(out, {"CVE-2026-3333": ["2026-11-06"]})

    def test_only_cve_numbers_and_dates_reach_the_file(self):
        out = self.build([sitrep("2026-11-06", ["Exploits CVE-2026-1111 at Contoso."])])
        text = json.dumps(out)
        self.assertNotIn("Contoso", text)
        for cve, dates in out.items():
            self.assertRegex(cve, r"^CVE-\d{4}-\d{4,}$")
            for d in dates:
                self.assertRegex(d, r"^\d{4}-\d{2}-\d{2}$")

    def test_same_issues_same_bytes(self):
        issues = [sitrep("2026-11-06", ["CVE-2026-1111"]), sitrep("2026-11-09", ["CVE-2026-2222"])]
        self.assertEqual(news.to_text(self.build(issues)), news.to_text(self.build(list(reversed(issues)))))

    def test_no_issues_gives_an_empty_object(self):
        self.assertEqual(self.build([]), {})


class Cli(unittest.TestCase):
    def test_writes_next_to_the_sitrep_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            folder = data / "sitrep"
            folder.mkdir()
            i = sitrep("2026-11-06", ["CVE-2026-1111"])
            (folder / "2026-11-06.json").write_text(add_sitrep.to_json(i), "utf-8")
            (folder / "index.json").write_text(add_sitrep.to_json(add_sitrep.build_index({i["date"]: i})), "utf-8")
            self.assertEqual(news.main(["--data", str(data)]), 0)
            self.assertEqual(json.loads((data / "cve-news.json").read_text("utf-8")), {"CVE-2026-1111": ["2026-11-06"]})
            self.assertEqual(add_sitrep.check(folder), 1, "the Sitrep folder stays clean")


if __name__ == "__main__":
    unittest.main()
