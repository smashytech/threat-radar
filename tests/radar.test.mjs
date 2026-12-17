// Spec 025 AC-1: the radar's pure logic. Run: node --test tests/radar.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { radarItems, layout, ageText, todayRadius, MAX_PER_SECTOR, SCOPE } from "../site/radar-logic.js";

const TODAY = "2026-12-10";
const kev = (cve, dateAdded, vendor = "Microsoft", product = "Exchange Server") => ({ cveID: cve, dateAdded, vendorProject: vendor, product });
const watch = (cve, since, vendor = null) => ({ cve, since, title: `Flaw ${cve}`, vendor, product: null });

test("age words", () => {
  assert.equal(ageText(0), "today");
  assert.equal(ageText(1), "yesterday");
  assert.equal(ageText(3), "3 days ago");
});

test("exploited: CISA's additions of the last 7 days, newest first, with a name and a link", () => {
  const items = radarItems({
    kev: [kev("CVE-2026-1001", "2026-12-10"), kev("CVE-2026-1002", "2026-12-07"), kev("CVE-2026-1003", "2026-12-04"), kev("CVE-2026-1004", "2026-12-03"), kev("CVE-2026-1005", "2026-12-11")],
    today: TODAY,
  });
  assert.deepEqual(items.map((i) => [i.id, i.age]), [["CVE-2026-1001", 0], ["CVE-2026-1002", 3], ["CVE-2026-1003", 6]], "this week only (as Today counts it); 7 days old and future dates left out");
  const b = items[1];
  assert.equal(b.kind, "kev");
  assert.equal(b.href, "exploited/#CVE-2026-1002");
  assert.equal(b.label, "CVE-2026-1002, Microsoft Exchange Server, exploited, added 3 days ago");
});

test("not yet exploited: watch-list entries of the last 7 days", () => {
  const items = radarItems({ watch: { entries: [watch("CVE-2026-1009", "2026-12-09", "Ivanti"), watch("CVE-2026-1008", "2026-11-01")] }, today: TODAY });
  assert.deepEqual(items.map((i) => i.id), ["CVE-2026-1009"]);
  assert.equal(items[0].href, "watch/#CVE-2026-1009");
  assert.equal(items[0].label, "CVE-2026-1009, Ivanti, not yet exploited, flagged yesterday");
});

test("gangs: the 6 most active in the newest Breach Wire, bigger dots for more claims", () => {
  const groups = [["N0n", 41], ["Bavacai", 22], ["Booba Project", 11], ["SafePay", 9], ["Qilin", 6], ["2027 Dataleaks", 4], ["Tiny", 1]]
    .map(([name, hits]) => ({ name, hits }));
  const items = radarItems({ breach: { date: "2026-12-10", groups }, today: TODAY });
  assert.deepEqual(items.map((i) => i.name), ["N0n", "Bavacai", "Booba Project", "SafePay", "Qilin", "2027 Dataleaks"]);
  assert.equal(items[0].href, "adversaries/group/?g=n0n");
  assert.equal(items[2].href, "adversaries/group/?g=boobaproject");
  assert.equal(items[0].label, "N0n, 41 claims in the latest Breach Wire");
  assert.ok(items[0].size > items[5].size);
});

test("at most 20 per sector, newest first", () => {
  const many = Array.from({ length: 30 }, (_, n) => kev(`CVE-2026-${1000 + n}`, n < 10 ? "2026-12-10" : "2026-12-05"));
  const items = radarItems({ kev: many, today: TODAY });
  assert.equal(MAX_PER_SECTOR, 20);
  assert.equal(items.length, 20);
  assert.equal(items.filter((i) => i.age === 0).length, 10);
});

test("odd data is ignored, nothing at all gives no blips", () => {
  assert.deepEqual(radarItems({ today: TODAY }), []);
  assert.deepEqual(radarItems({ kev: [null, { cveID: "x" }, kev("bad", "2026-12-10")], watch: "x", breach: { groups: [{ name: 5 }] }, today: TODAY }), []);
});

test("025 A3: distance is age, with room for the recent days", () => {
  assert.ok(todayRadius(0) < todayRadius(1) && todayRadius(1) < todayRadius(3) && todayRadius(3) < todayRadius(7));
  assert.ok(todayRadius(1) - todayRadius(0) > todayRadius(7) - todayRadius(6), "a day near the centre gets more room than one at the edge");
  assert.ok(todayRadius(7) < SCOPE && todayRadius(99) === todayRadius(7));
});

