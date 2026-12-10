// Spec 025 AC-1: the radar's pure logic. Run: node --test tests/radar.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { radarItems, layout, ageText, SECTORS, MAX_PER_SECTOR, SCOPE } from "../site/radar-logic.js";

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

test("layout: each kind in its own sector, closer to the centre is newer, inside the scope", () => {
  const items = radarItems({
    kev: [kev("CVE-2026-1001", "2026-12-10"), kev("CVE-2026-1002", "2026-12-04")],
    watch: { entries: [watch("CVE-2026-1009", "2026-12-10")] },
    breach: { date: "2026-12-10", groups: [{ name: "N0n", hits: 41 }] },
    today: TODAY,
  });
  const placed = layout(items);
  for (const p of placed) {
    const [from, to] = SECTORS[p.kind];
    let angle = (Math.atan2(p.y, p.x) * 180) / Math.PI;
    while (angle < from) angle += 360;
    assert.ok(angle >= from && angle <= to, `${p.id} at ${angle.toFixed(0)}° outside ${from}..${to}`);
    assert.ok(Math.hypot(p.x, p.y) + p.size <= SCOPE, `${p.id} inside the scope`);
  }
  const [newer, older] = placed.filter((p) => p.kind === "kev");
  assert.ok(Math.hypot(newer.x, newer.y) < Math.hypot(older.x, older.y));
});

test("layout spreads blips of the same age so they don't sit on top of each other", () => {
  const items = radarItems({ kev: Array.from({ length: 8 }, (_, n) => kev(`CVE-2026-${1001 + n}`, "2026-12-10")), today: TODAY });
  const placed = layout(items);
  for (let a = 0; a < placed.length; a++) for (let b = a + 1; b < placed.length; b++) {
    assert.ok(Math.hypot(placed[a].x - placed[b].x, placed[a].y - placed[b].y) >= 5, `${placed[a].id} and ${placed[b].id} overlap`);
  }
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
