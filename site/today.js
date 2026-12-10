// today.js: the Today page, a morning briefing (spec 007).
//
// Reads the same published data as the other pages and shows a summary:
// a headline from the latest Cyber Sitrep, four key numbers, three columns
// (newly exploited, Sitrep highlights, Breach Wire) and the monthly trend.
// All the deciding is in today-logic.js (tested); this file only draws.

import { el, numberFmt, formatDate, formatLongDate, formatShortDay, monthFmt, monthYearFmt, isoToDate, localToday, timeAgo, loadJSON, svgEl, infoTip, enableInfoTips } from "./ui.js";
import { monthlyCounts } from "./stats.js";
import { teaserLabel, newsIndex } from "./sitrep-logic.js";
import {
  firstSentence, weekLine, weekEntries, newest, dueStatus, todayNumbers, wireBars, busiestMonth, stackWeekCount, OVERDUE_HELP,
} from "./today-logic.js";
import { readStack } from "./stack-page.js";
import { normaliseCve } from "./cve-logic.js";
import { cleanWatch, todayPicks, matchesStack } from "./watch-logic.js";
import { radarItems, layout, radarCounts, radiusFor, RINGS, SECTORS, SCOPE } from "./radar-logic.js";

let radarDrawn = false; // spec 025: declared before init() runs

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
    loadJSON("data/watchlist.json", { optional: true }).then(renderWatch).catch((err) => console.error(err)), // spec 023: extra
  ];
  setupRadar(today); // spec 025: only draws once the Terminal look is on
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

// ---------- Spec 025: the radar (Terminal look only) ----------

/** Draw the radar when Terminal is on now, or the first time it's switched on. Nothing is loaded before that. */
function setupRadar(today) {
  const html = document.documentElement;
  const draw = () => {
    if (radarDrawn || html.getAttribute("data-look") !== "terminal") return;
    radarDrawn = true;
    loadRadar(today).catch((err) => { radarDrawn = false; console.error(err); });
  };
  draw();
  new MutationObserver(draw).observe(html, { attributes: true, attributeFilter: ["data-look"] });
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
  const pad = 14;
  const svg = svgEl("svg", { class: "crt-radar__svg", viewBox: `${-SCOPE - pad} ${-SCOPE - pad} ${2 * (SCOPE + pad)} ${2 * (SCOPE + pad)}`,
    role: "group", "aria-label": `Threat radar: ${items.length} things from this week` });
  svg.append(svgEl("circle", { class: "crt-radar__glass", r: SCOPE }));
  for (const ring of RINGS) svg.append(svgEl("circle", { class: "crt-radar__ring", r: radiusFor(ring.age) }));
  for (const [from] of Object.values(SECTORS)) {
    const a = (from * Math.PI) / 180;
    svg.append(svgEl("line", { class: "crt-radar__spoke", x1: 0, y1: 0, x2: SCOPE * Math.cos(a), y2: SCOPE * Math.sin(a) }));
  }
  const beamEnd = (-40 * Math.PI) / 180;
  const sweep = svgEl("g", { class: "crt-radar__sweep", "aria-hidden": "true" });
  sweep.append(
    svgEl("path", { class: "crt-radar__beam", d: `M0 0 L${SCOPE} 0 A${SCOPE} ${SCOPE} 0 0 0 ${SCOPE * Math.cos(beamEnd)} ${SCOPE * Math.sin(beamEnd)} Z` }),
    svgEl("line", { class: "crt-radar__arm", x1: 0, y1: 0, x2: SCOPE, y2: 0 }),
  );
  svg.append(sweep, svgEl("circle", { class: "crt-radar__hub", r: 1.6 }));

  const scope = $("crt-radar-scope");
  const label = el("div", { className: "crt-radar__label", attrs: { "aria-hidden": "true" } });
  label.hidden = true;
  const KIND = { kev: "exploited", watch: "not yet exploited", gang: "gang" };
  for (const item of items) {
    const blip = svgEl("a", { class: `crt-radar__blip crt-radar__blip--${item.kind}`, href: item.href, "aria-label": item.label });
    blip.append(svgEl("circle", { class: "crt-radar__hit", cx: item.x, cy: item.y, r: Math.max(6, item.size + 3) }),
      svgEl("circle", { class: "crt-radar__dot", cx: item.x, cy: item.y, r: item.size }));
    const show = () => {
      label.className = `crt-radar__label crt-radar__label--${item.kind}`;
      label.replaceChildren(el("span", { className: "crt-radar__label-kind", text: item.kind === "gang" ? `gang · ${item.hits} claims` : `${KIND[item.kind]} · ${item.age === 0 ? "today" : `${item.age}d ago`}` }),
        document.createTextNode(item.kind === "gang" ? item.name : `${item.id}${item.name ? ` · ${item.name}` : ""}`));
      const box = scope.getBoundingClientRect();
      const fx = (item.x + SCOPE + pad) / (2 * (SCOPE + pad));
      const fy = (item.y + SCOPE + pad) / (2 * (SCOPE + pad));
      label.hidden = false;
      // Keep the label inside the scope's box: to the left of blips on the right half, below blips in the top half.
      const left = fx > 0.5 ? fx * box.width - label.offsetWidth - 10 : fx * box.width + 10;
      const top = fy < 0.5 ? fy * box.height + 10 : fy * box.height - label.offsetHeight - 10;
      label.style.left = `${Math.max(0, left)}px`;
      label.style.top = `${Math.max(0, top)}px`;
    };
    const hide = () => { label.hidden = true; };
    blip.addEventListener("mouseenter", show);
    blip.addEventListener("focus", show);
    blip.addEventListener("mouseleave", hide);
    blip.addEventListener("blur", hide);
    svg.append(blip);
  }
  scope.replaceChildren(svg, label);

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
function renderWatch(raw) {
  const watch = cleanWatch(raw);
  const picks = todayPicks(watch);
  if (!picks.length) return;
  const vendors = readStack().vendors;
  $("today-watch-list").replaceChildren(...picks.map((e) => {
    const tags = [el("span", { className: "today-item__code", text: e.cve })];
    if (matchesStack(e, vendors)) tags.push(el("span", { className: "badge badge--mine", text: "Your stack" }));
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
