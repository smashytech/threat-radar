// radar-draw.js: draws a radar scope (spec 025; shared by Today and, since A2, Exploited).
// The positions come from radar-logic.js; this only builds the SVG, the blips' links and the
// hover/focus label. Colours come from styles.css, so the radar follows light, dark and Terminal.
import { el, svgEl } from "./ui.js";
import { SCOPE } from "./radar-logic.js";

const PAD = 14;

/**
 * host: the .crt-radar__scope element. items: placed blips ({x, y, size, href, label, …}).
 * opts: rings (radii), spokes (angles in degrees, may be empty), ariaLabel,
 *       blipClass(item), labelClass(item), kindText(item), mainText(item), ringed(item) (stack ring).
 */
export function drawScope(host, items, opts) {
  const box = SCOPE + PAD;
  const svg = svgEl("svg", { class: "crt-radar__svg", viewBox: `${-box} ${-box} ${2 * box} ${2 * box}`, role: "group", "aria-label": opts.ariaLabel });
  svg.append(svgEl("circle", { class: "crt-radar__glass", r: SCOPE }));
  for (const r of opts.rings) svg.append(svgEl("circle", { class: "crt-radar__ring", r }));
  for (const from of opts.spokes ?? []) {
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

  const label = el("div", { className: "crt-radar__label", attrs: { "aria-hidden": "true" } });
  label.hidden = true;
  for (const item of items) {
    const blip = svgEl("a", { class: `crt-radar__blip ${opts.blipClass(item)}`, href: item.href, "aria-label": item.label });
    blip.append(svgEl("circle", { class: "crt-radar__hit", cx: item.x, cy: item.y, r: Math.max(6, item.size + 3) }));
    if (opts.ringed?.(item)) blip.append(svgEl("circle", { class: "crt-radar__mine", cx: item.x, cy: item.y, r: item.size + 2.5 }));
    blip.append(svgEl("circle", { class: "crt-radar__dot", cx: item.x, cy: item.y, r: item.size }));
    const show = () => {
      label.className = `crt-radar__label ${opts.labelClass(item)}`;
      label.replaceChildren(el("span", { className: "crt-radar__label-kind", text: opts.kindText(item) }), document.createTextNode(opts.mainText(item)));
      const size = host.getBoundingClientRect();
      const fx = (item.x + box) / (2 * box);
      const fy = (item.y + box) / (2 * box);
      label.hidden = false;
      // Inside the scope's box: left of blips on the right half, below blips in the top half.
      const left = fx > 0.5 ? fx * size.width - label.offsetWidth - 10 : fx * size.width + 10;
      const top = fy < 0.5 ? fy * size.height + 10 : fy * size.height - label.offsetHeight - 10;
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
  host.replaceChildren(svg, label);
}
