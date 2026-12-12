// today.js: the Today page, a morning briefing (spec 007).
//
// Reads the same published data as the other pages and shows a summary:
// a headline from the latest Cyber Sitrep, four key numbers, three columns
// (newly exploited, Sitrep highlights, Breach Wire) and the monthly trend.
// All the deciding is in today-logic.js (tested); this file only draws.

import { el, numberFmt, formatDate, formatLongDate, formatShortDay, monthFmt, monthYearFmt, isoToDate, localToday, timeAgo, loadJSON, infoTip, enableInfoTips } from "./ui.js";
import { monthlyCounts } from "./stats.js";
import { teaserLabel, newsIndex } from "./sitrep-logic.js";
import {
  firstSentence, weekLine, weekEntries, newest, dueStatus, todayNumbers, wireBars, busiestMonth, stackWeekCount, stackButtonText, OVERDUE_HELP,
} from "./today-logic.js";
import { readStack } from "./stack-page.js";
import { normaliseCve } from "./cve-logic.js";
import { cleanWatch, todayPicks, matchesStack } from "./watch-logic.js";
import { radarItems, layout, radarCounts, radiusFor, RINGS, SECTORS } from "./radar-logic.js";
import { drawScope } from "./radar-draw.js";
import { cleanScores } from "./scores-logic.js";
import { scoreChips } from "./score-chips.js";

let radarDrawn = false; // spec 025: declared before init() runs (draw once)

enableInfoTips(); // tap/Escape behaviour for the (i) tips (spec 007 A1)

// Spec 019: the "Look up a CVE" box. The security policy blocks form submissions, so script opens the page.
document.getElementById("lookup-form")?.addEventListener("submit", (event) => {
  event.preventDefault();
  const input = document.getElementById("lookup-input");
  const error = document.getElementById("lookup-error");
  const id = normaliseCve(input.value);
  error.hidden = Boolean(id);
  error.textContent = id ? "" : "That isn't a CVE number (format: CVE-2026-12345).";
  if (id) location.href = `cve/?id=${encodeURIComponent(id)}`;
});
const $ = (id) => document.getElementById(id);

// Old links (bookmarks, feeds, Slack) pointed at the Radar on the front page:
// zelin.se/#CVE-…, #mystack, #stack=…  The Radar now lives at /exploited/.
// replace() keeps the Back button working (no extra history entry).
const OLD_RADAR_HASH = /^#(CVE-\d{4}-\d+|mystack|stack=.*)$/i;
if (OLD_RADAR_HASH.test(window.location.hash)) {
  window.location.replace(`exploited/${window.location.hash}`);
} else {
  init();
}

async function init() {
  const today = localToday();
  $("today-date").textContent = `${formatLongDate(today)} · Briefing`;
  // Spec 009: each part is drawn as soon as its own file arrives, so the headline
  // (from the Sitrep) never waits for the catalog, and one slow or missing file
  // doesn't hold up the rest. The catalog is the small slice built at deploy.
  const parts = [
    loadJSON("data/sitrep/index.json", { optional: true }).then(async (index) => {
      const sitrep = index?.issues?.[0] || null;
      renderHeadline(sitrep, today);
      await renderSitrep(sitrep, today);
    }),
    // Breach Wire: only the allow-listed index fields are ever read (spec 003 rule: no victim names).
    loadJSON("data/breachwire/index.json", { optional: true }).then((index) => {
      const bw = index?.issues?.[0] || null;
      renderWireNumbers(bw);
      renderWire(bw);
    }),
    loadJSON("data/kev-recent.json").then((kev) => {
      renderWeek(kev, today);
      renderKevNumbers(kev, today);
      renderKev(kev, today);
      renderTrend(kev, today);
      markInTheNews(); // spec 017: after the entries are on screen
    }),
    loadJSON("data/meta.json", { optional: true }).then(renderFreshness),
    Promise.all([loadJSON("data/watchlist.json", { optional: true }), loadJSON("data/scores.json", { optional: true }).catch(() => null)])
      .then(([watch, scores]) => renderWatch(watch, cleanScores(scores))).catch((err) => console.error(err)), // specs 023, 026: extra
  ];
  setupRadar(today); // spec 025 A2: in every look
  const results = await Promise.allSettled(parts);
  const failed = results.filter((r) => r.status === "rejected");
  if (failed.length) {
    failed.forEach((r) => console.error(r.reason));
    $("today-week").textContent = "Part of the briefing couldn't load. Please try again in a moment.";
  }
}

