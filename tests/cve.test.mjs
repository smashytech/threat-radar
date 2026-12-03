// Spec 019: the CVE lookup's logic. Run: node --test tests/cve.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { normaliseCve, lookUp } from "../site/cve-logic.js";

test("input: upper or lower case, spaces and typographic dashes are fine; anything else is refused", () => {
  assert.equal(normaliseCve("CVE-2026-12345"), "CVE-2026-12345");
  assert.equal(normaliseCve("  cve-2024-3400 "), "CVE-2024-3400");
  assert.equal(normaliseCve("CVE–2024–3400"), "CVE-2024-3400", "en dashes from copied text");
  for (const bad of ["", "   ", "2024-3400", "CVE-24-3400", "CVE-2024-123", "CVE-2024-3400; drop", "<script>", null, undefined, 42]) {
    assert.equal(normaliseCve(bad), null, String(bad));
  }
});

const KEV = [
  { cveID: "CVE-2026-1111", vendorProject: "Fortinet", product: "FortiOS", vulnerabilityName: "FortiOS Flaw",
    dateAdded: "2026-11-01", dueDate: "2026-11-22", knownRansomwareCampaignUse: "Known", shortDescription: "D.", requiredAction: "Patch." },
  { cveID: "CVE-2026-2222", vendorProject: "Microsoft", product: "Exchange", vulnerabilityName: "Exchange Flaw",
    dateAdded: "2026-11-30", dueDate: "2026-12-21", knownRansomwareCampaignUse: "Unknown", shortDescription: "E.", requiredAction: "Patch." },
];
const NEWS = new Map([["CVE-2026-1111", ["2026-12-02", "2026-11-24"]], ["CVE-2025-9999", ["2026-11-20"]]]);

test("a catalog entry: facts, overdue, ransomware, your stack and Sitrep mentions", () => {
  const a = lookUp("CVE-2026-1111", KEV, NEWS, { Fortinet: [] }, "2026-12-03");
  assert.equal(a.inKev, true);
  assert.equal(a.entry.product, "FortiOS");
  assert.deepEqual(a.due, { overdue: true, date: "2026-11-22" });
  assert.equal(a.ransom, true);
  assert.equal(a.mine, true);
  assert.deepEqual(a.news, ["2026-12-02", "2026-11-24"]);
  const b = lookUp("CVE-2026-2222", KEV, NEWS, { Fortinet: [] }, "2026-12-03");
  assert.deepEqual([b.due.overdue, b.ransom, b.mine, b.news], [false, false, false, []]);
});

test("not in the catalog: still reports Sitrep mentions", () => {
  assert.deepEqual(lookUp("CVE-2025-9999", KEV, NEWS, {}, "2026-12-03"), { id: "CVE-2025-9999", inKev: false, news: ["2026-11-20"] });
  assert.deepEqual(lookUp("CVE-2025-0001", KEV, new Map(), {}, "2026-12-03"), { id: "CVE-2025-0001", inKev: false, news: [] });
});
