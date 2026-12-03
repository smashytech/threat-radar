// group.js: one group's profile (spec 018), chosen by ?g=<key>. Reads only the site's own
// adversaries.json and My stack (this browser). No victim names exist in the data.
import { el, svgEl, formatDate, formatShortDay, numberFmt, loadJSON, externalLink } from "../../ui.js";
import { findGroup, monthBars, stackCves, targetsStack, TYPE_LABEL, risingLine, attributionLine } from "../../adversaries-logic.js";
import { readStack } from "../../stack-page.js";

const $ = (id) => document.getElementById(id);
const ISSUES_SHOWN = 12;
const attackUrl = (id) => `https://attack.mitre.org/techniques/${id.replace(".", "/")}/`;

function fact(label, value) {
  return el("div", {}, [el("dt", { text: label }), el("dd", { text: value })]);
}

function chart(group, from, to) {
  const bars = monthBars(group.months, from, to);
  const w = 48, gap = 16, h = 120, top = 18;
  const width = bars.length * (w + gap) - gap;
  const svg = svgEl("svg", { class: "adv-chart__svg", viewBox: `0 0 ${width} ${h + top + 22}`, width, height: h + top + 22, role: "img",
    "aria-label": `Claims per month: ${bars.map((b) => `${b.label} ${b.claims}${b.partial ? " so far" : ""}`).join(", ")}` });
  bars.forEach((b, i) => {
    const x = i * (w + gap), bh = Math.max(2, Math.round(b.share * h));
    svg.append(svgEl("rect", { class: `adv-bar${b.partial ? " adv-bar--partial" : ""}`, x, y: top + h - bh, width: w, height: bh, rx: 4 }));
    svg.append(svgEl("text", { class: "adv-chart__value", x: x + w / 2, y: top + h - bh - 5, "text-anchor": "middle" }, numberFmt.format(b.claims)));
    svg.append(svgEl("text", { class: "adv-chart__label", x: x + w / 2, y: top + h + 17, "text-anchor": "middle" }, b.label + (b.partial ? "*" : "")));
  });
  return svg;
}

function rows(list) {
  if (!list.length) return [el("li", { className: "muted", text: "Not recorded." })];
  const max = Math.max(...list.map((r) => r.days));
  return list.map((r) => el("li", { className: "adv-row" }, [
    el("span", { className: "adv-row__name", text: r.name }),
    (() => {
      const svg = svgEl("svg", { class: "adv-row__bar", viewBox: "0 0 100 8", preserveAspectRatio: "none", "aria-hidden": "true" });
      svg.append(svgEl("rect", { class: "adv-row__track", x: 0, y: 0, width: 100, height: 8, rx: 4 }));
      svg.append(svgEl("rect", { class: "adv-bar", x: 0, y: 0, width: Math.max(4, (100 * r.days) / max), height: 8, rx: 4 }));
      return svg;
    })(),
    el("span", { className: "adv-row__n", text: `${r.days} day${r.days === 1 ? "" : "s"}` }),
  ]));
}

function renderHowIn(group, vendors) {
  const mine = stackCves(group, vendors);
  if (group.cves?.length) {
    $("g-cves").replaceChildren(...group.cves.map((c) => el("li", { className: "adv-cve" }, [
      el("span", { className: "adv-cve__id mono", text: c.id }),
      el("span", { className: "adv-cve__what", text: `${c.vendor} ${c.product}` }),
      ...(mine.has(c.id) ? [el("span", { className: "badge badge--mine", text: "Your stack" })] : []),
      el("a", { className: "adv-cve__link", text: "Look up →", attrs: { href: `../../cve/?id=${encodeURIComponent(c.id)}`, "aria-label": `Look up ${c.id}` } }),
    ])));
    $("g-cves-wrap").hidden = false;
  }
  if (group.techniques?.length) {
    $("g-tech").replaceChildren(...group.techniques.map((t) => el("li", { className: "chip adv-tech__chip" }, [
      externalLink(`${t.id} ${t.name}`, attackUrl(t.id)),
    ])));
    $("g-tech-wrap").hidden = false;
  }
  if (group.sources?.length) {
    $("g-sources").replaceChildren(el("strong", { text: "Sources: " }),
      ...group.sources.flatMap((s, i) => [...(i ? [document.createTextNode(" · ")] : []), externalLink(`${s.title} ↗`, s.url)]));
  }
  $("g-howin").hidden = !(group.cves?.length || group.techniques?.length);
}