test("025 A3: a heavy day (19 of one day + 1 older: the cap of 20) spreads around the whole circle, no overlaps, inside the scope, newer closer", () => {
  const items = radarItems({
    kev: [...Array.from({ length: 19 }, (_, n) => kev(`CVE-2026-${2000 + n * 37}`, "2026-12-09")), kev("CVE-2026-1002", "2026-12-04")], // 20: the cap
    watch: { entries: ["2026-12-10", "2026-12-08", "2026-12-07", "2026-12-05"].map((d, n) => watch(`CVE-2026-90${n}`, d)) },
    breach: { date: "2026-12-09", groups: ["N0n", "Qilin", "Akira", "SafePay", "Play", "Lynx"].map((name, n) => ({ name, hits: 40 - n * 6 })) },
    today: TODAY,
  });
  const placed = layout(items);
  assert.equal(placed.length, items.length);
  for (let a = 0; a < placed.length; a++) {
    const p = placed[a];
    assert.ok(Math.hypot(p.x, p.y) + p.size <= SCOPE, `${p.id} inside the scope`);
    for (let b = a + 1; b < placed.length; b++) {
      const q = placed[b];
      assert.ok(Math.hypot(p.x - q.x, p.y - q.y) >= p.size + q.size, `${p.id} and ${q.id} overlap`);
    }
  }
  // the 20 of one day use the whole circle, not one third of it
  const quadrants = new Set(placed.filter((p) => p.kind === "kev" && p.age === 1).map((p) => `${p.x > 0}${p.y > 0}`));
  assert.equal(quadrants.size, 4);
  const dist = (p) => Math.hypot(p.x, p.y);
  const yesterday = placed.filter((p) => p.kind === "kev" && p.age === 1);
  const old = placed.find((p) => p.id === "CVE-2026-1002");
  assert.ok(yesterday.every((p) => dist(p) < dist(old)), "yesterday's are all closer than the 6-day-old one");
  assert.deepEqual(layout(items), placed, "same input, same picture");
});

test("025 A3: a blip keeps its spot when nothing crowds it", () => {
  const one = layout(radarItems({ kev: [kev("CVE-2026-1001", "2026-12-10")], today: TODAY }))[0];
  const again = layout(radarItems({ kev: [kev("CVE-2026-1001", "2026-12-10"), kev("CVE-2026-1002", "2026-12-04")], today: TODAY }))
    .find((p) => p.id === "CVE-2026-1001");
  assert.ok(Math.hypot(one.x - again.x, one.y - again.y) < 0.01);
});

// ---------- Spec 025 A2: the Exploited page's radar (exploited only, last 30 days) ----------
import { exploitedItems, layoutRound, angleFor, EXPLOITED_DAYS } from "../site/radar-logic.js";

const full = (cve, dateAdded, extra = {}) => ({ cveID: cve, dateAdded, vendorProject: "Microsoft", product: "Exchange Server", knownRansomwareCampaignUse: "Unknown", ...extra });

test("exploited radar: the last 30 days, tinted by ransomware use and age, stack marked", () => {
  const items = exploitedItems([
    full("CVE-2026-1001", "2026-12-10"),
    full("CVE-2026-1002", "2026-12-01"),
    full("CVE-2026-1003", "2026-11-20", { knownRansomwareCampaignUse: "Known" }),
    full("CVE-2026-1004", "2026-11-10"),
  ], TODAY, (e) => e.cveID === "CVE-2026-1002");
  assert.equal(EXPLOITED_DAYS, 30);
  assert.deepEqual(items.map((i) => [i.id, i.tint, i.mine]),
    [["CVE-2026-1001", "new", false], ["CVE-2026-1002", "old", true], ["CVE-2026-1003", "ransom", false]], "30 days old is left out");
  assert.equal(items[0].href, "#CVE-2026-1001");
  assert.equal(items[1].label, "CVE-2026-1002, Microsoft Exchange Server, added 9 days ago, in your stack");
  assert.equal(items[2].label, "CVE-2026-1003, Microsoft Exchange Server, added 20 days ago, used in ransomware");
  assert.ok(items[0].size > items[1].size, "this week's are bigger");
});

test("exploited radar: each blip keeps its own direction, newer closer to the centre, inside the scope", () => {
  assert.equal(angleFor("CVE-2026-1001"), angleFor("CVE-2026-1001"));
  const placed = layoutRound(exploitedItems([full("CVE-2026-1001", "2026-12-10"), full("CVE-2026-1002", "2026-11-12")], TODAY, () => false), EXPLOITED_DAYS);
  const [near, far] = placed.map((p) => Math.hypot(p.x, p.y));
  assert.ok(near < far);
  for (const p of placed) assert.ok(Math.hypot(p.x, p.y) + p.size <= SCOPE);
});
