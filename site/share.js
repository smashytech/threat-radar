// Spec 028: the Share button. On touch screens it opens the phone's own share sheet (Teams, Slack, Mail…);
// elsewhere it copies the text. If copying isn't allowed, a box shows the text selected, to copy by hand.
// No third-party code: the share sheet and the clipboard are the browser's own.
import { el, svgEl } from "./ui.js";

const touch = () => typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches;

function icon() {
  const svg = svgEl("svg", { viewBox: "0 0 16 16", width: 14, height: 14, "aria-hidden": "true", focusable: "false", class: "share-button__icon" });
  svg.append(
    svgEl("path", { d: "M8 2v8M5 5l3-3 3 3", fill: "none", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }),
    svgEl("path", { d: "M4 8H3v6h10V8h-1", fill: "none", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }));
  return svg;
}

/** A Share button. getText() is called on click, so the text uses what's on screen at that moment. */
export function shareButton(getText, { title = "Threat Radar", label = "Share", what = "this" } = {}) {
  const text = el("span", { text: label });
  const button = el("button", { className: "share-button", attrs: { type: "button", "aria-label": `Share ${what}` } }, [icon(), text]);
  const status = el("span", { className: "visually-hidden", attrs: { role: "status" } });
  const wrap = el("span", { className: "share" }, [button, status]);
  let timer;

  const done = (message) => {
    text.textContent = message;
    status.textContent = message;
    clearTimeout(timer);
    timer = setTimeout(() => { text.textContent = label; status.textContent = ""; }, 2000);
  };

  const manual = (body) => {
    wrap.querySelector(".share-box")?.remove();
    const area = el("textarea", { className: "share-box__text", attrs: { readonly: "", rows: String(Math.min(8, body.split("\n").length + 1)), "aria-label": "Text to share" } });
    area.value = body;
    const close = el("button", { className: "share-box__close", text: "Close", attrs: { type: "button" } });
    const box = el("div", { className: "share-box" }, [el("p", { className: "share-box__note", text: "Copy this text and paste it into your team chat:" }), area, close]);
    close.addEventListener("click", () => { box.remove(); button.focus(); });
    wrap.append(box);
    area.focus();
    area.select();
  };

  button.addEventListener("click", async () => {
    const body = getText();
    if (touch() && typeof navigator.share === "function") {
      try { await navigator.share({ title, text: body }); return; } catch (err) {
        if (err?.name === "AbortError") return; // the visitor closed the sheet
      }
    }
    try {
      await navigator.clipboard.writeText(body); // throws if the clipboard isn't available or allowed
      done("Copied ✓");
    } catch {
      manual(body);
    }
  });
  return wrap;
}
