// adversaries-logic.js: the Adversaries pages' logic (spec 018), kept free of the page so it can be tested.
import { inStack } from "./stack-logic.js";
import { groupKey } from "./breach-stats-logic.js";

export const TYPE_LABEL = { ransomware: "Ransomware", extortion: "Extortion", state: "State-backed" };
const GANG = new Set(["ransomware", "extortion"]);
const isState = (g) => g.type === "state";
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const byName = (a, b) => a.name.localeCompare(b.name, "en", { sensitivity: "base" });
const growth = (g) => g.last30 / Math.max(g.prev30, 1);

// Step 2: state-backed groups have no claims or first-seen date, so they follow the gangs, by name.
const statesLast = (sort) => (a, b) => Number(isState(a)) - Number(isState(b)) || (isState(a) ? byName(a, b) : sort(a, b));
const SORTS = {
  active: statesLast((a, b) => b.last30 - a.last30 || b.claims - a.claims || byName(a, b)),
  rising: statesLast((a, b) => Number(b.rising) - Number(a.rising) || growth(b) - growth(a) || b.last30 - a.last30 || byName(a, b)),
  newest: statesLast((a, b) => b.firstSeen.localeCompare(a.firstSeen) || b.last30 - a.last30 || byName(a, b)),
  az: byName,
};

/** A sorted copy: "active" (last 30 days), "rising", "newest" or "az". Unknown modes sort by activity.
 *  Amendment A1: under "newest", gangs present since records began (`from`) come after the dated ones. */
export function sortGroups(groups, mode, from) {
  const sorted = [...groups].sort(SORTS[mode] ?? SORTS.active);
  if (mode !== "newest" || !from) return sorted;
  const fromStart = (g) => g.type !== "state" && g.firstSeen === from;
  return [...sorted.filter((g) => !fromStart(g) && g.type !== "state"), ...sorted.filter(fromStart), ...sorted.filter(isState)];
}

/** Amendment A1: "dated" (first seen after records began), "since-start", or null (no Breach Wire activity). */
export function firstSeenLine(group, from) {
  if (!group.firstSeen) return null;
  return group.firstSeen === from ? "since-start" : "dated";
}

/** The group's curated CVEs that match My stack (the catalog's vendor and product, as stored in the data file). */
export function stackCves(group, vendors) {
  const hits = (group.cves ?? []).filter((c) => inStack({ vendorProject: c.vendor, product: c.product }, vendors));
  return new Set(hits.map((c) => c.id));
}

/** "Targets your stack": at least one curated CVE is in My stack (spec 018 §3). */
export function targetsStack(group, vendors) {
  return stackCves(group, vendors).size > 0;
}

/** Filters: "all", "ransom" (ransomware and extortion gangs), "state" (step 2) or "mine" (targets your stack). */
export function filterGroups(groups, filter, vendors) {
  if (filter === "mine") return groups.filter((g) => targetsStack(g, vendors));
  if (filter === "ransom") return groups.filter((g) => GANG.has(g.type));
  if (filter === "state") return groups.filter(isState);
  return groups;
}

/** Step 2: "Attributed by US and partners to China"; empty for gangs. */
export function attributionLine(group) {
  return group.attribution ? `Attributed by ${group.attribution.by} to ${group.attribution.to}` : "";
}

/** Cards for gangs with an approved brief; every other gang goes in the compact list. */
export function splitOverview(groups) {
  return { cards: groups.filter((g) => g.brief), others: groups.filter((g) => !g.brief) };
}

/** One bar per month from the start of the records to the newest day; the newest month is "so far". */
export function monthBars(months, from, to) {
  if (!from || !to) return [];
  const out = [];
  let [y, m] = from.slice(0, 7).split("-").map(Number);
  const end = to.slice(0, 7);
  for (;;) {
    const key = `${y}-${String(m).padStart(2, "0")}`;
    out.push({ month: key, label: MONTHS[m - 1], claims: months?.[key] ?? 0, partial: key === end });
    if (key >= end) break;
    [y, m] = m === 12 ? [y + 1, 1] : [y, m + 1];
  }
  const max = Math.max(1, ...out.map((b) => b.claims));
  return out.map((b) => ({ ...b, share: b.claims / max }));
}

/** The group for ?g=…, matched by key (case and punctuation don't matter); null if there is none. */
export function findGroup(data, g) {
  const key = groupKey(g ?? "");
  if (!key || !data?.groups) return null;
  return data.groups.find((x) => x.key === key) ?? null;
}

export function risingLine({ last30, prev30 }) {
  return `${last30} claim${last30 === 1 ? "" : "s"} in the last 30 days (${prev30} the 30 days before)`;
}

// ---------- Spec 020: daily activity and rank ----------

export const DAILY_DAYS = 60;

/** One slot per day for the 60 days ending on `to` (the newest day in Breach Wire); days without claims are 0. */
export function dailySlots(daily, to, days = DAILY_DAYS) {
  if (!to) return [];
  const end = new Date(`${to}T00:00:00Z`);
  return Array.from({ length: days }, (_, i) => {
    const d = new Date(end);
    d.setUTCDate(end.getUTCDate() - (days - 1 - i));
    const date = d.toISOString().slice(0, 10);
    return { date, claims: daily?.[date] ?? 0 };
  });
}

/** The busiest day (the first of equal days), or null when there were no claims. */
export function peakDay(slots) {
  return slots.reduce((best, s) => (s.claims > (best?.claims ?? 0) ? s : best), null);
}

/** For screen readers: "Last 60 days: 85 claims on 3 days, most on Thu 19 Nov: 41." */
export function dailySummary(slots, formatDay) {
  const total = slots.reduce((sum, s) => sum + s.claims, 0);
  if (!total) return `Last ${slots.length} days: no claims.`;
  const active = slots.filter((s) => s.claims > 0).length;
  const peak = peakDay(slots);
  return `Last ${slots.length} days: ${total} claim${total === 1 ? "" : "s"} on ${active} day${active === 1 ? "" : "s"}, most on ${formatDay(peak.date)}: ${peak.claims}.`;
}

export function rankLine(r) {
  return r ? `#${r.rank} of ${r.of}` : "not active";
}

/** The month of the newest day ("so far") and the month before it. */
export function monthKeys(to) {
  const [y, m] = to.slice(0, 7).split("-").map(Number);
  const before = m === 1 ? `${y - 1}-12` : `${y}-${String(m - 1).padStart(2, "0")}`;
  return { now: to.slice(0, 7), before };
}
