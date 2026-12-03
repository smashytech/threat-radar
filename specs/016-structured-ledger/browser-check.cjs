// Browser check for spec 016 (a structured threat actor ledger). From the repo root,
// with the site served on :8765 and breachwire-groups.json built:
//   node specs/016-structured-ledger/browser-check.cjs specs/016-structured-ledger/evidence
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const SITE = process.env.SITE || 'http://localhost:8765/';
const OUT = process.argv[2];
const results = [];
const check = (id, name, ok, detail = '') => results.push({ id, name, ok: Boolean(ok), detail: String(detail) });
const key = (n) => n.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
const groups = new Map(JSON.parse(fs.readFileSync('site/data/breachwire-groups.json', 'utf-8')).groups.map((g) => [key(g.name), g]));
const index = JSON.parse(fs.readFileSync('site/data/breachwire/index.json', 'utf-8'));
const day = index.issues[0].date;
const issue = JSON.parse(fs.readFileSync(`site/data/breachwire/${day}.json`, 'utf-8'));
const lum = (rgb) => { const [r, g, b] = rgb.match(/\d+/g).slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
// A see-through background (rgba) is blended over what's behind it, as the browser paints it.
const over = (top, under) => { const t = top.match(/[\d.]+/g).map(Number), u = under.match(/[\d.]+/g).map(Number); const a = t.length > 3 ? t[3] : 1;
  return `rgb(${[0, 1, 2].map((i) => Math.round(t[i] * a + u[i] * (1 - a))).join(', ')})`; };
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };

async function open(b, opts, route) {
  const ctx = await b.newContext(opts);
  const p = await ctx.newPage();
  const errors = [];
  p.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  if (route) await p.route(/breachwire\/\d{4}-\d{2}-\d{2}\.json$/, route);
  await p.route(/breachwire-groups\.json$/, async (r) => { await new Promise((res) => setTimeout(res, 600)); await r.continue(); });
  return { ctx, p, errors };
}

(async () => {
  const b = await chromium.launch();
  {
    const { ctx, p, errors } = await open(b, { viewport: { width: 1280, height: 900 } });
    await p.goto(`${SITE}breaches/?d=${day}`);
    await p.waitForSelector('#issue-body:not([hidden])');
    const briefsBefore = await p.locator('#ledger .ledger__brief:not([hidden])').count();
    await p.waitForLoadState('networkidle');
    await p.waitForTimeout(200);
    const cards = await p.evaluate(() => [...document.querySelectorAll('#ledger .ledger__card')].map((c) => ({
      name: c.dataset.group, brief: c.querySelector('.ledger__brief').hidden ? null : c.querySelector('.ledger__brief').textContent,
      facts: c.querySelector('.ledger__facts').hidden ? null : c.querySelector('.ledger__facts').textContent,
      countries: [...c.querySelectorAll('.chip--country')].map((x) => x.textContent), sectors: [...c.querySelectorAll('.chip--sector')].map((x) => x.textContent),
      none: [...c.querySelectorAll('.chip--none')].length, tip: !!c.querySelector('.info-tip'), text: c.innerText,
    })));
    check('AC-3', 'The issue is on screen before the gang file arrives', briefsBefore === 0, `${briefsBefore} briefs before`);
    check('AC-3', 'No newsletter notes, no "No notes" text and no (i) on the ledger', cards.every((c) => !c.tip && !/No notes|No profile/.test(c.text))
      && !(await p.locator('.ledger__profile').count()), `${cards.length} cards`);
    const expectBrief = issue.groups.map((g) => groups.get(key(g.name))?.brief ?? null);
    check('AC-3', 'Cards show the written brief where there is one, and a facts line for every known gang',
      cards.every((c, i) => c.brief === expectBrief[i] && (groups.has(key(c.name)) ? /^In Breach Wire since/.test(c.facts) : c.facts === null)),
      `${cards.filter((c) => c.brief).length} with brief, ${cards.filter((c) => c.facts).length} with facts`);
    check('AC-3', 'Chips match the stored lists; empty lists say "Not disclosed"',
      cards.every((c, i) => { const g = issue.groups[i]; return c.countries.join('|') === g.countries.slice(0, 6).join('|') && c.sectors.join('|') === g.sectors.slice(0, 6).join('|')
        && c.none === (g.countries.length ? 0 : 1) + (g.sectors.length ? 0 : 1); }), '');
    const n0n = cards.find((c) => c.name === 'N0n');
    if (n0n) await p.locator('#ledger .ledger__card[data-group="N0n"]').screenshot({ path: path.join(OUT, 'card-desktop.png') });
    const colors = await p.evaluate(() => { const s = getComputedStyle(document.querySelector('.chip--sector')), c = getComputedStyle(document.querySelector('.chip--country'));
      return { sector: [s.color, s.backgroundColor], country: [c.color, c.backgroundColor], card: getComputedStyle(document.querySelector('.ledger__card')).backgroundColor }; });
    const bg = (x) => over(x, colors.card);
    const light = [ratio(colors.sector[0], bg(colors.sector[1])), ratio(colors.country[0], bg(colors.country[1]))];
    check('AC-3', 'Chip text contrast at least 4.5:1 (light)', light.every((r) => r >= 4.5), light.map((r) => r.toFixed(2)).join(', '));
    check('AC-3', 'No console errors', errors.length === 0, errors.join(' | '));
    await ctx.close();
  }
  {
    // "+N more": a test issue with nine countries for the first gang
    const big = JSON.parse(JSON.stringify(issue));
    const all = [...new Set(issue.regions.flatMap((r) => r.countries.map((c) => c.country)).filter((c) => c !== 'Country not disclosed'))];
    const extra = ['Sweden', 'Norway', 'Denmark', 'Finland', 'Iceland', 'Estonia', 'Latvia', 'Lithuania', 'Poland'];
    big.groups[0].countries = extra;
    const { ctx, p } = await open(b, { viewport: { width: 390, height: 844 }, colorScheme: 'dark' },
      (r) => r.fulfill({ contentType: 'application/json', body: JSON.stringify(big) }));
    await p.goto(`${SITE}breaches/?d=${day}`, { waitUntil: 'networkidle' });
    const first = p.locator('#ledger .ledger__card').first();
    const before = await first.locator('.chip--country').count();
    const label = await first.locator('.chip--more').first().textContent();
    await first.locator('.chip--more').first().click();
    const after = await first.locator('.chip--country').count();
    check('AC-3', '"+N more" shows the rest on tap', before === 6 && label === '+3 more' && after === 9, `${before} → ${label} → ${after}`);
    const s = await p.evaluate(() => { const x = getComputedStyle(document.querySelector('.chip--sector')); return { c: x.color, b: x.backgroundColor,
      card: getComputedStyle(document.querySelector('.ledger__card')).backgroundColor, overflow: document.documentElement.scrollWidth > innerWidth }; });
    const r = ratio(s.c, over(s.b, s.card));
    check('AC-3', '390 px dark: no sideways scroll; sector chip contrast at least 4.5:1', !s.overflow && r >= 4.5, `${r.toFixed(2)}`);
    await first.screenshot({ path: path.join(OUT, 'card-phone-dark.png') });
    await ctx.close();
  }
  await b.close();
  fs.writeFileSync(path.join(OUT, '..', 'browser-results.json'), JSON.stringify(results, null, 1) + '\n');
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'} ${r.id} ${r.name}${r.detail ? ` — ${r.detail}` : ''}`);
  process.exit(results.every((r) => r.ok) ? 0 : 1);
})();
