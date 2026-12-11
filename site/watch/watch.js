// watch.js: the "Not yet exploited" page (spec 023). Reads only the site's own data:
// watchlist.json (built at deploy) and My stack (this browser). All deciding is in watch-logic.js.
import { el, formatDate, formatShortDay, loadJSON, enableInfoTips } from "../ui.js";
import { cleanWatch, matchesStack, headStart } from "../watch-logic.js";
import { readStack, renderStackLine } from "../stack-page.js";
import { cleanScores } from "../scores-logic.js";
import { scoreChips, scoreHelp } from "../score-chips.js";

const $ = (id) => document.getElementById(id);
const MOVED_SHOWN = 10;
let watch = { entries: [], graduated: {} };
let vendors = {};
let scores = cleanScores(null); // spec 026

function link(text, href, external = false) {
  return el("a", { text, attrs: external ? { href, target: "_blank", rel: "noopener noreferrer" } : { href } });
}

function item(e) {
  const mine = matchesStack(e, vendors);
  const tags = [el("span", { className: "watch-item__cve mono", text: e.cve })];
  if (mine) tags.push(el("span", { className: "badge badge--mine", text: "Your stack" }));
  const chips = scoreChips(scores.get(e.cve)); // spec 026
  if (chips.length) tags.push(...chips, ...scoreHelp(`score-tip-${e.cve}`)); // A1
  const where = [e.vendor, e.product].filter(Boolean).join(" · ");
  const foot = [document.createTextNode(`On the watch list since ${formatDate(e.since)} · `),
    link(`Cyber Sitrep ${formatShortDay(e.latest)}`, `../sitrep/?d=${encodeURIComponent(e.latest)}`)];
  if (e.url) foot.push(document.createTextNode(" · "), link(`${e.source ?? "Source"} ↗`, e.url, true));
  foot.push(document.createTextNode(" · "), link("CVE lookup", `../cve/?id=${encodeURIComponent(e.cve)}`));
  return el("li", { className: "watch-item", attrs: { id: e.cve, "data-mine": mine ? "yes" : "no" } }, [
    el("p", { className: "watch-item__top" }, tags),
    el("h2", { className: "watch-item__title", text: e.title }),
    ...(where ? [el("p", { className: "watch-item__vendor", text: where })] : []),
    el("p", { className: "watch-item__foot muted" }, foot),
  ]);
}

function render() {
  const onlyMine = $("watch-filter").checked;
  const shown = watch.entries.filter((e) => !onlyMine || matchesStack(e, vendors));
  const n = watch.entries.length;
  $("watch-count").textContent = !n
    ? "Nothing on the watch list right now. Critical flaws that aren't exploited yet appear here when the Cyber Sitrep covers them."
    : onlyMine
      ? `${shown.length} of ${n} ${n === 1 ? "flaw matches" : "flaws match"} your stack.`
      : `${n} critical ${n === 1 ? "flaw" : "flaws"} not known to be exploited yet, newest first.`;
  $("watch-list").replaceChildren(...shown.map(item));
}

function renderMoved() {
  const moved = Object.entries(watch.graduated)
    .sort(([, a], [, b]) => b.kevAdded.localeCompare(a.kevAdded)).slice(0, MOVED_SHOWN);
  if (!moved.length) return;
  $("watch-moved-list").replaceChildren(...moved.map(([cve, g]) => el("li", {}, [
    link(cve, `../exploited/#${encodeURIComponent(cve)}`),
    document.createTextNode(`: on the watch list from ${formatDate(g.since)}, ${headStart(g.days)} (${formatDate(g.kevAdded)}).`),
  ])));
  $("watch-moved").hidden = false;
}

function scrollToHash() {
  document.querySelectorAll(".watch-item--target").forEach((li) => li.classList.remove("watch-item--target"));
  const target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (target) {
    target.classList.add("watch-item--target");
    target.scrollIntoView({ block: "start" });
  }
}

async function init() {
  enableInfoTips();
  const stack = readStack();
  vendors = stack.vendors;
  renderStackLine($("watch-stack"), stack, "../exploited/#mystack");
  $("watch-filter-label").hidden = !stack.has;
  $("watch-filter").addEventListener("change", render);
  try {
    watch = cleanWatch(await loadJSON("../data/watchlist.json", { optional: true }));
  } catch (err) {
    console.error(err);
    $("watch-count").textContent = "The watch list couldn't load. Please try again in a moment.";
    return;
  }
  render();
  renderMoved();
  scrollToHash();
  // Spec 026: scores after the list is on screen, never delaying it.
  loadJSON("../data/scores.json", { optional: true }).then((raw) => { scores = cleanScores(raw); render(); scrollToHash(); }).catch((err) => console.error(err));
  window.addEventListener("hashchange", scrollToHash);
}

init();
