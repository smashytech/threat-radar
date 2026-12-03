// cve.js: the CVE lookup page (spec 019). Reads only the site's own data:
// kev.json (CISA's catalog), cve-news.json (Sitrep mentions, spec 017) and My stack (this browser).
import { el, formatDate, formatShortDay, localToday, loadJSON, infoTip, enableInfoTips } from "../ui.js";
import { normaliseCve, lookUp } from "../cve-logic.js";
import { newsIndex } from "../sitrep-logic.js";
import { OVERDUE_HELP } from "../today-logic.js";
import { readStack } from "../stack-page.js";

const $ = (id) => document.getElementById(id);
const NVD = "https://nvd.nist.gov/vuln/detail/";
const CISA_SEARCH = "https://www.cisa.gov/known-exploited-vulnerabilities-catalog?search_api_fulltext=";

let data = null;
function loadData() {
  data ??= Promise.all([
    loadJSON("../data/kev.json"),
    loadJSON("../data/cve-news.json", { optional: true }).catch(() => null),
  ]).then(([kev, news]) => ({ kev, news: newsIndex(news) }));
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

function renderAnswer(a) {
  const box = $("cve-answer");
  const links = el("p", { className: "cve-answer__links" }, [
    ...(a.inKev ? [link("Open in Exploited", `../exploited/#${encodeURIComponent(a.id)}`), document.createTextNode(" · ")] : []),
    link("NVD ↗", NVD + encodeURIComponent(a.id), true),
    ...(a.inKev ? [document.createTextNode(" · "), link("CISA catalog ↗", CISA_SEARCH + encodeURIComponent(a.id), true)] : []),
  ]);
  if (!a.inKev) {
    box.replaceChildren(
      el("p", { className: "cve-answer__id mono", text: a.id }),
      el("h2", { className: "cve-answer__verdict cve-answer__verdict--clear", text: "Not in CISA's catalog of exploited vulnerabilities" }),
      el("p", { className: "cve-answer__note", text: "That means no confirmed exploitation has been reported to CISA, not that it is safe. Check the vendor's advisory and NVD." }),
      newsLine(a.news), links);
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
    const { kev, news } = await loadData();
    renderAnswer(lookUp(id, kev, news, readStack().vendors, localToday()));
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
