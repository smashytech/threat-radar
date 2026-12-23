#!/usr/bin/env python3
"""Post Threat Radar news to the owner's Slack channel (spec 005 FR-10 to FR-17).

The workflow runs this after every successful deploy. It compares the data at
the last alert (OLD) with the data just published (NEW) and sends at most one
message per kind:

  KEV           new exploited vulnerabilities (up to 10 listed, then "and N more")
  Watch list    new critical flaws not yet exploited (spec 023; up to 10, then "and N more")
  Sitrep        new Cyber Sitrep issue(s)
  Breach Wire   new Breach Wire issue(s): statistics only, never victim names

Safety rules:
  * The webhook address comes only from the SLACK_WEBHOOK_URL environment
    variable (a GitHub secret) and is never printed, not even in errors.
  * In Slack, "<...>" writes links and mentions (<!channel> pings everyone), so
    every piece of data text is escaped: & → &amp;, < → &lt;, > → &gt;.
  * Link previews are off, and only Slack's own addresses are accepted.

Usage:
  python3 scripts/notify_slack.py --old /tmp/old-data --new site/data --site-url https://zelin.se/
  python3 scripts/notify_slack.py --test-message --site-url https://zelin.se/   # prove the setup
  ... --dry-run                                                                # print, don't send

Exit codes: 0 = sent, nothing to send, or not set up; 1 = Slack refused or was
unreachable (the news is retried next run); 2 = bad input.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import add_sitrep  # noqa: E402
import build_watchlist  # noqa: E402
from build_feeds import BREACHWIRE_FIELDS, SITREP_FIELDS, clean_text, cve_sort_key, long_day, pick, plural, site_address  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WEBHOOK_PREFIXES = ("https://hooks.slack.com/",)
TIMEOUT = 10        # seconds to wait for Slack
PAUSE = 1.1         # seconds between messages: Slack accepts about one per second per webhook
MAX_LISTED = 10     # KEV entries listed in one message
MAX_ISSUES = 5      # Sitrep / Breach Wire issues listed in one message
MAX_ALERT_AGE_DAYS = 3  # spec 012: older Breach Wire issues (imports, catch-ups) are published but not announced
KINDS = ("KEV", "Watch list", "Sitrep", "Breach Wire")
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$")


class Alert(NamedTuple):
    kind: str
    count: int
    payload: dict


# ---------- Making text safe for Slack ----------

def slack_escape(value: object, limit: int | None = None) -> str:
    """Plain text that Slack shows as-is: no mentions, no disguised links."""
    text = clean_text(value)
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"  # shorten BEFORE escaping, so "&amp;" is never cut in half
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def link(url: str, label: str) -> str:
    """A Slack link to our own site, or just the label if the address looks odd."""
    if any(ch in url for ch in "<>| \n"):
        return slack_escape(label)
    return f"<{url}|{slack_escape(label)}>"


def section(text: str) -> dict:
    return {"type": "section", "text": {"type": "mrkdwn", "text": text[:3000]}}  # Slack's limit per section


def context(text: str) -> dict:
    return {"type": "context", "elements": [{"type": "mrkdwn", "text": text[:3000]}]}


def message(fallback: str, blocks: list[dict]) -> dict:
    """fallback = what notifications and screen readers show."""
    return {"text": fallback[:3000], "blocks": blocks[:50], "unfurl_links": False, "unfurl_media": False}


# ---------- What's new ----------

def new_kev(old: list[dict], new: list[dict]) -> list[dict]:
    seen = {e["cveID"] for e in old}
    return sorted((e for e in new if e["cveID"] not in seen), key=cve_sort_key, reverse=True)


def new_issues(old_index: dict, new_index: dict, fields: tuple[str, ...]) -> list[dict]:
    """Issues in NEW that OLD didn't have, newest first, with only the allowed fields."""
    seen = {i["date"] for i in old_index.get("issues", [])}
    fresh = [pick(i, fields) for i in new_index.get("issues", []) if i["date"] not in seen]
    return sorted(fresh, key=lambda i: i["date"], reverse=True)


# ---------- The messages ----------

