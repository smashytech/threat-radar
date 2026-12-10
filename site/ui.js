// ui.js: small helpers shared by the Radar page and the Sitrep page.
//
// SECURITY RULE: el() puts text on the page with textContent, which the
// browser always treats as plain characters, never as HTML. Every page builds
// its DOM through these helpers. tests/site.test.mjs fails the build if any
// site file uses an HTML-injection API.

export const SVG_NS = "http://www.w3.org/2000/svg";

/** Create an element. Text goes in via textContent, which is always safe. */
export function el(tag, { className, text, attrs } = {}, children = []) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  if (attrs) for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

/** Create an SVG element (SVG needs its own namespace). */
export function svgEl(tag, attrs = {}, text) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  if (text !== undefined) node.textContent = text;
  return node;
}

/** Only real, encrypted web links become clickable (spec 008: https only).
 *  Blocks tricks like "javascript:" URLs and links with a user name or password in them. */
export function safeWebUrl(text) {
  try {
    const url = new URL(String(text).trim());
    return url.protocol === "https:" && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

/** A link that opens in a new tab and can't control this page (or null if the URL is unsafe). */
export function externalLink(text, url, className) {
  const href = safeWebUrl(url);
  if (!href) return el("span", { className, text });
  return el("a", { className, text, attrs: { href, target: "_blank", rel: "noopener noreferrer" } });
}

export function localToday() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function isoToDate(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, (m || 1) - 1, d || 1));
}

export function daysBetween(fromIso, toIso) {
  return Math.round((isoToDate(toIso) - isoToDate(fromIso)) / 86400000);
}

// The site is written in British English, so dates and numbers follow it too,
// whatever language the visitor's browser uses (otherwise a Swedish browser shows
// "söndag 8 november" in the middle of English text). Tested in tests/ui.test.mjs.
export const SITE_LOCALE = "en-GB";

// ---------- Canonical address (spec 024) ----------
export const SITE_URL = "https://zelin.se/";

/** The page's real address: the issue or profile asked for (?d= / ?g=), or the bare page. */
export function canonicalUrl(path, key, value) {
  return value ? `${SITE_URL}${path}?${key}=${encodeURIComponent(value)}` : `${SITE_URL}${path}`;
}

/** Set the one canonical link for what's on screen. Only these script-driven pages do this; the HTML has none. */
export function setCanonical(href) {
  let link = document.querySelector('link[rel="canonical"]');
  if (!link) {
    link = document.createElement("link");
    link.rel = "canonical";
    document.head.append(link);
  }
  link.href = href;
}
export const numberFmt = new Intl.NumberFormat(SITE_LOCALE);
const dateFmt = new Intl.DateTimeFormat(SITE_LOCALE, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
const longDateFmt = new Intl.DateTimeFormat(SITE_LOCALE, { weekday: "long", year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
const shortDayFmt = new Intl.DateTimeFormat(SITE_LOCALE, { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" });
export const monthFmt = new Intl.DateTimeFormat(SITE_LOCALE, { month: "short", timeZone: "UTC" });
export const monthYearFmt = new Intl.DateTimeFormat(SITE_LOCALE, { month: "long", year: "numeric", timeZone: "UTC" });
const relFmt = new Intl.RelativeTimeFormat(SITE_LOCALE, { numeric: "auto" });

export const formatDate = (iso) => dateFmt.format(isoToDate(iso));
export const formatLongDate = (iso) => longDateFmt.format(isoToDate(iso));
export const formatShortDay = (iso) => shortDayFmt.format(isoToDate(iso));

export function timeAgo(isoDateTime) {
  const seconds = (new Date(isoDateTime).getTime() - Date.now()) / 1000;
  if (!Number.isFinite(seconds)) return "";
  for (const [unit, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) {
    if (Math.abs(seconds) >= size) return relFmt.format(Math.round(seconds / size), unit);
  }
  return "just now";
}

export function debounce(fn, wait) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), wait); };
}

export async function loadJSON(path, { optional = false } = {}) {
  try {
    const response = await fetch(path, { cache: "no-cache" });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return await response.json();
  } catch (err) {
    if (optional) return null;
    throw err;
  }
}

// ---------- (i) info tips (spec 007 A1; shared with Breaches → Trends, spec 013) ----------

/**
 * A small (i) button with a bubble that shows on hover, keyboard focus or tap.
 * `content` is text or a list of nodes (always built with el(), never HTML).
 * Call enableInfoTips() once per page for tap-to-toggle and Escape.
 */
export function infoTip(id, label, content, { className = "" } = {}) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  for (const [tag, attrs] of [["circle", { cx: 8, cy: 8, r: 7 }], ["path", { d: "M8 7v4.5" }], ["circle", { cx: 8, cy: 4.6, r: 0.9, class: "info-tip__dot" }]]) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    svg.append(node);
  }
  const button = el("button", { className: `info-tip ${className}`.trim(), attrs: { type: "button", "aria-label": label, "aria-expanded": "false", "aria-describedby": id } }, [svg]);
  const bubble = typeof content === "string"
    ? el("span", { className: "info-tip__bubble", text: content, attrs: { id, role: "tooltip" } })
    : el("span", { className: "info-tip__bubble", attrs: { id, role: "tooltip" } }, content);
  return [button, bubble];
}

let infoTipsEnabled = false;
/** Tap or click toggles a tip (phones have no hover); clicking elsewhere or Escape closes it. */
export function enableInfoTips() {
  if (infoTipsEnabled) return;
  infoTipsEnabled = true;
  const closeTips = (except) => {
    for (const b of document.querySelectorAll('.info-tip[aria-expanded="true"]')) if (b !== except) b.setAttribute("aria-expanded", "false");
  };
  document.addEventListener("click", (event) => {
    if (event.target.closest?.(".info-tip__bubble")) return; // clicks inside an open bubble (its link) keep it open
    const button = event.target.closest?.(".info-tip");
    closeTips(button);
    if (button) button.setAttribute("aria-expanded", button.getAttribute("aria-expanded") === "true" ? "false" : "true");
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    const open = document.querySelector('.info-tip[aria-expanded="true"]');
    if (open) { open.setAttribute("aria-expanded", "false"); open.focus(); }
  });
}
