// Static safety checks on every page and script in site/.
// Run from the repo root:  node --test tests/site.test.mjs
//
// These read the source code as text and look for things that must never be
// there. Cheap, fast and surprisingly effective. New files are picked up
// automatically, so a new page can't skip the checks.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const SITE = fileURLToPath(new URL("../site/", import.meta.url));

function filesUnder(dir, ext) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === "data" ? [] : filesUnder(path, ext);
    return path.endsWith(ext) ? [path] : [];
  });
}

const jsFiles = filesUnder(SITE, ".js");
const htmlFiles = filesUnder(SITE, ".html");
const label = (path) => `site/${relative(SITE, path)}`;

/** Drop full-line comments so explanations that *mention* risky APIs don't trip the check. */
const codeOnly = (source) =>
  source.split("\n").filter((line) => !/^\s*(\/\/|\*|\/\*)/.test(line)).join("\n");
const withoutHtmlComments = (html) => html.replace(/<!--[\s\S]*?-->/g, "");

test("found the expected pages and scripts", () => {
  const names = [...jsFiles, ...htmlFiles].map(label).sort();
  for (const expected of ["site/exploited/app.js", "site/exploited/index.html", "site/index.html", "site/theme.js", "site/sitrep/index.html", "site/sitrep/sitrep.js", "site/ui.js"]) {
    assert.ok(names.includes(expected), `missing ${expected}`);
  }
});

for (const file of jsFiles) {
  test(`${label(file)} never turns text into HTML (AC-6 / 002 AC-7)`, () => {
    const code = codeOnly(readFileSync(file, "utf8"));
    for (const banned of ["innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function",
      "setAttribute(\"style\"", "srcdoc", "createContextualFragment", "DOMParser"]) {
      assert.ok(!code.includes(banned), `${label(file)} contains ${banned}`);
    }
  });
}

