// cve.js: the CVE lookup page (spec 019). Reads only the site's own data:
// kev.json (CISA's catalog), cve-news.json (Sitrep mentions, spec 017) and My stack (this browser).
import { el, formatDate, formatShortDay, localToday, loadJSON, infoTip, enableInfoTips } from "../ui.js";
import { normaliseCve, lookUp, recordUrl, parseRecord } from "../cve-logic.js";
import { newsIndex } from "../sitrep-logic.js";
import { OVERDUE_HELP } from "../today-logic.js";
import { readStack } from "../stack-page.js";
import { cleanWatch, lookupNote, matchesStack, headStart } from "../watch-logic.js";

const $ = (id) => document.getElementById(id);
const NVD = "https://nvd.nist.gov/vuln/detail/";
const CISA_SEARCH = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog?search_api_fulltext=";
const CVE_ORG = "https://www.cve.org/CVERecord?id=";
const CVE_TERMS = "https://www.cve.org/Legal/TermsOfUse";
const FETCH_TIMEOUT = 10_000;
const RECORD_MAX_BYTES = 2_000_000;
let shownId = null; // the CVE on screen, so a slow answer for an earlier lookup is ignored

let data = null;
function loadData() {
  data ??= Promise.all([
    loadJSON("../data/kev.json"),
    loadJSON("../data/cve-news.json", { optional: true }).catch(() => null),
    loadJSON("../data/watchlist.json", { optional: true }).catch(() => null), // spec 023: extra
  ]).then(([kev, news, watch]) => ({ kev, news: newsIndex(news), watch: cleanWatch(watch) }));
  return data;
}

function showError(text) {
  $("cve-error").textContent = text;
  $("cve-error").hidden = !text;
  $("cve-input").setAttribute("aria-invalid", text ? "true" : "false");
}

function link(text, href, external = false) {
  return el("a", { text, attrs: external ? { href, target: "_blank", rel: "noopener noreferrer" } : { href } });
}

function newsLine(dates) {
  if (!dates.length) return el("p", { className: "cve-answer__news muted", text: "The Cyber Sitrep hasn't mentioned it." });
  return el("p", { className: "cve-answer__news" }, [
    el("strong", { text: "In the news: " }), document.createTextNode("Cyber Sitrep "),
    ...dates.slice(0, 5).flatMap((d, i) => [...(i ? [document.createTextNode(" · ")] : []),
      link(formatShortDay(d), `../sitrep/?d=${encodeURIComponent(d)}`)]),
  ]);
}

function row(label, value) {
  return el("div", {}, [el("dt", { text: label }), el("dd", {}, Array.isArray(value) ? value : [document.createTextNode(value)])]);
}

/** Spec 022: the official record's description, fetched only when the visitor asks. */
function recordBox(id) {
  const box = el("section", { className: "cve-record", attrs: { "aria-live": "polite" } });
  const button = el("button", { className: "button", text: "Get the description from the CVE list", attrs: { type: "button" } });
  const note = el("p", { className: "cve-record__note muted",
    text: "Asks GitHub, which hosts the CVE Program's official records. GitHub will see your IP address and this CVE number. Nothing is sent until you click." });
  button.addEventListener("click", () => fetchRecord(id, box, button));
  box.replaceChildren(button, note);
  return box;
}

function recordMessage(box, text, id) {
  box.replaceChildren(el("p", { className: "cve-record__message" }, [document.createTextNode(`${text} `),
    link("Open it on cve.org ↗", CVE_ORG + encodeURIComponent(id), true)]));
}

async function fetchRecord(id, box, button) {
  button.disabled = true;
  button.textContent = "Getting the description…";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT);
  let result;
  try {
    const response = await fetch(recordUrl(id), { credentials: "omit", referrerPolicy: "no-referrer", signal: controller.signal });
    if (response.status === 404) result = { state: "missing" };
    else if (!response.ok) result = { state: "error" };
    else {
      const text = await response.text();
      let json = null;
      try { json = text.length <= RECORD_MAX_BYTES ? JSON.parse(text) : null; } catch { json = null; }
      result = parseRecord(json, id);
    }
  } catch {
    result = { state: "error" };
  } finally {
    clearTimeout(timer);
  }
  if (shownId !== id) return; // the visitor has moved on to another CVE
  if (result.state === "missing") return recordMessage(box, "The CVE list has no record for this number yet (it may be reserved).", id);
  if (result.state === "rejected") return recordMessage(box, "The CVE Program rejected this number: it isn't a valid vulnerability record.", id);
  if (result.state !== "published") return recordMessage(box, "Couldn't get the description from the CVE list. Try again later, or", id);
  box.replaceChildren(
    el("h3", { className: "cve-record__title", text: result.title ?? "Description from the CVE list" }),
    el("p", { className: "cve-record__text", text: result.description }),
    el("p", { className: "cve-record__credit muted" }, [
      ...(result.published ? [document.createTextNode(`Published ${formatDate(result.published)}. `)] : []),
      ...(result.truncated ? [link("Read the full record ↗", CVE_ORG + encodeURIComponent(id), true), document.createTextNode(". ")] : []),
      document.createTextNode("Description: CVE Program (CVE.org), © The MITRE Corporation, under the "),
      link("CVE Terms of Use ↗", CVE_TERMS, true), document.createTextNode("."),
    ]));
}

