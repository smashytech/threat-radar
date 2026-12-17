// Spec 028: the short texts the Share button hands to a team chat. Pure, so it's tested in Node.
// Only facts already on the page go in; a line is left out when its data is missing.
import { epssText, cvssText } from "./scores-logic.js";
import { cleanTitle, isActionNeeded, splitActions } from "./sitrep-logic.js";
import { SITE_LOCALE, SITE_URL } from "./ui.js";

const SITE = SITE_URL.replace(/\/$/, ""); // the canonical address (spec 024), whoever shares
const day = new Intl.DateTimeFormat(SITE_LOCALE, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const longDay = new Intl.DateTimeFormat(SITE_LOCALE, { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const fmt = (iso) => day.format(new Date(`${iso}T00:00:00Z`));
const lines = (...parts) => parts.filter((p) => p !== null && p !== undefined && String(p).trim() !== "").join("\n");

/** A CVE: { id, entry (the KEV entry or null), watch (lookupNote result or null), score (spec 026 or null) }. */
export function cveShareText({ id, entry = null, watch = null, score = null }) {
  const watching = watch?.state === "watch" ? watch.entry : null;
  const title = entry?.vulnerabilityName || (watching ? cleanTitle(watching.title).title : "");
  const status = entry ? `Exploited (CISA KEV, added ${fmt(entry.dateAdded)})`
    : watching ? "Not yet exploited (on the Threat Radar watch list)" : "Not in CISA KEV";
  const facts = [status,
    entry?.knownRansomwareCampaignUse === "Known" ? "used in ransomware" : null,
    score ? cvssText(score) : null,
    score ? epssText(score.epss) : null].filter(Boolean);
  return lines(title ? `${id} · ${title}` : id, facts.join(" · "),
    entry?.dueDate ? `Fix by: ${fmt(entry.dueDate)}` : null,
    `${SITE}/cve/?id=${encodeURIComponent(id)}`);
}

/** One Sitrep item, linking to its card (#item-n) on that day's issue. */
export function sitrepItemShareText(item, date, n) {
  const { title, notYetExploited, nordic } = cleanTitle(item.title);
  const tags = [nordic ? `${nordic.flag} ${nordic.name}` : null, notYetExploited ? "Not yet exploited" : null].filter(Boolean);
  return lines(tags.length ? `${title} (${tags.join(", ")})` : title,
    item.description,
    `Source: ${item.source}${item.published ? `, ${fmt(item.published)}` : ""} ${item.url}`,
    `From the Cyber Sitrep, ${fmt(date)}: ${SITE}/sitrep/?d=${date}#item-${n}`);
}

/** The whole issue: date, TL;DR, how many actions, link. */
export function sitrepIssueShareText(issue) {
  const steps = splitActions(issue.action);
  const actions = !isActionNeeded(issue.action) ? "No action needed"
    : steps.length > 1 ? `${steps.length} actions needed today` : "Action needed today";
  return lines(`Cyber Sitrep · ${longDay.format(new Date(`${issue.date}T00:00:00Z`)).replace(",", "")}`,
    issue.tldr, actions, `${SITE}/sitrep/?d=${issue.date}`);
}
