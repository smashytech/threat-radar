// Tests for site/sitrep-logic.js, the Sitrep page's pure logic.
// Run from the repo root:  node --test tests/sitrep.test.mjs

import { test } from "node:test";
import assert from "node:assert/strict";
import { pickIssueDate, kevSet, ransomSet, markCves, newsIndex, isActionNeeded, teaserLabel, CVE_ID_RE } from "../site/sitrep-logic.js";

const issues = [{ date: "2026-11-06" }, { date: "2026-11-05" }, { date: "2026-11-04" }];

test("no ?d= shows the latest issue", () => {
  assert.deepEqual(pickIssueDate("", issues), { date: "2026-11-06", status: "latest" });
});

test("a listed date opens that issue (AC-3)", () => {
  assert.deepEqual(pickIssueDate("?d=2026-11-04", issues), { date: "2026-11-04", status: "requested" });
});

test("unknown or malformed dates fall back to the latest, flagged (AC-3)", () => {
  for (const bad of ["2026-11-01", "2026-13-99", "../data/kev", "2026-11-06.json", "2026-11-06/../x", "%2e%2e%2f", "<script>"]) {
    const result = pickIssueDate(`?d=${encodeURIComponent(bad)}`, issues);
    assert.equal(result.status, "unknown", bad);
    assert.equal(result.date, "2026-11-06", bad);
    assert.equal(result.requested, bad);
  }
});

test("no issues at all", () => {
  assert.deepEqual(pickIssueDate("?d=2026-11-06", []), { date: null, status: "none" });
  assert.deepEqual(pickIssueDate("", undefined), { date: null, status: "none" });
});

test("CVE ↔ KEV matching marks only KEV-listed CVEs (AC-5)", () => {
  const kev = kevSet([{ cveID: "CVE-2026-7273" }, { cveID: "CVE-2024-27834" }]);
  assert.deepEqual(markCves(["CVE-2026-7273", "CVE-2026-107441"], kev), [
    { cve: "CVE-2026-7273", inKev: true, ransom: false },
    { cve: "CVE-2026-107441", inKev: false, ransom: false },
  ]);
  assert.deepEqual(markCves([], kev), []);
  assert.deepEqual(markCves(undefined, kev), []);
  assert.deepEqual(markCves(["CVE-2024-27834"], null), [{ cve: "CVE-2024-27834", inKev: false, ransom: false }]); // KEV not loaded yet
});

test("action-needed detection matches the Python gatekeeper", () => {
  assert.equal(isActionNeeded("Nothing requiring action."), false);
  assert.equal(isActionNeeded("  nothing requiring action today"), false);
  assert.equal(isActionNeeded("Patch Zyxel GS1900 switches now."), true);
});

test("teaser says Today's for today's issue, Latest otherwise", () => {
  assert.equal(teaserLabel("2026-11-06", "2026-11-06"), "Today's Sitrep");
  assert.equal(teaserLabel("2026-11-05", "2026-11-06"), "Latest Sitrep");
});

test("CVE id pattern used for /#CVE-… deep links", () => {
  assert.ok(CVE_ID_RE.test("CVE-2021-44228"));
  assert.ok(CVE_ID_RE.test("CVE-2026-111497"));
  assert.ok(!CVE_ID_RE.test("CVE-2021-44228x"));
  assert.ok(!CVE_ID_RE.test("javascript:alert(1)"));
});

test("spec 017: a KEV chip knows when the flaw is used in ransomware campaigns", () => {
  const data = [
    { cveID: "CVE-2026-7273", knownRansomwareCampaignUse: "Known" },
    { cveID: "CVE-2026-1111", knownRansomwareCampaignUse: "Unknown" },
  ];
  const ransom = ransomSet(data);
  assert.deepEqual([...ransom], ["CVE-2026-7273"]);
  assert.deepEqual(markCves(["CVE-2026-7273", "CVE-2026-1111", "CVE-2026-9999"], kevSet(data), ransom), [
    { cve: "CVE-2026-7273", inKev: true, ransom: true },
    { cve: "CVE-2026-1111", inKev: true, ransom: false },
    { cve: "CVE-2026-9999", inKev: false, ransom: false },
  ]);
  assert.equal(ransomSet(null).size, 0);
});

test("spec 017: the news index takes valid CVEs and dates only, newest first", () => {
  const index = newsIndex({
    "CVE-2026-1111": ["2026-11-24", "2026-12-02"],
    "CVE-2026-2222": ["not a date", "2026-11-30"],
    "not-a-cve": ["2026-11-30"],
    "CVE-2026-3333": "2026-11-30",
  });
  assert.deepEqual(index.get("CVE-2026-1111"), ["2026-12-02", "2026-11-24"]);
  assert.deepEqual(index.get("CVE-2026-2222"), ["2026-11-30"]);
  assert.equal(index.has("not-a-cve"), false);
  assert.equal(index.has("CVE-2026-3333"), false);
  assert.equal(newsIndex(null).size, 0);
  assert.equal(newsIndex([1, 2]).size, 0);
});

// ---------- Spec 027: the Sitrep as a front page ----------
import { isoWeek, weekTabs, adjacentWeeks, splitActions, cleanTitle, topCvss } from "../site/sitrep-logic.js";

test("027: ISO week numbers, including across a year end", () => {
  assert.equal(isoWeek("2026-12-14"), 51);
  assert.equal(isoWeek("2026-12-11"), 50);
  assert.equal(isoWeek("2027-01-01"), 53); // Friday 1 Jan 2027 is in 2026's week 53
  assert.equal(isoWeek("2027-01-04"), 1);
});