/** Spec 023: on the watch list now, or before CISA listed it. */
function watchFlag(note, vendors) {
  if (!note) return [];
  if (note.state === "graduated") {
    return [el("p", { className: "watch-flag watch-flag--moved" }, [
      document.createTextNode(`Was on the watch list from ${formatDate(note.since)}, ${headStart(note.days)}.`)])];
  }
  const e = note.entry;
  const mine = matchesStack(e, vendors) ? " It matches a vendor in your stack." : "";
  return [el("p", { className: "watch-flag" }, [
    el("strong", { text: "On the watch list: " }),
    document.createTextNode(`critical, not known to be exploited yet. Flagged by the Cyber Sitrep on ${formatDate(e.since)}.${mine} `),
    link("See the watch list", `../watch/#${encodeURIComponent(e.cve)}`),
  ])];
}

function renderAnswer(a, note = null, vendors = {}) {
  shownId = a.id;
  const box = $("cve-answer");
  const links = el("p", { className: "cve-answer__links" }, [
    ...(a.inKev ? [link("Open in Exploited", `../exploited/#${encodeURIComponent(a.id)}`), document.createTextNode(" · ")] : []),
    link("cve.org ↗", CVE_ORG + encodeURIComponent(a.id), true), document.createTextNode(" · "),
    link("NVD ↗", NVD + encodeURIComponent(a.id), true),
    ...(a.inKev ? [document.createTextNode(" · "), link("CISA catalog ↗", CISA_SEARCH + encodeURIComponent(a.id), true)] : []),
  ]);
  if (!a.inKev) {
    box.replaceChildren(
      el("p", { className: "cve-answer__id mono", text: a.id }),
      el("h2", { className: "cve-answer__verdict cve-answer__verdict--clear", text: "Not in CISA's catalog of exploited vulnerabilities" }),
      ...watchFlag(note, vendors),
      el("p", { className: "cve-answer__note", text: "That means no confirmed exploitation has been reported to CISA, not that it is safe. Check the vendor's advisory and NVD." }),
      recordBox(a.id), newsLine(a.news), links);
  } else {
    const e = a.entry;
    const dueParts = [document.createTextNode(formatDate(a.due.date))];
    if (a.due.overdue) {
      dueParts.push(document.createTextNode(" "), el("span", { className: "today-item__due--overdue", text: "Overdue" }),
        ...infoTip("cve-due-tip", "What does Overdue mean?", OVERDUE_HELP));
    }
    const badges = [];
    if (a.ransom) badges.push(el("span", { className: "badge badge--ransom", text: "Ransomware" }));
    if (a.mine) badges.push(el("span", { className: "badge badge--mine", text: "Your stack" }));
    box.replaceChildren(
      el("p", { className: "cve-answer__id mono", text: a.id }),
      el("h2", { className: "cve-answer__verdict cve-answer__verdict--exploited", text: "Known to be exploited" }),
      el("p", { className: "cve-answer__name", text: e.vulnerabilityName }),
      ...watchFlag(note, vendors),
      ...(badges.length ? [el("p", { className: "detail__badges" }, badges)] : []),
      el("p", { className: "cve-answer__desc", text: e.shortDescription }),
      el("dl", { className: "detail__facts" }, [
        row("Vendor", e.vendorProject), row("Product", e.product),
        row("Added to catalog", formatDate(e.dateAdded)), row("Federal fix-by date", dueParts),
        row("Ransomware use", a.ransom ? "Known to be used" : "Not known"),
        row("Your stack", a.mine ? "Yes, it matches your stack" : "No"),
      ]),
      newsLine(a.news), links);
  }
  box.hidden = false;
  document.title = `${a.id}: CVE lookup: Threat Radar`;
}

async function show(raw, { push = false } = {}) {
  const id = normaliseCve(raw);
  if (!id) {
    showError(raw ? "That isn't a CVE number (format: CVE-2026-12345)." : "");
    $("cve-answer").hidden = true;
    return;
  }
  showError("");
  $("cve-input").value = id;
  if (push) history.pushState(null, "", `?id=${encodeURIComponent(id)}`);
  try {
    const { kev, news, watch } = await loadData();
    const vendors = readStack().vendors;
    renderAnswer(lookUp(id, kev, news, vendors, localToday()), lookupNote(id, watch), vendors);
  } catch (err) {
    console.error(err);
    showError("Couldn't load the catalog. Please try refreshing the page.");
  }
}

enableInfoTips();
$("cve-form").addEventListener("submit", (event) => {
  event.preventDefault(); // the security policy allows no form submissions; the page answers itself
  show($("cve-input").value, { push: true });
});
$("cve-input").addEventListener("input", () => showError(""));
window.addEventListener("popstate", () => show(new URLSearchParams(location.search).get("id") || ""));
show(new URLSearchParams(location.search).get("id") || "");
