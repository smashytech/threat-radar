// Spec 023: the watch list's browser logic. Run: node --test tests/watch.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { cleanWatch, matchesStack, todayPicks, lookupNote, headStart, TODAY_COUNT } from "../site/watch-logic.js";

const entry = (cve, since, vendor = "Microsoft", extra = {}) => ({
  cve, since, latest: since, title: `Flaw ${cve}`, source: "watchTowr", url: "https://example.com/a", vendor, product: "IIS", ...extra,
});

test("cleanWatch keeps good entries and drops anything odd", () => {
  const raw = {
    entries: [entry("CVE-2026-1111", "2026-12-10"), entry("not a cve", "2026-12-10"), entry("CVE-2026-2222", "yesterday"),
      entry("CVE-2026-3333", "2026-12-09", null), { cve: "CVE-2026-4444" }, entry("CVE-2026-5555", "2026-12-08", "x".repeat(200)),
      entry("CVE-2026-6666", "2026-12-08", "Acme", { url: "javascript:alert(1)" })],
    graduated: { "CVE-2026-7777": { since: "2026-12-01", kevAdded: "2026-12-04", days: 3 }, "bad": { days: 1 },
      "CVE-2026-8888": { since: "2026-12-01", kevAdded: "2026-12-04", days: -1 } },
  };
  const w = cleanWatch(raw);
  assert.deepEqual(w.entries.map((e) => e.cve), ["CVE-2026-1111", "CVE-2026-3333", "CVE-2026-6666", "CVE-2026-5555"]);
  assert.equal(w.entries[1].vendor, null);
  assert.equal(w.entries[2].url, null, "an unsafe link is dropped, not the entry");
  assert.equal(w.entries[3].vendor, null, "an over-long vendor is dropped, not the entry");
  assert.deepEqual(Object.keys(w.graduated), ["CVE-2026-7777"]);
  for (const bad of [null, "x", [], { entries: "x" }]) assert.deepEqual(cleanWatch(bad), { entries: [], graduated: {} });
});

test("cleanWatch sorts newest first", () => {
  const w = cleanWatch({ entries: [entry("CVE-2026-1111", "2026-12-08"), entry("CVE-2026-2222", "2026-12-10")], graduated: {} });
  assert.deepEqual(w.entries.map((e) => e.cve), ["CVE-2026-2222", "CVE-2026-1111"]);
});

test("stack match is by vendor, ignoring case, whatever products are ticked", () => {
  assert.equal(matchesStack(entry("CVE-2026-1111", "2026-12-10"), { Microsoft: [] }), true);
  assert.equal(matchesStack(entry("CVE-2026-1111", "2026-12-10"), { microsoft: ["Exchange Server"] }), true);
  assert.equal(matchesStack(entry("CVE-2026-1111", "2026-12-10"), { Cisco: [] }), false);
  assert.equal(matchesStack(entry("CVE-2026-1111", "2026-12-10", null), { Microsoft: [] }), false);
  assert.equal(matchesStack(entry("CVE-2026-1111", "2026-12-10"), null), false);
});

test("the Today box shows the newest few", () => {
  const list = Array.from({ length: 8 }, (_, n) => entry(`CVE-2026-${1000 + n}`, `2026-12-${String(10 + n).padStart(2, "0")}`));
  const w = cleanWatch({ entries: list, graduated: {} });
  const picks = todayPicks(w);
  assert.equal(TODAY_COUNT, 5);
  assert.deepEqual(picks.map((e) => e.cve), ["CVE-2026-1007", "CVE-2026-1006", "CVE-2026-1005", "CVE-2026-1004", "CVE-2026-1003"]);
  assert.deepEqual(todayPicks(cleanWatch({ entries: [], graduated: {} })), []);
});

test("lookup note: on the list, since listed by CISA, or nothing", () => {
  const w = cleanWatch({ entries: [entry("CVE-2026-1111", "2026-12-10")],
    graduated: { "CVE-2026-2222": { since: "2026-12-01", kevAdded: "2026-12-04", days: 3 } } });
  assert.equal(lookupNote("CVE-2026-1111", w).state, "watch");
  assert.equal(lookupNote("CVE-2026-1111", w).entry.cve, "CVE-2026-1111");
  assert.deepEqual(lookupNote("CVE-2026-2222", w), { state: "graduated", since: "2026-12-01", kevAdded: "2026-12-04", days: 3 });
  assert.equal(lookupNote("CVE-2026-9999", w), null);
  assert.equal(lookupNote("CVE-2026-1111", null), null);
});

test("head start wording", () => {
  assert.equal(headStart(3), "3 days before CISA listed it");
  assert.equal(headStart(1), "1 day before CISA listed it");
  assert.equal(headStart(0), "the same day CISA listed it");
});
