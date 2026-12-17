// group.js: one group's profile (spec 018), chosen by ?g=<key>. Reads only the site's own
// adversaries.json and My stack (this browser). No victim names exist in the data.
import { el, svgEl, formatDate, formatShortDay, numberFmt, loadJSON, externalLink, debounce, SITE_LOCALE, canonicalUrl, setCanonical } from "../../ui.js";
import { findGroup, stackCves, targetsStack, TYPE_LABEL, risingLine, attributionLine,
  dailySlots, peakDay, dailySummary, rankLine, monthKeys } from "../../adversaries-logic.js";
import { readStack } from "../../stack-page.js";

const $ = (id) => document.getElementById(id);
const ISSUES_SHOWN = 12;
const attackUrl = (id) => `https://attack.mitre.org/techniques/${id.replace(".", "/")}/`;

function fact(label, value) {
  return el("div", {}, [el("dt", { text: label }), el("dd", { text: value })]);
}

// Month names in the site's language, never the browser's (site rule, tests/site.test.mjs).
const monthFmt = new Intl.DateTimeFormat(SITE_LOCALE, { month: "long", timeZone: "UTC" });
const monthName = (ym) => monthFmt.format(new Date(`${ym}-01T00:00:00Z`));

/** Spec 020: claims per day for the last 60 days; empty days stay visible as a thin line. */
function dailyChart(group, to) {
  const slots = dailySlots(group.daily, to);
  const peak = peakDay(slots);
  // Bars sized to the space available, so the dates stay readable on a phone (5–10 px per day).
  const step = Math.max(5, Math.min(10, Math.floor((($("g-chart").clientWidth || 598) + 2) / slots.length)));
  const gap = step >= 8 ? 2 : 1, w = step - gap, h = 96, top = 18, bottom = 22;
  const width = slots.length * (w + gap) - gap;
  const svg = svgEl("svg", { class: "actor-chart__svg", viewBox: `0 0 ${width} ${top + h + bottom}`, width, height: top + h + bottom,
    role: "img", "aria-label": dailySummary(slots, formatShortDay) });
  const max = Math.max(1, peak?.claims ?? 0);
  slots.forEach((s, i) => {
    const x = i * (w + gap);
    if (!s.claims) {
      svg.append(svgEl("rect", { class: "actor-daily__empty", x, y: top + h - 1, width: w, height: 1 }));
      return;
    }
    const bh = Math.max(2, Math.round((s.claims / max) * h));
    svg.append(svgEl("rect", { class: "actor-bar", x, y: top + h - bh, width: w, height: bh, rx: 1.5 }, ));
    if (s === peak) svg.append(svgEl("text", { class: "actor-chart__value", x: x + w / 2, y: top + h - bh - 5, "text-anchor": "middle" }, String(s.claims)));
  });
  for (const i of [0, Math.floor((slots.length - 1) / 2), slots.length - 1]) {
    const anchor = i === 0 ? "start" : i === slots.length - 1 ? "end" : "middle";
    const x = i === 0 ? 0 : i === slots.length - 1 ? width : i * (w + gap) + w / 2;
    svg.append(svgEl("text", { class: "actor-chart__label", x, y: top + h + 17, "text-anchor": anchor }, formatShortDay(slots[i].date)));
  }
  return svg;
}

function rows(list) {
  if (!list.length) return [el("li", { className: "muted", text: "Not recorded." })];
  const max = Math.max(...list.map((r) => r.days));
  return list.map((r) => el("li", { className: "actor-row" }, [
    el("span", { className: "actor-row__name", text: r.name }),
    (() => {
      const svg = svgEl("svg", { class: "actor-row__bar", viewBox: "0 0 100 8", preserveAspectRatio: "none", "aria-hidden": "true" });
      svg.append(svgEl("rect", { class: "actor-row__track", x: 0, y: 0, width: 100, height: 8, rx: 4 }));
      svg.append(svgEl("rect", { class: "actor-bar", x: 0, y: 0, width: Math.max(4, (100 * r.days) / max), height: 8, rx: 4 }));
      return svg;
    })(),
    el("span", { className: "actor-row__n", text: `${r.days} day${r.days === 1 ? "" : "s"}` }),
  ]));
}

function renderHowIn(group, vendors) {
  const mine = stackCves(group, vendors);
  if (group.cves?.length) {
    $("g-cves").replaceChildren(...group.cves.map((c) => el("li", { className: "actor-cve" }, [
      el("span", { className: "actor-cve__id mono", text: c.id }),
      el("span", { className: "actor-cve__what", text: `${c.vendor} ${c.product}` }),
      ...(mine.has(c.id) ? [el("span", { className: "badge badge--mine", text: "Your stack" })] : []),
      el("a", { className: "actor-cve__link", text: "Look up →", attrs: { href: `../../cve/?id=${encodeURIComponent(c.id)}`, "aria-label": `Look up ${c.id}` } }),
    ])));
    $("g-cves-wrap").hidden = false;
  }
  if (group.techniques?.length) {
    $("g-tech").replaceChildren(...group.techniques.map((t) => el("li", { className: "chip actor-tech__chip" }, [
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
  // Spec 024: the address of this profile.
  setCanonical(canonicalUrl("adversaries/group/", "g", group.key));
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

  // Spec 020: lead with what the card can't show: where it ranks, and day-by-day activity.
  const { now, before } = monthKeys(data.to);
  const ranks = group.ranks ?? {};
  $("g-facts").replaceChildren(
    fact(`Rank in ${monthName(now)} (so far)`, rankLine(ranks[now])),
    fact(`Rank in ${monthName(before)}`, rankLine(ranks[before])),
    fact(`Share of all claims in ${monthName(now)}`, ranks[now] ? `${ranks[now].share.toFixed(1)} %` : "–"),
    fact("Days with claims", numberFmt.format(group.days)),
    fact("First and last seen", `${formatDate(group.firstSeen)} – ${formatDate(group.lastSeen)}`));
  $("g-chart-note").textContent = `Counted on the day the claims were posted. Rank and share are worked out exactly as in Trends. Newest day: ${formatDate(data.to)}.`;

  renderHowIn(group, vendors);

  $("g-sectors").replaceChildren(...rows(group.sectors));
  $("g-countries").replaceChildren(...rows(group.countries));
  renderNews(group);
  const shown = group.issues.slice(0, ISSUES_SHOWN);
  const drawChart = () => $("g-chart").replaceChildren(dailyChart(group, data.to));
  $("g-issues").replaceChildren(
    document.createTextNode(`Named in ${group.issues.length} issue${group.issues.length === 1 ? "" : "s"}: `),
    ...dateLinks(shown, (d) => `../../breaches/?d=${encodeURIComponent(d)}`),
    ...(group.issues.length > ISSUES_SHOWN ? [el("span", { className: "muted", text: ` and ${group.issues.length - ISSUES_SHOWN} earlier` })] : []));
  $("g-profile").hidden = false;
  drawChart(); // after the profile is shown, so the chart can measure its width
  window.addEventListener("resize", debounce(drawChart, 150));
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
