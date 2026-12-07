// archive.js: draws a grouped archive (Housekeeping H8) for Breach Wire and the Sitrep.
// Months and years are native <details>: they open and close without script, by keyboard or touch.
import { el, numberFmt } from "./ui.js";
import { groupArchive } from "./archive-logic.js";

const count = (n) => `${numberFmt.format(n)} issue${n === 1 ? "" : "s"}`;

/**
 * `row(issue)` → the <li> for one issue (each page keeps its own); `summary(issues)` → the
 * closed month's one-line summary. Replaces the list's content.
 */
export function renderGroupedArchive(list, issues, selected, row, summary) {
  const { recent, years } = groupArchive(issues, { selected });
  const month = (m) => el("li", { className: "archive__group" }, [
    el("details", { className: "archive__month", attrs: m.open ? { open: "" } : {} }, [
      el("summary", { className: "archive__summary" }, [
        el("span", { className: "archive__month-name", text: m.label }),
        el("span", { className: "archive__meta", text: summary(m.issues) }),
      ]),
      el("ol", { className: "archive__list archive__list--nested" }, m.issues.map(row)),
    ]),
  ]);
  const groups = years.flatMap((y) => (!y.grouped ? y.months.map(month) : [el("li", { className: "archive__group" }, [
    el("details", { className: "archive__year", attrs: y.open ? { open: "" } : {} }, [
      el("summary", { className: "archive__summary" }, [
        el("span", { className: "archive__month-name", text: y.year }),
        el("span", { className: "archive__meta", text: count(y.months.reduce((n, m) => n + m.issues.length, 0)) }),
      ]),
      el("ol", { className: "archive__list archive__list--nested" }, y.months.map(month)),
    ]),
  ])]));
  list.replaceChildren(...recent.map(row), ...groups);
}

export { count as issueCount };
