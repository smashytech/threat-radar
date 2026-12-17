// Spec 028: the texts the Share button hands over. Only data already on the page; nothing invented.
import { test } from "node:test";
import assert from "node:assert/strict";
import { cveShareText, sitrepItemShareText, sitrepIssueShareText } from "../site/share-logic.js";

const kev = {
  cveID: "CVE-2022-0342", vulnerabilityName: "Zyxel Multiple Firewalls Improper Authentication Vulnerability",
  dateAdded: "2026-12-16", dueDate: "2026-12-19", knownRansomwareCampaignUse: "Unknown",
};
const scored = { epss: 0.9512, pct: 0.999, cvss: 9.8, sev: "critical", v: "3.1", by: "Zyxel" };

const clean = (text) => {
  assert.ok(!/undefined|null|NaN/.test(text), text);
  assert.ok(!/\n\s*\n/.test(text) && !text.startsWith("\n") && !text.endsWith("\n"), "no empty lines");
};

test("028: a KEV entry with scores", () => {
  const t = cveShareText({ id: kev.cveID, entry: kev, score: scored });
  assert.equal(t, [
    "CVE-2022-0342 · Zyxel Multiple Firewalls Improper Authentication Vulnerability",
    "Exploited (CISA KEV, added 16 Dec 2026) · critical 9.8 · EPSS 95%",
    "Fix by: 19 Dec 2026",
    "https://zelin.se/cve/?id=CVE-2022-0342",
  ].join("\n"));
  clean(t);
});

test("028: ransomware is named only when CISA says Known; no scores, no score parts", () => {
  const t = cveShareText({ id: kev.cveID, entry: { ...kev, knownRansomwareCampaignUse: "Known" }, score: null });
  assert.equal(t.split("\n")[1], "Exploited (CISA KEV, added 16 Dec 2026) · used in ransomware");
  clean(t);
  const partial = cveShareText({ id: kev.cveID, entry: kev, score: { epss: null, pct: null, cvss: 7.5, sev: "high" } });
  assert.equal(partial.split("\n")[1], "Exploited (CISA KEV, added 16 Dec 2026) · high 7.5");
});

test("028: a watch-list CVE uses the watch title without the marker, and has no fix-by date", () => {
  const watch = { state: "watch", entry: { cve: "CVE-2026-145705", title: "Not yet exploited: IIS2Bleed memory leak in IIS", since: "2026-12-14" } };
  const t = cveShareText({ id: "CVE-2026-145705", entry: null, watch, score: { epss: 0.004, pct: 0.5, cvss: null, sev: null } });
  assert.equal(t, [
    "CVE-2026-145705 · IIS2Bleed memory leak in IIS",
    "Not yet exploited (on the Threat Radar watch list) · EPSS <1%",
    "https://zelin.se/cve/?id=CVE-2026-145705",
  ].join("\n"));
  clean(t);
});

test("028: a CVE outside KEV and off the watch list", () => {
  const t = cveShareText({ id: "CVE-2024-1234", entry: null, watch: null, score: null });
  assert.equal(t, "CVE-2024-1234\nNot in CISA KEV\nhttps://zelin.se/cve/?id=CVE-2024-1234");
  const moved = cveShareText({ id: "CVE-2024-1234", entry: null, watch: { state: "graduated", since: "2026-12-01", days: 3 }, score: null });
  assert.equal(moved.split("\n")[1], "Not in CISA KEV");
});

test("028: a Sitrep item, with the marker and flag turned into words, linking to its card", () => {
  const item = { title: "🇸🇪 Not yet exploited: Router flaw at Swedish ISP", description: "A critical flaw. Patch now.",
    source: "SVT Nyheter", url: "https://www.svt.se/x", published: "2026-12-16" };
  const t = sitrepItemShareText(item, "2026-12-17", 3);
  assert.equal(t, [
    "Router flaw at Swedish ISP (🇸🇪 Sweden, Not yet exploited)",
    "A critical flaw. Patch now.",
    "Source: SVT Nyheter, 16 Dec 2026 https://www.svt.se/x",
    "From the Cyber Sitrep, 17 Dec 2026: https://zelin.se/sitrep/?d=2026-12-17#item-3",
  ].join("\n"));
  clean(t);
  const plain = sitrepItemShareText({ title: "Exchange flaw exploited", description: "Patch.", source: "BleepingComputer", url: "https://b.example/" }, "2026-12-17", 1);
  assert.equal(plain.split("\n")[0], "Exchange flaw exploited");
  assert.equal(plain.split("\n")[2], "Source: BleepingComputer https://b.example/");
  clean(plain);
});

test("028: the whole issue: TL;DR, number of actions, link", () => {
  const issue = { date: "2026-12-14", tldr: "NemesIIS escalated.", action: "(1) Patch IIS. (2) Upgrade Vite. (3) Rotate keys." };
  assert.equal(sitrepIssueShareText(issue), [
    "Cyber Sitrep · Monday 14 December 2026",
    "NemesIIS escalated.",
    "3 actions needed today",
    "https://zelin.se/sitrep/?d=2026-12-14",
  ].join("\n"));
  assert.equal(sitrepIssueShareText({ ...issue, action: "Patch Exchange today." }).split("\n")[2], "Action needed today");
  assert.equal(sitrepIssueShareText({ ...issue, action: "Nothing requiring action." }).split("\n")[2], "No action needed");
  clean(sitrepIssueShareText({ ...issue, action: "" }));
});
