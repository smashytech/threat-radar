// watch-logic.js: the watch list's pure logic (spec 023). No DOM, so Node can test it.
// The data is built at deploy by scripts/build_watchlist.py from the Sitrep's items marked
// "Not yet exploited: " and CISA's catalog; it is still checked here before use.
import { safeWebUrl } from "./ui.js";

export const TODAY_COUNT = 5;
const CVE_SHAPE = /^CVE-\d{4}-\d{4,}$/;
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const TEXT_MAX = 400;
const NAME_MAX = 80;

const text = (v, max) => (typeof v === "string" && v.trim() && v.length <= max ? v : null);

function cleanEntry(e) {
  if (!e || typeof e !== "object" || !CVE_SHAPE.test(e.cve) || !DAY.test(e.since) || !DAY.test(e.latest)) return null;
  const title = text(e.title, TEXT_MAX);
  if (!title) return null;
  return {
    cve: e.cve, since: e.since, latest: e.latest, title,
    source: text(e.source, NAME_MAX), url: safeWebUrl(e.url),
    vendor: text(e.vendor, NAME_MAX), product: text(e.product, NAME_MAX),
  };
}

/** A checked copy of watchlist.json: { entries (newest first), graduated: { CVE: {since, kevAdded, days} } }. */
export function cleanWatch(raw) {
  const out = { entries: [], graduated: {} };
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return out;
  if (Array.isArray(raw.entries)) {
    out.entries = raw.entries.map(cleanEntry).filter(Boolean)
      .sort((a, b) => b.since.localeCompare(a.since) || b.cve.localeCompare(a.cve));
  }
  if (raw.graduated && typeof raw.graduated === "object") {
    for (const [cve, g] of Object.entries(raw.graduated)) {
      if (CVE_SHAPE.test(cve) && g && DAY.test(g.since) && DAY.test(g.kevAdded) && Number.isInteger(g.days) && g.days >= 0) {
        out.graduated[cve] = { since: g.since, kevAdded: g.kevAdded, days: g.days };
      }
    }
  }
  return out;
}

/** Does this entry's vendor appear in My stack? Vendor level only: product names in CVE records and CISA's catalog differ. */
export function matchesStack(entry, vendors) {
  if (!entry?.vendor || !vendors || typeof vendors !== "object") return false;
  const want = entry.vendor.toLowerCase();
  return Object.keys(vendors).some((v) => v.toLowerCase() === want);
}

/** The newest few, for the Today page's box. */
export function todayPicks(watch, n = TODAY_COUNT) {
  return (watch?.entries ?? []).slice(0, n);
}

/** For the CVE lookup and the Exploited page: { state: "watch", entry } | { state: "graduated", since, kevAdded, days } | null. */
export function lookupNote(id, watch) {
  if (!watch) return null;
  const entry = watch.entries.find((e) => e.cve === id);
  if (entry) return { state: "watch", entry };
  const g = watch.graduated[id];
  return g ? { state: "graduated", ...g } : null;
}

export function headStart(days) {
  if (days === 0) return "the same day CISA listed it";
  return `${days} ${days === 1 ? "day" : "days"} before CISA listed it`;
}