function renderHeadline(sitrep, today) {
  const headline = firstSentence(sitrep?.tldr);
  $("today-headline").textContent = headline || "This week in exploited vulnerabilities";
  $("today-headline").classList.toggle("today-hero__headline--long", (headline || "").length > 100);
  const link = $("today-sitrep-link");
  if (sitrep) {
    link.href = `sitrep/?d=${encodeURIComponent(sitrep.date)}`;
    link.textContent = sitrep.date === today ? "Read today's Sitrep" : `Read the latest Sitrep (${formatShortDay(sitrep.date)})`;
  } else {
    link.hidden = true;
  }
}

function renderWeek(kev, today) {
  $("today-week").textContent = weekLine(kev, today);
  const stack = readStack();
  // 007 A7: the hero button invites you to tick a stack, or shows this week's matches once you have one.
  $("today-stack-button").textContent = stackButtonText(stack.has, stack.has ? stackWeekCount(kev, stack.vendors, today) : 0);
  if (stack.has) {
    const mine = stackWeekCount(kev, stack.vendors, today);
    const total = weekEntries(kev, today).length;
    $("today-stack").replaceChildren(
      "Your stack (", el("strong", { text: stack.name }), `): ${mine} of this week's ${total} new ${total === 1 ? "entry" : "entries"}. `,
      el("a", { text: "See them", attrs: { href: "exploited/" } }));
    $("today-stack").hidden = false;
  }
}

function renderFreshness(meta) {
  if (meta?.catalogVersion) {
    $("today-fresh").replaceChildren("CISA catalog ", el("strong", { text: meta.catalogVersion }),
      meta.dateReleased ? `, released ${timeAgo(meta.dateReleased)}` : "");
  }
}

function renderKevNumbers(kev, today) {
  const n = todayNumbers(kev, null, today);
  $("glance-week").textContent = numberFmt.format(n.week);
  $("glance-month").textContent = numberFmt.format(n.month);
}

function renderWireNumbers(bw) {
  const n = todayNumbers([], bw, localToday());
  $("glance-claims").textContent = n.claims === null ? "–" : numberFmt.format(n.claims);
  if (bw?.window) $("glance-claims-label").textContent = `ransomware claims on ${formatShortDay(bw.window)}`;
  const sweden = $("glance-sweden");
  sweden.textContent = n.sweden === null ? "–" : numberFmt.format(n.sweden);
  sweden.classList.toggle("glance__n--alert", n.sweden > 0);
  sweden.classList.toggle("glance__n--ok", n.sweden === 0);
}


function renderKev(kev, today) {
  const items = newest(kev, 4).map((e, i) => {
    const due = dueStatus(e, today);
    // The due tag sits next to the link, not inside it: a button inside a link is invalid
    // and a tap on the (i) would also open the entry.
    const dueBox = el("span", { className: "today-due" }, [
      el("span", {
        className: due.overdue ? "today-item__due today-item__due--overdue" : "today-item__due",
        text: due.overdue ? "Overdue" : due.date ? `Due ${formatDate(due.date)}` : "",
      }),
    ]);
    if (due.overdue) dueBox.append(...infoTip(`due-tip-${i}`, "What does Overdue mean?", `${OVERDUE_HELP} Deadline: ${formatDate(due.date)}.`));
    return el("li", { className: "today-entry", attrs: { "data-cve": e.cveID } }, [
      el("a", { className: "today-item", attrs: { href: `exploited/#${encodeURIComponent(e.cveID)}` } }, [
        el("span", { className: "today-item__top" }, [
          el("span", { className: "today-item__left" }, [el("span", { className: "today-item__code", text: e.cveID })]),
        ]),
        el("span", { className: "today-item__title", text: e.vulnerabilityName }),
      ]),
      dueBox,
    ]);
  });
  $("today-kev").replaceChildren(...items);
}

// ---------- Spec 025: the radar (A2: in every look) ----------

/** Spec 025 A2: the radar shows in every look; it's drawn after the rest of Today, never delaying it. */
function setupRadar(today) {
  if (radarDrawn) return;
  radarDrawn = true;
  loadRadar(today).catch((err) => { radarDrawn = false; console.error(err); });
}

