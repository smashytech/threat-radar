#!/usr/bin/env python3
"""Breach Wire collector (spec 029): the site's Breach Wire issue, straight from the sources.

Fetches the leak-site postings for the previous UTC day(s) from Ransomware.live (API PRO,
token in RANSOMWARE_LIVE_TOKEN) and RansomLook, counts them by the rules in spec 029 §5
(FR-5 to FR-8), and hands the issue, numbers and fixed lists only, to the gatekeeper
(add_breachwire.publish_issue) together with the day's victim names, held in memory, so
the name guard can refuse an issue that contains one.

Victim names and domains are NEVER printed, written to disk, put in the step summary or
in any output: this repository and its run logs are public. All output goes through
`say()`, and only numbers, dates, fixed labels and gang names are passed to it.

Modes (environment variable BREACHWIRE_COLLECTOR):
  shadow   (default) build the last 3 days, compare with the stored issues, publish nothing
  publish  build and store every missing day of the last 7 (amendment A2)

Run: python3 -I scripts/collect_breachwire.py [--out site/data/breachwire] [--now YYYY-MM-DDTHH:MM]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_breachwire as bw  # noqa: E402
import check_victim_names as cvn  # noqa: E402
import countries  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "site" / "data" / "breachwire"

RL_NAME, RK_NAME = "Ransomware.live", "RansomLook"
RL_BASE = "https://api-pro.ransomware.live"
RK_BASE = "https://www.ransomlook.io/api"
USER_AGENT = "threat-radar-collector/1 (+https://zelin.se/)"
TIMEOUT = 30
MAX_BYTES = 60_000_000
MAX_CALLS = 10            # FR-12
LOOKBACK = 30             # days, for reposts and the coverage average (FR-5, FR-8)
CATCH_UP = 7              # days a missing day is retried (FR-1, A2)
SHADOW_DAYS = 3           # days compared in shadow mode
SAME_POST_DAYS = 3        # the other source may list the same posting this many days later (A2)
READY_HOUR = 6            # UTC, the day after: late postings are in by then (A2)
MISSING_HOUR = 12         # UTC, the day after: from here a missing day is reported (A2)
UNLISTED = "Unlisted group"
NOT_DISCLOSED = "Not disclosed"

# Ransomware.live's own fixed sector list (its /listsectors, checked 2026-12-22) → the site's list.
RL_SECTORS = {
    "agriculture and food production": "Food & agriculture",
    "education": "Education",
    "energy & utilities": "Energy, utilities & resources",
    "financial services": "Financial services & insurance",
    "government & defense": "Government & public sector",
    "healthcare": "Healthcare & life sciences",
    "hospitality": "Hospitality & leisure",
    "manufacturing": "Manufacturing & industrial",
    "not found": NOT_DISCLOSED,
    "other": bw.OTHER_SECTOR,
    "professional services": "Professional services",
    "retail & e-commerce": "Retail & e-commerce",
    "technology": "Technology & telecom",
    "transportation": "Transportation & logistics",
}

MASK_RE = re.compile(r"\*|\b(redacted|censored|hidden)\b", re.I)
DOMAINISH_RE = re.compile(r"^(?:https?://)?(?:www\.)?([a-z0-9-]+(?:\.[a-z0-9-]+)*)\.([a-z]{2,})(?:/.*)?$", re.I)
# The first half of two-part endings: .com.au, .co.uk, .org.br … (only before a two-letter country ending)
SECOND_LEVEL = {"com", "co", "org", "net", "gov", "gob", "gouv", "gub", "edu", "ac", "mil", "or", "ne", "go", "ltd", "plc",
                "nom", "ind", "id", "in", "info", "biz", "web", "sch", "nhs", "police", "asn", "gen", "k12"}
BAD_GROUP_RE = re.compile(r"https?:|www\.|\.[a-z]{2,4}$|^\d+$|onion", re.I)
LEGAL_WORDS = {"inc", "llc", "ltd", "limited", "gmbh", "ag", "ab", "sa", "sas", "srl", "spa", "bv", "nv", "plc",
               "corp", "corporation", "co", "company", "pty", "oy", "oyj", "as", "aps", "kg", "lp", "llp", "pc",
               "pllc", "sarl", "sro", "doo", "kft", "sp", "zoo", "the"}


class SourceError(Exception):
    """A source couldn't be used. Messages are fixed wording, never source data."""


# ---------- Output: the only way anything is printed ----------

def say(text: str, summary: Path | None = None) -> None:
    print(text)
    if summary is not None:
        with summary.open("a", encoding="utf-8") as fh:
            fh.write(text + "\n")


# ---------- Records ----------

