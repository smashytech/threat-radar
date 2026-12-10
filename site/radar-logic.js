// radar-logic.js: the Terminal look's radar on Today (spec 025). Pure logic, no DOM, so Node can test it.
//
// Three sectors of a round scope, each a kind of threat:
//   exploited (kev):          vulnerabilities CISA added this week (today and the 6 days before)
//   not yet exploited (watch): watch-list entries of the last 7 days (spec 023)
//   gangs (gang):             the 6 most active gangs in the newest Breach Wire
// Distance from the centre is age (centre = now, edge = 7 days), so newer threats sit closer.
import { daysBetween } from "./ui.js";
import { groupKey } from "./breach-stats-logic.js";

export const MAX_AGE = 7; // the outer ring; blips are 0–6 days old, the same "this week" as the rest of Today
export const MAX_PER_SECTOR = 20;
export const GANGS = 6;
export const SCOPE = 100; // the scope's radius, in the SVG's own units
const INNER = 12;         // "now" ring
const OUTER = 92;         // "7 days" ring
// Sector edges in degrees, 0 = right, clockwise (SVG's y points down): exploited top-right,
// not yet exploited at the bottom, gangs top-left.
export const SECTORS = { kev: [-90, 30], watch: [30, 150], gang: [150, 270] };
export const RINGS = [{ age: 1, label: "24h" }, { age: 3, label: "3d" }, { age: 7, label: "7d" }];
const CVE = /^CVE-\d{4}-\d{4,}$/;
const DAY = /^\d{4}-\d{2}-\d{2}$/;

export function ageText(days) {
  return days === 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`;
}

const fresh = (day, today) => {
  if (typeof day !== "string" || !DAY.test(day)) return null;
  const age = daysBetween(day, today);
  return age >= 0 && age < MAX_AGE ? age : null;
};
const newest = (a, b) => a.age - b.age || a.id.localeCompare(b.id);

/** Every blip on the radar, each with kind, id, name, age, size, link and a spoken label. */
export function radarItems({ kev = [], watch = null, breach = null, today }) {
  const out = [];
  const exploited = (Array.isArray(kev) ? kev : []).flatMap((e) => {
    const age = e && CVE.test(e.cveID) ? fresh(e.dateAdded, today) : null;
    if (age === null) return [];
    const name = [e.vendorProject, e.product].filter((x) => typeof x === "string" && x).join(" ");
    return [{ kind: "kev", id: e.cveID, name, age, size: 2.8, href: `exploited/#${e.cveID}`,
      label: `${e.cveID}, ${name}, exploited, added ${ageText(age)}` }];
  });
  out.push(...exploited.sort(newest).slice(0, MAX_PER_SECTOR));

  const entries = Array.isArray(watch?.entries) ? watch.entries : [];
  const waiting = entries.flatMap((e) => {
    const age = e && CVE.test(e.cve) ? fresh(e.since, today) : null;
    if (age === null) return [];
    const name = [e.vendor, e.product].filter((x) => typeof x === "string" && x).join(" ");
    return [{ kind: "watch", id: e.cve, name: name || e.title, age, size: 2.8, href: `watch/#${e.cve}`,
      label: `${e.cve}${name ? `, ${name}` : ""}, not yet exploited, flagged ${ageText(age)}` }];
  });
  out.push(...waiting.sort(newest).slice(0, MAX_PER_SECTOR));

  const age = fresh(breach?.date, today);
  const groups = Array.isArray(breach?.groups) ? breach.groups : [];
  const gangs = age === null ? [] : groups
    .filter((g) => g && typeof g.name === "string" && g.name.trim() && Number.isInteger(g.hits) && g.hits > 0)
    .sort((a, b) => b.hits - a.hits || a.name.localeCompare(b.name))
    .slice(0, GANGS)
    .map((g) => ({ kind: "gang", id: g.name, name: g.name, age, hits: g.hits,
      size: Math.min(7, 2.5 + Math.sqrt(g.hits) * 0.6),
      href: `adversaries/group/?g=${encodeURIComponent(groupKey(g.name))}`,
      label: `${g.name}, ${g.hits} ${g.hits === 1 ? "claim" : "claims"} in the latest Breach Wire` }));
  out.push(...gangs);
  return out;
}