def kev_message(entries: list[dict], base: str) -> dict | None:
    if not entries:
        return None
    n = len(entries)
    shown = entries[:MAX_LISTED]
    headline = f"{plural(n, 'new exploited vulnerability', 'new exploited vulnerabilities')} in CISA's KEV catalog"
    blocks = [section(f":shield: *{headline}*")]
    for e in shown:
        cve = str(e["cveID"])
        title = link(f"{base}exploited/#{cve}", cve) if CVE_RE.match(cve) else slack_escape(cve)
        line = (f"*{title}* {slack_escape(e['vulnerabilityName'], 300)}\n"
                f"{slack_escape(e['vendorProject'], 120)} · {slack_escape(e['product'], 120)} · CISA due {slack_escape(e.get('dueDate'))}")
        if e.get("knownRansomwareCampaignUse") == "Known":
            line += "\n:rotating_light: Known ransomware use"
        blocks.append(section(line))
    rest = n - len(shown)
    blocks.append(context((f"…and {rest} more. " if rest else "") + link(base, "Open Threat Radar")))
    ids = ", ".join(slack_escape(e["cveID"]) for e in shown) + (f" and {rest} more" if rest else "")
    return message(f"{headline}: {ids}", blocks)


def watch_message(entries: list[dict], base: str) -> dict | None:
    """Spec 023: built from the watch list's CVE numbers and the Sitrep titles (already checked text)."""
    if not entries:
        return None
    n = len(entries)
    shown = entries[:MAX_LISTED]
    headline = f"{plural(n, 'new flaw', 'new flaws')} on the watch list: critical, not yet exploited"
    blocks = [section(f":eyes: *{headline}*")]
    for e in shown:
        cve = str(e["cve"])
        title = link(f"{base}watch/#{cve}", cve) if CVE_RE.match(cve) else slack_escape(cve)
        blocks.append(section(f"*{title}* {slack_escape(e['title'], 300)}\nFirst in the Sitrep of {long_day(e['since'])}"))
    rest = n - len(shown)
    blocks.append(context((f"…and {rest} more. " if rest else "") + link(f"{base}watch/", "See the watch list")))
    ids = ", ".join(slack_escape(e["cve"]) for e in shown) + (f" and {rest} more" if rest else "")
    return message(f"{headline}: {ids}", blocks)


def watch_entries(root: Path) -> tuple[dict[str, dict], set[str]] | None:
    """(entries still waiting, every CVE ever marked) for one data folder; None without stored Sitreps.
    Raises Unreadable if the Sitrep issues or the catalog can't be read."""
    if not (root / "sitrep").is_dir():
        return None
    try:
        marked = build_watchlist.marked(add_sitrep.load_stored(root / "sitrep"))
        kev = load(root / "kev.json") or []
    except add_sitrep.IssueError as err:
        raise Unreadable("sitrep") from err
    listed = {e.get("cveID") for e in kev if isinstance(e, dict)}
    return {c: e for c, e in marked.items() if c not in listed}, set(marked)


def new_watch(old_dir: Path, new_dir: Path) -> tuple[list[dict], str | None]:
    try:
        new, old = watch_entries(new_dir), watch_entries(old_dir)
    except Unreadable:
        return [], "Watch list: couldn't read the Sitrep issues; skipped this time"
    if new is None or not new[0]:
        return [], None
    if old is None:
        return [], "Watch list: no earlier data to compare with; skipped this time"
    fresh = [e for c, e in new[0].items() if c not in old[1]]
    return sorted(fresh, key=lambda e: (e["since"], e["cve"]), reverse=True), None


def sitrep_message(issues: list[dict], base: str) -> dict | None:
    if not issues:
        return None
    blocks = [section(f":newspaper: *{plural(len(issues), 'new Cyber Sitrep issue', 'new Cyber Sitrep issues')}*")] if len(issues) > 1 else []
    for i in issues[:MAX_ISSUES]:
        action = " · :warning: *Action needed*" if i["actionNeeded"] else ""
        blocks.append(section(
            f":newspaper: *Cyber Sitrep, {long_day(i['date'])}*{action}\n{slack_escape(i['tldr'], 1200)}\n"
            f"{plural(int(i['items']), 'item', 'items')}, {plural(int(i['emerging']), 'emerging threat', 'emerging threats')} · "
            + link(f"{base}sitrep/?d={i['date']}", "Read the Sitrep")))
    if len(issues) > MAX_ISSUES:
        blocks.append(context(f"…and {len(issues) - MAX_ISSUES} more. " + link(f"{base}sitrep/", "All issues")))
    first = issues[0]
    return message(f"Cyber Sitrep, {long_day(first['date'])}: {slack_escape(first['tldr'], 300)}", blocks)


