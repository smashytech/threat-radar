#!/usr/bin/env python3
"""Build the Adversaries data file (spec 018, step 1).

Reads, at deploy time:
  - the stored, already-checked Breach Wire issues (site/data/breachwire/)
  - the written gang briefs (content/group-briefs.json, spec 015)
  - the curated facts the owner approves (content/adversaries.json): aliases,
    MITRE ATT&CK IDs, CVEs, techniques and their sources
  - CISA's catalog (site/data/kev.json), to check and describe the curated CVEs
  - the stored Cyber Sitrep issues (site/data/sitrep/), to find mentions

and writes site/data/adversaries.json. The file is derived and never committed.
It holds only group names, numbers, dates, fixed-list values (countries,
sectors) and the curated fields: never victim names or email text.

A gang's countries and sectors are counted as "days listed": the number of
issues in which the country or sector was named for that gang. They are not
victim counts.

Run: python3 scripts/build_adversaries.py [--data site/data]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402
import add_sitrep  # noqa: E402
from build_breach_stats import BriefError, display_names, load_briefs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "site" / "data"
BRIEFS = ROOT / "content" / "group-briefs.json"
CURATED = ROOT / "content" / "adversaries.json"
OUT_NAME = "adversaries.json"

TOP = 5            # countries and sectors shown per gang
MAX_NEWS = 10      # Sitrep issues listed per gang
PLACEHOLDERS = {"Country not disclosed", "Not disclosed", "Other", "Unknown"}  # say nothing about a gang

# ---------- The "Rising" rule (spec 018 §3) ----------

RISING_MIN = 20     # claims in the last 30 days
RISING_FACTOR = 1.5  # times the 30 days before


def is_rising(last30: int, prev30: int) -> bool:
    return last30 >= RISING_MIN and last30 >= RISING_FACTOR * prev30


# ---------- Spec 020: daily claims and Trends' monthly ranking ----------

DAILY_DAYS = 60


def pct(part: int, whole: int) -> float:
    """A share in per cent with one decimal, rounded half up exactly like Trends' JavaScript (Math.round)."""
    return math.floor(part / whole * 1000 + 0.5) / 10 if whole else 0


