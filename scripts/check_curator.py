#!/usr/bin/env python3
"""Hold the weekly curator to its rules (spec 021).

The curator (a scheduled task) may, in commits titled "curator: …":
  - add up to 5 new gang briefs a week (approved briefs are never changed or removed);
  - add or extend up to 3 gangs' curated facts a week (CVEs, techniques, aliases, ATT&CK ID),
    with sources only on cisa.gov, ic3.gov or attack.mitre.org;
  - never add, change or remove a state-backed group, and never remove anything.
State-backed groups go to a pull request the owner merges instead.

The deploy runs this for every curator commit since the last deploy, comparing each commit with its
parent. The usual guards (CVE in CISA's catalog, lengths, https) run in build_adversaries.py as well.

Run: python3 scripts/check_curator.py [--repo .] [--base deployed]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_breach_stats import BriefError, validate_briefs  # noqa: E402

PREFIX = "curator:"
BRIEFS = "content/group-briefs.json"
CURATED = "content/adversaries.json"
MAX_NEW_BRIEFS = 5
MAX_GANG_UPDATES = 3
ALLOWED_HOSTS = {"cisa.gov", "www.cisa.gov", "ic3.gov", "www.ic3.gov", "attack.mitre.org"}
LIST_FIELDS = ("cves", "techniques", "sources", "aliases")


def is_curator(subject: str) -> bool:
    return subject.startswith(PREFIX)


def _key(field: str, item) -> str:
    """What counts as the same list item: a technique by its ID, a source by its URL."""
    if field == "techniques":
        return item.get("id")
    if field == "sources":
        return item.get("url")
    return item


def check(old_briefs: dict, new_briefs: dict, old_cur: dict, new_cur: dict) -> list[str]:
    """Every rule the change breaks, each naming the group; an empty list means allowed."""
    problems: list[str] = []

    # Briefs: approved ones stay exactly as they are; at most 5 new ones, each valid.
    for key, entry in old_briefs.items():
        if key not in new_briefs:
            problems.append(f"{key}: approved brief removed")
        elif new_briefs[key] != entry:
            problems.append(f"{key}: approved brief changed")
    added = [k for k in new_briefs if k not in old_briefs]
    if len(added) > MAX_NEW_BRIEFS:
        problems.append(f"{len(added)} new briefs this week; the limit is {MAX_NEW_BRIEFS}")
    for key in added:
        try:
            validate_briefs({key: new_briefs[key]})
        except BriefError as err:
            problems.append(f"{key}: new brief breaks the brief rules ({err})")

    # Curated facts.
    is_state = lambda e: isinstance(e, dict) and e.get("type") == "state"  # noqa: E731
    updated = []
    for key in sorted(set(old_cur) | set(new_cur)):
        old, new = old_cur.get(key), new_cur.get(key)
        if is_state(old) or is_state(new):
            if old != new:
                problems.append(f"{key}: state-backed groups change only through a pull request the owner merges")
            continue
        if old == new:
            continue
        if new is None:
            problems.append(f"{key}: curated entry removed")
            continue
        old = old or {}
        updated.append(key)
        for field in ("type", "attackId"):
            if field in old and new.get(field) != old[field]:
                problems.append(f"{key}: {field} changed from {old[field]!r}")
        for field in LIST_FIELDS:
            kept = {_key(field, i) for i in new.get(field, [])}
            gone = [_key(field, i) for i in old.get(field, []) if _key(field, i) not in kept]
            if gone:
                problems.append(f"{key}: {field}: approved entries removed or replaced ({', '.join(map(str, gone))})")
        known = {_key("sources", s) for s in old.get("sources", [])}
        for s in new.get("sources", []):
            if s.get("url") in known:
                continue
            host = (urlsplit(s.get("url", "")).hostname or "").lower()
            if host not in ALLOWED_HOSTS:
                problems.append(f"{key}: sources: {host or s.get('url')!r} is not cisa.gov, ic3.gov or attack.mitre.org")
    if len(updated) > MAX_GANG_UPDATES:
        problems.append(f"{len(updated)} gangs' curated facts changed this week ({', '.join(updated)}); the limit is {MAX_GANG_UPDATES}")
    return problems


# ---------- Git: check every curator commit since the last deploy ----------

def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def _json_at(repo: Path, ref: str, path: str) -> dict:
    try:
        return json.loads(_git(repo, "show", f"{ref}:{path}"))
    except subprocess.CalledProcessError:
        return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default="deployed", help="the last deployed commit (tag)")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    try:
        _git(repo, "rev-parse", "--verify", f"{args.base}^{{commit}}")
    except subprocess.CalledProcessError:
        print(f"No '{args.base}' yet: nothing to compare.")
        return 0
    failed = False
    checked = 0
    for sha in _git(repo, "rev-list", "--reverse", f"{args.base}..HEAD").split():
        subject = _git(repo, "log", "-1", "--format=%s", sha).strip()
        if not is_curator(subject):
            continue
        checked += 1
        parent = f"{sha}^"
        problems = check(_json_at(repo, parent, BRIEFS), _json_at(repo, sha, BRIEFS),
                         _json_at(repo, parent, CURATED), _json_at(repo, sha, CURATED))
        for p in problems:
            print(f"::error::curator commit {sha[:7]} ({subject[:60]}): {p}")
        failed = failed or bool(problems)
    print(f"Checked {checked} curator commit(s): {'REFUSED' if failed else 'OK'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