def breachwire_message(issues: list[dict], base: str) -> dict | None:
    """Built only from BREACHWIRE_FIELDS (see new_issues): there's nowhere for a victim name to come from."""
    if not issues:
        return None
    blocks = []
    for i in issues[:MAX_ISSUES]:
        victims, countries, groups, sweden = (int(i[k]) for k in ("victims", "countries", "groups", "sweden"))
        sweden_line = (f":rotating_light: *Sweden hit: {plural(sweden, 'organisation', 'organisations')} claimed*"
                       if sweden else "Sweden: none")
        blocks.append(section(
            f":bar_chart: *Breach Wire №{int(i['issue'])}* · {long_day(i['date'])}\n"
            f"{plural(victims, 'claimed victim', 'claimed victims')} in {plural(countries, 'country', 'countries')}, "
            f"posted by {plural(groups, 'group', 'groups')}.\n{sweden_line} · "
            + link(f"{base}breaches/?d={i['date']}", "See the statistics")))
    if len(issues) > MAX_ISSUES:
        blocks.append(context(f"…and {len(issues) - MAX_ISSUES} more. " + link(f"{base}breaches/", "All issues")))
    # Spec 005 amendment A1: name the data's sources, linked, wherever it is shown.
    blocks.append(context("Source: " + link("https://www.ransomware.live/", "Ransomware.live") + " and "
                          + link("https://www.ransomlook.io/", "RansomLook")))
    first = issues[0]
    hit = " (Sweden hit)" if int(first["sweden"]) else ""
    return message(f"Breach Wire №{int(first['issue'])}: {plural(int(first['victims']), 'claimed victim', 'claimed victims')}{hit}", blocks)


def test_message(base: str) -> dict:
    text = "Threat Radar alerts are set up. New KEV entries, Cyber Sitrep and Breach Wire issues will be posted here."
    return message(text, [section(f":white_check_mark: *Threat Radar alerts are set up.*\n"
                                  f"New KEV entries, Cyber Sitrep and Breach Wire issues will be posted here. "
                                  + link(base, "Open Threat Radar"))])


# ---------- Deploy gate (spec 008) ----------

RUN_URL_PREFIX = "https://github.com/"


def gate_message(report: dict, kind: str, base: str, run_url: str | None = None) -> dict | None:
    """kind "blocked": the deploy was stopped and why. kind "heads-up": code changed (None if nothing to say).
    Built from the gate report only: commit titles and file names, never data or secrets."""
    run = link(run_url, "See the run") if run_url and run_url.startswith(RUN_URL_PREFIX) else ""
    files = lambda names: ", ".join(f"`{slack_escape(n, 200)}`" for n in names)
    if kind == "blocked":
        lines = [":no_entry: *Deploy stopped by the security gate.* The live site is unchanged."]
        for v in report.get("lane_violations", []):
            lines.append(f"• A {slack_escape(v.get('lane'))} publisher commit (_{slack_escape(v.get('subject'), 120)}_) "
                         f"changed files outside its data: {files(v.get('files', []))}")
        for f in report.get("rule_failures", []):
            lines.append(f"• The {slack_escape(f.get('gatekeeper'))} rules were changed, and the data no longer passes the "
                         "previous rules. If that change is intended, run the workflow by hand with *accept rule change*.")
        if report.get("lane_violations"):
            lines.append("If you've checked (or reverted) these commits, run the workflow by hand with *approve publisher commits*.")
        blocks = [section("\n".join(lines))]
        if run:
            blocks.append(context(run))
        return message("Threat Radar: deploy stopped by the security gate", blocks)
    code = report.get("code_changes", {})
    approved = report.get("accepted_rule_change") or report.get("approved_publisher_commits")
    if report.get("first_run") or (not code.get("files") and not approved):
        return None
    more = code.get("more_files", 0)
    lines = [":mag: *Code changed in this deploy* (not just data). Worth a glance:" if code.get("files")
             else ":mag: *This deploy went through with a manual approval.*"]
    if code.get("files"):
        lines.append(files(code["files"]) + (f" and {more} more" if more else ""))
    if code.get("commits"):
        lines.append("Commits: " + "; ".join(f"_{slack_escape(c, 120)}_" for c in code["commits"]))
    if report.get("accepted_rule_change"):
        lines.append(":warning: A loosened gatekeeper rule was accepted by a manual run.")
    if report.get("approved_publisher_commits"):
        lines.append(":warning: Publisher commits that changed files outside their data were approved by a manual run.")
    blocks = [section("\n".join(lines))]
    blocks.append(context((run + " · " if run else "") + link(base, "Open Threat Radar")))
    return message("Threat Radar: code changed in this deploy", blocks)