async function loadRadar(today) {
  const [kev, watch, index] = await Promise.all([
    loadJSON("data/kev-recent.json"),
    loadJSON("data/watchlist.json", { optional: true }).catch(() => null),
    loadJSON("data/breachwire/index.json", { optional: true }),
  ]);
  const latest = index?.issues?.[0]?.date;
  // Only the group names and counts are read (spec 003 rule: no victim names).
  const issue = latest ? await loadJSON(`data/breachwire/${encodeURIComponent(latest)}.json`, { optional: true }) : null;
  const items = layout(radarItems({ kev, watch: cleanWatch(watch), breach: issue && { date: issue.date, groups: issue.groups }, today }));
  drawRadar(items);
}

function drawRadar(items) {
  const KIND = { kev: "exploited", watch: "not yet exploited", gang: "gang" };
  drawScope($("crt-radar-scope"), items, {
    rings: RINGS.map((r) => radiusFor(r.age)),
    spokes: Object.values(SECTORS).map(([from]) => from),
    ariaLabel: `Threat radar: ${items.length} things from this week`,
    blipClass: (i) => `crt-radar__blip--${i.kind}`,
    labelClass: (i) => `crt-radar__label--${i.kind}`,
    kindText: (i) => (i.kind === "gang" ? `gang · ${i.hits} claims` : `${KIND[i.kind]} · ${i.age === 0 ? "today" : `${i.age}d ago`}`),
    mainText: (i) => (i.kind === "gang" ? i.name : `${i.id}${i.name ? ` · ${i.name}` : ""}`),
  });

  const counts = radarCounts(items);
  const HEADS = { kev: "exploited", watch: "not yet exploited", gang: "gangs" };
  $("crt-radar-legend").replaceChildren(...["kev", "watch", "gang"].map((kind) => el("li", { className: `crt-radar__key crt-radar__key--${kind}` }, [
    el("span", { text: kind === "gang" ? "gangs, size = claims" : HEADS[kind] }),
    el("span", { className: "crt-radar__count", text: String(counts[kind]) }),
  ])));
  // The fold-out: one short line per item, like a terminal listing; the full sentence stays its spoken name.
  const ages = (a) => (a === 0 ? "today" : a === 1 ? "1d ago" : `${a}d ago`);
  $("crt-radar-list").replaceChildren(...["kev", "watch", "gang"].map((kind) => {
    const mine = items.filter((i) => i.kind === kind);
    return el("section", { className: `crt-radar-list__group crt-radar-list__group--${kind}` }, [
      el("h3", { className: "crt-radar-list__head", text: `${HEADS[kind]} · ${mine.length}` }),
      mine.length
        ? el("ol", { className: "crt-radar-list__rows" }, mine.map((i) => el("li", {}, [
          el("a", { className: "crt-radar-list__row", attrs: { href: i.href, "aria-label": i.label } }, kind === "gang"
            ? [el("span", { className: "crt-radar-list__id", text: i.name }), el("span", { className: "crt-radar-list__age", text: `${i.hits} claims` })]
            : [el("span", { className: "crt-radar-list__id", text: i.id }), el("span", { className: "crt-radar-list__name", text: i.name }), el("span", { className: "crt-radar-list__age", text: ages(i.age) })]),
        ])))
        : el("p", { className: "crt-radar-list__none", text: "nothing this week" }),
    ]);
  }));
  $("crt-radar-more").hidden = false;
  $("crt-radar").hidden = false;
}

/** Spec 023: the newest few flaws on the watch list; the box stays hidden when there are none. */
function renderWatch(raw, scores = cleanScores(null)) {
  const watch = cleanWatch(raw);
  const picks = todayPicks(watch);
  if (!picks.length) return;
  const vendors = readStack().vendors;
  $("today-watch-list").replaceChildren(...picks.map((e) => {
    const tags = [el("span", { className: "today-item__code", text: e.cve })];
    if (matchesStack(e, vendors)) tags.push(el("span", { className: "badge badge--mine", text: "Your stack" }));
    tags.push(...scoreChips(scores.get(e.cve))); // spec 026
    return el("li", {}, [
      el("a", { className: "today-item", attrs: { href: `watch/#${encodeURIComponent(e.cve)}` } }, [
        el("span", { className: "today-item__top" }, [
          el("span", { className: "today-item__left" }, tags),
          el("span", { className: "today-item__due", text: `Since ${formatShortDay(e.since)}` }),
        ]),
        el("span", { className: "today-item__title", text: e.title }),
        ...(e.vendor ? [el("span", { className: "today-watch__vendor", text: [e.vendor, e.product].filter(Boolean).join(" · ") })] : []),
      ]),
    ]);
  }));
  const n = watch.entries.length;
  $("today-watch-more").textContent = n > picks.length ? `See all ${n} on the watch list →` : "See the watch list →";
  $("today-watch").hidden = false;
}

