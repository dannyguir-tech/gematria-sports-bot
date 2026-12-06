// GMGN list page: monitor signals (strong, 2nd leg, holders fast, theme, curve, VolTrak call), alerts, Telegram,
// paper trades, background scanning with the tab hidden. Then the Photon dock: click opens GMGN or copies the CA.
const {chromium} = require('playwright'); const fs = require('fs');
const SRC = fs.readFileSync(process.argv[2], 'utf8'), STUBS = fs.readFileSync(__dirname + '/stubs.js', 'utf8');
const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz', addr = tag => (tag).padEnd(40, 'x').replace(/[0OIl]/g, 'x') + 'pump';
const T0 = Date.UTC(2026, 10, 26, 15, 0);
(async () => {
  const browser = await chromium.launch(); const page = await browser.newPage({viewport: {width: 1300, height: 950}}); const errs = [];
  page.on('pageerror', e => errs.push(String(e).slice(0, 300)));
  await page.clock.install({time: T0});
  await page.addInitScript(STUBS);
  await page.addInitScript(() => { window.__step = 0; });
  // Coins by step k: run (steady climb + holders), leg (pump, pullback, bounce), 3 cat coins pumping, a graduation run, a called coin.
  await page.route('**/*', r => {
    const u = r.request().url();
    if (/\/defi\/quotation\/v1\/rank\//.test(u)) {
      const k = +new URL(u).searchParams.get('k');
      const legPath = [10, 11, 14, 18, 21, 22, 19, 16, 15, 15.5, 16.5, 17.5, 18.5, 19, 19.5, 20, 20.5, 21, 21.5, 22];
      const row = (tag, sym, name, mc, extra = {}) => ({address: addr(tag), symbol: sym, name, market_cap: mc, liquidity: 9000, volume: 30000, holder_count: 150, top_10_holder_rate: 0.18, bundler_rate: 0.05,
        creator_hold_rate: 0.01, smart_degen_count: 0, swaps_5m_buys: 70, swaps_5m_sells: 30, dev: {rug_ratio: 0.02}, ...extra});
      const rank = [
        row('Run', 'RUN', 'Runner', 20000 * Math.pow(1.06, k), {holder_count: 100 + 12 * k}),
        row('Leg', 'LEGG', 'Leggy', 1000 * legPath[Math.min(k, legPath.length - 1)]),
        row('CatA', 'CATA', 'Cat Alpha', 9000 * (1 + 0.25 * k)), row('CatB', 'CATB', 'Cat Bravo', 9000 * (1 + 0.25 * k)), row('CatC', 'CATC', 'Cat Charlie', 9000 * (1 + 0.25 * k)),
        row('Grad', 'GRAD', 'Graduate', 50000 + 200 * k, {progress: 0.82}),
        row('Call', 'CALL', 'Called One', 30000 + 100 * k),
        row('Late', 'LATE', 'Late Bloomer', k < 14 ? 15000 : 15000 * Math.pow(1.12, k - 13), {holder_count: k < 14 ? 80 : 80 + 25 * (k - 13)}),
      ];
      return r.fulfill({contentType: 'application/json', body: JSON.stringify({code: 0, data: {rank}})});
    }
    return u.startsWith('https://gmgn.ai/') ? r.fulfill({contentType: 'text/html', body: '<!doctype html><html><body style="background:#0b0e11"><h1>list</h1></body></html>'}) : r.abort();
  });
  await page.goto('https://gmgn.ai/?chain=sol');
  await page.evaluate(([call]) => { GM_setValue('vts3.calls', [{id: 'c1', mint: call, messageAt: Date.now(), name: 'CALL'}]); GM_setValue('vts3.tgToken', 'T'); GM_setValue('vts3.tgChat', '1');
    GM_setValue('vts3.rpcKey', 'k'); GM_setValue('vts3.mon.log', [{kind: 'wake', k: 'Wxn', m: 'WxnnerCoxnxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump', t: Date.now() - 3600000, mc0: 10000, r10: 40, r30: 150}]);
    window.__xhrReply = o => /helius-rpc/.test(o.url) ? {jsonrpc: '2.0', id: 'vtm', result: []} : null; }, [addr('Call')]);
  await page.addScriptTag({content: SRC});
  const feed = k => page.evaluate(k => fetch('/defi/quotation/v1/rank/sol/swaps/5m?k=' + k).then(r => r.json()), k);
  for (let k = 0; k < 14; k++) { await feed(k); await page.clock.runFor(30000); }
  await page.evaluate(() => document.querySelector('#vts-root [data-tab="scanner"]')?.click()); await page.clock.runFor(4000);
  await page.evaluate(() => document.querySelector('#vts-root .mon-chips [data-f="all"]').click()); await page.clock.runFor(1000);
  const cards = await page.evaluate(() => [...document.querySelectorAll('#vts-root .mon-card')].map(c => c.querySelector('.mon-top a').textContent + ' :: ' + [...c.querySelectorAll('.mon-tags > *')].map(t => t.textContent).filter(t => !/^(seen|DEX|page only)/.test(t)).join(', ')));
  console.log('CARDS\n  ' + cards.join('\n  '));
  const g = await page.evaluate(() => ({notes: window.__gm.notes, tg: window.__gm.xhr.filter(x => /telegram/.test(x.url)).map(x => JSON.parse(x.data).text.split('\n')[0]), paper: GM_getValue('vts3.mon.paper', null), note: document.querySelector('#vts-root p.mon-note')?.textContent, board: document.querySelector('#vts-root .mon-board')?.textContent}));
  console.log('NOTIFICATIONS', g.notes.length, g.notes.slice(0, 4));
  console.log('TELEGRAM', g.tg.slice(0, 4));
  console.log('PAPER open', (g.paper?.open || []).map(p => p.sym + ' (' + p.why.join(', ') + ')'), 'closed', (g.paper?.closed || []).length);
  console.log('WINNER JOB helius calls', await page.evaluate(() => window.__gm.xhr.filter(x => /helius-rpc/.test(x.url)).map(x => JSON.parse(x.data).method + ':' + JSON.parse(x.data).params[0].slice(0, 6) + ':' + JSON.parse(x.data).params[1].sortOrder)), '| learned', await page.evaluate(() => GM_getValue('vts3.mon.winLearned', [])));
  console.log('DEBUG log', JSON.stringify(await page.evaluate(() => GM_getValue('vts3.mon.log', []).filter(x => x.r10 != null || x.r30 != null).map(x => [x.s, x.kind, x.r10, x.r30]))), 'paperClosed', JSON.stringify(await page.evaluate(() => (GM_getValue('vts3.mon.paper', null)?.closed || []).map(x => [x.sym, x.peak]))));
  console.log('NOTE', g.note); console.log('BOARD tail', (g.board || '').slice(-420));
  // Hidden tab: timers slow down; GMGN frames keep the monitor going.
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => true}); document.dispatchEvent(new Event('visibilitychange')); });
  const before = await page.evaluate(() => Object.keys(GM_getValue('vts3.mon.alerted', {})).length);
  const legBefore = await page.evaluate(() => [...document.querySelectorAll('#vts-root .mon-card')].length);
  for (let k = 14; k < 20; k++) { await feed(k); await page.clock.runFor(30000); }
  const after = await page.evaluate(() => ({alerted: Object.keys(GM_getValue('vts3.mon.alerted', {})).length, snaps: null}));
  const late = await page.evaluate(() => ({notes: window.__gm.notes.filter(n => /LATE/.test(n)), paper: (GM_getValue('vts3.mon.paper', null)?.open || []).map(p => p.sym)}));
  console.log('HIDDEN tab: alerted coins before', before, 'after', after.alerted, '| LATE alerts while hidden:', late.notes, '| paper open', late.paper);
  // Photon dock: a card click opens GMGN in a new tab; with "copy CA" it copies the contract address instead.
  const ph = await browser.newPage({viewport: {width: 1300, height: 950}}); ph.on('pageerror', e => errs.push('photon: ' + String(e).slice(0, 300)));
  await ph.addInitScript(STUBS);
  const pool = i => ('PxxQ' + 'ABCDEFGH'[i]).padEnd(43, 'y') + 'z', mint = i => ('Mxnt' + 'ABCDEFGH'[i]).padEnd(40, 'x') + 'pump';
  const rows = Array.from({length: 6}, (_, i) => `<div class="row"><a href="/en/lp/${pool(i)}">PH${i}</a> <span>MC $${20 + i}K</span> <span>Vol $${5 + i}K</span><button data-address="${mint(i)}">copy</button></div>`).join('');
  await ph.route(u => u.href.startsWith('https://'), r => r.request().url().startsWith('https://photon-sol.tinyastro.io/') ? r.fulfill({contentType: 'text/html', body: '<!doctype html><html><body style="background:#111">' + rows + '</body></html>'}) : r.abort());
  await ph.goto('https://photon-sol.tinyastro.io/en/memescope'); await ph.addScriptTag({content: SRC}); await ph.waitForTimeout(3500);
  await ph.evaluate(() => document.querySelector('#vts-dock .mon-chips [data-f="all"]')?.click()); await ph.waitForTimeout(300);
  const n = await ph.evaluate(() => document.querySelectorAll('#vts-dock .mon-card').length);
  const href = await ph.evaluate(() => document.querySelector('#vts-dock .mon-card .mon-top a')?.href);
  console.log('PHOTON debug: dock', await ph.evaluate(() => !!document.getElementById('vts-dock')), 'cards', n, 'note', await ph.evaluate(() => document.querySelector('#vts-dock p.mon-note')?.textContent), 'head', await ph.evaluate(() => document.querySelector('#vts-dock .mon-head .lbl')?.textContent));
  await ph.click('#vts-dock .mon-card .mon-grid'); await ph.waitForTimeout(200);
  const o1 = await ph.evaluate(() => ({opened: window.__gm.opened.slice(), url: location.href}));
  await ph.evaluate(() => GM_setValue('vts3.photonClick', 'ca'));
  await ph.click('#vts-dock .mon-card .mon-grid'); await ph.waitForTimeout(200);
  const o2 = await ph.evaluate(() => ({clip: window.__gm.clip, url: location.href, opened: window.__gm.opened.length, note: document.querySelector('#vts-dock p.mon-note')?.textContent}));
  console.log('PHOTON cards', n, '| symbol link', href);
  console.log('PHOTON click (default): opened', JSON.stringify(o1.opened), '| page stayed on Photon:', /photon-sol/.test(o1.url));
  console.log('PHOTON click (copy CA): clipboard', o2.clip, '| page stayed:', /photon-sol/.test(o2.url), '| opened count', o2.opened, '| note', o2.note);
  console.log('ERRORS', errs.length ? errs : 'none');
  await browser.close();
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
