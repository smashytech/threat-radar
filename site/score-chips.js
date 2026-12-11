// score-chips.js: the small EPSS and CVSS chips (spec 026), shared by Exploited, the watch list, Today and the lookup.
import { el, infoTip } from "./ui.js";
import { epssText, epssBand, cvssText, cvssBand, EPSS_HELP, CVSS_HELP } from "./scores-logic.js";

/** Chips for one CVE's scores ({epss, cvss, sev, …} from cleanScores), or [] when it has none. */
export function scoreChips(score) {
  if (!score) return [];
  const chips = [];
  if (score.epss !== null) {
    chips.push(el("span", { className: `score score--${epssBand(score.epss)}`, text: epssText(score.epss),
      attrs: { title: EPSS_HELP } }));
  }
  if (score.cvss !== null) {
    chips.push(el("span", { className: `score score--${cvssBand(score.sev)}`, text: cvssText(score),
      attrs: { title: CVSS_HELP } }));
  }
  return chips;
}

/** Spec 026 A1: an (i) tip explaining both scores, for places where it can sit next to the chips. */
export function scoreHelp(id) {
  return infoTip(id, "What do EPSS and CVSS mean?", [el("span", { text: EPSS_HELP }), el("br"), el("span", { text: CVSS_HELP })]);
}