/** Spec 017: tag the KEV entries that a Cyber Sitrep mentioned. Extra: the page works without it. */
async function markInTheNews() {
  try {
    const news = newsIndex(await loadJSON("data/cve-news.json", { optional: true }));
    for (const li of document.querySelectorAll("#today-kev .today-entry[data-cve]")) {
      if (news.has(li.dataset.cve)) {
        li.querySelector(".today-item__left").append(el("span", { className: "badge badge--news", text: "In the news" }));
      }
    }
  } catch (err) {
    console.error(err);
  }
}

async function renderSitrep(sitrep, today) {
  const list = $("today-sitrep");
  if (!sitrep) {
    $("sitrep-meta").textContent = "No Sitrep has been published yet.";
    $("sitrep-more").hidden = true;
    return;
  }
  const href = `sitrep/?d=${encodeURIComponent(sitrep.date)}`;
  $("sitrep-more").href = href;
  $("sitrep-more").textContent = `All ${sitrep.items} items →`;
  $("sitrep-meta").textContent = sitrep.date === today
    ? `${teaserLabel(sitrep.date, today)} · ${sitrep.items} items`
    : `No Sitrep yet today. From ${formatShortDay(sitrep.date)}:`;
  const issue = await loadJSON(`data/sitrep/${encodeURIComponent(sitrep.date)}.json`, { optional: true });
  const titles = (issue?.items || []).slice(0, 3).map((item) => String(item.title || "")).filter(Boolean);
  list.replaceChildren(...titles.map((title) =>
    el("li", {}, [el("a", { className: "today-item", attrs: { href } }, [el("span", { className: "today-item__title", text: title })])])));
}

function renderWire(bw) {
  if (!bw) {
    $("bw-meta").textContent = "No Breach Wire issue has been published yet.";
    $("bw-more").hidden = true;
    return;
  }
  $("col-bw").textContent = `Breach Wire №${bw.issue}`;
  $("bw-meta").textContent = `Leak-site claims from ${formatLongDate(bw.window)} (UTC). Claims, not confirmed breaches.`;
  $("bw-more").href = `breaches/?d=${encodeURIComponent(bw.date)}`;
  $("bw-bars").replaceChildren(...wireBars(bw).map((bar) => {
    const fill = el("span", { className: "today-bar__fill" });
    fill.style.width = `${Math.round(bar.ratio * 100)}%`;
    return el("div", { className: "today-bar" }, [
      el("span", { className: "today-bar__label", text: bar.label }),
      el("span", { className: "today-bar__track" }, [fill]),
      el("span", { className: "today-bar__n", text: numberFmt.format(bar.n) }),
    ]);
  }));
  const sweden = $("bw-sweden");
  const hit = Number(bw.sweden) > 0;
  sweden.textContent = hit ? `Sweden: ${bw.sweden} claimed` : "Sweden: no claims";
  sweden.className = hit ? "chip chip--alert" : "chip chip--ok";
  sweden.hidden = false;
}

function renderTrend(kev, today) {
  const months = monthlyCounts(kev, today, 12);
  const busiest = busiestMonth(months);
  const current = months[months.length - 1];
  if (busiest) {
    $("trend-note").textContent =
      `Busiest: ${monthYearFmt.format(isoToDate(busiest.month))} (${busiest.count}). This month so far: ${current.count}.`;
  }
  const top = Math.max(1, ...months.map((m) => m.count));
  $("today-chart").replaceChildren(...months.map((m, i) => {
    const isCurrent = i === months.length - 1;
    const isBusiest = busiest && m.month === busiest.month;
    const bar = el("span", { className: `today-chart__bar${isCurrent ? " today-chart__bar--current" : isBusiest ? " today-chart__bar--busiest" : ""}` });
    bar.style.height = `${Math.round((m.count / top) * 100)}%`;
    return el("div", { className: "today-chart__col", attrs: { title: `${monthYearFmt.format(isoToDate(m.month))}: ${m.count} added` } }, [
      el("span", { className: "today-chart__n", text: String(m.count) }),
      el("span", { className: "today-chart__plot" }, [bar]),
      el("span", { className: "today-chart__label", text: monthFmt.format(isoToDate(m.month)) }),
    ]);
  }));
  $("today-chart").setAttribute("aria-label", months.map((m) => `${monthFmt.format(isoToDate(m.month))} ${m.count}`).join(", "));
  $("today-chart").setAttribute("role", "img");
}
