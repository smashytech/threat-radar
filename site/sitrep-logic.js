// sitrep-logic.js: pure functions for the Sitrep page and the homepage teaser.
// No DOM, no network, no clock, so they're easy to test (tests/sitrep.test.mjs).

export const CVE_ID_RE = /^CVE-\d{4}-\d{4,}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const NOTHING_TO_DO_RE = /^\s*nothing requiring action/i;

/** Decide which issue to show from the page address (?d=YYYY-MM-DD).
 *  Only a date that is BOTH well-formed AND listed in the index is accepted,
 *  so the address can never point the page at some other file. */
export function pickIssueDate(search, issues) {
  if (!Array.isArray(issues) || issues.length === 0) return { date: null, status: "none" };
  const latest = issues[0].date;
  const requested = new URLSearchParams(search).get("d");
  if (requested === null || requested === "") return { date: latest, status: "latest" };
  if (DATE_RE.test(requested) && issues.some((i) => i.date === requested)) {
    return { date: requested, status: "requested" };
  }
  return { date: latest, status: "unknown", requested };
}

/** A fast lookup of every CVE in the KEV catalog. */
export function kevSet(kevEntries) {
  return new Set((kevEntries || []).map((e) => e.cveID));
}

/** Spec 017: the KEV entries known to be used in ransomware campaigns. */
export function ransomSet(kevEntries) {
  return new Set((kevEntries || []).filter((e) => e && e.knownRansomwareCampaignUse === "Known").map((e) => e.cveID));
}

/** Pair each CVE with whether it's in KEV right now and, spec 017, whether ransomware gangs use it. */
export function markCves(cves, kev, ransom = null) {
  return (cves || []).map((cve) => ({ cve, inKev: Boolean(kev && kev.has(cve)), ransom: Boolean(ransom && ransom.has(cve)) }));
}

/**
 * Spec 017: cve-news.json → Map of CVE → Sitrep dates (newest first).
 * Only valid CVE numbers and dates are kept, whatever the file holds.
 */
export function newsIndex(data) {
  const out = new Map();
  if (!data || typeof data !== "object" || Array.isArray(data)) return out;
  for (const [cve, dates] of Object.entries(data)) {
    if (!/^CVE-\d{4}-\d{4,}$/.test(cve) || !Array.isArray(dates)) continue;
    const ok = dates.filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(String(d))).sort().reverse();
    if (ok.length) out.set(cve, ok);
  }
  return out;
}

/** Same rule as add_sitrep.py: "Nothing requiring action…" means no action needed. */
export function isActionNeeded(action) {
  return !NOTHING_TO_DO_RE.test(String(action || ""));
}

export function teaserLabel(issueDate, today) {
  return issueDate === today ? "Today's Sitrep" : "Latest Sitrep";
}

// ---------- Spec 027: the Sitrep as a front page ----------

const DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const utc = (date) => new Date(`${date}T00:00:00Z`);
const iso = (d) => d.toISOString().slice(0, 10);
const addDays = (date, n) => { const d = utc(date); d.setUTCDate(d.getUTCDate() + n); return iso(d); };
/** Monday of the ISO week a date belongs to. */
const mondayOf = (date) => addDays(date, -((utc(date).getUTCDay() + 6) % 7));

/** ISO 8601 week number ("Week 51"). */
export function isoWeek(date) {
  const thursday = utc(addDays(mondayOf(date), 3)); // the week's Thursday decides its year
  const jan1 = Date.UTC(thursday.getUTCFullYear(), 0, 1);
  return 1 + Math.floor((thursday - jan1) / 86400000 / 7);
}

/** The day tabs: Mon–Fri of the shown issue's week (plus its own day if it's a weekend issue). */
export function weekTabs(date, issueDates) {
  const has = new Set(issueDates || []);
  const monday = mondayOf(date);
  const days = [0, 1, 2, 3, 4].map((n) => addDays(monday, n));
  if (!days.includes(date)) days.push(date);
  return days.map((d) => ({ date: d, day: DAY_NAMES[utc(d).getUTCDay()], num: utc(d).getUTCDate(), has: has.has(d), current: d === date }));
}

/** The nearest issue before this week's Monday and after this week's Sunday (or null). */
export function adjacentWeeks(date, issueDates) {
  const monday = mondayOf(date);
  const sunday = addDays(monday, 6);
  const sorted = [...(issueDates || [])].sort();
  return {
    prev: sorted.filter((d) => d < monday).at(-1) ?? null,
    next: sorted.find((d) => d > sunday) ?? null,
  };
}

/** "(1) … (2) …" → ["…", "…"]. Anything else (incl. a lone "(1)") stays as one item. */
export function splitActions(text) {
  const s = String(text ?? "").trim();
  if (!s) return [];
  if (!/^\(1\)\s/.test(s) || !/\s\(2\)\s/.test(s)) return [s];
  const parts = [];
  let n = 1;
  let rest = s.slice(3);
  for (;;) {
    const next = rest.indexOf(` (${n + 1}) `);
    if (next === -1) { parts.push(rest.trim()); break; }
    parts.push(rest.slice(0, next).trim());
    rest = rest.slice(next + ` (${n + 1}) `.length);
    n += 1;
  }
  return parts.filter(Boolean);
}

const NOT_YET_RE = /^\s*not\s+yet\s+exploited\s*:\s*/i;
const NORDIC = new Map([["🇸🇪", "Sweden"], ["🇳🇴", "Norway"], ["🇩🇰", "Denmark"], ["🇫🇮", "Finland"], ["🇮🇸", "Iceland"]]);

/** A Sitrep title → the title to show, plus the "Not yet exploited" and Nordic flag chips it carried. */
export function cleanTitle(raw) {
  const original = String(raw ?? "");
  let title = original.trim();
  let notYetExploited = false;
  let nordic = null;
  for (let i = 0; i < 2; i += 1) {
    const flag = [...NORDIC.keys()].find((f) => title.startsWith(f));
    if (flag && !nordic) { nordic = { flag, name: NORDIC.get(flag) }; title = title.slice(flag.length).trim(); continue; }
    if (NOT_YET_RE.test(title) && !notYetExploited) { notYetExploited = true; title = title.replace(NOT_YET_RE, "").trim(); }
  }
  if (!title) return { title: original, notYetExploited: false, nordic: null };
  return { title, notYetExploited, nordic };
}

/** The score with the highest CVSS among an item's CVEs (spec 026 scores Map), or null. */
export function topCvss(cves, scores) {
  if (!scores) return null;
  let best = null;
  for (const cve of cves || []) {
    const s = scores.get(cve);
    if (s && s.cvss !== null && s.cvss !== undefined && (!best || s.cvss > best.cvss)) best = s;
  }
  return best;
}
