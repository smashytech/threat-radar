#!/usr/bin/env python3
"""Build monthly Breach Wire statistics (spec 010).

Reads the stored, already-checked issues in site/data/breachwire/ and writes
site/data/breachwire-stats.json at deploy time. The file is derived, never
committed, and holds only numbers, the fixed sector names and group names:
no group profiles or other free text is copied (AC-5).

A month is the month the claims were posted (the issue's `window` day),
not the day the digest was sent.

Run: python3 scripts/build_breach_stats.py [--data site/data]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "site" / "data"
OUT_NAME = "breachwire-stats.json"
GROUPS_NAME = "breachwire-groups.json"  # spec 013, reworked in spec 015
BRIEFS = Path(__file__).resolve().parent.parent / "content" / "group-briefs.json"  # spec 015, written by hand
TOP_GROUPS = 15
ALL_SECTORS = bw.SECTORS + [bw.OTHER_SECTOR]


def display_name(key: str, spellings: Counter) -> str:
    """The alias if there is one, else the most used spelling.
    Ties: prefer a spelling that is not all capitals, then alphabetical."""
    for alias in bw.GROUP_ALIASES.values():
        if bw.group_key(alias) == key:
            return alias
    return min(spellings, key=lambda s: (-spellings[s], s.isupper(), s))


def display_names(issues: dict[str, dict]) -> dict[str, str]:
    """group_key → the name Trends shows (alias, else most used spelling)."""
    spellings: dict[str, Counter] = defaultdict(Counter)
    for issue in issues.values():
        for g in issue["groups"]:
            spellings[bw.group_key(g["name"])][g["name"]] += g["hits"]
    return {key: display_name(key, c) for key, c in spellings.items()}


def build(issues: dict[str, dict]) -> dict:
    by_month: dict[str, list[dict]] = defaultdict(list)
    for issue in issues.values():
        by_month[issue["window"][:7]].append(issue)

    names = display_names(issues)

    months, seen = [], set()
    for month in sorted(by_month):
        batch = by_month[month]
        victims = sum(i["stats"]["victims"] for i in batch)
        sectors = dict.fromkeys(ALL_SECTORS, 0)
        hits: Counter = Counter()
        for i in batch:
            for s in i["sectors"]:
                sectors[s["sector"]] += s["count"]
            for g in i["groups"]:
                hits[bw.group_key(g["name"])] += g["hits"]
        ranked = sorted(hits, key=lambda k: (-hits[k], names[k].lower(), names[k]))
        new = None if not months else sorted((names[k] for k in hits if k not in seen), key=str.lower)
        seen.update(hits)
        months.append({
            "month": month,
            "days": len(batch),
            "victims": victims,
            "perDay": round(victims / len(batch), 1),
            "sweden": sum(i["sweden"] for i in batch),
            "sectors": sectors,
            "groupCount": len(hits),
            "groups": [{"name": names[k], "hits": hits[k]} for k in ranked[:TOP_GROUPS]],
            "newGroups": new,
        })

    windows = sorted(i["window"] for i in issues.values())
    return {
        "from": windows[0] if windows else None,
        "to": windows[-1] if windows else None,
        "issues": len(issues),
        "sectors": ALL_SECTORS,
        "months": months,
    }


class BriefError(ValueError):
    """content/group-briefs.json breaks a format rule (spec 015)."""


BRIEF_MAX = 160
BRIEF_FIELDS = {"name", "brief"}
# A brief must not point anywhere: no web addresses, domains or leak-site (.onion) addresses.
ADDRESS_RE = re.compile(r"https?://|www\.|\.onion\b|\b[a-z0-9-]+\.[a-z]{2,}\b", re.I)
MARKUP_RE = re.compile(r"[<>{}\x00-\x1f]")


def validate_briefs(data: object) -> dict:
    """Spec 015 FR-1: {group key: {"name", "brief"}}, each brief one or two plain sentences."""
    if not isinstance(data, dict):
        raise BriefError("the briefs file must be an object keyed by group")
    for key, entry in data.items():
        if not isinstance(entry, dict) or set(entry) != BRIEF_FIELDS:
            raise BriefError(f"{key}: needs exactly the fields name and brief")
        name, brief = entry["name"], entry["brief"]
        if not isinstance(name, str) or bw.group_key(name) != key:
            raise BriefError(f"{key}: the key must be the group key of its name")
        if not isinstance(brief, str) or not brief.strip():
            raise BriefError(f"{key}: empty brief")
        if len(brief) > BRIEF_MAX:
            raise BriefError(f"{key}: brief is {len(brief)} characters (at most {BRIEF_MAX})")
        if ADDRESS_RE.search(brief):
            raise BriefError(f"{key}: briefs may not contain web addresses or domains")
        if MARKUP_RE.search(brief) or MARKUP_RE.search(name):
            raise BriefError(f"{key}: plain text only")
    return data


def load_briefs(path: Path) -> dict:
    if not path.exists():
        return {}
    return validate_briefs(json.loads(path.read_text("utf-8")))


def build_groups(issues: dict[str, dict], briefs: dict) -> dict:
    """Spec 015: per gang, its written brief (if any) and facts from the issues:
    first day its claims were posted, days active per month, newest issue listing it.
    No text from the emails (ledger profiles) is copied."""
    names = display_names(issues)
    first, latest, active = {}, {}, defaultdict(Counter)
    for day in sorted(issues):
        issue = issues[day]
        for key in {bw.group_key(g["name"]) for g in issue["groups"]}:
            first.setdefault(key, issue["window"])
            first[key] = min(first[key], issue["window"])
            latest[key] = max(latest.get(key, ""), issue["date"])
            active[key][issue["window"][:7]] += 1
    out = []
    for key in names:
        entry = {"name": names[key]}
        if key in briefs:
            entry["brief"] = briefs[key]["brief"]
        entry.update(firstSeen=first[key], activeDays=dict(sorted(active[key].items())), latestIssue=latest[key])
        out.append(entry)
    since = min((i["window"] for i in issues.values()), default=None)  # spec 003 A2: first day of our records
    return {"from": since, "groups": sorted(out, key=lambda e: (e["name"].lower(), e["name"]))}


def to_text(stats: dict) -> str:
    return json.dumps(stats, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the site's data folder")
    parser.add_argument("--briefs", type=Path, default=BRIEFS, help="the written group briefs (spec 015)")
    args = parser.parse_args(argv)
    try:
        stats = build(bw.load_stored(args.data / "breachwire"))
    except bw.IssueError as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 1
    out = args.data / OUT_NAME
    bw.write_atomic(out, to_text(stats))
    print(f"Wrote {out.name}: {stats['issues']} issues, {len(stats['months'])} months.")
    try:
        briefs = load_briefs(args.briefs)
    except (BriefError, json.JSONDecodeError) as err:
        print(f"Refused: {args.briefs.name}: {err}", file=sys.stderr)
        return 1
    groups = build_groups(bw.load_stored(args.data / "breachwire"), briefs)
    bw.write_atomic(args.data / GROUPS_NAME, to_text(groups))
    with_brief = sum("brief" in g for g in groups["groups"])
    print(f"Wrote {GROUPS_NAME}: {len(groups['groups'])} groups, {with_brief} with a written brief.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