@dataclass(frozen=True)
class Rec:
    source: str
    group: str          # as the source spells it
    name: str           # the victim as posted (never printed)
    day: str            # YYYY-MM-DD, UTC
    country: str = ""   # ISO code (Ransomware.live only)
    activity: str = ""  # sector label (Ransomware.live only)
    website: str = ""   # (never printed)
    stamp: datetime | None = None  # the source's own time, as given (RansomLook; A3)


def _day(value: object) -> str | None:
    if isinstance(value, str) and re.match(r"^\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value[:10]).isoformat()
        except ValueError:
            return None
    return None


def _stamp(value: object) -> datetime | None:
    """A source's time stamp without a time zone, or None if there is no time of day in it."""
    if not isinstance(value, str) or len(value) < 16:
        return None
    try:
        return datetime.fromisoformat(value.strip()).replace(tzinfo=None)
    except ValueError:
        return None


def parse_rl(data: object) -> list[Rec]:
    """Ransomware.live /victims/?year=&month= → records. Refuses an unexpected shape."""
    items = data.get("victims") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise SourceError(f"{RL_NAME} returned something that isn't a victim list")
    recs = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name, group, day = item.get("victim"), item.get("group"), _day(item.get("discovered"))
        if isinstance(name, str) and name.strip() and isinstance(group, str) and group.strip() and day:
            text = lambda k: item.get(k).strip() if isinstance(item.get(k), str) else ""  # noqa: E731
            recs.append(Rec(RL_NAME, group.strip(), name.strip(), day, text("country"), text("activity"), text("website")))
    if items and len(recs) < len(items) / 2:
        raise SourceError(f"{RL_NAME}'s victim list has an unexpected shape")
    return recs


def parse_rk(data: object) -> list[Rec]:
    """RansomLook /last/N → records. Posts marked private are left out."""
    if not isinstance(data, list):
        raise SourceError(f"{RK_NAME} returned something that isn't a post list")
    recs, usable = [], 0
    for item in data:
        if not isinstance(item, dict):
            continue
        name, group, day = item.get("post_title"), item.get("group_name"), _day(item.get("discovered"))
        if isinstance(name, str) and name.strip() and isinstance(group, str) and group.strip() and day:
            usable += 1
            if item.get("private") is not True:
                recs.append(Rec(RK_NAME, group.strip(), name.strip(), day, stamp=_stamp(item.get("discovered"))))
    if data and usable < len(data) / 2:
        raise SourceError(f"{RK_NAME}'s post list has an unexpected shape")
    return recs


def parse_groups(data: object) -> dict[str, str]:
    """A source's gang list → {group key: a display spelling}. Accepts both sources' shapes."""
    items = data.get("groups") if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise SourceError("a group list has an unexpected shape")
    out: dict[str, str] = {}
    for entry in items:
        names = [entry] if isinstance(entry, str) else (
            [entry.get(k) for k in ("group", "name", "altname")] if isinstance(entry, dict) else [])
        names = [n.strip() for n in names if isinstance(n, str) and n.strip()]
        for n in names:  # the main spelling first; an alternative name points at it
            key = bw.group_key(n)
            if key:
                out.setdefault(key, names[0])
    return out


# ---------- Rules (FR-4 to FR-8) ----------

def victim_key(name: str) -> str:
    """Normalised victim, so the two sources' spellings of one victim meet."""
    m = DOMAINISH_RE.match(name.strip())
    base = name
    if m and " " not in name.strip():
        labels = m.group(1).split(".")
        if len(labels) > 1 and len(m.group(2)) == 2 and labels[-1].lower() in SECOND_LEVEL:
            labels.pop()  # A2: "alpha.com.au" is "alpha", not "com"
        if len(labels[-1]) > 2:  # "J.Smith" and "Dr.Berg" aren't web addresses
            base = labels[-1]
    words = bw.normalize(base).split()
    while words and words[-1] in LEGAL_WORDS:
        words.pop()
    while words and words[0] == "the":
        words.pop(0)
    return " ".join(words) or bw.normalize(name)


def masked(name: str) -> bool:
    return bool(MASK_RE.search(name)) or not bw.normalize(name)


def fixed_vocab(group_names: list[str]) -> set[str]:
    words = bw.SECTORS + [bw.OTHER_SECTOR] + sorted(bw.REGIONS) + [countries.UNATTRIBUTED_NAME]
    words += [countries.lookup(c)[0] for c in countries.codes()] + group_names
    return {bw.normalize(w) for w in words if bw.normalize(w)}


PLACEHOLDER_RULE = "placeholder words only"


def non_victim(name: str, vocab: set[str]) -> bool:
    return non_victim_rule(name, vocab) is not None


def non_victim_rule(name: str, vocab: set[str]) -> str | None:
    """Which rule says this posting isn't a victim (spec 011's placeholder rules), or None.
    Only the rule's label is ever reported, never the posting."""
    needle = bw.normalize(name)
    if not needle:
        return "empty after cleaning"
    if not cvn.placeholder(needle, vocab):
        return None
    words = needle.split()
    if any(f" {needle} " in f" {phrase} " for phrase in vocab):
        return "same as a country, sector, region or gang name"
    if all(w in cvn.PLACEHOLDER_WORDS or w.isdigit() for w in words):
        return PLACEHOLDER_RULE
    return "reads like a description (a/an + 4 words)"


def sector_of(label: str) -> str:
    if not label:
        return NOT_DISCLOSED
    return RL_SECTORS.get(label.strip().lower()) or bw.map_sector(label)


def same_gang(a: str, b: str) -> bool:
    ka, kb = bw.group_key(a), bw.group_key(b)
    return bool(ka and kb) and (ka == kb or ka.startswith(kb) or kb.startswith(ka))


def _days_apart(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def split_postings(today: list[Rec]) -> list[list[Rec]]:
    """One victim's records on one day → its postings (A2). The same gang is one posting. Two gangs on
    ONE source are two postings; one gang per source is one posting the sources disagree about."""
    clusters: list[list[Rec]] = []
    for r in today:
        home = next((c for c in clusters if any(same_gang(r.group, o.group) for o in c)), None)
        if home is None:
            clusters.append([r])
        else:
            home.append(r)
    only = lambda c, source: all(r.source == source for r in c)  # noqa: E731
    out = [c for c in clusters if not only(c, RL_NAME) and not only(c, RK_NAME)]
    rl = [c for c in clusters if only(c, RL_NAME)]
    rk = [c for c in clusters if only(c, RK_NAME)]
    while rl and rk:
        out.append(rl.pop(0) + rk.pop(0))
    return out + rl + rk


def repost_rule(posting: list[Rec], earlier: list[Rec]) -> str:
    """Why a posting is a repost, as a fixed label (A3)."""
    same = [e for e in earlier for r in posting if same_gang(e.group, r.group)]
    on_same_source = [e for e in same if any(e.source == r.source for r in posting)]
    pick = on_same_source or same
    last = min(_days_apart(e.day, posting[0].day) for e in pick)
    where = "same source" if on_same_source else "other source"
    return f"{where}, {'at most' if last <= SAME_POST_DAYS else 'more than'} {SAME_POST_DAYS} days earlier"


def near_matches(victims: list[list[Rec]]) -> int:
    """Victims on one source only that nearly match one of the same gang on the other source (A3): a count."""
    rl = [v[0] for v in victims if all(r.source == RL_NAME for r in v)]
    rk = [v[0] for v in victims if all(r.source == RK_NAME for r in v)]
    found = 0
    for a in rl:
        ka = victim_key(a.name)
        for b in rk:
            kb = victim_key(b.name)
            if not same_gang(a.group, b.group):
                continue
            wa, wb = set(ka.split()), set(kb.split())
            ja, jb = ka.replace(" ", ""), kb.replace(" ", "")
            if ja == jb or wa <= wb or wb <= wa or SequenceMatcher(None, ja, jb).ratio() >= 0.85:
                rk.remove(b)
                found += 1
                break
    return found


def hour_back(recs: list[Rec]) -> list[Rec]:
    """The same records with RansomLook's clock moved back one hour (A3: measured, not used)."""
    return [replace(r, day=(r.stamp - timedelta(hours=1)).date().isoformat()) if r.stamp else r for r in recs]


def clock_line(recs: list[Rec], now: datetime) -> str | None:
    stamps = [r.stamp for r in recs if r.source == RK_NAME and r.stamp]
    if not stamps:
        return None
    minutes = round((max(stamps) - now.replace(tzinfo=None)).total_seconds() / 60)
    return f"{RK_NAME}'s newest time stamp is {abs(minutes)} minutes {'ahead of' if minutes > 0 else 'behind'} UTC."


def history(posting: list[Rec], earlier: list[Rec]) -> str:
    """"new", "repost" or "counted" (already counted on an earlier day), by amendment A2's table."""
    sources = {r.source for r in posting}
    day = posting[0].day
    if any(e.source == r.source and same_gang(e.group, r.group) for e in earlier for r in posting):
        return "repost"
    recent = [e for e in earlier if _days_apart(e.day, day) <= SAME_POST_DAYS]
    if len(sources) == 1 and recent and not any(e.source in sources for e in recent):
        return "counted"
    if any(same_gang(e.group, r.group) and _days_apart(e.day, day) > SAME_POST_DAYS for e in earlier for r in posting):
        return "repost"
    return "new"


GENERIC_LAST_WORDS = {"ransomware", "group", "team", "gang"}


def core_key(name: str) -> str:
    """A gang's key without a last word like "Ransomware" (A3): "Vexy Ransomware" → "vexy"."""
    words = bw.normalize(name).split()
    while len(words) > 1 and words[-1] in GENERIC_LAST_WORDS:
        words.pop()
    return bw.group_key(" ".join(words))


class Groups:
    """Turns a source's gang spelling into the published name, or "Unlisted group" (FR-4)."""

    def __init__(self, known: dict[str, str], stored_names: dict[str, str]):
        self.known, self.stored = known, stored_names
        cores: dict[str, set[str]] = {}
        for published in stored_names.values():
            cores.setdefault(core_key(published), set()).add(published)
        self.by_core = {k: next(iter(v)) for k, v in cores.items() if len(v) == 1}

    def _published(self, key: str, raw: str) -> str | None:
        """The spelling the site already uses for this gang (A3), if there is one."""
        return self.stored.get(key) or self.by_core.get(core_key(raw)) or self.by_core.get(core_key(self.known[key]))

    def name(self, raw: str) -> str:
        key = bw.group_key(raw)
        if not key or key not in self.known or BAD_GROUP_RE.search(raw.strip()):
            return UNLISTED
        if key in bw.GROUP_ALIASES:
            return bw.GROUP_ALIASES[key]
        published = self._published(key, raw)
        display = " ".join((published or self.known[key]).split())
        if not published and display == display.lower():
            display = display[:1].upper() + display[1:]
        if BAD_GROUP_RE.search(display) or not 1 <= len(display) <= 60:
            return UNLISTED
        return display


def stored_group_names(stored: dict[str, dict]) -> dict[str, str]:
    """Each gang's spelling in the published issues: the most used one with capitals, else the most used."""
    seen: dict[str, Counter] = {}
    for issue in stored.values():
        for g in issue["groups"]:
            seen.setdefault(bw.group_key(g["name"]), Counter())[g["name"]] += 1
    out = {}
    for key, spellings in seen.items():
        ranked = sorted(spellings.items(), key=lambda kv: (kv[0] == kv[0].lower(), -kv[1], kv[0]))
        out[key] = ranked[0][0]
    return out


@dataclass
class Built:
    issue: dict
    names: list[str]          # in memory only, for the name guard
    merged_by_day: int        # merged count for this window (for lateToPress of later issues)
    why_not_victim: Counter = None  # rule label + source → count (shadow summary; no names)
    why_repost: Counter = None      # rule label → count (A3)
    near: int = 0                   # near matches between the sources (A3)


def build(window: str, recs: list[Rec], ok: dict[str, bool], groups: Groups, stored: dict[str, dict],
          issue_no: int, late: int = 0) -> Built:
    """The issue for one window (one UTC day). Pure: no network, no files, no output."""
    w = date.fromisoformat(window)
    lo = (w - timedelta(days=LOOKBACK)).isoformat()
    window_recs = [r for r in recs if lo <= r.day <= window]
    vocab = fixed_vocab(list(groups.stored.values()) + list(groups.known.values()))

    # Amendment A1: hidden names ("Ne*****h", "Company #12") are masked victims. They count on the day
    # they appear (the same title on both sources once) and are never matched across days.
    entities: dict[str, list[Rec]] = {}
    for r in window_recs:
        if masked(r.name) or non_victim_rule(r.name, vocab) == PLACEHOLDER_RULE:
            if r.day != window:
                continue
            key = "masked:" + " ".join(r.name.lower().split())
        else:
            key = victim_key(r.name)
        entities.setdefault(key, []).append(r)

    counts = Counter()
    why = Counter()
    why_repost = Counter()
    victims: list[list[Rec]] = []
    names: list[str] = []
    for key, rs in entities.items():
        today = [r for r in rs if r.day == window]
        if not today:
            continue
        if key.startswith("masked:"):
            counts["masked"] += 1
            for r in today:
                if non_victim_rule(r.name, vocab) == PLACEHOLDER_RULE:
                    why[f"{PLACEHOLDER_RULE}, counted as masked ({r.source})"] += 1
            continue
        earlier = [r for r in rs if r.day < window]
        for posting in split_postings(today):
            past = history(posting, earlier)
            if past == "counted":
                continue  # the other source listed it first: counted on that day
            if any(non_victim(r.name, vocab) for r in posting):
                counts["nonVictims"] += 1
                for r in posting:
                    rule = non_victim_rule(r.name, vocab)
                    if rule:
                        why[f"{rule} ({r.source})"] += 1
            elif past == "repost":
                counts["reposts"] += 1
                why_repost[repost_rule(posting, earlier)] += 1
            else:
                victims.append(posting)
                names += [r.name for r in posting] + [r.website for r in posting if r.website]

    # Each victim: gang, country and sector from Ransomware.live when it has the victim.
    rows = []
    disagree = single = 0
    for today in victims:
        rl = [r for r in today if r.source == RL_NAME]
        rk = [r for r in today if r.source == RK_NAME]
        first = (rl or rk)[0]
        place = next((countries.lookup(r.country) for r in rl if countries.lookup(r.country)), None)
        sector = sector_of(rl[0].activity) if rl else NOT_DISCLOSED
        rows.append((groups.name(first.group), place, sector))
        if rl and rk:
            disagree += not any(same_gang(a.group, b.group) for a in rl for b in rk)
        else:
            single += 1

    regions: dict[str, Counter] = {}
    flags: dict[str, str] = {}
    sectors = Counter()
    per_group: dict[str, dict] = {}
    for gname, place, sector in rows:
        cname, cflag, region = place or (countries.UNATTRIBUTED_NAME, countries.UNATTRIBUTED_FLAG, bw.UNATTRIBUTED)
        regions.setdefault(region, Counter())[cname] += 1
        flags[cname] = cflag
        sectors[sector] += 1
        g = per_group.setdefault(gname, {"hits": 0, "countries": Counter(), "sectors": Counter()})
        g["hits"] += 1
        if place:
            g["countries"][cname] += 1
        g["sectors"][sector] += 1

    def ranked(counter: Counter) -> list[str]:
        return [k for k, _ in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))]

    region_list = [{"region": r, "countries": [{"country": c, "flag": flags[c], "count": regions[r][c]} for c in ranked(regions[r])]}
                   for r in sorted(regions, key=lambda r: (r == bw.UNATTRIBUTED, -sum(regions[r].values()), r))]
    group_list = [{"name": n, "hits": g["hits"], "countries": ranked(g["countries"]), "sectors": ranked(g["sectors"])}
                  for n, g in sorted(per_group.items(), key=lambda kv: (-kv[1]["hits"], kv[0].lower()))]
    named = [c for r in region_list if r["region"] != bw.UNATTRIBUTED for c in r["countries"]]

    seen_before = {bw.group_key(g["name"]) for i in stored.values() if i["window"] < window for g in i["groups"]}
    new_groups = sum(1 for n in per_group if n != UNLISTED and bw.group_key(n) not in seen_before)

    per_day = Counter(r.day for r in window_recs if r.source == RL_NAME and r.day < window)
    average = sum(per_day.values()) / LOOKBACK
    on_day = {s: sum(1 for r in window_recs if r.source == s and r.day == window) for s in (RL_NAME, RK_NAME)}
    low = not all(ok.values()) or (average > 0 and on_day[RL_NAME] < average / 4)

    victims_n = len(rows)
    issue = {
        "date": (w + timedelta(days=1)).isoformat(), "issue": issue_no, "window": window,
        "stats": {"victims": victims_n, "groups": len(group_list), "countries": len(named),
                  "regions": sum(1 for r in region_list if r["region"] != bw.UNATTRIBUTED)},
        "sweden": sum(c["count"] for c in named if c["country"] == "Sweden"),
        "regions": region_list,
        "sectors": [{"sector": s, "count": n} for s, n in sorted(sectors.items(), key=lambda kv: (-kv[1], kv[0]))],
        "groups": group_list,
        "quality": {"singleSourced": single, "claimOnly": None, "sourcesDisagree": disagree, "newGroups": new_groups},
        "health": {"sources": [{"source": s, "ok": ok.get(s, False), "records": on_day[s]} for s in (RL_NAME, RK_NAME)],
                   "merged": victims_n + counts["masked"] + counts["reposts"] + counts["nonVictims"],
                   "masked": counts["masked"], "reposts": counts["reposts"], "nonVictims": counts["nonVictims"],
                   "lowCoverage": low},
        "lateToPress": late,
        "method": "collector",
    }
    return Built(issue, names, issue["health"]["merged"], why, why_repost, near_matches(victims))


