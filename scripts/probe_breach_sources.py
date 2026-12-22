#!/usr/bin/env python3
"""One-off probe for spec 029 (task T01). Temporary: removed once the collector is built.

Asks Ransomware.live (API PRO, with the token) and RansomLook which endpoints answer and
what their records look like, and prints ONLY structure: HTTP status, field names, value
types, how often each field is filled, date ranges, ISO country codes and sector labels
already mapped to the site's fixed sector list. It never prints a victim name, domain,
description, URL or any other free text: the run log of this public repo is public.

Run: RANSOMWARE_LIVE_TOKEN=… python3 -I scripts/probe_breach_sources.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402

UA = "threat-radar-probe/1 (+https://zelin.se/)"
TIMEOUT = 30
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
ISO2_RE = re.compile(r"^[A-Z]{2}$")
SECTOR_HINT = re.compile(r"activity|sector|industry", re.I)
COUNTRY_HINT = re.compile(r"country", re.I)
GROUP_HINT = re.compile(r"^(group|group_name|groupname)$", re.I)


def get(url: str, token: str | None) -> tuple[int | str, object]:
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if token:
        headers["X-API-KEY"] = token
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as r:
            raw = r.read(60_000_000)
            try:
                return r.status, json.loads(raw.decode("utf-8"))
            except ValueError:
                return r.status, "<not JSON>"
    except urllib.error.HTTPError as err:
        return err.code, None
    except Exception:  # noqa: BLE001 - fixed wording only, never the exception text
        return "unreachable", None


def records_of(data: object) -> list[dict] | None:
    if isinstance(data, list) and data and all(isinstance(x, dict) for x in data[:50]):
        return data
    if isinstance(data, dict):
        for key in ("data", "victims", "posts", "results", "items"):
            if isinstance(data.get(key), list):
                return records_of(data[key]) or []
    return None


def shape(data: object) -> str:
    if isinstance(data, dict):
        return "object with keys " + ", ".join(sorted(map(str, data.keys()))[:30])
    if isinstance(data, list):
        return f"list of {len(data)}"
    return type(data).__name__


def describe(label: str, status: object, data: object, groups: set[str] | None = None) -> set[str]:
    print(f"\n## {label}\nHTTP {status}; top level: {shape(data) if data is not None else '-'}")
    recs = records_of(data)
    if not recs:
        return set()
    print(f"records: {len(recs)}")
    fields: dict[str, Counter] = {}
    filled = Counter()
    for rec in recs:
        for k, v in rec.items():
            fields.setdefault(k, Counter())[type(v).__name__] += 1
            if v not in (None, "", [], {}):
                filled[k] += 1
    print("| field | types | filled |")
    for k in sorted(fields):
        types = ", ".join(f"{t}×{n}" for t, n in fields[k].most_common())
        print(f"| {k} | {types} | {100 * filled[k] // len(recs)}% |")
    names_seen: set[str] = set()
    for k in sorted(fields):
        vals = [rec.get(k) for rec in recs if isinstance(rec.get(k), str)]
        dates = [v[:10] for v in vals if DATE_RE.match(v)]
        if dates and len(dates) >= len(vals) * 0.9:
            per_day = Counter(dates)
            last = sorted(per_day)[-5:]
            print(f"- {k}: dates {min(dates)} … {max(dates)}; last days: " + ", ".join(f"{d}={per_day[d]}" for d in last))
        if COUNTRY_HINT.search(k) and vals:
            iso = [v for v in vals if ISO2_RE.match(v)]
            print(f"- {k}: {len(iso)} of {len(vals)} are 2-letter codes; top: " +
                  ", ".join(f"{c}={n}" for c, n in Counter(iso).most_common(12)))
        if SECTOR_HINT.search(k) and vals:
            mapped = Counter(bw.map_sector(v) for v in vals if len(v) <= 80)
            print(f"- {k}: {len(vals)} labels → site sectors: " + ", ".join(f"{s}={n}" for s, n in mapped.most_common()))
            # Labels the site's rules don't know. Only short labels used by 3+ records (a taxonomy,
            # not free text) are shown; anything else is only counted.
            other = Counter(v for v in vals if len(v) <= 40 and bw.map_sector(v) == bw.OTHER_SECTOR)
            shown = [(lab, n) for lab, n in other.most_common() if n >= 3]
            print(f"  unmatched labels used 3+ times: " + (", ".join(f"{lab}={n}" for lab, n in shown) or "none") +
                  f"; rarer unmatched records: {sum(n for lab, n in other.items() if n < 3)}")
        if GROUP_HINT.match(k) and vals:
            names_seen = {bw.group_key(v) for v in vals}
            known = "" if groups is None else f"; on the group list: {sum(1 for g in names_seen if g in groups)}"
            print(f"- {k}: {len(names_seen)} distinct groups{known}")
    return names_seen


def group_keys(data: object) -> set[str]:
    out: set[str] = set()
    items = data
    if isinstance(data, dict):
        items = data.get("data") or data.get("groups") or list(data.keys())
    if isinstance(items, list):
        for g in items:
            name = g.get("name") if isinstance(g, dict) else g
            if isinstance(name, str):
                out.add(bw.group_key(name))
    return out


def main() -> int:
    token = os.environ.get("RANSOMWARE_LIVE_TOKEN", "").strip()
    print("# Probe for spec 029 (structure only)")
    print(f"token present: {'yes' if token else 'NO'}")
    now = datetime.now(timezone.utc)
    y, m = now.year, f"{now.month:02d}"
    pro = "https://api-pro.ransomware.live"

    status, data = get(f"{pro}/validate", token)
    print(f"\n## Ransomware.live /validate\nHTTP {status}; " +
          (f"status field: {data.get('status')!r}" if isinstance(data, dict) and isinstance(data.get("status"), str) and len(data["status"]) < 20 else shape(data)))

    status, data = get(f"{pro}/groups", token)
    g = data.get("groups") if isinstance(data, dict) else None
    first = g[0] if isinstance(g, list) and g else (next(iter(g.values())) if isinstance(g, dict) and g else None)
    print(f"\n## Ransomware.live /groups\nHTTP {status}; groups is {type(g).__name__} of {len(g) if g else 0}; "
          f"an entry is {shape(first) if first is not None else '-'}")
    rl_groups = set()
    if isinstance(g, dict):
        rl_groups = {bw.group_key(k) for k in g}
    elif isinstance(g, list):
        for e in g:
            n = e if isinstance(e, str) else (e.get("name") or e.get("group") or e.get("group_name")) if isinstance(e, dict) else None
            if isinstance(n, str):
                rl_groups.add(bw.group_key(n))
    print(f"group names found: {len(rl_groups)}")

    status, data = get(f"{pro}/listsectors", token)
    secs = data.get("sectors") if isinstance(data, dict) else None
    print(f"\n## Ransomware.live /listsectors (the source's fixed taxonomy)\nHTTP {status}; {type(secs).__name__}")
    if isinstance(secs, list):
        for e in secs:
            label = e if isinstance(e, str) else (e.get("sector") or e.get("name")) if isinstance(e, dict) else None
            if isinstance(label, str) and len(label) <= 60:
                print(f"- {label} → {bw.map_sector(label)}")
    elif isinstance(secs, dict):
        for label in secs:
            if len(label) <= 60:
                print(f"- {label} → {bw.map_sector(label)}")

    for path in (f"/victims/?year={y}&month={m}",):
        status, data = get(pro + path, token)
        describe(f"Ransomware.live {path.split('?')[0]}" + (" (this month)" if "year" in path else ""), status, data, rl_groups)


    rk = "https://www.ransomlook.io/api"
    status, data = get(f"{rk}/groups", None)
    rk_groups = group_keys(data) if status == 200 else set()
    print(f"\n## RansomLook /groups\nHTTP {status}; {shape(data) if data is not None else '-'}; group names: {len(rk_groups)}")
    for path in ("/last/3",):
        status, data = get(rk + path, None)
        describe(f"RansomLook {path}", status, data, rk_groups)

    print(f"\nprobe finished {now:%Y-%m-%d %H:%M} UTC (yesterday = {(now - timedelta(days=1)):%Y-%m-%d})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