/** Distance from the centre for an age in days, on a scope whose edge is `maxAge` days. */
export function radiusFor(age, maxAge = MAX_AGE) {
  return INNER + (Math.min(age, maxAge) / maxAge) * (OUTER - INNER);
}

/** Place every blip: x, y in the scope's units (centre 0,0). Same-age blips spread across their sector. */
export function layout(items) {
  const placed = [];
  for (const kind of Object.keys(SECTORS)) {
    const [from, to] = SECTORS[kind];
    const mine = items.filter((i) => i.kind === kind);
    if (kind === "gang") {
      // Gangs share one age: spread them along the sector, biggest nearest the centre.
      mine.forEach((g, n) => {
        const angle = from + ((to - from) * (n + 0.5)) / mine.length;
        place(g, angle, radiusFor(g.age) + 8 + n * 6);
      });
      continue;
    }
    const byAge = new Map();
    for (const i of mine) byAge.set(i.age, [...(byAge.get(i.age) ?? []), i]);
    for (const [age, group] of byAge) {
      group.forEach((item, n) => {
        const angle = from + 6 + ((to - from - 12) * (n + 0.5)) / group.length;
        place(item, angle, radiusFor(age) + (n % 2) * 6);
      });
    }
  }
  return placed;

  function place(item, angle, radius) {
    const r = Math.min(radius, SCOPE - item.size - 1);
    const a = (angle * Math.PI) / 180;
    placed.push({ ...item, angle, x: r * Math.cos(a), y: r * Math.sin(a) });
  }
}

/** Counts for the legend. */
export function radarCounts(items) {
  return { kev: items.filter((i) => i.kind === "kev").length, watch: items.filter((i) => i.kind === "watch").length,
    gang: items.filter((i) => i.kind === "gang").length };
}

// ---------- Spec 025 A2: the Exploited page's radar ----------
// One kind (exploited), the last 30 days. Each CVE keeps its own direction (from its number),
// distance is age, tint is ransomware use or this week, and the visitor's stack is marked.
export const EXPLOITED_DAYS = 30;
export const EXPLOITED_RINGS = [{ age: 7, label: "7d" }, { age: 14, label: "14d" }, { age: 30, label: "30d" }];

/** A stable pseudo-random direction per CVE (degrees), so each blip always sits in the same spot. */
export function angleFor(text) {
  let hash = 2166136261;
  for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 16777619);
  return ((hash >>> 0) % 3600) / 10;
}

export function exploitedItems(entries, today, isMine = () => false) {
  return (Array.isArray(entries) ? entries : []).flatMap((e) => {
    if (!e || !CVE.test(e.cveID) || typeof e.dateAdded !== "string" || !DAY.test(e.dateAdded)) return [];
    const age = daysBetween(e.dateAdded, today);
    if (age < 0 || age >= EXPLOITED_DAYS) return [];
    const ransom = e.knownRansomwareCampaignUse === "Known";
    const mine = Boolean(isMine(e));
    const name = [e.vendorProject, e.product].filter((x) => typeof x === "string" && x).join(" ");
    return [{ kind: "kev", id: e.cveID, name, age, mine, tint: ransom ? "ransom" : age < 7 ? "new" : "old",
      size: age < 7 ? 3.4 : 2.6, href: `#${e.cveID}`,
      label: `${e.cveID}, ${name}, added ${ageText(age)}${ransom ? ", used in ransomware" : ""}${mine ? ", in your stack" : ""}` }];
  }).sort(newest);
}

/** Place blips all the way round: each in its own direction, at its age's distance. */
export function layoutRound(items, maxAge) {
  return items.map((item) => {
    const r = Math.min(radiusFor(item.age, maxAge), SCOPE - item.size - 1);
    const a = (angleFor(item.id) * Math.PI) / 180;
    return { ...item, angle: angleFor(item.id), x: r * Math.sin(a), y: -r * Math.cos(a) };
  });
}