for (const file of htmlFiles) {
  const html = withoutHtmlComments(readFileSync(file, "utf8"));

  test(`${label(file)} declares a strict Content-Security-Policy (AC-7 / 002 AC-11)`, () => {
    const match = html.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/);
    assert.ok(match, "CSP meta tag missing");
    let csp = match[1];
    // Spec 022: the CVE lookup page alone may read the CVE Program's records on GitHub, and (spec 026) FIRST's
    // EPSS API, only via connect-src, and only when the visitor clicks its button.
    const CVE_RECORDS = "connect-src 'self' https://raw.githubusercontent.com https://api.first.org;";
    if (label(file) === "site/cve/index.html") {
      assert.ok(csp.includes(CVE_RECORDS), "the CVE lookup page allows exactly the CVE records and EPSS addresses");
      csp = csp.replace(CVE_RECORDS, "connect-src 'self';");
    } else {
      assert.doesNotMatch(csp, /raw\.githubusercontent|api\.first\.org/, "only the CVE lookup page may reach the CVE records and EPSS");
    }
    assert.match(csp, /default-src 'self'/);
    assert.match(csp, /script-src 'self'/);
    assert.match(csp, /object-src 'none'/);
    assert.doesNotMatch(csp, /unsafe-inline|unsafe-eval|\*|https?:/, "CSP must not allow inline code, wildcards or other domains");
  });

  test(`${label(file)} loads nothing from other domains and has no inline code (NFR-1)`, () => {
    // Spec 024: a canonical tag names this page's own address; it loads nothing, but must stay on zelin.se.
    for (const m of html.matchAll(/<link rel="canonical" href="([^"]+)">/g)) assert.doesNotMatch(m[1], /^(https?:)?\/\/(?!zelin\.se\/)/, "canonical on another domain");
    const loads = [...html.matchAll(/<(?:script|link|img|iframe)\b(?![^>]*rel="canonical")[^>]*\b(?:src|href)="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(loads.length >= 3, "expected local script, stylesheet and icon");
    for (const url of loads) assert.doesNotMatch(url, /^(https?:)?\/\//, `external resource: ${url}`);
    // Spec 024: the one exception is the home page's JSON-LD data block, which browsers never run.
    assert.doesNotMatch(html, /<script(?![^>]*\bsrc=)(?![^>]*type="application\/ld\+json")[^>]*>/, "inline <script> found");
    assert.doesNotMatch(html, /\sstyle="/, "inline style attribute found");
    assert.doesNotMatch(html, /\son[a-z]+="/, "inline event handler found");
  });

  test(`${label(file)}: links that open new tabs can't control this page`, () => {
    for (const tag of html.match(/<a\b[^>]*target="_blank"[^>]*>/g) || []) {
      assert.match(tag, /rel="[^"]*noopener[^"]*"/, tag);
    }
  });
}

test("JS that opens new tabs always adds rel=noopener", () => {
  for (const file of jsFiles) {
    const code = codeOnly(readFileSync(file, "utf8"));
    for (const line of code.split("\n").filter((l) => l.includes('target: "_blank"'))) {
      assert.match(line, /rel: "noopener noreferrer"/, `${label(file)}: ${line.trim()}`);
    }
  }
});

test("dates and numbers always use the site's language, never the browser's", () => {
  for (const file of jsFiles) {
    const code = codeOnly(readFileSync(file, "utf8"));
    for (const match of code.matchAll(/new Intl\.\w+\(([^,)]*)/g)) {
      assert.equal(match[1].trim(), "SITE_LOCALE", `${label(file)}: ${match[0]} must use SITE_LOCALE`);
    }
    assert.doesNotMatch(code, /\.toLocale(Date|Time)?String\(/, `${label(file)}: toLocale…String() follows the browser's language`);
  }
});

// Spec 014: pages built with JavaScript say so when it is off, and hide their empty parts.
const JS_PAGES = ["index.html", "exploited/index.html", "sitrep/index.html", "breaches/index.html", "cve/index.html", "watch/index.html", "adversaries/index.html", "adversaries/group/index.html"];
test("spec 014: the four JavaScript pages carry the no-JavaScript note; Feeds doesn't need it", () => {
  for (const page of JS_PAGES) {
    const html = withoutHtmlComments(readFileSync(join(SITE, page), "utf8"));
    const prefix = "../".repeat(page.split("/").length - 1); // spec 018: some pages are two folders deep
    assert.match(html, new RegExp(`<noscript><link rel="stylesheet" href="${prefix}noscript\\.css"></noscript>`), `${page}: stylesheet`);
    assert.match(html, /<noscript>\s*(<h1[^>]*>[^<]+<\/h1>\s*)?<p class="notice noscript-note">Threat Radar builds this page with JavaScript, from this site only \(no trackers\)\. Turn it on to see it, or follow the same data in a feed reader: <a href="[./]*feeds\/">Feeds<\/a>\.<\/p>\s*<\/noscript>/, `${page}: note`);
    assert.match(html, /class="[^"]*\bneeds-js\b/, `${page}: marks its JavaScript-only parts`);
  }
  const feeds = withoutHtmlComments(readFileSync(join(SITE, "feeds/index.html"), "utf8"));
  assert.doesNotMatch(feeds, /noscript-note/);
  assert.match(readFileSync(join(SITE, "noscript.css"), "utf8"), /\.needs-js\s*\{\s*display:\s*none\s*!important;?\s*\}/);
});

// Spec 018 A2: ad blockers hide elements by class or id name, whatever is in them. The adversaries pages
// used "adv-" (for "adversaries") and vanished behind an ad blocker. Keep every name clear of ad words.
const AD_NAME = /^(ad|ads|adv|advert\w*|banner\w*|sponsor\w*|promo\w*)([-_]|$)/i;

function namesIn(path) {
  const src = readFileSync(path, "utf8");
  const names = [];
  const add = (text) => names.push(...String(text).split(/\s+/).filter(Boolean));
  if (path.endsWith(".html")) {
    for (const m of withoutHtmlComments(src).matchAll(/\b(?:class|id)="([^"]*)"/g)) add(m[1]);
  } else if (path.endsWith(".css")) {
    for (const m of src.replace(/\/\*[\s\S]*?\*\//g, "").matchAll(/[.#](-?[_a-zA-Z][\w-]*)/g)) add(m[1]);
  } else {
    const code = codeOnly(src);
    for (const m of code.matchAll(/\b(?:className|id)\s*:\s*[`"']([^`"']*)[`"']/g)) add(m[1].replace(/\$\{[^}]*\}/g, ""));
    for (const m of code.matchAll(/classList\.(?:add|toggle|remove)\(\s*[`"']([^`"']*)[`"']/g)) add(m[1]);
    for (const m of code.matchAll(/\b(?:getElementById|querySelector(?:All)?|\$)\(\s*[`"']([^`"']*)[`"']/g)) {
      for (const n of m[1].matchAll(/(?:^|[.#\s])(-?[_a-zA-Z][\w-]*)/g)) add(n[1]);
    }
  }
  return names;
}

test("018 A2: no class or id that ad blockers hide (ad-, ads, adv, advert, banner, sponsor, promo)", () => {
  const bad = [];
  for (const path of [...htmlFiles, ...jsFiles, join(SITE, "styles.css")]) {
    for (const name of namesIn(path)) if (AD_NAME.test(name)) bad.push(`${label(path)}: ${name}`);
  }
  assert.deepEqual([...new Set(bad)], []);
});

test("018 A2: the ad-name check catches what it should, and only that", () => {
  for (const n of ["adv-box", "ad-slot", "ads", "ads-top", "advert", "advertisement-x", "banner", "banner-top", "sponsored", "promo_box"]) assert.ok(AD_NAME.test(n), n);
  for (const n of ["actor-box", "adversaries", "address", "adoption", "badge", "header-linkedin", "radar", "shadow"]) assert.ok(!AD_NAME.test(n), n);
});
