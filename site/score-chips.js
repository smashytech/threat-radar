// score-chips.js: the small EPSS and CVSS chips (spec 026), shared by Exploited, the watch list, Today and the lookup.
import { el } from "./ui.js";
import { epssText, epssBand, cvssText, cvssBand } from "./scores-logic.js";

/** Chips for one CVE's scores ({epss, cvss, sev, …} from cleanScores), or [] when it has none. */
export function scoreChips(score) {
  if (!score) return [];
  const chips = [];
  if (score.epss !== null) {
    chips.push(el("span", { className: `score score--${epssBand(score.epss)}`, text: epssText(score.epss),
      attrs: { title: "Chance of exploitation in the next 30 days (EPSS, FIRST.org)" } }));
  }
  if (score.cvss !== null) {
    chips.push(el("span", { className: `score score--${cvssBand(score.sev)}`, text: cvssText(score),
      attrs: { title: `Severity (CVSS ${score.v ?? ""})`.trim() } }));
  }
  return chips;
}
