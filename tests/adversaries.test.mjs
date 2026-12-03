// Spec 018 (Adversaries), AC-3: the page logic.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  sortGroups, filterGroups, targetsStack, stackCves, splitOverview, monthBars, findGroup, TYPE_LABEL, risingLine, attributionLine, firstSeenLine, dailySlots, peakDay, dailySummary, rankLine, monthKeys,
} from "../site/adversaries-logic.js";

const G = (key, more = {}) => ({ key, name: key.toUpperCase(), type: "ransomware", claims: 10, last30: 5, prev30: 5,
  rising: false, firstSeen: "2026-10-01", months: {}, ...more });

const groups = [
  G("akira", { brief: "b", last30: 32, prev30: 21, rising: true, firstSeen: "2026-10-01",
    cves: [{ id: "CVE-2024-40766", vendor: "SonicWall", product: "SonicOS", ransomware: true },
      { id: "CVE-2024-40711", vendor: "Veeam", product: "Backup & Replication", ransomware: true }] }),
  G("n0n", { brief: "b", type: "extortion", last30: 168, prev30: 40, rising: true, firstSeen: "2026-10-03" }),
  G("qilin", { brief: "b", last30: 83, prev30: 114, firstSeen: "2026-10-01" }),
  G("zzz", { last30: 1, prev30: 0, firstSeen: "2026-11-30" }),
];

test("sort: most active, rising, newest, A–Z", () => {
  assert.deepEqual(sortGroups(groups, "active").map((g) => g.key), ["n0n", "qilin", "akira", "zzz"]);
  assert.deepEqual(sortGroups(groups, "rising").map((g) => g.key), ["n0n", "akira", "zzz", "qilin"]); // rising first, then by growth (Qilin is shrinking)
  assert.deepEqual(sortGroups(groups, "newest").map((g) => g.key), ["zzz", "n0n", "qilin", "akira"]); // A1: same day → busiest first
  assert.deepEqual(sortGroups(groups, "az").map((g) => g.key), ["akira", "n0n", "qilin", "zzz"]);
  assert.deepEqual(sortGroups(groups, "nonsense").map((g) => g.key), ["n0n", "qilin", "akira", "zzz"]); // falls back to active
  assert.equal(groups[0].key, "akira", "does not reorder the input");
});

test("filter: all, ransomware & extortion, targets your stack", () => {
  const vendors = { SonicWall: [] };
  assert.equal(filterGroups(groups, "all", vendors).length, 4);
  assert.equal(filterGroups(groups, "ransom", vendors).length, 4);
  assert.deepEqual(filterGroups(groups, "mine", vendors).map((g) => g.key), ["akira"]);
  assert.deepEqual(filterGroups(groups, "mine", {}).map((g) => g.key), []);
});

test("targets your stack: vendor with all products, or the exact product", () => {
  const akira = groups[0];
  assert.equal(targetsStack(akira, { SonicWall: [] }), true);
  assert.equal(targetsStack(akira, { Veeam: ["Backup & Replication"] }), true);
  assert.equal(targetsStack(akira, { Veeam: ["ONE"] }), false);
  assert.equal(targetsStack(akira, null), false);
  assert.equal(targetsStack(groups[2], { SonicWall: [] }), false); // no curated CVEs
  assert.deepEqual(stackCves(akira, { Veeam: [] }), new Set(["CVE-2024-40711"]));
});

test("overview: cards for gangs with a brief, the rest listed", () => {
  const { cards, others } = splitOverview(groups);
  assert.deepEqual(cards.map((g) => g.key), ["akira", "n0n", "qilin"]);
  assert.deepEqual(others.map((g) => g.key), ["zzz"]);
});

test("month bars: every month from the first, current month marked so far", () => {
  const bars = monthBars({ "2026-10": 24, "2026-12": 8 }, "2026-10-01", "2026-12-02");
  assert.deepEqual(bars.map((b) => [b.month, b.claims, b.partial]), [["2026-10", 24, false], ["2026-11", 0, false], ["2026-12", 8, true]]);
  assert.equal(bars[0].label, "Oct");
  assert.equal(bars[0].share, 1);
  assert.equal(bars[2].share, 8 / 24);
  assert.deepEqual(monthBars({}, null, null), []);
});

test("find a group by its key, forgiving case and punctuation", () => {
  const data = { groups };
  assert.equal(findGroup(data, "akira").key, "akira");
  assert.equal(findGroup(data, "AKIRA").key, "akira");
  assert.equal(findGroup(data, "n-0-n").key, "n0n");
  assert.equal(findGroup(data, "nope"), null);
  assert.equal(findGroup(data, ""), null);
  assert.equal(findGroup(null, "akira"), null);
});