def _prev_month(ym: str) -> str:
    y, m = map(int, ym.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def monthly_ranks(issues: dict[str, dict], names: dict[str, str], months: list[str]) -> dict[str, dict]:
    """group key → {month: {rank, of, share}} for the given months, ranked exactly as Trends does
    (claims in the month, ties by display name; share of the month's victims)."""
    out: dict[str, dict] = defaultdict(dict)
    for month in months:
        batch = [i for i in issues.values() if i["window"][:7] == month]
        victims = sum(i.get("stats", {}).get("victims", 0) for i in batch)
        hits: Counter = Counter()
        for i in batch:
            for g in i["groups"]:
                hits[bw.group_key(g["name"])] += g["hits"]
        ranked = sorted(hits, key=lambda k: (-hits[k], names[k].lower(), names[k]))
        for pos, key in enumerate(ranked, start=1):
            out[key][month] = {"rank": pos, "of": len(ranked), "share": pct(hits[key], victims)}
    return out


# ---------- Sitrep mentions (spec 018 §3) ----------

# A gang's name counts only in an item that is about ransomware or extortion: many gang names are
# also vendors, products or ordinary words (found on real data: "Barracuda", "Falcon", "Play", "Storm").
CONTEXT = re.compile(r"ransom|extort|leak site|data leak", re.IGNORECASE)


STATE_MIN_NAME = 5  # step 2: state groups' short aliases ("VT") are never matched


def mentions(text: str, name: str, context: bool = True) -> bool:
    """True if `name` appears in `text` as whole words, with the same capitals, and (for gangs) in a
    ransomware/extortion item. State-backed groups (step 2) need no such context."""
    found = bool(re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", text))
    return found and (not context or bool(CONTEXT.search(text)))


def sitrep_news(names: dict[str, tuple[list[str], bool]], sitrep: dict[str, dict]) -> dict[str, list[str]]:
    """group key → Sitrep issue dates (newest first) with an item mentioning one of its names.
    `names` maps a key to (spellings, needs ransomware/extortion context)."""
    found: dict[str, set] = defaultdict(set)
    for day, issue in sitrep.items():
        for item in issue.get("items", []) + issue.get("emerging", []):
            text = f"{item.get('title', '')} {item.get('description', '')}"
            for key, (spellings, context) in names.items():
                if any(mentions(text, n, context) for n in spellings):
                    found[key].add(day)
    return {k: sorted(v, reverse=True)[:MAX_NEWS] for k, v in found.items()}


# ---------- The curated file (spec 018 §3, AC-2) ----------

class CuratedError(ValueError):
    """content/adversaries.json breaks a rule."""


KEY = re.compile(r"^[a-z0-9]{1,40}$")
CVE = re.compile(r"^CVE-\d{4}-\d{4,}$")
TECHNIQUE = re.compile(r"^T\d{4}(\.\d{3})?$")
ATTACK_ID = re.compile(r"^G\d{4}$")
HTTPS = re.compile(r"^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>\"']*)?$")
LINKISH = re.compile(r"https?:|www\.|[<>]|\.(com|org|net|gov|io)\b", re.IGNORECASE)
TYPES = {"ransomware", "extortion", "state"}
FIELDS = {"type", "aliases", "attackId", "cves", "techniques", "sources", "name", "brief", "attribution"}
STATE_ONLY = ("name", "brief", "attribution")  # gangs get their name from Breach Wire, their brief from group-briefs.json


def kev_index(kev: list[dict]) -> dict[str, dict]:
    return {e["cveID"]: e for e in kev if isinstance(e, dict) and "cveID" in e}


def _text(value, where: str, field: str, low: int, high: int) -> str:
    if not isinstance(value, str) or not low <= len(value.strip()) <= high or value != value.strip():
        raise CuratedError(f"{where}: {field}: must be text of {low}–{high} characters")
    if LINKISH.search(value):
        raise CuratedError(f"{where}: {field}: no links, web addresses or markup in text")
    return value


def _list(value, where: str, field: str, high: int) -> list:
    if not isinstance(value, list) or not value or len(value) > high:
        raise CuratedError(f"{where}: {field}: must be a list of 1–{high} entries")
    return value


def validate_curated(data: object, kev: dict[str, dict]) -> dict:
    if not isinstance(data, dict):
        raise CuratedError("the curated file must be an object keyed by group")
    out = {}
    for key, entry in data.items():
        if not isinstance(key, str) or not KEY.match(key):
            raise CuratedError(f"{key!r}: keys are the group's key (lower-case letters and digits)")
        if not isinstance(entry, dict):
            raise CuratedError(f"{key}: must be an object")
        for field in entry:
            if field not in FIELDS:
                raise CuratedError(f"{key}: {field}: unknown field")
        clean: dict = {}
        if "type" in entry:
            if entry["type"] not in TYPES:
                raise CuratedError(f"{key}: type: must be one of {sorted(TYPES)}")
            clean["type"] = entry["type"]
        if clean.get("type") == "state":  # step 2: a state-backed group must say who attributed it, and to whom
            for field in (*STATE_ONLY, "sources"):
                if field not in entry:
                    raise CuratedError(f"{key}: {field}: required for a state-backed group")
            clean["name"] = _text(entry["name"], key, "name", 2, 40)
            if bw.group_key(clean["name"]) != key:
                raise CuratedError(f"{key}: name: the key must be the name's key ({bw.group_key(clean['name'])})")
            clean["brief"] = _text(entry["brief"], key, "brief", 20, 160)
            att = entry["attribution"]
            if not isinstance(att, dict) or set(att) != {"to", "by"}:
                raise CuratedError(f"{key}: attribution: needs exactly 'to' and 'by'")
            clean["attribution"] = {"to": _text(att["to"], key, "attribution", 2, 40), "by": _text(att["by"], key, "attribution", 2, 60)}
        else:
            for field in STATE_ONLY:
                if field in entry:
                    raise CuratedError(f"{key}: {field}: only for state-backed groups (gang briefs live in group-briefs.json)")
        if "aliases" in entry:
            clean["aliases"] = [_text(a, key, "aliases", 2, 40) for a in _list(entry["aliases"], key, "aliases", 8)]
        if "attackId" in entry:
            if not isinstance(entry["attackId"], str) or not ATTACK_ID.match(entry["attackId"]):
                raise CuratedError(f"{key}: attackId: must look like G1234")
            clean["attackId"] = entry["attackId"]
        if "cves" in entry:
            cves = _list(entry["cves"], key, "cves", 20)
            for c in cves:
                if not isinstance(c, str) or not CVE.match(c):
                    raise CuratedError(f"{key}: cves: {c!r} is not a CVE number")
                if c not in kev:
                    raise CuratedError(f"{key}: cves: {c} is not in CISA's catalog")
            if len(set(cves)) != len(cves):
                raise CuratedError(f"{key}: cves: listed twice")
            clean["cves"] = list(cves)
        if "techniques" in entry:
            techs = []
            for t in _list(entry["techniques"], key, "techniques", 25):
                if not isinstance(t, dict) or set(t) != {"id", "name"}:
                    raise CuratedError(f"{key}: techniques: each needs exactly an id and a name")
                if not isinstance(t["id"], str) or not TECHNIQUE.match(t["id"]):
                    raise CuratedError(f"{key}: techniques: {t['id']!r} must look like T1234 or T1234.001")
                techs.append({"id": t["id"], "name": _text(t["name"], key, "techniques", 3, 60)})
            clean["techniques"] = techs
        if "sources" in entry:
            srcs = []
            for s in _list(entry["sources"], key, "sources", 6):
                if not isinstance(s, dict) or set(s) != {"title", "url"}:
                    raise CuratedError(f"{key}: sources: each needs exactly a title and a url")
                if not isinstance(s["url"], str) or len(s["url"]) > 300 or not HTTPS.match(s["url"]):
                    raise CuratedError(f"{key}: sources: {s.get('url')!r} must be an https:// link")
                srcs.append({"title": _text(s["title"], key, "sources", 3, 80), "url": s["url"]})
            clean["sources"] = srcs
        if {"attackId", "cves", "techniques"} & set(clean) and "sources" not in clean:
            raise CuratedError(f"{key}: sources: facts need at least one source")
        out[key] = clean
    return out


# ---------- Building ----------

def _day(s: str) -> date:
    return date.fromisoformat(s)


def build(issues: dict[str, dict], briefs: dict, curated: dict, kev: dict[str, dict], sitrep: dict[str, dict]) -> dict:
    names = display_names(issues)
    to = max((i["window"] for i in issues.values()), default=None)
    since = min((i["window"] for i in issues.values()), default=None)
    cut30 = (_day(to) - timedelta(days=30)).isoformat() if to else ""
    cut_daily = (_day(to) - timedelta(days=DAILY_DAYS)).isoformat() if to else ""
    ranks = monthly_ranks(issues, names, [_prev_month(to[:7]), to[:7]]) if to else {}
    daily: dict[str, Counter] = defaultdict(Counter)
    cut60 = (_day(to) - timedelta(days=60)).isoformat() if to else ""

    stats: dict[str, dict] = defaultdict(lambda: {"claims": 0, "windows": set(), "months": Counter(), "issues": set(),
                                                  "countries": Counter(), "sectors": Counter(), "last30": 0, "prev30": 0})
    for issue in issues.values():
        window = issue["window"]
        seen_here: dict[str, tuple[set, set]] = defaultdict(lambda: (set(), set()))
        for g in issue["groups"]:
            key = bw.group_key(g["name"])
            s = stats[key]
            s["claims"] += g["hits"]
            s["windows"].add(window)
            s["months"][window[:7]] += g["hits"]
            s["issues"].add(issue["date"])
            if window > cut_daily:
                daily[key][window] += g["hits"]
            if window > cut30:
                s["last30"] += g["hits"]
            elif window > cut60:
                s["prev30"] += g["hits"]
            countries, sectors = seen_here[key]
            countries.update(c for c in g.get("countries", []) if c not in PLACEHOLDERS)
            sectors.update(x for x in g.get("sectors", []) if x not in PLACEHOLDERS)
        for key, (countries, sectors) in seen_here.items():  # one count per issue, even if spellings repeat
            stats[key]["countries"].update(countries)
            stats[key]["sectors"].update(sectors)

    states = {k: c for k, c in curated.items() if c.get("type") == "state"}
    for key in states:
        if key in stats:
            raise CuratedError(f"{key}: a state-backed group may not share a key with a Breach Wire gang")
    spellings = {key: ([names[key], *curated.get(key, {}).get("aliases", [])], True) for key in stats}
    spellings.update({key: ([n for n in (c["name"], *c.get("aliases", [])) if len(n) >= STATE_MIN_NAME], False)
                      for key, c in states.items()})
    news = sitrep_news(spellings, sitrep)

    def top(counter: Counter) -> list[dict]:
        return [{"name": n, "days": d} for n, d in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP]]

    groups = []
    for key in sorted(stats):
        s, c = stats[key], curated.get(key, {})
        entry = {"key": key, "name": names[key], "type": c.get("type", "ransomware")}
        if key in briefs:
            entry["brief"] = briefs[key]["brief"]
        entry.update(
            claims=s["claims"], days=len(s["windows"]), months=dict(sorted(s["months"].items())),
            firstSeen=min(s["windows"]), lastSeen=max(s["windows"]),
            last30=s["last30"], prev30=s["prev30"], rising=is_rising(s["last30"], s["prev30"]),
            countries=top(s["countries"]), sectors=top(s["sectors"]),
            issues=sorted(s["issues"], reverse=True), news=news.get(key, []),
            daily=dict(sorted(daily[key].items())), ranks=ranks.get(key, {}))
        if "aliases" in c:
            entry["aliases"] = c["aliases"]
        if "attackId" in c:
            entry["attackId"] = c["attackId"]
        if "cves" in c:
            entry["cves"] = [{"id": cve, "vendor": kev[cve].get("vendorProject", ""), "product": kev[cve].get("product", ""),
                              "ransomware": kev[cve].get("knownRansomwareCampaignUse") == "Known"} for cve in c["cves"]]
        if "techniques" in c:
            entry["techniques"] = c["techniques"]
        if "sources" in c:
            entry["sources"] = c["sources"]
        groups.append(entry)
    for key, c in states.items():  # step 2: no leak site, so no activity fields
        entry = {"key": key, "name": c["name"], "type": "state", "brief": c["brief"], "attribution": c["attribution"]}
        for field in ("aliases", "attackId"):
            if field in c:
                entry[field] = c[field]
        if "cves" in c:
            entry["cves"] = [{"id": cve, "vendor": kev[cve].get("vendorProject", ""), "product": kev[cve].get("product", ""),
                              "ransomware": kev[cve].get("knownRansomwareCampaignUse") == "Known"} for cve in c["cves"]]
        for field in ("techniques", "sources"):
            if field in c:
                entry[field] = c[field]
        entry["news"] = news.get(key, [])
        groups.append(entry)
    groups.sort(key=lambda g: g["key"])
    return {"from": since, "to": to, "groups": groups}


def to_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the site's data folder")
    parser.add_argument("--briefs", type=Path, default=BRIEFS, help="the written gang briefs (spec 015)")
    parser.add_argument("--curated", type=Path, default=CURATED, help="the owner-approved curated facts (spec 018)")
    args = parser.parse_args(argv)
    try:
        kev = kev_index(json.loads((args.data / "kev.json").read_text("utf-8")))
        briefs = load_briefs(args.briefs)
        curated = validate_curated(json.loads(args.curated.read_text("utf-8")), kev) if args.curated.exists() else {}
        issues = bw.load_stored(args.data / "breachwire")
        sitrep = add_sitrep.load_stored(args.data / "sitrep")
    except (CuratedError, BriefError, bw.IssueError, add_sitrep.IssueError, json.JSONDecodeError, OSError) as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 1
    unknown = sorted(k for k in set(curated) - {bw.group_key(g["name"]) for i in issues.values() for g in i["groups"]}
                     if curated[k].get("type") != "state")
    if unknown:
        print(f"Note: curated entries for groups not in Breach Wire yet (kept for later): {', '.join(unknown)}")
    try:
        data = build(issues, briefs, curated, kev, sitrep)
    except CuratedError as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 1
    bw.write_atomic(args.data / OUT_NAME, to_text(data))
    rising = sum(g.get("rising", False) for g in data["groups"])
    print(f"Wrote {OUT_NAME}: {len(data['groups'])} groups, {sum('cves' in g for g in data['groups'])} with curated flaws, "
          f"{rising} rising, {sum(g['type'] == 'state' for g in data['groups'])} state-backed, "
          f"{sum(bool(g['news']) for g in data['groups'])} in the Sitrep.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
