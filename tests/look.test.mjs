// Spec 025 AC-2: the Terminal look and its >_ button, in the same small fake browser as theme.test.mjs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SOURCE = readFileSync(new URL("../site/theme.js", import.meta.url), "utf8");
const THEME = "threat-radar.theme.v1";
const LOOK = "threat-radar.look.v1";

function fakeElement() {
  const attrs = new Map();
  const listeners = {};
  return {
    attrs,
    getAttribute: (n) => (attrs.has(n) ? attrs.get(n) : null),
    setAttribute: (n, v) => attrs.set(n, String(v)),
    removeAttribute: (n) => attrs.delete(n),
    addEventListener: (type, fn) => { listeners[type] = fn; },
    click() { listeners.click?.(); },
  };
}

function browser({ theme = null, look = null, deviceDark = false, storage = "ok" } = {}) {
  const data = new Map([...(theme ? [[THEME, theme]] : []), ...(look ? [[LOOK, look]] : [])]);
  const localStorage = storage === "blocked"
    ? { getItem() { throw new Error("SecurityError"); }, setItem() { throw new Error("SecurityError"); }, removeItem() { throw new Error("SecurityError"); } }
    : { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)), removeItem: (k) => data.delete(k) };
  const html = fakeElement();
  const themeButtons = [fakeElement()];
  const lookButtons = [fakeElement(), fakeElement()];
  const docListeners = {};
  const winListeners = {};
  const media = { matches: deviceDark, addEventListener() {} };
  const window = { matchMedia: () => media, addEventListener: (type, fn) => { winListeners[type] = fn; }, get localStorage() { return localStorage; } };
  const document = {
    documentElement: html,
    readyState: "loading",
    addEventListener: (type, fn) => { docListeners[type] = fn; },
    querySelectorAll: (sel) => (sel === "[data-theme-toggle]" ? themeButtons : sel === "[data-look-toggle]" ? lookButtons : []),
  };
  vm.runInNewContext(SOURCE, { window, document, localStorage });
  return {
    html, themeButtons, lookButtons, data,
    ready() { docListeners.DOMContentLoaded?.(); },
    otherTab(key, value) { value === null ? data.delete(key) : data.set(key, value); winListeners.storage?.({ key, newValue: value }); },
  };
}

test("Terminal is off unless chosen", () => {
  const b = browser();
  b.ready();
  assert.equal(b.html.getAttribute("data-look"), null);
  assert.equal(b.lookButtons[0].getAttribute("aria-pressed"), "false");
});

test("a stored Terminal choice is applied before the page is drawn", () => {
  const b = browser({ look: "terminal" });
  assert.equal(b.html.getAttribute("data-look"), "terminal", "set before ready(): no flash");
  b.ready();
  assert.equal(b.lookButtons[1].getAttribute("aria-pressed"), "true");
});

test(">_ turns Terminal on, remembers it, and again goes back to the look you had", () => {
  const b = browser({ theme: "dark" });
  b.ready();
  b.lookButtons[0].click();
  assert.equal(b.html.getAttribute("data-look"), "terminal");
  assert.equal(b.data.get(LOOK), "terminal");
  assert.equal(b.lookButtons[1].getAttribute("aria-pressed"), "true", "every >_ button updates");
  b.lookButtons[0].click();
  assert.equal(b.html.getAttribute("data-look"), null);
  assert.equal(b.data.has(LOOK), false);
  assert.equal(b.html.getAttribute("data-theme"), "dark", "the earlier look is untouched");
});

test("light/dark while Terminal is on turns Terminal off and switches as its icon says", () => {
  const b = browser({ theme: "light", look: "terminal" });
  b.ready();
  b.themeButtons[0].click();
  assert.equal(b.html.getAttribute("data-look"), null);
  assert.equal(b.data.has(LOOK), false);
  assert.equal(b.html.getAttribute("data-theme"), "dark");
  assert.equal(b.lookButtons[0].getAttribute("aria-pressed"), "false");
});

test("odd stored values are ignored", () => {
  assert.equal(browser({ look: "<script>" }).html.getAttribute("data-look"), null);
});

test("blocked storage: >_ still works for this page view", () => {
  const b = browser({ storage: "blocked" });
  b.ready();
  b.lookButtons[0].click();
  assert.equal(b.html.getAttribute("data-look"), "terminal");
});

test("a choice made in another tab follows here", () => {
  const b = browser();
  b.ready();
  b.otherTab(LOOK, "terminal");
  assert.equal(b.html.getAttribute("data-look"), "terminal");
  b.otherTab(LOOK, null);
  assert.equal(b.html.getAttribute("data-look"), null);
});
