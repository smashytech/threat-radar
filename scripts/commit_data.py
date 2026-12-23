#!/usr/bin/env python3
"""Commit and push a run's own data, without pulling anyone else's commits in (spec 008 A1).

The security gate and the tests check the commit a run starts from. A "git pull" later in the
run would bring in newer commits that neither has seen, and publish them. So this script never
pulls. If the push is refused because main has moved, it undoes its own commit; the run publishes
the commit it checked, and the newer push gets a run (and a gate) of its own.

  python3 scripts/commit_data.py --log FILE --message "data: …" site/data/kev.json …
  python3 scripts/commit_data.py --log FILE --verify CHECKED_SHA     # before packaging

FILE lists the commits this run made; --verify exits 1 if anything else sits on top of CHECKED_SHA.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], check=check, capture_output=True, text=True)


def _sha(repo: Path, ref: str) -> str:
    return _git(repo, "rev-parse", f"{ref}^{{commit}}").stdout.strip()


def commit(repo: Path, log: Path, message: str, paths: list[str]) -> int:
    _git(repo, "add", "--", *paths)
    if _git(repo, "diff", "--cached", "--quiet", check=False).returncode == 0:
        print("Nothing changed. Nothing to commit.")
        return 0
    before = _sha(repo, "HEAD")
    _git(repo, "commit", "-q", "-m", message)
    if _git(repo, "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
        with log.open("a", encoding="utf-8") as fh:
            fh.write(_sha(repo, "HEAD") + "\n")
        print(f"Committed and pushed: {message}")
        return 0
    fetched = _git(repo, "fetch", "-q", "origin", "main", check=False).returncode == 0
    if fetched and _git(repo, "merge-base", "--is-ancestor", "FETCH_HEAD", "HEAD", check=False).returncode != 0:
        _git(repo, "reset", "-q", "--hard", before)
        print("::notice::main moved during this run. This run publishes the commit it checked; "
              "the newer push has its own run, which saves the new data.")
        return 0
    print("::error::The data commit could not be pushed.", file=sys.stderr)
    return 1


def verify(repo: Path, log: Path, checked: str) -> int:
    own = set(log.read_text("utf-8").split()) if log.exists() else set()
    if _git(repo, "merge-base", "--is-ancestor", checked, "HEAD", check=False).returncode != 0:
        print("::error::The commit about to be published doesn't build on the one that was checked.")
        return 1
    foreign = [s for s in _git(repo, "rev-list", f"{checked}..HEAD").stdout.split() if s not in own]
    if foreign:
        print(f"::error::{len(foreign)} commit(s) were not checked by this run's gate ({', '.join(s[:7] for s in foreign[:5])}). "
              "Nothing is published.")
        return 1
    print("Publishing the checked commit" + (f" plus {len(own)} data commit(s) from this run." if own else "."))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--log", type=Path, required=True, help="file listing the commits this run made")
    parser.add_argument("--message", help="commit title")
    parser.add_argument("--verify", metavar="SHA", help="check that only this run's commits sit on top of SHA")
    parser.add_argument("paths", nargs="*", help="files or folders to commit")
    args = parser.parse_args(argv)
    if args.verify:
        return verify(args.repo, args.log, args.verify)
    if not args.message or not args.paths:
        parser.error("give --message and at least one path, or --verify")
    return commit(args.repo, args.log, args.message, args.paths)


if __name__ == "__main__":
    sys.exit(main())
