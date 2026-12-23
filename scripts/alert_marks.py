#!/usr/bin/env python3
"""Remembers in git tags what Slack has already been told (spec 005; housekeeping H10; spec 029 A2).

  alerts-sent         the commit whose data was last announced
  breachwire-alerted  the same for Breach Wire only. It stays put while an issue is held back by the
                      name check, so the issue is still announced once it is released (H10)
  missing-told        its message lists the missing Breach Wire days already reported, so each is
                      reported once (029 A2)

  alert_marks.py old --out DIR                     write the data as it was at the last alert
  alert_marks.py done --sha SHA [--held]           everything was sent: move the marks
  alert_marks.py untold --missing JSON             print the missing days not reported yet, as JSON
  alert_marks.py told --sha SHA --missing JSON     remember that these days were reported
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ALL, BREACHWIRE, TOLD = "alerts-sent", "breachwire-alerted", "missing-told"
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEEP_DAYS = 30


def _git(repo: Path, *args: str, check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], check=check, capture_output=True, text=text)


def has(repo: Path, tag: str) -> bool:
    return _git(repo, "rev-parse", "-q", "--verify", f"refs/tags/{tag}", check=False).returncode == 0


def _export(repo: Path, ref: str, path: str, out: Path) -> None:
    """The folder `path` as it was at `ref`, into `out`. Nothing if it didn't exist then."""
    if _git(repo, "cat-file", "-e", f"{ref}:{path}", check=False).returncode != 0:
        return
    data = _git(repo, "archive", f"{ref}:{path}", text=False).stdout
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(out, filter="data")


def old_data(repo: Path, out: Path) -> None:
    _export(repo, ALL, "site/data", out)
    if has(repo, BREACHWIRE):
        shutil.rmtree(out / "breachwire", ignore_errors=True)
        _export(repo, BREACHWIRE, "site/data/breachwire", out / "breachwire")


def _move(repo: Path, tag: str, ref: str) -> None:
    sha = _git(repo, "rev-parse", f"{ref}^{{commit}}").stdout.strip()
    _git(repo, "tag", "-f", tag, sha)
    _git(repo, "push", "-q", "-f", "origin", f"refs/tags/{tag}")


def done(repo: Path, sha: str, held: bool) -> None:
    if not held:
        _move(repo, BREACHWIRE, sha)
    elif not has(repo, BREACHWIRE):
        _move(repo, BREACHWIRE, ALL)  # first held issue ever: remember where Breach Wire stood
    _move(repo, ALL, sha)


def _missing(text: str) -> list[dict]:
    data = json.loads(text or "[]")
    if not isinstance(data, list) or not all(isinstance(m, dict) and DAY.match(str(m.get("day"))) for m in data):
        raise ValueError("not a list of missing days")
    return data


def told_days(repo: Path) -> set[str]:
    if not has(repo, TOLD):
        return set()
    return {w for w in _git(repo, "tag", "-l", "--format=%(contents)", TOLD).stdout.split() if DAY.match(w)}


def untold(repo: Path, missing: list[dict]) -> list[dict]:
    known = told_days(repo)
    return [m for m in missing if m["day"] not in known]


def tell(repo: Path, sha: str, missing: list[dict]) -> None:
    days = sorted(told_days(repo) | {m["day"] for m in missing})[-KEEP_DAYS:]
    _git(repo, "tag", "-f", "-a", TOLD, "-m", " ".join(days), sha)
    _git(repo, "push", "-q", "-f", "origin", f"refs/tags/{TOLD}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["old", "done", "untold", "told"])
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--sha")
    parser.add_argument("--held", action="store_true")
    parser.add_argument("--missing", default="[]")
    args = parser.parse_args(argv)
    if args.action == "old":
        old_data(args.repo, args.out)
    elif args.action == "done":
        done(args.repo, args.sha, args.held)
    elif args.action == "untold":
        print(json.dumps(untold(args.repo, _missing(args.missing)), separators=(",", ":")))
    else:
        tell(args.repo, args.sha, _missing(args.missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
