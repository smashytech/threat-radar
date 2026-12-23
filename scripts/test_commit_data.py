"""Tests for commit_data.py (spec 008 A1): a run only publishes what its own gate checked.

Throwaway git repositories: "origin", the workflow's checkout ("run"), and someone else's ("other").
"""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commit_data as cd  # noqa: E402
import deploy_gate as gate  # noqa: E402

KEV = "site/data/kev.json"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


class CommitData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.origin, self.run_, self.other, self.log = root / "o.git", root / "run", root / "other", root / "shas.txt"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        for repo in (self.run_, self.other):
            subprocess.run(["git", "clone", "-q", str(self.origin), str(repo)], check=True, capture_output=True)
            git(repo, "config", "user.name", "t")
            git(repo, "config", "user.email", "t@example.invalid")
        git(self.run_, "checkout", "-q", "-B", "main")
        self.write(self.run_, KEV, "1")
        self.write(self.run_, "scripts/x.py", "ok")
        git(self.run_, "add", "-A")
        git(self.run_, "commit", "-qm", "base")
        git(self.run_, "tag", "deployed")
        git(self.run_, "push", "-q", "origin", "main")
        git(self.other, "fetch", "-q")
        git(self.other, "checkout", "-q", "-B", "main", "origin/main")
        self.base = git(self.run_, "rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, repo, path, text):
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)

    def commit(self, message="data: KEV catalog 2", *paths):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            code = cd.main(["--repo", str(self.run_), "--log", str(self.log), "--message", message, *(paths or (KEV,))])
        self.printed = out.getvalue()
        return code

    def verify(self):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            code = cd.main(["--repo", str(self.run_), "--log", str(self.log), "--verify", self.base])
        self.printed = out.getvalue()
        return code

    def push_from_other(self):
        self.write(self.other, "scripts/x.py", "bad")
        git(self.other, "commit", "-qam", "sitrep: 2026-12-23")
        git(self.other, "push", "-q", "origin", "main")

    def test_new_data_is_committed_and_pushed(self):
        self.write(self.run_, KEV, "2")
        self.assertEqual(self.commit(), 0)
        self.assertEqual(git(self.origin, "rev-parse", "main"), git(self.run_, "rev-parse", "HEAD"))
        self.assertEqual(git(self.run_, "log", "-1", "--format=%s"), "data: KEV catalog 2")
        self.assertEqual(self.verify(), 0)

    def test_unchanged_data_makes_no_commit(self):
        self.assertEqual(self.commit(), 0)
        self.assertEqual(git(self.run_, "rev-parse", "HEAD"), self.base)
        self.assertEqual(self.verify(), 0)

    def test_a_push_during_the_run_is_not_published(self):
        self.push_from_other()
        self.write(self.run_, KEV, "2")
        self.assertEqual(self.commit(), 0)
        self.assertEqual(git(self.run_, "rev-parse", "HEAD"), self.base)          # our own commit is undone
        self.assertEqual((self.run_ / "scripts/x.py").read_text(), "ok")            # theirs never arrived
        self.assertEqual((self.run_ / KEV).read_text(), "1")
        self.assertEqual(self.verify(), 0)
        # The next run starts from the newest commit, and its gate sees and stops the bad one.
        git(self.run_, "tag", "-f", "deployed", "HEAD")
        git(self.run_, "pull", "-q", "origin", "main")
        report = gate.run(self.run_)
        self.assertFalse(report["ok"])
        self.assertEqual(report["lane_violations"][0]["files"], ["scripts/x.py"])

    def test_an_undone_commit_keeps_the_runs_earlier_one(self):
        self.write(self.run_, KEV, "2")
        self.commit()
        first = git(self.run_, "rev-parse", "HEAD")
        git(self.other, "pull", "-q", "origin", "main")
        self.push_from_other()
        self.write(self.run_, "site/data/breachwire/2026-12-23.json", "{}")
        self.assertEqual(self.commit("breachwire: 2026-12-23 (collector)", "site/data/breachwire"), 0)
        self.assertEqual(git(self.run_, "rev-parse", "HEAD"), first)
        self.assertFalse((self.run_ / "site/data/breachwire/2026-12-23.json").exists())
        self.assertEqual(self.verify(), 0)

    def test_a_push_that_fails_for_another_reason_stops_the_run(self):
        git(self.run_, "remote", "set-url", "--push", "origin", str(self.origin) + "-gone")
        self.write(self.run_, KEV, "2")
        self.assertEqual(self.commit(), 1)

    def test_verify_stops_a_commit_this_run_did_not_make(self):
        self.push_from_other()
        git(self.run_, "pull", "-q", "origin", "main")
        self.assertEqual(self.verify(), 1)
        self.assertIn("not checked", self.printed)


if __name__ == "__main__":
    unittest.main()
