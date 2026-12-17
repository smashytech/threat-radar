// adversaries.js: the Adversaries overview (spec 018). Reads only the site's own adversaries.json
// (built at deploy) and My stack (this browser). No victim names exist in the data.
import { el, svgEl, formatDate, formatShortDay, numberFmt, loadJSON } from "../ui.js";
import { sortGroups, filterGroups, targetsStack, splitOverview, monthBars, TYPE_LABEL, risingLine, attributionLine, firstSeenLine } from "../adversaries-logic.js";
import { readStack } from "../stack-page.js";

const $ = (id) => document.getElementById(id);
const state = { data: null, filter: "all", sort: "active", vendors: readStack().vendors };

/** A small bar per month (SVG: the security policy allows no inline styles). */
function sparkBars(group, from, to) {
  const bars = monthBars(group.months, from, to);
  const w = 14, gap = 4, h = 40;
  const svg = svgEl("svg", { class: "actor-spark", viewBox: `0 0 ${bars.length * (w + gap) - gap} ${h + 12}`,
    width: bars.length * (w + gap) - gap, height: h + 12, role: "img",
    "aria-label": `Claims per month: ${bars.map((b) => `${b.label} ${b.claims}${b.partial ? " so far" : ""}`).join(", ")}` });
  bars.forEach((b, i) => {
    const bh = Math.max(2, Math.round(b.share * h));
    svg.append(svgEl("rect", { class: `actor-bar${b.partial ? " actor-bar--partial" : ""}`, x: i * (w + gap), y: h - bh, width: w, height: bh, rx: 2 }));
    svg.append(svgEl("text", { class: "actor-spark__label", x: i * (w + gap) + w / 2, y: h + 11, "text-anchor": "middle" }, b.label[0]));
  });
  return svg;
}

function tags(group) {
  const out = [el("span", { className: `badge badge--${group.type}`, text: TYPE_LABEL[group.type] ?? "Ransomware" })];
  if (targetsStack(group, state.vendors)) out.push(el("span", { className: "badge badge--mine", text: "Targets your stack" }));
  if (group.rising) out.push(el("span", { className: "badge badge--new", text: "▲ Rising", attrs: { title: risingLine(group) } }));
  return el("p", { className: "actor-card__tags" }, out);
}

function card(group) {
  const href = `group/?g=${encodeURIComponent(group.key)}`;
  return el("li", { className: "actor-card" }, [
    tags(group),
    el("h2", { className: "actor-card__name" }, [el("a", { text: group.name, attrs: { href } })]),
    ...(group.aliases ? [el("p", { className: "actor-card__aka muted", text: `Also: ${group.aliases.join(", ")}` })] : []),
    el("p", { className: "actor-card__brief", text: group.brief }),
    ...(group.type === "state" ? stateFacts(group) : gangFacts(group)),
  ]);
}

/** Step 2: state-backed groups have no leak site; show who attributed them instead. */
function stateFacts(group) {
  const mentions = group.news.length;
  return [
    el("p", { className: "actor-card__attr" }, [el("strong", { text: attributionLine(group) }),
      ...(group.attackId ? [el("span", { className: "muted", text: ` · MITRE ATT&CK ${group.attackId}` })] : [])]),
    el("p", { className: "actor-card__foot" }, [
      el("span", { className: "muted", text: mentions ? `In ${mentions} Cyber Sitrep issue${mentions === 1 ? "" : "s"}` : "Not in the Cyber Sitrep yet" }),
      el("a", { text: "Profile →", attrs: { href: `group/?g=${encodeURIComponent(group.key)}`, "aria-label": `${group.name} profile` } }),
    ]),
  ];
}

function gangFacts(group) {
  const href = `group/?g=${encodeURIComponent(group.key)}`;
  return [
    el("div", { className: "actor-card__stats" }, [
      el("p", { className: "actor-card__total" }, [  // A1: the number the page is sorted by
        el("strong", { text: numberFmt.format(group.last30) }),
        el("span", { className: "muted", text: `claim${group.last30 === 1 ? "" : "s"}, last 30 days` }),
      ]),
      sparkBars(group, state.data.from, state.data.to),
    ]),
    el("p", { className: "actor-card__foot" }, [
      el("span", { className: "muted", text: `${numberFmt.format(group.claims)} ${totalSince(group)}` }),
      el("a", { text: "Profile →", attrs: { href, "aria-label": `${group.name} profile` } }),
    ]),
  ];
}

/** A1: a gang's total counts from its first day, so one phrase says both. */
function totalSince(group) {
  return firstSeenLine(group, state.data.from) === "since-start"
    ? `since records began (${formatShortDay(group.firstSeen)})` : `since first seen ${formatShortDay(group.firstSeen)}`;
}

function firstSeenText(group) {
  return firstSeenLine(group, state.data.from) === "since-start" ? "since records began" : `first seen ${formatShortDay(group.firstSeen)}`;
}

function other(group) {
  const detail = state.sort === "newest" ? firstSeenText(group) : `${numberFmt.format(group.last30)} in the last 30 days`;
  return el("li", {}, [
    el("a", { text: group.name, attrs: { href: `group/?g=${encodeURIComponent(group.key)}` } }),
    el("span", { className: "muted", text: ` ${detail}` }),
  ]);
}

function render() {
  const shown = sortGroups(filterGroups(state.data.groups, state.filter, state.vendors), state.sort, state.data.from);
  const { cards, others } = splitOverview(shown);
  $("actor-cards").replaceChildren(...cards.map(card));
  $("actor-others").replaceChildren(...others.map(other));
  $("actor-others-section").hidden = others.length === 0;
  const empty = shown.length === 0;
  $("actor-empty").hidden = !empty;
  $("actor-empty").replaceChildren(...(state.filter !== "mine" ? [document.createTextNode("No groups to show.")]
    : Object.keys(state.vendors).length ? [document.createTextNode("None of the groups with known flaws uses a flaw in your stack.")]
      : [el("a", { text: "Pick your vendors in My stack", attrs: { href: "../exploited/#mystack" } }),
        document.createTextNode(" to see which groups use flaws in them.")]));
  for (const b of document.querySelectorAll(".actor-filter")) b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
}

async function init() {
  for (const b of document.querySelectorAll(".actor-filter")) {
    b.addEventListener("click", () => { state.filter = b.dataset.filter; render(); });
  }
  $("actor-sort").addEventListener("change", (e) => { state.sort = e.target.value; render(); });
  try {
    state.data = await loadJSON("../data/adversaries.json");
  } catch (err) {
    console.error(err);
    $("actor-error").textContent = "Couldn't load the groups. Please try refreshing the page.";
    $("actor-error").hidden = false;
    return;
  }
  $("actor-since").textContent = `From Breach Wire, ${formatDate(state.data.from)} to ${formatDate(state.data.to)}. ` +
    "State-backed groups only where governments have named them. Flaws and techniques only where CISA or MITRE ATT&CK has published them. No victim names, ever.";
  render();
}

init();