test("labels", () => {
  assert.equal(TYPE_LABEL.ransomware, "Ransomware");
  assert.equal(TYPE_LABEL.extortion, "Extortion");
  assert.equal(risingLine({ last30: 32, prev30: 21 }), "32 claims in the last 30 days (21 the 30 days before)");
  assert.equal(risingLine({ last30: 1, prev30: 0 }), "1 claim in the last 30 days (0 the 30 days before)");
});

// Step 2 (AC-6): state-backed groups have no leak-site activity.
const vt = { key: "volttyphoon", name: "Volt Typhoon", type: "state", brief: "b", attribution: { to: "China", by: "US" },
  cves: [{ id: "CVE-2023-20269", vendor: "Cisco", product: "ASA", ransomware: true }], news: [] };
const apt = { key: "apt29", name: "APT29", type: "state", brief: "b", attribution: { to: "Russia (SVR)", by: "US" }, news: [] };
const mixed = [...groups, vt, apt];

test("step 2: State-backed filter, and gangs filter without them", () => {
  assert.deepEqual(filterGroups(mixed, "state", {}).map((g) => g.key), ["volttyphoon", "apt29"]);
  assert.equal(filterGroups(mixed, "ransom", {}).some((g) => g.type === "state"), false);
  assert.deepEqual(filterGroups(mixed, "mine", { Cisco: [] }).map((g) => g.key), ["volttyphoon"]);
  assert.equal(TYPE_LABEL.state, "State-backed");
});

test("step 2: state groups sort after the gangs, by name; A–Z mixes everyone", () => {
  for (const mode of ["active", "rising", "newest"]) {
    assert.deepEqual(sortGroups(mixed, mode).slice(-2).map((g) => g.key), ["apt29", "volttyphoon"], mode);
  }
  assert.deepEqual(sortGroups(mixed, "az").map((g) => g.key), ["akira", "apt29", "n0n", "qilin", "volttyphoon", "zzz"]);
  assert.deepEqual(splitOverview(mixed).cards.map((g) => g.key).slice(-2), ["volttyphoon", "apt29"]);
});

test("step 2: attribution line", () => {
  assert.equal(attributionLine(vt), "Attributed by US to China");
  assert.equal(attributionLine(groups[0]), "");
});

// Amendment A1: sorting that explains itself.
test("A1: Newest puts gangs present from day one after the rest, busiest first", () => {
  const list = [G("old1", { firstSeen: "2026-10-01", last30: 5 }), G("new1", { firstSeen: "2026-11-09" }),
    G("old2", { firstSeen: "2026-10-01", last30: 50 }), G("new2", { firstSeen: "2026-11-18" }), vt];
  assert.deepEqual(sortGroups(list, "newest", "2026-10-01").map((g) => g.key), ["new2", "new1", "old2", "old1", "volttyphoon"]);
});

test("A1: first-seen line", () => {
  assert.equal(firstSeenLine({ firstSeen: "2026-10-01" }, "2026-10-01"), "since-start");
  assert.equal(firstSeenLine({ firstSeen: "2026-11-09" }, "2026-10-01"), "dated");
  assert.equal(firstSeenLine({}, "2026-10-01"), null);
});

// Spec 020 (AC-2): daily activity and rank lines.
test("020: 60 day slots ending on the newest day, zeros filled in", () => {
  const slots = dailySlots({ "2026-12-02": 4, "2026-10-04": 5, "2026-11-01": 7 }, "2026-12-02");
  assert.equal(slots.length, 60);
  assert.deepEqual(slots.at(-1), { date: "2026-12-02", claims: 4 });
  assert.equal(slots[0].date, "2026-10-04");
  assert.equal(slots[0].claims, 5);
  assert.equal(slots.filter((s) => s.claims > 0).length, 3);
  assert.deepEqual(dailySlots({}, null), []);
});

test("020: peak day and summary", () => {
  const slots = dailySlots({ "2026-11-19": 41, "2026-11-20": 41, "2026-12-01": 3 }, "2026-12-02");
  assert.deepEqual(peakDay(slots), { date: "2026-11-19", claims: 41 }); // first of equal days
  assert.equal(peakDay(dailySlots({}, "2026-12-02")), null);
  assert.equal(dailySummary(slots, (d) => d), "Last 60 days: 85 claims on 3 days, most on 2026-11-19: 41.");
  assert.equal(dailySummary(dailySlots({}, "2026-12-02"), (d) => d), "Last 60 days: no claims.");
});

test("020: rank lines", () => {
  assert.equal(rankLine({ rank: 2, of: 61, share: 14.2 }), "#2 of 61");
  assert.equal(rankLine(undefined), "not active");
  assert.deepEqual(monthKeys("2026-12-02"), { now: "2026-12", before: "2026-11" });
  assert.deepEqual(monthKeys("2027-01-05"), { now: "2027-01", before: "2026-12" });
});
