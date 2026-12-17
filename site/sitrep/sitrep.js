// sitrep.js: the Cyber Sitrep page.
//
// Flow: load the index → pick the issue from ?d= → draw the issue, the week's day tabs and the archive
//       → load KEV data and add "In KEV" badges to matching CVEs → load scores and add severity chips.
// Spec 027: laid out as a front page (lead + action box, emerging strip, card grid, archive below).
// My stack (spec 004): KEV chips in the visitor's stack get a "Your stack" tag,
// and stories naming a ticked vendor get "Mentions <vendor>" tags.
//
// Issue text was written by an AI from web sources, so it's untrusted. It is
// only ever placed on the page as text (el() / textContent), and links go
// through safeWebUrl() via externalLink(). See ui.js.

import { shareButton } from "../share.js";
import { sitrepItemShareText, sitrepIssueShareText } from "../share-logic.js";
import { el, externalLink, formatDate, formatShortDay, loadJSON, canonicalUrl, setCanonical, SITE_LOCALE } from "../ui.js";
import { pickIssueDate, kevSet, ransomSet, markCves, isActionNeeded, isoWeek, weekTabs, adjacentWeeks, splitActions, cleanTitle, topCvss } from "../sitrep-logic.js";
import { cleanScores, cvssText, cvssBand, CVSS_HELP } from "../scores-logic.js";
import { inStack, mentionedVendors } from "../stack-logic.js";
import { readStack, renderStackLine } from "../stack-page.js";
import { renderGroupedArchive, issueCount } from "../archive.js";