def name_check_message(report: dict, base: str, run_url: str | None = None) -> dict | None:
    """Spec 011: Breach Wire was held back by the independent victim-name check.
    Built from the check's report only: dates, counts, line numbers, never names."""
    outcome = report.get("outcome")
    if outcome not in ("held", "found"):
        return None
    run = link(run_url, "See the run") if run_url and run_url.startswith(RUN_URL_PREFIX) else ""
    issues = [i for i in report.get("issues", []) if isinstance(i, dict)]
    if outcome == "found":
        lines = [":rotating_light: *A victim name was found in Breach Wire.* The rest of the site was published; "
                 "Breach Wire stays as it was last checked, and the run is marked failed."]
        for i in issues:
            if i.get("outcome") == "found":
                lines.append(f"• Issue of {slack_escape(i.get('date'), 20)}: line {slack_escape(i.get('line'), 10)} "
                             f"of the {slack_escape(report.get('source'), 40)} list for its days.")
        lines.append("The name is in the public repository: follow *SECURITY.md → A victim name reached the repository*.")
        fallback = "Threat Radar: a victim name was found in Breach Wire"
    else:
        dates = ", ".join(slack_escape(i.get("date"), 20) for i in issues if i.get("outcome") == "held")
        lines = [f":hourglass: *Breach Wire held back:* {slack_escape(report.get('reason'), 120)}. "
                 f"Not yet published: {dates or 'none'}. The rest of the site is up to date; the next run tries again."]
        fallback = "Threat Radar: Breach Wire held back"
    blocks = [section("\n".join(lines))]
    blocks.append(context((run + " · " if run else "") + link(base, "Open Threat Radar")))
    return message(fallback, blocks)


def missing_message(report: dict, base: str, run_url: str | None = None) -> dict | None:
    """Spec 029 A2: Breach Wire days the collector couldn't publish. Dates and fixed wording only, never names."""
    days = [m for m in report.get("missing", []) if isinstance(m, dict) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(m.get("day")))]
    if not days:
        return None
    lines = [f":warning: *Breach Wire is missing {plural(len(days), 'day', 'days')}.* Every run tries again for 7 days."]
    lines += [f"• {long_day(m['day'])}: {slack_escape(m.get('reason'), 120)}" for m in days[:MAX_LISTED]]
    run = link(run_url, "See the run") if run_url and run_url.startswith(RUN_URL_PREFIX) else ""
    blocks = [section("\n".join(lines)), context((run + " · " if run else "") + link(base, "Open Threat Radar"))]
    return message(f"Threat Radar: Breach Wire is missing {plural(len(days), 'day', 'days')}", blocks)


# ---------- From data folders to alerts ----------

class Unreadable(Exception):
    pass


