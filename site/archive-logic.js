// archive-logic.js: Housekeeping H8. The Breach Wire and Sitrep archives show the newest
// issues as a list and everything older in month groups (and year groups for earlier years).
import { SITE_LOCALE } from "./ui.js";

export const FLAT = 7;
const monthFmt = new Intl.DateTimeFormat(SITE_LOCALE, { month: "long", year: "numeric", timeZone: "UTC" });

/** "2026-11" → "November 2026", in the site's language (never the browser's). */
export function monthLabel(ym) {
  return monthFmt.format(new Date(`${ym}-01T00:00:00Z`));
}

/**
 * Split the index's issues (newest first) into `recent` (the newest `flat`) and `years`:
 * [{year, grouped, open, months: [{month, label, open, issues}]}], newest first. Only years before
 * the newest issue's year are `grouped` under a year heading. `selected` opens its month and year.
 */
export function groupArchive(issues, { flat = FLAT, selected = null } = {}) {
  const list = issues || [];
  const recent = list.slice(0, flat);
  const older = list.slice(flat);
  const newestYear = list[0]?.date.slice(0, 4);
  const years = [];
  for (const issue of older) {
    const year = issue.date.slice(0, 4), month = issue.date.slice(0, 7);
    let y = years.at(-1);
    if (!y || y.year !== year) years.push((y = { year, grouped: year !== newestYear, open: false, months: [] }));
    let m = y.months.at(-1);
    if (!m || m.month !== month) y.months.push((m = { month, label: monthLabel(month), open: false, issues: [] }));
    m.issues.push(issue);
    if (issue.date === selected) m.open = y.open = true;
  }
  return { recent, years };
}
