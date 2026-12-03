"""Tests for curator_candidates.py (spec 021): which gangs the curator writes briefs for."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curator_candidates as cand  # noqa: E402


def month(m, names):
    return {"month": m, "groups": [{"name": n, "hits": 100 - i} for i, n in enumerate(names)]}


class Candidates(unittest.TestCase):
    STATS = {"months": [month("2026-10", ["Old"]), month("2026-11", ["Qilin", "Lynx", "Akira"]),
                        month("2026-12", ["N0n", "Vortex", "THE GENTLEMEN", "Lynx"])]}
    BRIEFS = {"akira": {}, "n0n": {}, "thegentlemen": {}}

    def test_top_gangs_of_the_last_two_months_without_a_brief(self):
        out = cand.candidates(self.STATS, self.BRIEFS)
        self.assertEqual([c["key"] for c in out], ["vortex", "lynx", "qilin"])  # this month first, then last month
        self.assertEqual(out[0], {"key": "vortex", "name": "Vortex", "month": "2026-12", "rank": 2})
        self.assertNotIn("old", [c["key"] for c in out])  # older months don't count

    def test_limit_and_top_15(self):
        stats = {"months": [month("2026-12", [f"Gang{i}" for i in range(20)])]}
        out = cand.candidates(stats, {})
        self.assertEqual(len(out), 5)
        self.assertEqual(cand.candidates(stats, {}, limit=50)[-1]["rank"], 15)


if __name__ == "__main__":
    unittest.main()
