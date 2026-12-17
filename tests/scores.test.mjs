// Spec 026 AC-2: risk scores in the browser. Run: node --test tests/scores.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { cleanScores, epssText, epssBand, percentileText, cvssText, cvssBand, sortByEpss, parseEpssAnswer, cvssFromRecord, EPSS_URL } from "../site/scores-logic.js";

test("cleanScores keeps good values and drops odd ones", () => {
  const s = cleanScores({ epssDate: "2026-12-11", scores: {
    "CVE-2026-1001": { epss: 0.9432, pct: 0.9987, cvss: 9.8, sev: "critical", v: "3.1", by: "microsoft" },
    "CVE-2026-1002": { epss: 2, pct: 0.5, cvss: 11, sev: "huge" },
    "CVE-2026-1003": { cvss: null },
    "nope": { epss: 0.1, pct: 0.1 },
  } });
  assert.deepEqual(s.get("CVE-2026-1001"), { epss: 0.9432, pct: 0.9987, cvss: 9.8, sev: "critical", v: "3.1", by: "microsoft" });
  assert.deepEqual(s.get("CVE-2026-1002"), { epss: null, pct: null, cvss: null, sev: null, v: null, by: null });
  assert.equal(s.has("nope"), false);
  assert.equal(s.date, "2026-12-11");
  for (const bad of [null, "x", [], { scores: "x" }]) assert.equal(cleanScores(bad).size, 0);
});

test("EPSS words and colour bands", () => {
  assert.equal(epssText(0.9432), "EPSS 94%");
  assert.equal(epssText(0.034), "EPSS 3%");
  assert.equal(epssText(0.0043), "EPSS <1%");
  assert.equal(epssText(null), null);
  assert.equal(epssBand(0.1), "high");
  assert.equal(epssBand(0.0999), "mid");
  assert.equal(epssBand(0.01), "mid");
  assert.equal(epssBand(0.0099), "low");
  assert.equal(percentileText(0.9987), "higher than 99% of all CVEs");
  assert.equal(percentileText(0.5), "higher than 50% of all CVEs");
});

test("CVSS words and colour bands", () => {
  assert.equal(cvssText({ cvss: 9.8, sev: "critical" }), "critical 9.8");
  assert.equal(cvssText({ cvss: 5, sev: "medium" }), "medium 5.0");
  assert.equal(cvssText({ cvss: null }), null);
  assert.equal(cvssBand("critical"), "high");
  assert.equal(cvssBand("high"), "high");
  assert.equal(cvssBand("medium"), "mid");
  assert.equal(cvssBand("low"), "low");
});

test("Most likely exploited: highest EPSS first, no score last, newest first on ties", () => {
  const scores = cleanScores({ scores: { "CVE-2026-1001": { epss: 0.2, pct: 0.9 }, "CVE-2026-1002": { epss: 0.9, pct: 0.99 } } });
  const entries = [
    { cveID: "CVE-2026-1003", dateAdded: "2026-12-10" },
    { cveID: "CVE-2026-1001", dateAdded: "2026-12-01" },
    { cveID: "CVE-2026-1004", dateAdded: "2026-12-11" },
    { cveID: "CVE-2026-1002", dateAdded: "2026-11-01" },
  ];
  assert.deepEqual(sortByEpss(entries, scores).map((e) => e.cveID), ["CVE-2026-1002", "CVE-2026-1001", "CVE-2026-1004", "CVE-2026-1003"]);
  assert.equal(entries[0].cveID, "CVE-2026-1003", "the input isn't changed");
});

test("the lookup reads FIRST's answer: scored, not scored, or odd", () => {
  assert.equal(EPSS_URL("CVE-2026-1001"), "https://api.first.org/data/v1/epss?cve=CVE-2026-1001");
  assert.deepEqual(parseEpssAnswer({ data: [{ cve: "CVE-2026-1001", epss: "0.943", percentile: "0.998" }] }, "CVE-2026-1001"),
    { state: "scored", epss: 0.943, pct: 0.998 });
  assert.deepEqual(parseEpssAnswer({ data: [] }, "CVE-2026-1001"), { state: "none" });
  for (const bad of [null, { data: "x" }, { data: [{ cve: "CVE-2026-9999", epss: "0.1", percentile: "0.1" }] },
    { data: [{ cve: "CVE-2026-1001", epss: "7", percentile: "0.1" }] }]) {
    assert.deepEqual(parseEpssAnswer(bad, "CVE-2026-1001"), bad?.data?.[0]?.cve === "CVE-2026-9999" ? { state: "none" } : { state: "invalid" });
  }
});

