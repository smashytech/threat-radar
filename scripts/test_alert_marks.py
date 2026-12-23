"""Tests for alert_marks.py: held issues are announced once released (H10); missing days are told once (029 A2)."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alert_marks as marks  # noqa: E402
import notify_slack  # noqa: E402

BASE = "https://zelin.se/"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def entry(day, number):
    return {"date": day, "issue": number, "window": day, "victims": 3, "groups": 1, "countries": 1, "sweden": 0}


class Marks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo, self.root = root / "repo", root
        subprocess.run(["git", "init", "-q", "--bare", str(root / "o.git")], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)
        git(self.repo, "remote", "add", "origin", str(root / "o.git"))
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "config", "user.email", "t@example.invalid")
        self.first = self.commit([entry("2026-12-21", 1)], "1")
        git(self.repo, "tag", marks.ALL)

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, issues, kev):
        data = self.repo / "site/data"
        (data / "breachwire").mkdir(parents=True, exist_ok=True)
        (data / "breachwire/index.json").write_text(json.dumps({"issues": issues}))
        (data / "note.txt").write_text(kev)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", kev)
        return git(self.repo, "rev-parse", "HEAD")

    def alerts(self, published_from, n):
        """What Slack would be told, with `published_from` as the Breach Wire data the site shows."""
        old, new = self.root / f"old{n}", self.root / f"new{n}"
        marks.old_data(self.repo, old)
        marks._export(self.repo, published_from, "site/data", new)
        return [a.count for a in notify_slack.messages_for(old, new, BASE, date(2026, 12, 22))[0] if a.kind == "Breach Wire"]

    def test_a_held_issue_is_announced_once_when_released(self):
        second = self.commit([entry("2026-12-22", 2), entry("2026-12-21", 1)], "2")
        self.assertEqual(self.alerts(self.first, 1), [], "held: the site still shows the first issue")
        marks.main(["done", "--repo", str(self.repo), "--sha", second, "--held"])
        self.assertEqual(self.alerts(second, 2), [1], "released: announced")
        marks.main(["done", "--repo", str(self.repo), "--sha", second])
        self.assertEqual(self.alerts(second, 3), [], "and only once")

    def test_other_news_moves_on_while_breach_wire_is_held(self):
        second = self.commit([entry("2026-12-22", 2), entry("2026-12-21", 1)], "2")
        marks.done(self.repo, second, held=True)
        self.assertEqual(git(self.repo, "rev-parse", marks.ALL), second)
        self.assertEqual(git(self.repo, "rev-parse", marks.BREACHWIRE), self.first)
        old = self.root / "old"
        marks.old_data(self.repo, old)
        self.assertEqual((old / "note.txt").read_text(), "2")

    def test_normal_day_is_announced_once(self):
        second = self.commit([entry("2026-12-22", 2), entry("2026-12-21", 1)], "2")
        self.assertEqual(self.alerts(second, 1), [1])
        marks.done(self.repo, second, held=False)
        self.assertEqual(self.alerts(second, 2), [])

    def test_missing_days_are_told_once(self):
        a, b = {"day": "2026-12-20", "reason": "x"}, {"day": "2026-12-21", "reason": "y"}
        self.assertEqual(marks.untold(self.repo, [a]), [a])
        marks.tell(self.repo, self.first, [a])
        self.assertEqual(marks.untold(self.repo, [a, b]), [b])
        marks.tell(self.repo, self.first, [b])
        self.assertEqual(marks.untold(self.repo, [a, b]), [])

    def test_odd_input_is_refused(self):
        for bad in ("{}", '["x"]', '[{"day": "yesterday"}]'):
            with self.assertRaises(ValueError):
                marks._missing(bad)


if __name__ == "__main__":
    unittest.main()
