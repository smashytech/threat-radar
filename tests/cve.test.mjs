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

// Spec 022 (AC-1): the CVE Program's record, fetched only on request.
import { recordUrl, parseRecord, DESCRIPTION_MAX } from "../site/cve-logic.js";

const record = (over = {}) => ({
  dataType: "CVE_RECORD",
  cveMetadata: { cveId: "CVE-2025-12345", state: "PUBLISHED", datePublished: "2025-03-03T10:00:00.000Z" },
  containers: { cna: { title: "Buffer overflow in Example", descriptions: [
    { lang: "fr", value: "Débordement" }, { lang: "en-US", value: "A buffer overflow in Example 1.2 lets an attacker run code." }] } },
  ...over,
});

test("022: record address for 4 to 7 digit numbers", () => {
  const base = "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/";
  assert.equal(recordUrl("CVE-2024-40766"), `${base}2024/40xxx/CVE-2024-40766.json`);
  assert.equal(recordUrl("CVE-2024-0999"), `${base}2024/0xxx/CVE-2024-0999.json`);
  assert.equal(recordUrl("CVE-2021-44228"), `${base}2021/44xxx/CVE-2021-44228.json`);
  assert.equal(recordUrl("CVE-2025-1234567"), `${base}2025/1234xxx/CVE-2025-1234567.json`);
  assert.equal(recordUrl("not a cve"), null);
});

test("022: a published record gives title, English description and date", () => {
  assert.deepEqual(parseRecord(record(), "CVE-2025-12345"), {
    state: "published", title: "Buffer overflow in Example",
    description: "A buffer overflow in Example 1.2 lets an attacker run code.", published: "2025-03-03", truncated: false });
});

test("022: refuses another CVE, reports rejected and malformed records", () => {
  assert.equal(parseRecord(record(), "CVE-2025-99999").state, "invalid");
  const rejected = record({ cveMetadata: { cveId: "CVE-2025-12345", state: "REJECTED" } });
  assert.equal(parseRecord(rejected, "CVE-2025-12345").state, "rejected");
  for (const bad of [null, "text", {}, { cveMetadata: {} }, record({ containers: { cna: { descriptions: [] } } })]) {
    assert.equal(parseRecord(bad, "CVE-2025-12345").state, "invalid");
  }
});

test("022: long text is cut and stays plain text", () => {
  const long = record({ containers: { cna: { title: "t".repeat(300), descriptions: [{ lang: "en", value: "<b>x</b> " + "y".repeat(3000) }] } } });
  const r = parseRecord(long, "CVE-2025-12345");
  assert.equal(r.title.length, 200);
  assert.ok(r.title.endsWith("…"));
  assert.equal(r.description.length, DESCRIPTION_MAX);
  assert.ok(r.truncated);
  assert.ok(r.description.startsWith("<b>x</b>"), "kept as text (the page sets it with textContent, never as HTML)");
});