test("CVSS from a CVE record, as at deploy: vendor's newest version, else CISA's", () => {
  const rec = (cna, adp = []) => ({ cveMetadata: { cveId: "CVE-2026-1001", state: "PUBLISHED" },
    containers: { cna: { providerMetadata: { shortName: "microsoft" }, metrics: cna }, adp: [{ providerMetadata: { shortName: "CISA-ADP" }, metrics: adp }] } });
  assert.deepEqual(cvssFromRecord(rec([{ cvssV3_1: { baseScore: 9.8, baseSeverity: "CRITICAL" } }, { cvssV4_0: { baseScore: 9.3, baseSeverity: "CRITICAL" } }]), "CVE-2026-1001"),
    { cvss: 9.3, sev: "critical", v: "4.0", by: "microsoft" });
  assert.deepEqual(cvssFromRecord(rec([], [{ cvssV3_1: { baseScore: 7.5, baseSeverity: "HIGH" } }]), "CVE-2026-1001"),
    { cvss: 7.5, sev: "high", v: "3.1", by: "CISA-ADP" });
  assert.equal(cvssFromRecord(rec([{ cvssV3_1: { baseScore: 12, baseSeverity: "CRITICAL" } }]), "CVE-2026-1001"), null);
  assert.equal(cvssFromRecord(rec([{ cvssV3_1: { baseScore: 9.8, baseSeverity: "CRITICAL" } }]), "CVE-2026-9999"), null);
});

// Spec 026 A1: one plain sentence each, for managers who don't know the acronyms.
import { EPSS_HELP, CVSS_HELP, SORT_HELP } from "../site/scores-logic.js";
test("help sentences: one sentence each, in plain words", () => {
  assert.equal(EPSS_HELP, "EPSS is the chance that attackers will exploit this flaw in the next 30 days, recalculated every day by FIRST.org from real attack data.");
  assert.equal(CVSS_HELP, "CVSS is how much damage this flaw could do if exploited, from 0 (minor) to 10 (worst case), as rated by the vendor or CISA.");
  for (const s of [EPSS_HELP, CVSS_HELP]) assert.equal(s.split(". ").length, 1, "one sentence");
  assert.match(SORT_HELP, /^"Most likely exploited" sorts by EPSS\./);
});

// Spec 026 A2: "Likely exploited (EPSS 10%+)": the same 10% line that turns the chip red; unscored CVEs left out.
import { likelyExploited, LIKELY_EPSS } from "../site/scores-logic.js";
test("likely exploited: EPSS 10% or more only, unscored left out", () => {
  const scores = cleanScores({ scores: { "CVE-2026-1001": { epss: 0.1, pct: 0.9 }, "CVE-2026-1002": { epss: 0.0999, pct: 0.8 }, "CVE-2026-1003": { cvss: 9.8, sev: "critical", v: "3.1" } } });
  const entries = ["CVE-2026-1001", "CVE-2026-1002", "CVE-2026-1003", "CVE-2026-1004"].map((cveID) => ({ cveID }));
  assert.equal(LIKELY_EPSS, 0.1);
  assert.deepEqual(likelyExploited(entries, scores).map((e) => e.cveID), ["CVE-2026-1001"]);
  assert.equal(epssBand(LIKELY_EPSS), "high", "same line as the red chip");
});

// ---------- Spec 026 A3: "Not scored" says why ----------
import { notScoredText } from "../site/scores-logic.js";

test("026 A3: why a score is missing", () => {
  const today = "2026-12-17";
  assert.equal(notScoredText("epss", { published: "2026-12-16", today }), "Not scored yet: FIRST scores new CVEs within a day or two");
  assert.equal(notScoredText("epss", { published: "2026-12-10", today }), "Not scored yet: FIRST scores new CVEs within a day or two"); // 7 days
  assert.equal(notScoredText("epss", { published: "2026-12-09", today }), "Not scored");
  assert.equal(notScoredText("epss", { published: "2026-12-16T15:12:16.406Z", today }), "Not scored yet: FIRST scores new CVEs within a day or two");
  assert.equal(notScoredText("epss", {}), "Not scored");
  assert.equal(notScoredText("cvss", { assigner: "Linux" }), "Not scored: the publisher (Linux) gave no CVSS score");
  assert.equal(notScoredText("cvss", { assigner: "  " }), "Not scored");
  assert.equal(notScoredText("cvss", {}), "Not scored");
  assert.equal(notScoredText("cvss", { assigner: "x".repeat(80) }), "Not scored"); // not a short name
});
