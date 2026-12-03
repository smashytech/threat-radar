// Browser check for spec 003 amendment A2: the gang (i) in the daily ledger.
// From the repo root, with the site served on :8765 and breachwire-groups.json built:
//   node specs/003-breach-wire-section/ledger-tip-check.cjs specs/003-breach-wire-section/evidence
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const SITE = process.env.SITE || 'http://localhost:8765/';
const OUT = process.argv[2];
const results = [];
const check = (name, ok, detail = '') => results.push({ name, ok: Boolean(ok), detail: String(detail) });
const key = (n) => n.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
const groups = JSON.parse(fs.readFileSync('site/data/breachwire-groups.json', 'utf-8'));
const byKey = new Map(groups.groups.map((g) => [key(g.name), g]));
const index = JSON.parse(fs.readFileSync('site/data/breachwire/index.json', 'utf-8'));
const day = process.env.DAY || index.issues[0].date;
const issue = JSON.parse(fs.readFileSync(`site/data/breachwire/${day}.json`, 'utf-8'));

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
  const p = await ctx.newPage();
  const errors = [], order = [];
  p.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  p.on('request', (r) => { if (/breachwire-groups\.json|breachwire-stats\.json/.test(r.url())) order.push(path.basename(r.url())); });
  await p.route(/breachwire-groups\.json$/, async (r) => { await new Promise((res) => setTimeout(res, 800)); await r.continue(); });
  await p.goto(`${SITE}breaches/?d=${day}`);
  await p.waitForSelector('#issue-body:not([hidden])');
  const tipsBefore = await p.locator('#ledger .info-tip').count();
  await p.waitForLoadState('networkidle');
  const cards = await p.evaluate(() => [...document.querySelectorAll('#ledger .ledger__card')].map((c) => ({
    name: c.querySelector('.ledger__name').firstChild.textContent,
    tip: Boolean(c.querySelector('.info-tip')),
    note: c.querySelector('.ledger__profile, .muted')?.textContent,
  })));
  check('The issue is on screen before the gang file arrives', tipsBefore === 0, `${tipsBefore} tips before`);
  const expected = issue.groups.map((g) => byKey.has(key(g.name)));
  check('Every ledger gang known to the gang file has an (i)', cards.length === issue.groups.length && cards.every((c, i) => c.tip === expected[i]),
    `${cards.filter((c) => c.tip).length} of ${cards.length}`);
  const empty = issue.groups.filter((g) => !g.profile.trim()).map((g) => g.name);
  check('Empty notes say "No notes on this gang today."', cards.filter((c) => empty.includes(c.name)).every((c) => c.note === 'No notes on this gang today.')
    && !(await p.content()).includes('No profile yet'), `${empty.length} empty: ${empty.join(', ')}`);
  const briefed = issue.groups.find((g) => !g.profile.trim() && byKey.get(key(g.name))?.brief) || issue.groups.find((g) => byKey.get(key(g.name))?.brief);
  if (briefed) {
    const i = issue.groups.indexOf(briefed);
    const tip = p.locator('#ledger .ledger__card').nth(i).locator('.info-tip');
    await tip.hover();
    const text = await p.locator('#ledger .ledger__card').nth(i).locator('.info-tip__bubble').textContent();
    check(`${briefed.name}'s (i) shows its written brief and "In Breach Wire since"`, text.includes(byKey.get(key(briefed.name)).brief) && text.includes('In Breach Wire since'), text.slice(0, 140));
    await p.locator('#ledger .ledger__card').nth(i).screenshot({ path: path.join(OUT, 'ledger-tip-card.png') });
    const box = await p.locator('#ledger .ledger__card').nth(i).locator('.info-tip__bubble').boundingBox();
    const nameBox = await p.locator('#ledger .ledger__card').nth(i).locator('.ledger__top').boundingBox();
    check('The bubble opens just under the gang name', box.y > nameBox.y && box.y - (nameBox.y + nameBox.height) < 20, `${Math.round(box.y - nameBox.y - nameBox.height)} px below`);
  }
  check('Only the gang file is fetched on the issue tab (statistics wait for Trends)', order.join(',') === 'breachwire-groups.json', order.join(','));
  await p.click('#tab-trends');
  await p.waitForSelector('#trends:not([hidden])');
  check('Opening Trends reuses the gang file (one fetch in total)', order.filter((u) => u === 'breachwire-groups.json').length === 1
    && await p.locator('#top-groups .info-tip').count() > 0, order.join(','));
  check('No console errors', errors.length === 0, errors.join(' | '));
  await b.close();
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'} ${r.name}${r.detail ? ` — ${r.detail}` : ''}`);
  process.exit(results.every((r) => r.ok) ? 0 : 1);
})();
