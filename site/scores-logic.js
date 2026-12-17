// scores-logic.js: EPSS and CVSS in the browser (spec 026). Pure logic, no DOM, so Node can test it.
//   EPSS: the chance a flaw is exploited in the next 30 days (FIRST.org).
//   CVSS: how severe it is, 0–10 and a word (from the CVE's official record).
// scores.json is built at deploy (scripts/build_scores.py); it is still checked here before use.

const CVE = /^CVE-\d{4}-\d{4,}$/;
const SEVERITIES = new Set(["low", "medium", "high", "critical"]);
const VERSIONS = [["cvssV4_0", "4.0"], ["cvssV3_1", "3.1"], ["cvssV3_0", "3.0"]];
const SCORER = /^[A-Za-z0-9 ._()-]{1,40}$/;

// Spec 026 A1: one plain sentence each, shown by the (i) tips and on hover.
export const EPSS_HELP = "EPSS is the chance that attackers will exploit this flaw in the next 30 days, recalculated every day by FIRST.org from real attack data.";
export const CVSS_HELP = "CVSS is how much damage this flaw could do if exploited, from 0 (minor) to 10 (worst case), as rated by the vendor or CISA.";
export const SORT_HELP = `"Most likely exploited" sorts by EPSS. ${EPSS_HELP} ${CVSS_HELP}`;

export const EPSS_URL = (id) => `https://api.first.org/data/v1/epss?cve=${encodeURIComponent(id)}`;

const unit = (v) => (typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 1 ? v : null);

/** A checked copy of scores.json: a Map from CVE to {epss, pct, cvss, sev, v, by}, with .date (EPSS date). */
export function cleanScores(raw) {
  const out = new Map();
  out.date = typeof raw?.epssDate === "string" && /^\d{4}-\d{2}-\d{2}$/.test(raw.epssDate) ? raw.epssDate : null;
  const scores = raw && typeof raw === "object" && !Array.isArray(raw) ? raw.scores : null;
  if (!scores || typeof scores !== "object" || Array.isArray(scores)) return out;
  for (const [cve, s] of Object.entries(scores)) {
    if (!CVE.test(cve) || !s || typeof s !== "object") continue;
    const epss = unit(s.epss);
    const pct = epss === null ? null : unit(s.pct);
    const scored = typeof s.cvss === "number" && s.cvss >= 0 && s.cvss <= 10 && SEVERITIES.has(s.sev);
    out.set(cve, {
      epss: pct === null ? null : epss, pct,
      cvss: scored ? s.cvss : null, sev: scored ? s.sev : null,
      v: scored && typeof s.v === "string" && /^[234]\.[01]$/.test(s.v) ? s.v : null,
      by: scored && typeof s.by === "string" && SCORER.test(s.by) ? s.by : null,
    });
  }
  return out;
}

export function epssText(epss) {
  if (epss === null || epss === undefined) return null;
  return epss < 0.01 ? "EPSS <1%" : `EPSS ${Math.round(epss * 100)}%`;
}

/** Spec 026 A2: "likely exploited" starts here, the same line that turns the EPSS chip red. */
export const LIKELY_EPSS = 0.1;
export const LIKELY_HELP = `Shows only flaws with an EPSS of 10% or more, which puts them among the riskiest few percent of all CVEs. ${EPSS_HELP}`;

/** Colour band: 10% or more is already in the top few percent of all CVEs. */
export function epssBand(epss) {
  return epss >= LIKELY_EPSS ? "high" : epss >= 0.01 ? "mid" : "low";
}

/** Only entries whose EPSS is at least LIKELY_EPSS; those without a score are left out. */
export function likelyExploited(entries, scores) {
  return entries.filter((e) => (scores.get(e.cveID)?.epss ?? -1) >= LIKELY_EPSS);
}

export function percentileText(pct) {
  return `higher than ${Math.floor(pct * 100)}% of all CVEs`;
}

export function cvssText(s) {
  return s?.cvss === null || s?.cvss === undefined ? null : `${s.sev} ${s.cvss.toFixed(1)}`;
}

export function cvssBand(sev) {
  return sev === "critical" || sev === "high" ? "high" : sev === "medium" ? "mid" : "low";
}

/** "Most likely exploited": highest EPSS first; no score last; newest first on ties. A new array. */
export function sortByEpss(entries, scores) {
  const epss = (e) => scores.get(e.cveID)?.epss ?? -1;
  return [...entries].sort((a, b) => epss(b) - epss(a) || (b.dateAdded ?? "").localeCompare(a.dateAdded ?? ""));
}

/** FIRST's answer for one CVE (the lookup's button): { state: "scored", epss, pct } | { state: "none" } | { state: "invalid" }. */
export function parseEpssAnswer(json, id) {
  const rows = json && typeof json === "object" ? json.data : null;
  if (!Array.isArray(rows)) return { state: "invalid" };
  const row = rows.find((r) => r && r.cve === id);
  if (!row) return { state: "none" };
  const epss = unit(Number(row.epss));
  const pct = unit(Number(row.percentile));
  return epss === null || pct === null ? { state: "invalid" } : { state: "scored", epss, pct };
}

function metric(metrics) {
  if (!Array.isArray(metrics)) return null;
  for (const [key, v] of VERSIONS) {
    for (const m of metrics) {
      const block = m?.[key];
      const sev = typeof block?.baseSeverity === "string" ? block.baseSeverity.toLowerCase() : null;
      if (typeof block?.baseScore === "number" && block.baseScore >= 0 && block.baseScore <= 10 && SEVERITIES.has(sev)) {
        return { cvss: Math.round(block.baseScore * 10) / 10, sev, v };
      }
    }
  }
  return null;
}

const scorer = (c) => (typeof c?.providerMetadata?.shortName === "string" && SCORER.test(c.providerMetadata.shortName) ? c.providerMetadata.shortName : null);

/** CVSS from an official CVE record, chosen the same way as at deploy. Null if none. */
export function cvssFromRecord(rec, id) {
  const meta = rec?.cveMetadata;
  if (!meta || meta.cveId !== id || meta.state !== "PUBLISHED") return null;
  const cna = rec.containers?.cna;
  const own = metric(cna?.metrics);
  if (own) return { ...own, by: scorer(cna) };
  for (const adp of Array.isArray(rec.containers?.adp) ? rec.containers.adp : []) {
    const found = metric(adp?.metrics);
    if (found) return { ...found, by: scorer(adp) };
  }
  return null;
}

/** Spec 026 A3: why a score is missing, when the lookup knows. kind "epss" or "cvss";
 *  published (ISO date or timestamp) and assigner (the record's short name) come from the fetched record. */
export function notScoredText(kind, { published = null, assigner = null, today = new Date().toISOString().slice(0, 10) } = {}) {
  if (kind === "epss" && typeof published === "string" && /^\d{4}-\d{2}-\d{2}/.test(published)) {
    const days = (Date.parse(`${today}T00:00:00Z`) - Date.parse(`${published.slice(0, 10)}T00:00:00Z`)) / 86400000;
    if (days >= 0 && days <= 7) return "Not scored yet: FIRST scores new CVEs within a day or two";
  }
  if (kind === "cvss" && typeof assigner === "string" && assigner.trim() && assigner.trim().length <= 40) {
    return `Not scored: the publisher (${assigner.trim()}) gave no CVSS score`;
  }
  return "Not scored";
}
