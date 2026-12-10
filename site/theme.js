// theme.js: light or dark (spec 007), and the opt-in Terminal look (spec 025).
//
// Loaded as a plain <script> in every page's <head>, NOT as a module and NOT
// deferred, so it runs before the page is drawn. That's what prevents a white
// flash for someone who chose dark mode.
//
// How the theme is decided:
//   1. The visitor tapped the toggle before → their choice, stored in this
//      browser under KEY, sets <html data-theme="light|dark">.
//   2. No choice stored → no data-theme at all; styles.css then follows the
//      device's own light/dark setting (prefers-color-scheme).
// Nothing leaves the browser; if storage is blocked the toggle still works
// for the current page view.
//
// Spec 025: the Terminal look is a separate, opt-in choice stored under LOOK_KEY.
// It sets <html data-look="terminal"> (styles.css draws it over light or dark).
// The >_ button turns it on and off; light/dark turns it off and switches.
(function () {
  "use strict";
  var KEY = "threat-radar.theme.v1";
  var LOOK_KEY = "threat-radar.look.v1";
  var root = document.documentElement;
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function valid(value) { return value === "light" || value === "dark" ? value : null; }

  function stored() {
    try { return valid(localStorage.getItem(KEY)); } catch (e) { return null; }
  }

  function store(value) {
    try { localStorage.setItem(KEY, value); } catch (e) { /* blocked storage: choice lasts for this page view */ }
  }

  function storedLook() {
    try { return localStorage.getItem(LOOK_KEY) === "terminal"; } catch (e) { return false; }
  }

  function storeLook(on) {
    try { if (on) localStorage.setItem(LOOK_KEY, "terminal"); else localStorage.removeItem(LOOK_KEY); } catch (e) { /* this page view only */ }
  }

  function applyLook(on) {
    if (on) root.setAttribute("data-look", "terminal");
    else root.removeAttribute("data-look");
    sync();
  }

  function terminalOn() { return root.getAttribute("data-look") === "terminal"; }

  function toggleLook() {
    var next = !terminalOn();
    storeLook(next);
    applyLook(next);
  }

  /** The theme actually showing right now. */
  function current() {
    return valid(root.getAttribute("data-theme")) || (media && media.matches ? "dark" : "light");
  }

  function apply(value) {
    if (value) root.setAttribute("data-theme", value);
    sync();
  }

  /** Every toggle says whether dark mode is on, and what a click will do. */
  function sync() {
    var dark = current() === "dark";
    var toggles = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < toggles.length; i++) {
      toggles[i].setAttribute("aria-pressed", dark ? "true" : "false");
      toggles[i].setAttribute("title", dark ? "Switch to light mode" : "Switch to dark mode");
    }
    var looks = document.querySelectorAll("[data-look-toggle]");
    for (var j = 0; j < looks.length; j++) looks[j].setAttribute("aria-pressed", terminalOn() ? "true" : "false");
  }

  function toggle() {
    if (terminalOn()) { storeLook(false); applyLook(false); } // spec 025: light/dark leaves Terminal
    var next = current() === "dark" ? "light" : "dark";
    store(next);
    apply(next);
  }

  // 1. Before drawing: apply a stored choice.
  apply(stored());
  applyLook(storedLook());

  // 2. Once the page exists: wire up the buttons.
  function wire() {
    var toggles = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < toggles.length; i++) toggles[i].addEventListener("click", toggle);
    var looks = document.querySelectorAll("[data-look-toggle]");
    for (var j = 0; j < looks.length; j++) looks[j].addEventListener("click", toggleLook);
    sync();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire);
  else wire();

  // 3. The "Exploited ▾" menu (007 A6) is a native <details>: it opens and closes without this.
  //    These extras close it with Escape or a click anywhere else.
  function closeMenus(except) {
    var open = document.querySelectorAll("details.site-nav__more[open]");
    for (var i = 0; i < open.length; i++) if (open[i] !== except) open[i].removeAttribute("open");
  }
  document.addEventListener("click", function (event) {
    closeMenus(event.target.closest ? event.target.closest("details.site-nav__more") : null);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    var menu = document.activeElement && document.activeElement.closest && document.activeElement.closest("details.site-nav__more");
    closeMenus(null);
    if (menu) menu.querySelector("summary").focus();
  });

  // The device switched light/dark (e.g. at sunset): only the buttons need updating.
  if (media && media.addEventListener) media.addEventListener("change", sync);

  // A choice made in another tab of this site.
  window.addEventListener("storage", function (event) {
    if (event.key === KEY) apply(valid(event.newValue));
    if (event.key === LOOK_KEY) applyLook(event.newValue === "terminal");
  });
})();
