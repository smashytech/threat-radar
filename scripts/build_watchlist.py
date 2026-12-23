#!/usr/bin/env python3
"""Build watchlist.json: critical flaws not yet exploited (spec 023).

Reads the stored, already-checked Sitrep issues and CISA's catalog (kev.json), and
writes site/data/watchlist.json at deploy time:

  { "entries":   [ {cve, title, since, latest, source, url, vendor, product}, ... ],
    "graduated": { "CVE-…": {since, kevAdded, days}, ... } }

An entry is a Sitrep item (not an emerging threat) whose title starts with the
marker "Not yet exploited: " and that names a CVE; one entry per CVE. A CVE that
is in CISA's catalog leaves the list; if CISA added it after it was first marked,
it is kept under "graduated" with the head start in days.

Vendor and product come from the CVE's official record (the CVE list on GitHub).
The record is untrusted: it must be for the same CVE and published, and the names
must be short plain text. A missing or odd record gives no vendor; it never stops
the build. The file is derived, never committed.

Run: python3 scripts/build_watchlist.py [--data site/data]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402
from fetch_kev import VENDOR_MERGE  # noqa: E402

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "site" / "data"
OUT_NAME = "watchlist.json"
MARKER = re.compile(r"^\s*not yet exploited\s*:\s*", re.IGNORECASE)
CVE_ID = re.compile(r"^CVE-(\d{4})-(\d{4,})$")
RECORDS = "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/"
NAME_MAX = 80
PLAIN = re.compile(r"^[^<>\x00-\x1f\x7f]+$")
TIMEOUT = 10
MAX_BYTES = 2 * 1024 * 1024

Lookup = Callable[[str], object]


def record_url(cve: str) -> str:
    m = CVE_ID.match(cve)
    if not m:
        raise ValueError(f"not a CVE number: {cve}")
    return f"{RECORDS}{m[1]}/{int(m[2]) // 1000}xxx/{cve}.json"


def _name(value) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > NAME_MAX or not PLAIN.match(value) or value.lower() in {"n/a", "unknown"}:
        return None
    return value


def vendor_product(rec, cve: str) -> tuple[str | None, str | None]:
    """The first affected vendor and product of a published record for `cve`, else (None, None)."""
    try:
        meta = rec["cveMetadata"]
        if meta["cveId"].upper() != cve or meta["state"] != "PUBLISHED":
            return None, None
        affected = rec["containers"]["cna"]["affected"][0]
        if not isinstance(affected, dict):
            return None, None  # H10: an odd record means "no vendor", never a stopped deploy
    except (KeyError, IndexError, TypeError, AttributeError):
        return None, None
    vendor, product = _name(affected.get("vendor")), _name(affected.get("product"))
    if vendor is None:
        return None, None
    rule = VENDOR_MERGE.get(vendor)
    if rule:
        vendor, prefix = rule
        if product and not product.startswith(prefix + " "):
            product = f"{prefix} {product}"
    return vendor, product


def marked(issues: dict[str, dict]) -> dict[str, dict]:
    """One entry per CVE from marked items: first date kept, newest mention's text and link."""
    found: dict[str, dict] = {}
    for day in sorted(issues):
        for item in issues[day]["items"]:
            if not MARKER.match(item["title"]):
                continue
            title = MARKER.sub("", item["title"], count=1)
            for cve in item.get("cves", []):
                cve = cve.upper()
                if not CVE_ID.match(cve):
                    continue
                entry = found.setdefault(cve, {"cve": cve, "since": day})
                entry.update(title=title, latest=day, source=item["source"], url=item["url"])
    return found


def build(issues: dict[str, dict], kev: list[dict], lookup: Lookup) -> dict:
    added = {e["cveID"]: e.get("dateAdded") for e in kev if isinstance(e, dict) and "cveID" in e}
    entries, graduated = [], {}
    for cve, entry in marked(issues).items():
        if cve in added:
            kev_day = added[cve]
            if isinstance(kev_day, str) and kev_day >= entry["since"]:
                days = (date.fromisoformat(kev_day) - date.fromisoformat(entry["since"])).days
                graduated[cve] = {"since": entry["since"], "kevAdded": kev_day, "days": days}
            continue
        entry["vendor"], entry["product"] = vendor_product(lookup(cve), cve)
        entries.append(entry)
    entries.sort(key=lambda e: (e["since"], e["cve"]), reverse=True)
    return {"entries": entries, "graduated": dict(sorted(graduated.items()))}


def fetch_record(cve: str):
    request = urllib.request.Request(record_url(cve), headers={"User-Agent": "threat-radar-watchlist"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310 (fixed https host)
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        return None
    return json.loads(body.decode("utf-8"))


def safe(fetch: Lookup) -> Lookup:
    def lookup(cve: str):
        try:
            return fetch(cve)
        except Exception as err:  # any failure only means "no vendor"
            print(f"Note: no CVE record for {cve} ({type(err).__name__})", file=sys.stderr)
            return None
    return lookup


def to_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main(argv: list[str] | None = None, fetch: Lookup = fetch_record) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the site's data folder")
    args = parser.parse_args(argv)
    try:
        issues = add_sitrep.load_stored(args.data / "sitrep")
    except add_sitrep.IssueError as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 1
    kev = json.loads((args.data / "kev.json").read_text("utf-8"))
    data = build(issues, kev, safe(fetch))
    add_sitrep.write_atomic(args.data / OUT_NAME, to_text(data))
    print(f"Wrote {OUT_NAME}: {len(data['entries'])} on the watch list, {len(data['graduated'])} since listed by CISA.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