def load(path: Path):
    """The file's data, or None if it doesn't exist. Raises Unreadable for empty or broken files."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text("utf-8"))
    except (ValueError, UnicodeDecodeError) as err:
        raise Unreadable(path.name) from err


def messages_for(old_dir: Path, new_dir: Path, base: str, today: date | None = None) -> tuple[list[Alert], list[str]]:
    """Alerts in the order KEV, Sitrep, Breach Wire, plus notes about kinds that were skipped.
    With `today`, Breach Wire issues older than MAX_ALERT_AGE_DAYS are left out (spec 012)."""
    alerts, notes = [], []
    sources = {
        "KEV": ("kev.json", lambda o, n: new_kev(o, n), kev_message),
        "Sitrep": ("sitrep/index.json", lambda o, n: new_issues(o, n, SITREP_FIELDS), sitrep_message),
        "Breach Wire": ("breachwire/index.json", lambda o, n: new_issues(o, n, BREACHWIRE_FIELDS), breachwire_message),
    }
    for kind in KINDS:
        if kind == "Watch list":
            fresh, note = new_watch(old_dir, new_dir)
            if note:
                notes.append(note)
            if fresh:
                alerts.append(Alert(kind, len(fresh), watch_message(fresh, base)))
            continue
        name, diff, build = sources[kind]
        try:
            old, new = load(old_dir / name), load(new_dir / name)
        except Unreadable:
            notes.append(f"{kind}: couldn't read {name}; skipped this time")
            continue
        if new is None:
            continue
        if old is None:  # no starting point for this kind: don't flood the channel with its whole history
            notes.append(f"{kind}: no earlier data to compare with; skipped this time")
            continue
        fresh = diff(old, new)
        if kind == "Breach Wire" and today is not None:
            cutoff = (today - timedelta(days=MAX_ALERT_AGE_DAYS)).isoformat()
            older = [i for i in fresh if i["date"] < cutoff]
            fresh = [i for i in fresh if i["date"] >= cutoff]
            if older:
                notes.append(f"Breach Wire: {len(older)} older issue(s) not announced")
        if fresh:
            alerts.append(Alert(kind, len(fresh), build(fresh, base)))
    return alerts, notes


# ---------- Sending ----------

def send(url: str, payload: dict) -> tuple[bool, str]:
    """POST one message. Returns (ok, Slack's answer or the problem). Never mentions the address."""
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return True, clean_text(response.read(200).decode("utf-8", "replace"))
    except urllib.error.HTTPError as err:
        return False, f"HTTP {err.code}: {clean_text(err.read(200).decode('utf-8', 'replace'))}"
    except urllib.error.URLError as err:
        if isinstance(err.reason, (TimeoutError, socket.timeout)):
            return False, "timed out"
        return False, f"couldn't connect ({type(err.reason).__name__})"
    except (TimeoutError, socket.timeout):
        return False, "timed out"
    except OSError as err:
        return False, f"couldn't connect ({type(err).__name__})"


def main(argv: list[str] | None = None, env: dict | None = None, sleep=time.sleep) -> int:
    env = os.environ if env is None else env
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--old", type=Path, help="data folder as it was at the last alert")
    parser.add_argument("--new", type=Path, default=ROOT / "site" / "data", help="data folder just published")
    parser.add_argument("--site-url", required=True, help="the live site address, for links")
    parser.add_argument("--test-message", action="store_true", help="send only a 'set up' test message")
    parser.add_argument("--dry-run", action="store_true", help="print the messages instead of sending them")
    parser.add_argument("--gate-report", help="a deploy gate report (JSON text) to post instead of news (spec 008)")
    parser.add_argument("--gate-kind", choices=["blocked", "heads-up", "name-check", "missing"], help="which gate message to post")
    parser.add_argument("--run-url", help="link to the workflow run (github.com only)")
    args = parser.parse_args(argv)
    try:
        base = site_address(args.site_url)
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    if args.gate_report is not None:
        try:
            report = json.loads(args.gate_report)
            if not isinstance(report, dict) or not args.gate_kind:
                raise ValueError("needs a JSON object and --gate-kind")
        except ValueError as err:
            print(f"Error: unreadable gate report ({err})", file=sys.stderr)
            return 2
        payload = (name_check_message(report, base, args.run_url) if args.gate_kind == "name-check"
                   else missing_message(report, base, args.run_url) if args.gate_kind == "missing"
                   else gate_message(report, args.gate_kind, base, args.run_url))
        alerts, notes = ([Alert("Gate", 1, payload)] if payload else []), []
        if not payload:
            print("Gate: nothing to report")
    elif args.test_message:
        alerts, notes = [Alert("Test", 1, test_message(base))], []
    elif args.old is None:
        print("Error: --old is required (or use --test-message)", file=sys.stderr)
        return 2
    else:
        alerts, notes = messages_for(args.old, args.new, base, today=datetime.now(timezone.utc).date())
    for note in notes:
        print(note)
    if not args.test_message and args.gate_report is None:
        for kind in KINDS:
            if kind not in {a.kind for a in alerts} and not any(n.startswith(kind + ":") for n in notes):
                print(f"{kind}: nothing new")

    if args.dry_run:
        for alert in alerts:
            print(f"--- {alert.kind} ({alert.count} new) ---")
            print(json.dumps(alert.payload, indent=2, ensure_ascii=False))
        return 0
    if not alerts:
        return 0

    url = str(env.get("SLACK_WEBHOOK_URL", "")).strip()
    if not url:
        print("Slack alerts aren't set up (no SLACK_WEBHOOK_URL secret). Skipping.")
        return 0
    if not url.startswith(WEBHOOK_PREFIXES):
        print("Error: SLACK_WEBHOOK_URL doesn't look like a Slack webhook address "
              "(it should start with https://hooks.slack.com/). Nothing was sent.", file=sys.stderr)
        return 2

    failed = False
    for n, alert in enumerate(alerts):
        if n:
            sleep(PAUSE)
        ok, detail = send(url, alert.payload)
        label = {"Test": "test message", "Gate": "gate message"}.get(alert.kind, f"{alert.count} new")
        if ok:
            print(f"{alert.kind}: {label} → sent")
        else:
            failed = True
            print(f"{alert.kind}: {label} → NOT sent, Slack said: {detail}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
