#!/usr/bin/env python3
"""Build scores.json: EPSS and CVSS for every CVE the site lists (spec 026).

  EPSS  the chance a flaw is exploited in the next 30 days, from FIRST.org's API
        (https://api.first.org/data/v1/epss), asked in batches of 100. Fresh at every deploy.
  CVSS  how severe it is, from the CVE's official record (the CVE list on GitHub): the newest
        version the vendor (CNA) gives, else the one CISA adds (its ADP container).

Records rarely change, so CVSS is reused from the previous deploy's scores.json (read from the
live site): only new CVEs are fetched, unscored ones are asked again after 3 days and scored ones
after 90. If FIRST or the CVE list can't be reached the deploy carries on: the last good scores
stay, or none are shown. Everything read from outside is range-checked; anything odd is dropped.

Writes site/data/scores.json (derived, never committed):
  {"epssDate": "YYYY-MM-DD" | null,
   "scores": {"CVE-…": {"epss": 0.94, "pct": 0.99, "cvss": 9.8, "sev": "critical", "v": "3.1",
                        "by": "microsoft", "checked": "YYYY-MM-DD"}}}

Run: python3 scripts/build_scores.py [--data site/data]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402
from build_watchlist import record_url  # noqa: E402

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "site" / "data"
OUT_NAME = "scores.json"
EPSS_API = "https://api.first.org/data/v1/epss"
PREVIOUS = "https://zelin.se/data/scores.json"
BATCH = 100
TIMEOUT = 15
MAX_BYTES = 4 * 1024 * 1024
RETRY_UNSCORED_DAYS = 3
RETRY_SCORED_DAYS = 90
CVE = re.compile(r"^CVE-\d{4}-\d{4,}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
# Newest first: v2 has no severity word and is left out.
VERSIONS = (("cvssV4_0", "4.0"), ("cvssV3_1", "3.1"), ("cvssV3_0", "3.0"))
SCORER = re.compile(r"^[A-Za-z0-9 ._()-]{1,40}$")


# ---------- CVSS ----------

def _metric(metrics) -> dict | None:
    if not isinstance(metrics, list):
        return None
    for key, version in VERSIONS:
        for m in metrics:
            block = m.get(key) if isinstance(m, dict) else None
            if not isinstance(block, dict):
                continue
            score, sev = block.get("baseScore"), block.get("baseSeverity")
            if isinstance(score, (int, float)) and not isinstance(score, bool) and 0 <= score <= 10 \
                    and isinstance(sev, str) and sev.upper() in SEVERITIES:
                return {"cvss": round(float(score), 1), "sev": sev.lower(), "v": version}
    return None


def _scorer(container) -> str | None:
    name = (container.get("providerMetadata") or {}).get("shortName") if isinstance(container, dict) else None
    return name if isinstance(name, str) and SCORER.match(name) else None


def cvss_from_record(rec, cve: str) -> dict | None:
    """{cvss, sev, v, by} from a published record for `cve`, else None."""
    try:
        meta = rec["cveMetadata"]
        if meta["cveId"].upper() != cve or meta["state"] != "PUBLISHED":
            return None
        containers = rec["containers"]
    except (KeyError, TypeError, AttributeError):
        return None
    cna = containers.get("cna") if isinstance(containers, dict) else None
    found = _metric(cna.get("metrics")) if isinstance(cna, dict) else None
    if found:
        return {**found, "by": _scorer(cna)}
    for adp in containers.get("adp") or []:
        found = _metric(adp.get("metrics")) if isinstance(adp, dict) else None
        if found:
            return {**found, "by": _scorer(adp)}
    return None


# ---------- EPSS ----------

def _unit(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, 4) if 0 <= number <= 1 else None


def parse_epss(answer) -> dict[str, tuple[float, float]]:
    out = {}
    rows = answer.get("data") if isinstance(answer, dict) else None
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("cve"), str) or not CVE.match(row["cve"]):
            continue
        epss, pct = _unit(row.get("epss")), _unit(row.get("percentile"))
        if epss is not None and pct is not None:
            out[row["cve"]] = (epss, pct)
    return out


def batches(cves: list[str]):
    for i in range(0, len(cves), BATCH):
        yield cves[i:i + BATCH]


# ---------- What to score ----------

def cve_set(data: Path, sitreps: dict[str, dict]) -> list[str]:
    found = set()
    kev = _read(data / "kev.json") or []
    found |= {e.get("cveID") for e in kev if isinstance(e, dict)}
    watch = _read(data / "watchlist.json") or {}
    found |= {e.get("cve") for e in watch.get("entries", []) if isinstance(e, dict)}
    for issue in sitreps.values():
        for entry in issue.get("items", []) + issue.get("emerging", []):
            found |= set(entry.get("cves", []))
    return sorted(c for c in found if isinstance(c, str) and CVE.match(c))


# ---------- Build ----------

def _cached_cvss(entry, today: str) -> dict | None:
    """The previous deploy's CVSS for one CVE, if it's still good to reuse; else None (fetch again)."""
    if not isinstance(entry, dict) or not isinstance(entry.get("checked"), str) or not DAY.match(entry["checked"]):
        return None
    age = (date.fromisoformat(today) - date.fromisoformat(entry["checked"])).days
    if entry.get("cvss") is None:
        return {"cvss": None, "checked": entry["checked"]} if 0 <= age < RETRY_UNSCORED_DAYS else None
    ok = isinstance(entry.get("cvss"), (int, float)) and 0 <= entry["cvss"] <= 10 and entry.get("sev") in {s.lower() for s in SEVERITIES} \
        and entry.get("v") in {v for _, v in VERSIONS}
    if not ok or not 0 <= age < RETRY_SCORED_DAYS:
        return None
    by = entry.get("by") if isinstance(entry.get("by"), str) and SCORER.match(entry["by"]) else None
    return {"cvss": float(entry["cvss"]), "sev": entry["sev"], "v": entry["v"], "by": by, "checked": entry["checked"]}


def build(cves: list[str], previous, fetch_epss: Callable, fetch_record: Callable, today: str) -> dict:
    prev = previous.get("scores", {}) if isinstance(previous, dict) and isinstance(previous.get("scores"), dict) else {}
    epss: dict[str, tuple[float, float]] = {}
    epss_date = None
    try:
        for batch in batches(cves):
            epss.update(parse_epss(fetch_epss(batch)))
        epss_date = today
    except Exception as err:  # keep the last good EPSS
        print(f"Note: EPSS not refreshed ({type(err).__name__}); keeping the last scores", file=sys.stderr)
        epss_date = previous.get("epssDate") if isinstance(previous, dict) and isinstance(previous.get("epssDate"), str) else None
        for cve in cves:
            old = prev.get(cve)
            if isinstance(old, dict) and _unit(old.get("epss")) is not None and _unit(old.get("pct")) is not None:
                epss[cve] = (_unit(old["epss"]), _unit(old["pct"]))

    cvss: dict[str, dict] = {}
    todo = []
    for cve in cves:
        cached = _cached_cvss(prev.get(cve), today)
        if cached is None:
            todo.append(cve)
        else:
            cvss[cve] = cached

    def read(cve):
        try:
            found = cvss_from_record(fetch_record(cve), cve)
        except Exception:  # unreachable or not found: try again next deploy, never cache a guess
            return cve, None, False
        return cve, found, True

    with ThreadPoolExecutor(max_workers=8) as pool:
        for cve, found, answered in pool.map(read, todo):
            if answered:
                cvss[cve] = {**(found or {"cvss": None}), "checked": today}

    scores = {}
    for cve in cves:
        entry = {}
        if cve in epss:
            entry["epss"], entry["pct"] = epss[cve]
        if cve in cvss:
            entry.update(cvss[cve])
        if entry:
            scores[cve] = entry
    return {"epssDate": epss_date, "scores": scores}


# ---------- Fetching ----------

def _get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "threat-radar-scores"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310 (fixed https hosts)
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("answer too large")
    return json.loads(body.decode("utf-8"))


def fetch_epss_batch(batch: list[str]):
    return _get_json(f"{EPSS_API}?cve={','.join(batch)}&limit={BATCH}")


def fetch_record(cve: str):
    return _get_json(record_url(cve))


def fetch_previous():
    return _get_json(PREVIOUS)


def _read(path: Path):
    try:
        return json.loads(path.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def main(argv: list[str] | None = None, fetch_epss=fetch_epss_batch, fetch_record=fetch_record, fetch_previous=fetch_previous) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the site's data folder")
    args = parser.parse_args(argv)
    try:
        sitreps = add_sitrep.load_stored(args.data / "sitrep")
    except add_sitrep.IssueError:
        sitreps = {}
    try:
        previous = fetch_previous()
    except Exception as err:
        print(f"Note: no previous scores ({type(err).__name__}); fetching everything", file=sys.stderr)
        previous = None
    today = datetime.now(timezone.utc).date().isoformat()
    out = build(cve_set(args.data, sitreps), previous, fetch_epss, fetch_record, today)
    add_sitrep.write_atomic(args.data / OUT_NAME, json.dumps(out, separators=(",", ":"), sort_keys=True) + "\n")
    scored = sum(1 for s in out["scores"].values() if s.get("cvss") is not None)
    with_epss = sum(1 for s in out["scores"].values() if "epss" in s)
    print(f"Wrote {OUT_NAME}: {len(out['scores'])} CVEs, {with_epss} with EPSS ({out['epssDate']}), {scored} with CVSS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