test("027: five tabs Mon–Fri for a Monday, a Wednesday and a Friday", () => {
  for (const d of ["2026-12-07", "2026-12-09", "2026-12-11"]) {
    const tabs = weekTabs(d, ["2026-12-07", "2026-12-09", "2026-12-11"]);
    assert.deepEqual(tabs.map((t) => t.date), ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]);
    assert.deepEqual(tabs.map((t) => t.day), ["Mon", "Tue", "Wed", "Thu", "Fri"]);
    assert.deepEqual(tabs.map((t) => t.num), [7, 8, 9, 10, 11]);
    assert.deepEqual(tabs.map((t) => t.has), [true, false, true, false, true]);
    assert.deepEqual(tabs.filter((t) => t.current).map((t) => t.date), [d]);
  }
});

test("027: a week spanning a year end, and a weekend issue gets its own tab", () => {
  const tabs = weekTabs("2026-12-31", ["2026-12-31", "2027-01-01"]);
  assert.deepEqual(tabs.map((t) => t.date), ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01"]);
  const weekend = weekTabs("2026-12-13", ["2026-12-13"]);
  assert.equal(weekend.length, 6);
  assert.deepEqual(weekend.at(-1), { date: "2026-12-13", day: "Sun", num: 13, has: true, current: true });
});

test("027: previous and next week point at the nearest issue outside the week", () => {
  const dates = ["2026-12-14", "2026-12-11", "2026-12-07", "2026-11-27"];
  assert.deepEqual(adjacentWeeks("2026-12-09", dates), { prev: "2026-11-27", next: "2026-12-14" });
  assert.deepEqual(adjacentWeeks("2026-12-14", dates), { prev: "2026-12-11", next: null });
  assert.deepEqual(adjacentWeeks("2026-11-27", dates), { prev: null, next: "2026-12-07" });
  assert.deepEqual(adjacentWeeks("2026-12-14", []), { prev: null, next: null });
});

test("027: '(1) … (2) …' action text becomes a list; other text stays whole", () => {
  assert.deepEqual(splitActions("(1) Patch IIS now. (2) Upgrade Vite (CVE-2026-140097). (3) Rotate keys."),
    ["Patch IIS now.", "Upgrade Vite (CVE-2026-140097).", "Rotate keys."]);
  assert.deepEqual(splitActions("  (1) One thing.  (2) Another thing (see 3) here."), ["One thing.", "Another thing (see 3) here."]);
  assert.deepEqual(splitActions("Patch Exchange today."), ["Patch Exchange today."]);
  assert.deepEqual(splitActions("(1) Only one item."), ["(1) Only one item."]);
  assert.deepEqual(splitActions("Do this (1) and that (2)."), ["Do this (1) and that (2)."]);
  assert.deepEqual(splitActions(""), []);
  assert.deepEqual(splitActions(undefined), []);
});

test("027: the 'Not yet exploited' marker becomes a chip, any case and spacing", () => {
  for (const t of ["Not yet exploited: Citrix flaws", "not YET exploited :Citrix flaws", "  Not  yet exploited:  Citrix flaws"]) {
    assert.deepEqual(cleanTitle(t), { title: "Citrix flaws", notYetExploited: true, nordic: null });
  }
  assert.deepEqual(cleanTitle("Exchange flaw not yet exploited: says Microsoft"),
    { title: "Exchange flaw not yet exploited: says Microsoft", notYetExploited: false, nordic: null });
});

test("027: only the five Nordic flags at the start become a country chip", () => {
  assert.deepEqual(cleanTitle("🇸🇪 Atlas Copco hit by incident"), { title: "Atlas Copco hit by incident", notYetExploited: false, nordic: { flag: "🇸🇪", name: "Sweden" } });
  assert.equal(cleanTitle("🇳🇴 X").nordic.name, "Norway");
  assert.equal(cleanTitle("🇩🇰 X").nordic.name, "Denmark");
  assert.equal(cleanTitle("🇫🇮 X").nordic.name, "Finland");
  assert.equal(cleanTitle("🇮🇸 X").nordic.name, "Iceland");
  assert.deepEqual(cleanTitle("🇺🇸 US agency breached"), { title: "🇺🇸 US agency breached", notYetExploited: false, nordic: null });
  assert.equal(cleanTitle("Breach at 🇸🇪 firm").nordic, null);
  const both = cleanTitle("🇸🇪 Not yet exploited: Swedish-made router flaw");
  assert.deepEqual(both, { title: "Swedish-made router flaw", notYetExploited: true, nordic: { flag: "🇸🇪", name: "Sweden" } });
  assert.equal(cleanTitle("🇸🇪").title, "🇸🇪"); // never leave an empty title
});

test("027: the highest CVSS among an item's CVEs", () => {
  const scores = new Map([
    ["CVE-2026-1", { epss: 0.1, pct: 0.9, cvss: 7.5, sev: "high" }],
    ["CVE-2026-2", { epss: null, pct: null, cvss: 9.8, sev: "critical" }],
    ["CVE-2026-3", { epss: 0.5, pct: 0.99, cvss: null, sev: null }],
  ]);
  assert.equal(topCvss(["CVE-2026-1", "CVE-2026-2", "CVE-2026-9"], scores).cvss, 9.8);
  assert.equal(topCvss(["CVE-2026-3"], scores), null);
  assert.equal(topCvss([], scores), null);
  assert.equal(topCvss(["CVE-2026-1"], null), null);
});
