// radar-logic.js: the Terminal look's radar on Today (spec 025). Pure logic, no DOM, so Node can test it.
//
// Three kinds of blip on a round scope:
//   exploited (kev):          vulnerabilities CISA added this week (today and the 6 days before)
//   not yet exploited (watch): watch-list entries of the last 7 days (spec 023)
//   gangs (gang):             the 6 most active gangs in the newest Breach Wire
// Distance from the centre is age (centre = now, edge = 7 days), so newer threats sit closer.
// Spec 025 A3: direction means nothing; each blip has its own spot anywhere on the circle, and
// colour and shape (a hollow ring for "not yet exploited") tell the kinds apart.
import { daysBetween } from "./ui.js";
import { groupKey } from "./breach-stats-logic.js";

export const MAX_AGE = 7; // the outer ring; blips are 0–6 days old, the same "this week" as the rest of Today
export const MAX_PER_SECTOR = 20;
export const GANGS = 6;
export const SCOPE = 100; // the scope's radius, in the SVG's own units
const INNER = 12;         // "now" ring
const OUTER = 92;         // "7 days" ring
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

/** Spec 025 A3: Today's distance for an age. It grows with the square root of age, so the recent
 *  days (where most blips are) get room; the centre is still now and the edge 7 days. */
export function todayRadius(age) {
  return INNER + Math.sqrt(Math.min(Math.max(age, 0), MAX_AGE) / MAX_AGE) * (OUTER - INNER);
}

/** A stable number in [0, 1) from a text (FNV-1a), so a blip always starts from the same spot. */
function unitHash(text) {
  let h = 2166136261;
  for (const ch of String(text)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}

const GAP = 1.2; // space kept between two blips' edges
const PASSES = 150;

/** Place every blip: x, y in the scope's units (centre 0,0). Each starts at its own spot inside its
 *  day's band, anywhere on the circle; overlapping blips then push each other apart (spec 025 A3). */
export function layout(items) {
  const pts = items.map((item) => {
    const lo = todayRadius(item.age) + item.size;
    const hi = Math.max(lo, Math.min(todayRadius(item.age + 1), SCOPE) - item.size);
    const a = unitHash(`${item.kind}:${item.id}`) * 2 * Math.PI;
    const r = lo + unitHash(`${item.kind}:${item.id}:r`) * (hi - lo);
    // A crowded day may spill a little past its band, but never past the scope's edge.
    return { item, lo, hi: Math.min(hi + 6, SCOPE - item.size - 1), x: r * Math.cos(a), y: r * Math.sin(a) };
  });
  const clamp = (p) => {
    const r = Math.hypot(p.x, p.y) || 0.01;
    const k = Math.min(p.hi, Math.max(p.lo, r)) / r;
    p.x *= k; p.y *= k;
  };
  for (let pass = 0; pass < PASSES; pass += 1) {
    let moved = false;
    for (let i = 0; i < pts.length; i += 1) {
      for (let j = i + 1; j < pts.length; j += 1) {
        const p = pts[i]; const q = pts[j];
        const need = p.item.size + q.item.size + GAP;
        let dx = q.x - p.x; let dy = q.y - p.y;
        let d = Math.hypot(dx, dy);
        if (d >= need) continue;
        if (d < 1e-6) { dx = Math.cos(i + j); dy = Math.sin(i + j); d = 1; } // exactly on top: pick a way out
        const push = (need - d) / 2 + 0.01;
        p.x -= (dx / d) * push; p.y -= (dy / d) * push;
        q.x += (dx / d) * push; q.y += (dy / d) * push;
        clamp(p); clamp(q);
        moved = true;
      }
    }
    if (!moved) break;
  }
  return pts.map(({ item, x, y }) => ({ ...item, angle: (Math.atan2(y, x) * 180) / Math.PI, x, y }));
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
