// Housekeeping H8: archives grouped by month (Breach Wire and the Sitrep).
import { test } from "node:test";
import assert from "node:assert/strict";
import { groupArchive, monthLabel } from "../site/archive-logic.js";

const days = (from, to) => { // newest first, like the index files
  const out = [];
  for (let d = new Date(`${to}T00:00:00Z`); d >= new Date(`${from}T00:00:00Z`); d.setUTCDate(d.getUTCDate() - 1)) {
    out.push({ date: d.toISOString().slice(0, 10) });
  }
  return out;
};

test("the 7 newest stay flat; older issues go into months, newest first", () => {
  const issues = days("2026-10-01", "2026-12-07"); // 68 days
  const g = groupArchive(issues);
  assert.deepEqual(g.recent.map((i) => i.date), days("2026-12-01", "2026-12-07").map((i) => i.date));
  assert.equal(g.years.length, 1);
  assert.equal(g.years[0].grouped, false); // only the newest issue's year: no year level
  assert.deepEqual(g.years[0].months.map((m) => [m.month, m.issues.length]), [["2026-11", 30], ["2026-10", 31]]);
  const total = g.recent.length + g.years.flatMap((y) => y.months).reduce((n, m) => n + m.issues.length, 0);
  assert.equal(total, issues.length);
});

test("the rest of the newest month is its own group", () => {
  const g = groupArchive(days("2026-11-25", "2026-12-12"));
  assert.equal(g.recent.at(-1).date, "2026-12-06");
  assert.deepEqual(g.years[0].months.map((m) => [m.month, m.issues.length]), [["2026-12", 5], ["2026-11", 6]]);
});

test("earlier years get a year level; the current year doesn't", () => {
  const g = groupArchive(days("2026-11-20", "2027-01-20"));
  assert.deepEqual(g.years.map((y) => [y.year, y.grouped]), [["2027", false], ["2026", true]]);
  assert.deepEqual(g.years[1].months.map((m) => m.month), ["2026-12", "2026-11"]);
});

test("the open issue opens its month and year", () => {
  const g = groupArchive(days("2026-10-01", "2026-12-07"), { selected: "2026-10-15" });
  assert.deepEqual(g.years[0].months.map((m) => m.open), [false, true]);
  assert.equal(g.years[0].open, true);
  assert.equal(groupArchive(days("2026-10-01", "2026-12-07"), { selected: "2026-12-07" }).years[0].months.some((m) => m.open), false);
});

test("few issues: no groups; none: nothing", () => {
  assert.deepEqual(groupArchive(days("2026-12-01", "2026-12-05")).years, []);
  assert.deepEqual(groupArchive([]), { recent: [], years: [] });
  assert.equal(groupArchive(days("2026-10-01", "2026-12-07"), { flat: 3 }).recent.length, 3);
});

test("month labels in the site's language", () => {
  assert.equal(monthLabel("2026-11"), "November 2026");
  assert.equal(monthLabel("2027-01"), "January 2027");
});