/** Step 2: a state-backed group has no leak site: attribution, flaws, techniques and news only. */
function renderState(group) {
  $("g-attr").textContent = `${attributionLine(group)}.`;
  $("g-attr").hidden = false;
  for (const id of ["g-activity", "g-sectors-box", "g-countries-box", "g-issues-box"]) $(id).hidden = true;
  renderHowIn(group, readStack().vendors);
  renderNews(group);
  $("g-profile").hidden = false;
}

function renderNews(group) {
  $("g-news").replaceChildren(...(group.news.length
    ? [document.createTextNode("Cyber Sitrep: "), ...dateLinks(group.news, (d) => `../../sitrep/?d=${encodeURIComponent(d)}`)]
    : [el("span", { className: "muted", text: "The Cyber Sitrep hasn't mentioned it." })]));
}

function dateLinks(dates, href) {
  return dates.flatMap((d, i) => [...(i ? [document.createTextNode(" · ")] : []), el("a", { text: formatShortDay(d), attrs: { href: href(d) } })]);
}

function render(group, data) {
  const vendors = readStack().vendors;
  document.title = `${group.name}: Adversaries: Threat Radar`;
  $("g-name").textContent = group.name;
  const tags = [el("span", { className: `badge badge--${group.type}`, text: TYPE_LABEL[group.type] ?? "Ransomware" })];
  if (targetsStack(group, vendors)) tags.push(el("span", { className: "badge badge--mine", text: "Targets your stack" }));
  if (group.rising) tags.push(el("span", { className: "badge badge--new", text: "▲ Rising", attrs: { title: risingLine(group) } }));
  $("g-tags").replaceChildren(...tags);
  const aka = [...(group.aliases ? [`Also: ${group.aliases.join(", ")}`] : [])];
  if (aka.length || group.attackId) {
    $("g-aka").replaceChildren(document.createTextNode(aka.join("")), ...(group.attackId
      ? [document.createTextNode(aka.length ? " · " : ""), externalLink(`MITRE ATT&CK ${group.attackId} ↗`, `https://attack.mitre.org/groups/${group.attackId}/`)] : []));
    $("g-aka").hidden = false;
  }
  if (group.brief) { $("g-brief").textContent = group.brief; $("g-brief").hidden = false; }
  if (group.type === "state") return renderState(group);

  $("g-facts").replaceChildren(
    fact(`Claims since ${formatDate(data.from)}`, numberFmt.format(group.claims)),
    fact("Last 30 days", `${numberFmt.format(group.last30)} (${numberFmt.format(group.prev30)} the 30 days before)`),
    fact("Days with claims", numberFmt.format(group.days)),
    fact("First and last seen", `${formatDate(group.firstSeen)} – ${formatDate(group.lastSeen)}`));
  $("g-chart").replaceChildren(chart(group, data.from, data.to));
  $("g-chart-note").textContent = `*${formatDate(data.to)} is the newest day in Breach Wire, so this month is not complete.`;

  renderHowIn(group, vendors);

  $("g-sectors").replaceChildren(...rows(group.sectors));
  $("g-countries").replaceChildren(...rows(group.countries));
  renderNews(group);
  const shown = group.issues.slice(0, ISSUES_SHOWN);
  $("g-issues").replaceChildren(
    document.createTextNode(`Named in ${group.issues.length} issue${group.issues.length === 1 ? "" : "s"}: `),
    ...dateLinks(shown, (d) => `../../breaches/?d=${encodeURIComponent(d)}`),
    ...(group.issues.length > ISSUES_SHOWN ? [el("span", { className: "muted", text: ` and ${group.issues.length - ISSUES_SHOWN} earlier` })] : []));
  $("g-profile").hidden = false;
}

async function init() {
  const g = new URLSearchParams(location.search).get("g");
  let data;
  try {
    data = await loadJSON("../../data/adversaries.json");
  } catch (err) {
    console.error(err);
    $("g-error").textContent = "Couldn't load the group. Please try refreshing the page.";
    $("g-error").hidden = false;
    return;
  }
  const group = findGroup(data, g);
  if (!group) { $("g-missing").hidden = false; return; }
  render(group, data);
}

init();
