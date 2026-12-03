#!/usr/bin/env python3
"""Build cve-news.json: which Sitrep issues mentioned each CVE (spec 017).

Reads the stored, already-checked Sitrep issues and writes site/data/cve-news.json
at deploy time: { "CVE-2026-1234": ["2026-12-02", "2026-11-24"], ... }, newest
first. Only CVE numbers and dates are copied; the file is derived, never committed.

Run: python3 scripts/build_cve_news.py [--data site/data]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "site" / "data"
OUT_NAME = "cve-news.json"
CVE_ID = re.compile(r"^CVE-\d{4}-\d{4,}$")


def build(issues: dict[str, dict]) -> dict[str, list[str]]:
    mentions: dict[str, set[str]] = {}
    for day, issue in issues.items():
        for entry in issue["items"] + issue["emerging"]:
            for cve in entry.get("cves", []):
                cve = cve.upper()
                if CVE_ID.match(cve):
                    mentions.setdefault(cve, set()).add(day)
    return {cve: sorted(days, reverse=True) for cve, days in sorted(mentions.items())}


def to_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the site's data folder")
    args = parser.parse_args(argv)
    try:
        data = build(add_sitrep.load_stored(args.data / "sitrep"))
    except add_sitrep.IssueError as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 1
    add_sitrep.write_atomic(args.data / OUT_NAME, to_text(data))
    print(f"Wrote {OUT_NAME}: {len(data)} CVEs mentioned in the Sitrep.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
