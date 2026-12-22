# Plan: Breach Wire without the email hop

| | |
|---|---|
| **Spec** | [spec.md](./spec.md) |
| **Status** | Draft, with the spec |

## 1. New and changed files

| File | Change |
|---|---|
| `scripts/collect_breachwire.py` | **New.** Fetch → merge → count → classify → build the issue dict → `add_breachwire.validate_issue` + `name_guard` (names passed in memory) → write (publish) or compare (shadow) |
| `scripts/test_collect_breachwire.py` | **New.** Fixture sources with planted names; every FR-5…FR-8 rule; no-name-in-output checks on stdout, stderr, files and the summary |
| `scripts/countries.py` | **New.** Fixed ISO-3166 alpha-2 → (name, flag, region) table, using the region names already in `add_breachwire.REGIONS` |
| `scripts/add_breachwire.py` | `quality.claimOnly` may be `null`; a `publish_issue(issue, names, out_dir)` entry point so the collector doesn't need a names file on disk; an optional `"method": "collector"` field |
| `scripts/check_victim_names.py` | Source URL → API PRO with the token header; keyless fallback removed |
| `.github/workflows/refresh-and-deploy.yml` | Collector step after the KEV refresh and before the 011 check, with `RANSOMWARE_LIVE_TOKEN` and `BREACHWIRE_COLLECTOR` (repo variable, default `shadow`) in that step's env only; commit `breachwire: … (collector)` in publish mode |
| `site/breaches/breachwire.js` | FR-11: method line; "not recorded" for `claimOnly: null` |
| `specs/029-breachwire-collector/browser-check.py` | AC-8 |

## 2. Data flow inside one run

```mermaid
flowchart TD
  F["Fetch: Ransomware.live PRO (window −3 … window)<br/>RansomLook recent"] --> P["Parse strictly<br/>bad shape = source failed"]
  P --> M["Merge by group + normalised victim"]
  M --> K["Split: masked / non-victim / repost / victim"]
  K --> C["Classify: country table, map_sector, group list"]
  C --> I["Issue dict (numbers and fixed lists only)"]
  I --> V["validate_issue + name_guard(names in memory)"]
  V -->|shadow| S["Step summary: counts vs stored issue"]
  V -->|publish| W["Write JSON, commit breachwire:"]
  style F fill:#E6F1FB,stroke:#185FA5,color:#0C447C
  style K fill:#FAEEDA,stroke:#854F0B,color:#633806
  style V fill:#E1F5EE,stroke:#0F6E56,color:#085041
  style W fill:#E1F5EE,stroke:#0F6E56,color:#085041
```

What to look for: names live only between **Fetch** and **name_guard**. Everything to the
right of **Issue dict** is numbers, fixed country/sector lists and checked group names.

## 3. Keeping names out of the log

- No `print` of any record field. Logging goes through one helper that accepts only
  ints, fixed strings and field paths (a test fails if another print appears).
- Exceptions from parsing are caught and re-raised as fixed-wording `SourceError`s (011 pattern).
- `set -o pipefail` and no `set -x` in the workflow step; the script runs with `python3 -I`.
- The temp issue in shadow mode is written under `$RUNNER_TEMP` and contains no names
  (it is the validated issue); it is deleted at the end of the step.

## 4. Calls per run

| Call | When | Count |
|---|---|---|
| Ransomware.live victims for the month(s) covering window −30 … window | Every run that has a day to build | 1–2 |
| Ransomware.live group list | Same | 1 |
| RansomLook recent posts | Same | 1–2 |
| 011 check (existing) | Changed issues only | 1–2 |

Well under the PRO limit (3,000/day) and RansomLook's fair use. Responses are cached by the
source for 30 minutes, so two runs a day never poll faster than they refresh.

## 5. Things T01 must confirm before the rules are coded

The API docs I could read list only some fields. T01 runs a **probe** in Actions that logs
**field names and value types only** (never values) for both sources, then:
- which field holds the leak-site posting date (011 uses `discovered`), the sector (`activity`?) and the country;
- RansomLook's endpoint for posts by date, and its record shape;
- the group-list endpoints.

If RansomLook can't be confirmed, v1 runs on Ransomware.live alone (spec §3).

## 6. Found during the build (22 Dec)

| What | Decision |
|---|---|
| Ransomware.live labels sectors with its own fixed list of 14 (`/listsectors`) | Mapped one-to-one in `RL_SECTORS` ("Not Found" → Not disclosed). The site's Construction, Media, Wholesale and Non-profit sectors have no counterpart there, so collector issues land those victims in Professional services, Other or similar. Visible in Trends; reviewed in the shadow week |
| RansomLook has no country or sector | Victims seen only on RansomLook count as "Country not disclosed" and "Not disclosed" |
| The two sources often see a posting on different days | A victim is counted on the first day either source saw it; a later sighting by the other source is not a repost |
| The old publisher runs at 08:45 Stockholm, after the 06:17 UTC run | Shadow mode builds the last 3 days and compares each with its published issue ("not published yet" for yesterday in the morning run) |
| `publish_issue(..., overwrite=False)` | The collector can never replace a stored issue (FR-1), tested |