const $ = (id) => document.getElementById(id);
const NVD = "https://nvd.nist.gov/vuln/detail/";
const stack = readStack();
const headDate = new Intl.DateTimeFormat(SITE_LOCALE, { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const yearOf = (iso) => iso.slice(0, 4);

async function init() {
  let issues = [];
  renderStackLine($("stack-line"), stack, "../exploited/#mystack");
  try {
    const index = await loadJSON("../data/sitrep/index.json", { optional: true });
    issues = index && Array.isArray(index.issues) ? index.issues : [];
    const pick = pickIssueDate(window.location.search, issues);
    renderArchive(issues, pick.date);
    // Someone who asked for a particular issue is browsing the archive: show it open.
    if (pick.status === "requested" || location.hash === "#archive-section") $("archive-box").open = true;
    $("archive-link").addEventListener("click", () => { $("archive-box").open = true; });

    if (pick.status === "none") {
      $("issue-line").textContent = "No issues published yet.";
      showNotice("The first Sitrep will appear here on the next weekday morning.");
      return;
    }
    if (pick.status === "unknown") {
      showNotice(`There's no Sitrep for “${pick.requested}”. Showing the latest issue instead.`);
    }

    // Safe to build this path: pick.date is a well-formed date that is listed in the index.
    const issue = await loadJSON(`../data/sitrep/${pick.date}.json`);
    renderIssue(issue);
    renderDays(pick.date, issues.map((i) => i.date));

    const [kev, scores] = await Promise.all([
      loadJSON("../data/kev.json", { optional: true }),
      loadJSON("../data/scores.json", { optional: true }).catch(() => null),
    ]);
    if (kev) applyKev(kev);
    if (scores) applyScores(cleanScores(scores));
  } catch (err) {
    console.error(err);
    $("issue-line").textContent = "Couldn't load the Sitrep. Please try refreshing the page.";
  }
}

function showNotice(text) {
  $("notice").textContent = text;
  $("notice").hidden = false;
}

// ---------- Issue ----------

function renderIssue(issue) {
  const items = issue.items || [];
  const emerging = issue.emerging || [];
  document.title = `Cyber Sitrep ${formatShortDay(issue.date)}: Threat Radar`;
  // Spec 024: the address of what's on screen: the asked-for issue, else the bare page.
  setCanonical(canonicalUrl("sitrep/", "d", new URLSearchParams(location.search).get("d") === issue.date ? issue.date : null));

  $("sf-week").textContent = `Cyber Sitrep · Week ${isoWeek(issue.date)}`;
  $("issue-heading").textContent = headDate.format(new Date(`${issue.date}T00:00:00Z`));
  $("issue-line").textContent = `${yearOf(issue.date)} · ${items.length} incidents · ${emerging.length} emerging threats`;

  $("tldr").textContent = issue.tldr;
  $("issue-share").replaceChildren(shareButton(() => sitrepIssueShareText(issue),
    { title: `Cyber Sitrep ${formatShortDay(issue.date)}`, label: "Share this issue", what: "this issue" }));
  $("tldr-box").hidden = false;

  const needed = isActionNeeded(issue.action);
  const steps = splitActions(issue.action);
  $("action-h").textContent = needed ? "⚠ Action needed today" : "No action needed";
  $("action-box").classList.toggle("sf-action--needed", needed);
  $("action").replaceChildren(steps.length > 1
    ? el("ol", { className: "sf-action__list" }, steps.map((step) => el("li", { text: step })))
    : el("p", { className: "sf-action__text", text: steps[0] || "" }));
  $("action-box").hidden = false;

  $("emerging").replaceChildren(...emerging.map(emergingItem));
  $("emerging-section").hidden = emerging.length === 0;

  $("items-h").textContent = items.length === 10 ? "Top 10" : "Top incidents";
  $("items").replaceChildren(...items.map((entry, i) => card(entry, i + 1, issue.date)));
  $("items-section").hidden = items.length === 0;
  // Spec 028: a shared link ends in #item-n; the cards exist only now, so scroll to it ourselves.
  const target = /^#item-\d+$/.test(location.hash) && document.getElementById(location.hash.slice(1));
  if (target) { target.scrollIntoView(); target.classList.add("sf-card--target"); }
}

/** The week's day tabs, with previous/next week links (spec 027). */
function renderDays(selected, dates) {
  const tabs = weekTabs(selected, dates).map((t) => {
    const label = [el("span", { className: "sf-day__name", text: t.day }), el("span", { className: "sf-day__num", text: String(t.num) })];
    const node = t.has
      ? el("a", { className: "sf-day", attrs: { href: `?d=${t.date}`, ...(t.current ? { "aria-current": "page" } : {}), "aria-label": formatShortDay(t.date) } }, label)
      : el("span", { className: "sf-day sf-day--empty", attrs: { "aria-label": `${formatShortDay(t.date)}: no issue` } }, label);
    return el("li", {}, [node]);
  });
  $("day-tabs").replaceChildren(...tabs);
  const { prev, next } = adjacentWeeks(selected, dates);
  for (const [id, date] of [["prev-week", prev], ["next-week", next]]) {
    $(id).hidden = !date;
    if (date) $(id).setAttribute("href", `?d=${date}`);
  }
  $("sf-days").hidden = false;
}

function meta(entry) {
  const parts = [el("span", { className: "sf-meta__source", text: entry.source })];
  if (entry.published) parts.push(document.createTextNode(` · ${formatDate(entry.published)}`));
  return parts;
}

function emergingItem(entry) {
  return el("li", { className: "sf-emerging__item" }, [
    el("p", { className: "sf-emerging__kicker" }, [el("span", { className: "sf-emerging__tag", text: "Emerging" }), document.createTextNode(" · "), ...meta(entry)]),
    el("h3", { className: "sf-emerging__title", text: cleanTitle(entry.title).title }),
    el("p", { className: "sf-emerging__desc", text: entry.description }),
    el("p", { className: "sf-emerging__link" }, [externalLink("Read the source ↗", entry.url, "story__source")]),
  ]);
}

function card(entry, number, date) {
  const { title, notYetExploited, nordic } = cleanTitle(entry.title);
  const tags = el("p", { className: "sf-card__tags" });
  if (nordic) tags.append(el("span", { className: "badge badge--nordic", text: `${nordic.flag} ${nordic.name}` }));
  if (notYetExploited) {
    tags.append(el("span", { className: "badge badge--notyet", text: "Not yet exploited",
      attrs: { title: "A critical flaw with no known exploitation yet: patch before attackers start." } }));
  }
  tags.dataset.cves = (entry.cves || []).join(" ");
  tags.hidden = !tags.childElementCount;

  const cves = el("p", { className: "story__cves" });
  cves.dataset.cves = (entry.cves || []).join(" ");
  cves.append(...markCves(entry.cves, null).map(cveChip));
  cves.hidden = !(entry.cves || []).length;

  // "Mentions", not "Affects": a vendor being named doesn't mean your setup is hit.
  const mentions = stack.has ? mentionedVendors(`${entry.title} ${entry.description}`, stack.vendors) : [];
  const mine = el("p", { className: "story__mentions" },
    mentions.map((vendor) => el("span", { className: "badge badge--mine", text: `Mentions ${vendor}` })));
  mine.hidden = mentions.length === 0;

  const share = el("p", { className: "sf-card__share" }, [shareButton(() => sitrepItemShareText(entry, date, number),
    { title: title, what: `item ${number}` })]);

  return el("li", { className: "sf-card", attrs: { id: `item-${number}` } }, [
    el("p", { className: "sf-card__meta" }, [
      el("span", { className: "sf-card__num", text: String(number).padStart(2, "0") }),
      el("span", { className: "sf-card__src" }, [externalLink(`${entry.source} ↗`, entry.url, "story__source"),
        ...(entry.published ? [document.createTextNode(` · ${formatDate(entry.published)}`)] : [])]),
    ]),
    el("h3", { className: "sf-card__title", text: title }),
    el("p", { className: "sf-card__desc", text: entry.description }),
    tags,
    cves,
    mine,
    share,
  ]);
}

/** Spec 027: once scores load, add the highest severity among each card's CVEs. */
function applyScores(scores) {
  for (const tags of document.querySelectorAll(".sf-card__tags")) {
    const best = topCvss(tags.dataset.cves ? tags.dataset.cves.split(" ") : [], scores);
    if (!best) continue;
    tags.append(el("span", { className: `score score--${cvssBand(best.sev)}`, text: cvssText(best), attrs: { title: CVSS_HELP } }));
    tags.hidden = false;
  }
}

/** A CVE chip: links to the Radar entry if it's in KEV, otherwise to NVD. */
function cveChip({ cve, inKev, ransom, mine }) {
  if (inKev) {
    const parts = [el("span", { className: "mono", text: cve }), el("span", { className: "cve-chip__tag", text: "In KEV" })];
    if (ransom) parts.push(el("span", { className: "cve-chip__tag cve-chip__tag--ransom", text: "Ransomware" })); // spec 017
    if (mine) parts.push(el("span", { className: "cve-chip__tag cve-chip__tag--mine", text: "Your stack" }));
    return el("a", {
      className: mine ? "cve-chip cve-chip--kev cve-chip--mine" : "cve-chip cve-chip--kev",
      attrs: { href: `../exploited/#${encodeURIComponent(cve)}`, title: "In CISA's Known Exploited Vulnerabilities catalog. Open it on the Exploited page." },
    }, parts);
  }
  return el("a", {
    className: "cve-chip",
    attrs: { href: NVD + encodeURIComponent(cve), target: "_blank", rel: "noopener noreferrer", title: "Not in KEV. Open on NVD." },
  }, [el("span", { className: "mono", text: cve })]);
}

/** Once KEV data has loaded, redraw every CVE chip with its KEV status (AC-5) and stack match. */
function applyKev(kevEntries) {
  const kev = kevSet(kevEntries);
  const ransom = ransomSet(kevEntries);
  const mine = new Set(stack.has ? kevEntries.filter((e) => inStack(e, stack.vendors)).map((e) => e.cveID) : []);
  for (const holder of document.querySelectorAll(".story__cves")) {
    const cves = holder.dataset.cves ? holder.dataset.cves.split(" ") : [];
    holder.replaceChildren(...markCves(cves, kev, ransom).map((chip) => cveChip({ ...chip, mine: mine.has(chip.cve) })));
  }
}

// ---------- Archive ----------

function renderArchive(issues, selected) {
  const row = (issue) => {
    const link = el("a", { className: "archive__item", attrs: { href: `?d=${encodeURIComponent(issue.date)}` } }, [
      el("span", { className: "archive__date", text: formatShortDay(issue.date) }),
      el("span", { className: "archive__meta", text: `${issue.items} items${issue.actionNeeded ? " · action needed" : ""}` }),
      el("span", { className: "archive__tldr", text: issue.tldr }),
    ]);
    if (issue.date === selected) link.setAttribute("aria-current", "page");
    return el("li", {}, [link]);
  };
  // H8: the newest 7 as a list, older issues in month groups.
  renderGroupedArchive($("archive"), issues, selected, row, (month) => {
    const action = month.filter((i) => i.actionNeeded).length;
    return `${issueCount(month.length)}${action ? ` · ${action} with action needed` : ""}`;
  });
  if (!issues.length) $("archive").replaceChildren(el("li", { className: "muted", text: "No issues yet." }));
  $("archive-count").textContent = issues.length ? `(${issueCount(issues.length)})` : "";
}

init();
