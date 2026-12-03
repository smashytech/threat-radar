#!/usr/bin/env python3
"""Which gangs the weekly curator writes a brief for (spec 021).

Gangs in Trends' top 15 this month or last month (from breachwire-stats.json, built by
build_breach_stats.py) that have no brief yet, this month's ranking first, at most 5.
Prints JSON for the curator task. Run after build_breach_stats.py:
  python3 scripts/curator_candidates.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TOP = 15
LIMIT = 5  # the weekly limit check_curator.py enforces


def candidates(stats: dict, briefs: dict, limit: int = LIMIT) -> list[dict]:
    out, seen = [], set(briefs)
    for m in reversed(stats.get("months", [])[-2:]):
        for rank, g in enumerate(m["groups"][:TOP], start=1):
            key = bw.group_key(g["name"])
            if key not in seen:
                seen.add(key)
                out.append({"key": key, "name": g["name"], "month": m["month"], "rank": rank})
    return out[:limit]


def main() -> int:
    stats = json.loads((ROOT / "site/data/breachwire-stats.json").read_text("utf-8"))
    briefs = json.loads((ROOT / "content/group-briefs.json").read_text("utf-8"))
    print(json.dumps(candidates(stats, briefs), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