def late_to_press(window: str, recs, ok, groups, stored_by_window: dict[str, dict]) -> int:
    """FR-7: postings for the two days before the window that weren't in their own issue (counts only)."""
    total = 0
    for back in (1, 2):
        day = (date.fromisoformat(window) - timedelta(days=back)).isoformat()
        if day in stored_by_window:
            now = build(day, recs, ok, groups, {}, 1).merged_by_day
            total += max(0, now - stored_by_window[day]["health"]["merged"])
    return total


# ---------- Network ----------

class Fetcher:
    def __init__(self, token: str, limit: int = MAX_CALLS):
        self.token, self.calls, self.limit = token, 0, limit

    def __call__(self, url: str, keyed: bool) -> object:
        if self.calls >= self.limit:
            raise SourceError("call limit reached")
        self.calls += 1
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if keyed:
            if not self.token:
                raise SourceError(f"no {RL_NAME} API token (secret RANSOMWARE_LIVE_TOKEN)")
            headers["X-API-KEY"] = self.token
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as r:
                return json.loads(r.read(MAX_BYTES).decode("utf-8"))
        except urllib.error.HTTPError as err:
            raise SourceError(f"a source answered HTTP {err.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise SourceError("a source could not be reached") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise SourceError("a source did not return JSON") from None


def months_between(start: date, end: date) -> list[tuple[int, int]]:
    out, d = [], start.replace(day=1)
    while d <= end:
        out.append((d.year, d.month))
        d = (d + timedelta(days=32)).replace(day=1)
    return out


def fetch_all(windows: list[str], today: date, fetch) -> tuple[list[Rec], dict[str, bool], dict[str, str], list[str]]:
    first = date.fromisoformat(min(windows)) - timedelta(days=LOOKBACK)
    recs: list[Rec] = []
    ok = {RL_NAME: True, RK_NAME: True}
    known: dict[str, str] = {}
    problems: list[str] = []
    try:
        for y, m in months_between(first, date.fromisoformat(max(windows))):
            recs += parse_rl(fetch(f"{RL_BASE}/victims/?year={y}&month={m:02d}", True))
        known.update(parse_groups(fetch(f"{RL_BASE}/groups", True)))
    except SourceError as err:
        ok[RL_NAME] = False
        recs = [r for r in recs if r.source != RL_NAME]
        problems.append(f"{RL_NAME}: {err}")
    try:
        days = min(60, (today - first).days + 1)
        rk = parse_rk(fetch(f"{RK_BASE}/last/{days}", False))
        rk_known = parse_groups(fetch(f"{RK_BASE}/groups", False))
        recs += rk
        for k, v in rk_known.items():
            known.setdefault(k, v)
    except SourceError as err:
        ok[RK_NAME] = False
        recs = [r for r in recs if r.source != RK_NAME]
        problems.append(f"{RK_NAME}: {err}")
    return recs, ok, known, problems


# ---------- Shadow comparison (counts only) ----------

def compare(mine: dict, theirs: dict | None) -> list[str]:
    def top(issue: dict, key: str, field: str, n: int = 5) -> str:
        return ", ".join(f"{x[field]} {x['count' if key == 'sectors' else 'hits']}" for x in issue[key][:n]) or "–"

    def unattributed(issue: dict) -> int:
        return sum(c["count"] for r in issue["regions"] if r["region"] == bw.UNATTRIBUTED for c in r["countries"])

    def not_disclosed(issue: dict) -> int:
        return sum(s["count"] for s in issue["sectors"] if s["sector"] == NOT_DISCLOSED)

    rows = [
        ("Victims", lambda i: i["stats"]["victims"]), ("Gangs", lambda i: i["stats"]["groups"]),
        ("Countries", lambda i: i["stats"]["countries"]), ("Sweden", lambda i: i["sweden"]),
        ("Country not disclosed", unattributed), ("Sector not disclosed", not_disclosed),
        ("Merged records", lambda i: i["health"]["merged"]), ("Masked", lambda i: i["health"]["masked"]),
        ("Reposts", lambda i: i["health"]["reposts"]), ("Non-victim posts", lambda i: i["health"]["nonVictims"]),
        ("Single-sourced", lambda i: i["quality"]["singleSourced"]),
        ("Sources disagree", lambda i: i["quality"]["sourcesDisagree"]),
        ("New gangs", lambda i: i["quality"]["newGroups"]),
        ("Records " + RL_NAME, lambda i: next((s["records"] for s in i["health"]["sources"] if s["source"] == RL_NAME), "–")),
        ("Records " + RK_NAME, lambda i: next((s["records"] for s in i["health"]["sources"] if s["source"] == RK_NAME), "–")),
        ("Low coverage", lambda i: "yes" if i["health"]["lowCoverage"] else "no"),
        ("Top sectors", lambda i: top(i, "sectors", "sector")), ("Top gangs", lambda i: top(i, "groups", "name")),
    ]
    out = ["| | Published (from the email) | Collector |", "|---|---|---|"]
    for label, get in rows:
        theirs_v = "not published yet" if theirs is None else ("–" if get(theirs) is None else get(theirs))
        out.append(f"| {label} | {theirs_v} | {'–' if get(mine) is None else get(mine)} |")
    return out


# ---------- Main ----------

def _at(window: str, days: int, hour: int) -> datetime:
    """`hour` UTC, `days` after the window's own date."""
    d = date.fromisoformat(window) + timedelta(days=days)
    return datetime(d.year, d.month, d.day, hour, tzinfo=timezone.utc)


def extra_counts(built: Built, moved: Built) -> list[str]:
    """Amendment A3: counts that explain a gap. Numbers, fixed labels and gang names only."""
    m = moved.issue
    lines = [f"\nWith {RK_NAME}'s clock moved back 1 hour: victims {m['stats']['victims']}, merged {m['health']['merged']}, "
             f"reposts {m['health']['reposts']}, top gangs " + ", ".join(f"{g['name']} {g['hits']}" for g in m["groups"][:5])]
    lines.append(f"Near matches between the sources (possibly counted twice): {built.near}")
    if built.why_repost:
        lines.append("Reposts by rule: " + "; ".join(f"{k}: {n}" for k, n in built.why_repost.most_common()))
    return lines


def windows_for(mode: str, now: datetime, stored: dict[str, dict]) -> list[str]:
    """The days to build. A day is ready from 06:00 UTC the day after (A2)."""
    back = CATCH_UP if mode == "publish" else SHADOW_DAYS
    recent = [(now.date() - timedelta(days=n)).isoformat() for n in range(back, 0, -1)]
    ready = [w for w in recent if now >= _at(w, 1, READY_HOUR)]
    if mode != "publish":
        return ready
    # Never a day before the first stored issue: this fills gaps, it doesn't import history.
    have = {i["window"] for i in stored.values()}
    first = min(have, default="")
    return [w for w in ready if w not in have and w >= first]


def number_for(window: str, stored: dict[str, dict]) -> int:
    """The issue number follows the day, so a late issue gets the number it should have had (A2)."""
    before = [i for i in stored.values() if i["window"] < window]
    if not before:
        return max((i["issue"] for i in stored.values()), default=0) + 1
    last = max(before, key=lambda i: i["window"])
    return last["issue"] + _days_apart(last["window"], window)


def missing_report(now: datetime, stored: dict[str, dict], reasons: dict[str, str], refused: set[str]) -> list[dict]:
    """Days Slack should hear about: refused, or still missing at 12:00 UTC the day after. Fixed wording only."""
    return [{"day": w, "reason": reasons.get(w, "it hasn't been built yet")} for w in windows_for("publish", now, stored)
            if w in refused or now >= _at(w, 1, MISSING_HOUR)]


def _output(outputs: Path | None, name: str, value: str) -> None:
    if outputs is not None:
        with outputs.open("a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def _copy_new(staging: Path, out_dir: Path, dates: list[str]) -> None:
    """Everything worked: put the new issues and the index in place."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in [f"{d}.json" for d in dates] + ["index.json"]:
        bw.write_atomic(out_dir / name, (staging / name).read_text("utf-8"))


def run(out_dir: Path, now: datetime, mode: str, fetch, summary: Path | None = None, outputs: Path | None = None) -> int:
    say(f"## Breach Wire collector ({mode})", summary)
    if mode != "publish":
        return _shadow(out_dir, now, fetch, summary)
    # A2: work on a copy, so a crash midway leaves nothing behind.
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp) / "breachwire"
        if out_dir.exists():
            shutil.copytree(out_dir, staging)
        published, missing = _publish(staging, now, fetch, summary)
        if published:
            _copy_new(staging, out_dir, published)
    if published:
        _output(outputs, "published", " ".join(published))
    if missing:
        _output(outputs, "missing", json.dumps(missing, separators=(",", ":")))
    return 0


def _sources(windows: list[str], now: datetime, fetch, summary: Path | None):
    recs, ok, known, problems = fetch_all(windows, now.date(), fetch)
    for p in problems:
        say(f"- Source problem: {p}", summary)
    return recs, ok, known


def _publish(staging: Path, now: datetime, fetch, summary: Path | None) -> tuple[list[str], list[dict]]:
    stored = bw.load_stored(staging)
    windows = windows_for("publish", now, stored)
    if not windows:
        say("Nothing to build: every day that is ready already has an issue.", summary)
        return [], []
    recs, ok, known = _sources(windows, now, fetch, summary)
    published: list[str] = []
    reasons: dict[str, str] = {}
    refused: set[str] = set()
    for window in windows:
        if not ok[RL_NAME]:
            reasons[window] = f"{RL_NAME} couldn't be used"
        elif not ok[RK_NAME] and now < _at(window, 2, READY_HOUR):
            reasons[window] = f"{RK_NAME} couldn't be used; waiting up to a day for it"
        if window in reasons:
            say(f"\n### Day {window}\nNot published: {reasons[window]}. A later run tries again.", summary)
            continue
        by_window = {i["window"]: i for i in stored.values()}
        groups = Groups(known, stored_group_names(stored))
        late = late_to_press(window, recs, ok, groups, by_window)
        built = build(window, recs, ok, groups, stored, number_for(window, stored), late)
        say(f"\n### Day {window}", summary)
        try:
            if built.issue["issue"] in {i["issue"] for i in stored.values()}:
                raise bw.IssueError("its issue number is already used")
            bw.publish_issue(built.issue, built.names, staging, overwrite=False)
        except bw.IssueError as err:
            say(f"The gatekeeper refused this day: {err}. A later run tries again.", summary)
            reasons[window] = "the gatekeeper refused it"
            refused.add(window)
            continue
        published.append(built.issue["date"])
        stored = bw.load_stored(staging)
        say(f"Published as issue {built.issue['issue']} ({built.issue['stats']['victims']} victims).", summary)
    return published, missing_report(now, stored, reasons, refused)


def _shadow(out_dir: Path, now: datetime, fetch, summary: Path | None) -> int:
    stored = bw.load_stored(out_dir)
    by_window = {i["window"]: i for i in stored.values()}
    windows = windows_for("shadow", now, stored)
    recs, ok, known = _sources(windows, now, fetch, summary)
    if not any(ok.values()):
        say("Both sources failed: nothing to compare. The next run tries again.", summary)
        return 0
    groups = Groups(known, stored_group_names(stored))
    clock, moved_recs = clock_line(recs, now), hour_back(recs)
    if clock:
        say(clock, summary)
    for window in windows:
        theirs = by_window.get(window)
        number = theirs["issue"] if theirs else number_for(window, stored)
        built = build(window, recs, ok, groups, stored, number, late_to_press(window, recs, ok, groups, by_window))
        say(f"\n### Day {window}", summary)
        if not ok[RL_NAME]:
            say(f"In publish mode this day would wait: {RL_NAME} couldn't be used.", summary)
        try:
            checked = bw.validate_issue(built.issue)
            bw.name_guard(checked, built.names)
        except bw.IssueError as err:
            say(f"The gatekeeper refused this day: {err}", summary)
            continue
        for line in compare(checked, theirs):
            say(line, summary)
        for line in extra_counts(built, build(window, moved_recs, ok, groups, stored, number)):
            say(line, summary)
        if built.why_not_victim:
            say("\nHidden or not a victim, by rule (counts only): " +
                "; ".join(f"{k}: {n}" for k, n in built.why_not_victim.most_common()), summary)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Breach Wire issues straight from the sources (spec 029).")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--now", help="pretend it is this UTC time, YYYY-MM-DDTHH:MM (for tests)")
    args = parser.parse_args(argv)
    mode = os.environ.get("BREACHWIRE_COLLECTOR", "shadow").strip().lower()
    if mode not in ("shadow", "publish"):
        mode = "shadow"
    now = datetime.fromisoformat(args.now).replace(tzinfo=timezone.utc) if args.now else datetime.now(timezone.utc)
    summary = Path(os.environ["GITHUB_STEP_SUMMARY"]) if os.environ.get("GITHUB_STEP_SUMMARY") else None
    outputs = Path(os.environ["GITHUB_OUTPUT"]) if os.environ.get("GITHUB_OUTPUT") else None
    out_dir = Path(args.out)
    try:
        return run(out_dir, now, mode, Fetcher(os.environ.get("RANSOMWARE_LIVE_TOKEN", "").strip()), summary, outputs)
    except bw.IssueError as err:
        say(f"Breach Wire collector stopped: {err}", summary)
    except Exception as err:  # noqa: BLE001 - never print source text, only the kind of error
        say(f"Breach Wire collector stopped: {type(err).__name__}", summary)
    if mode == "publish":  # nothing was written; say which days are missing because of it
        try:
            stored = bw.load_stored(out_dir)
            days = windows_for("publish", now, stored)
            missing = missing_report(now, stored, {w: "the collector stopped unexpectedly" for w in days}, set())
            if missing:
                _output(outputs, "missing", json.dumps(missing, separators=(",", ":")))
        except bw.IssueError:
            pass  # the stored data itself is broken: the tests step reports that
    return 1


if __name__ == "__main__":
    sys.exit(main())
