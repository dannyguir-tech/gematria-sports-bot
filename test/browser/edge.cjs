// Edge cases for the pump.fun side. node edge.cjs <script>
const H = require('./harness.cjs'); const {discordMsg, mint, sleep} = H;
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
const txt = (p, key) => p.evaluate(k => document.querySelector('#vts-root [data-vts="' + k + '"]')?.textContent || null, key);
const SCRIPT = process.argv[2];
const ONLY = process.env.ONLY, want = k => !ONLY || ONLY === k;   // ONLY=A runs the first case, B the second …; run.cjs starts them side by side
(async () => {
  const M1 = mint('MxntFxrst'), M2 = mint('MxntSecond');
  // A. GMGN refuses requests that do not come from its own page
  if (want('A')) { const h = await H.make(SCRIPT); await h.setWorld({gmgn: '403'});
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(5000);
    const all = await p.evaluate(() => document.getElementById('vts-root').innerText);
    console.log('A. GMGN answers 403 on pump.fun');
    check('panel still up with DEX data', /DEX Screener \d+s ago/.test(await txt(p, 'feed') || ''), await txt(p, 'feed'));
    check('says GMGN refused and what to do', /GMGN refused this page’s request \(403\)/.test(all) && /Open coins on/.test(all), (all.match(/GMGN refused[^\n]{0,200}/) || ['(not found)'])[0]);
    check('feed line says no answer', /GMGN trades: no answer/.test(await txt(p, 'feed') || ''));
    const n1 = await p.evaluate(() => window.__gm.xhr.filter(x => /gmgn\.ai/.test(x.url)).length); await sleep(8000);
    const n2 = await p.evaluate(() => window.__gm.xhr.filter(x => /gmgn\.ai/.test(x.url)).length);
    check('backs off for 60 s instead of hammering', n2 === n1, n1 + ' requests, then ' + (n2 - n1) + ' more in 8 s');
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // B. more than 50 trades between two reads: pages back, at most 4 pages a round
  if (want('B')) { const h = await H.make(SCRIPT); await h.setWorld({tradeMode: 'burst'});
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(9000);
    const tr = await p.evaluate(() => window.__gm.xhr.filter(x => /token_trades_v2/.test(x.url)).map(x => (x.url.match(/cursor=(\d+)/) || [0, 'first'])[1]));
    console.log('B. burst of trades'); console.log('   trade requests:', tr.join(' '));
    const rounds = tr.join(' ').split('first').slice(2).map(x => x.trim().split(' ').filter(Boolean).length + 1);   // rounds after the opening backfill
    check('each later round reads at most 4 pages', rounds.length >= 1 && rounds.every(n => n <= 4), 'pages per round: ' + rounds.join(', '));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // B2. a coin with no trades when the page opens: the first trade still shows up
  if (want('C')) { const h = await H.make(SCRIPT); await h.setWorld({tradeMode: 'none'});
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(6000);
    const before = await p.evaluate(() => window.__gm.xhr.filter(x => /token_trades_v2/.test(x.url)).length);
    await h.setWorld({tradeMode: 'steady', t0: Date.now()}); await sleep(9000);
    const after = await p.evaluate(() => window.__gm.xhr.filter(x => /token_trades_v2/.test(x.url)).length);
    console.log('B2. coin with no trades yet');
    check('keeps reading while there are no trades', before >= 2, before + ' reads in 6 s');
    check('trades appear once they start', /GMGN trades \d+s ago/.test(await txt(p, 'feed') || '') && after > before, await txt(p, 'feed'));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // C. strict page rules
  if (want('D')) { const h = await H.make(SCRIPT);
    const p = await h.open('https://pump.fun/coin/' + M1 + '?csp=style'); await sleep(2500);
    console.log('C. page rules');
    check('inline styles refused → Tampermonkey style injection used', await p.evaluate(() => window.__gm.styles) >= 1, 'GM_addStyle calls: ' + await p.evaluate(() => window.__gm.styles));
    const q = await h.open('https://pump.fun/coin/' + M1 + '?csp=tt'); await sleep(2500);
    check('Trusted Types page still gets the panel', await q.evaluate(() => !!document.querySelector('#vts-root header')), 'mint parsed: ' + await q.evaluate(() => !!document.querySelector('#vts-root [data-vts="status"]')?.textContent));
    const r = await h.open('https://www.pump.fun/advanced/coin/' + M1); await sleep(2500);
    check('www + /advanced/coin/ address works', await r.evaluate(() => document.getElementById('vts-root')?.dataset.site) === 'pump' && (await r.evaluate(() => window.__gm.xhr.some(x => /token_stat/.test(x.url)))));
    // the page rebuilds its body: the panel comes back
    await r.evaluate(() => { document.getElementById('vts-root').remove(); }); await sleep(2500);
    check('panel returns after the page drops it', await r.evaluate(() => !!document.getElementById('vts-root')?.isConnected));
    const s = await h.open('https://pump.fun/board'); await sleep(2000);
    check('non-coin pump.fun page: panel up, nothing asked from GMGN', await s.evaluate(() => !!document.getElementById('vts-root')) && await s.evaluate(() => window.__gm.xhr.filter(x => /gmgn\.ai/.test(x.url)).length) === 0);
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // D. Auto-open off → Discord opens nothing; old-version receiver record (no site) is not trusted as a pump.fun tab
  if (want('E')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999', 'vts3.autoload': false}});
    const d = await h.open('https://discord.com/channels/123/1531866550968254514');
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000001', mint('MxntZero'), 'Old Coin', 'OLD', Date.now() - 3600000)); await sleep(3200);
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000002', M1, 'First Coin', 'FRST', Date.now())); await sleep(2500);
    console.log('D. Auto-open off');
    check('nothing opened', h.log.filter(x => x.kind === 'open').length === 0 && h.context.pages().length === 1);
    check('notification says so', h.log.some(x => x.kind === 'note' && /Auto-open is off/.test(x.text)), h.log.filter(x => x.kind === 'note').map(x => x.text).join(' || '));
    check('Discord line explains, and does not send you to a button that would not open calls either', /No pump\.fun tab is open and Auto-open is off: calls are saved and announced, not opened\./.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await h.browser.close(); }
  if (want('F')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999', 'vts3.receiver': {id: 'old-gmgn-tab', at: Date.now() + 60000}}});
    const d = await h.open('https://discord.com/channels/123/1531866550968254514');
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000001', mint('MxntZero'), 'Old Coin', 'OLD', Date.now() - 3600000)); await sleep(3200);
    console.log('E. a receiver saved by an older version (GMGN tab, no site)');
    check('Discord does not count it as a pump.fun tab', /No pump\.fun tab is open/.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000002', M1, 'First Coin', 'FRST', Date.now())); await sleep(6000);
    check('call opens a pump.fun tab, which takes over', h.log.some(x => x.kind === 'open' && x.text === 'https://pump.fun/coin/' + M1) && h.shared['vts3.receiver']?.site === 'pump', JSON.stringify(h.shared['vts3.receiver']));
    // two calls 2 s apart with no tab: one tab only
    await h.browser.close(); }
  for (const slowMs of [0, 3000].filter(x => want('G') || want('G-' + x))) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}, slowMs});
    const d = await h.open('https://discord.com/channels/123/1531866550968254514');
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000001', mint('MxntZero'), 'Old Coin', 'OLD', Date.now() - 3600000)); await sleep(3200);
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000002', M1, 'First Coin', 'FRST', Date.now()));
    await sleep(700);
    await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000003', M2, 'Second Coin', 'SCND', Date.now())); await sleep(9000);
    console.log('F. two calls 0.7 s apart, no coin tab yet' + (slowMs ? ' (coin page takes ' + slowMs / 1000 + ' s to load)' : ' (coin page loads at once)'));
    const pump = h.context.pages().filter(p => /pump\.fun/.test(p.url())), rc = h.shared['vts3.receipts'] || {}, notes = h.log.filter(x => x.kind === 'note').map(x => x.text);
    check('one tab opened for the two calls', h.log.filter(x => x.kind === 'open').length === 1 && pump.length === 1, h.log.filter(x => x.kind === 'open').map(x => x.text).join(', '));
    check('that tab ends on the newest call', pump[0]?.url() === 'https://pump.fun/coin/' + M2, pump.map(p => p.url()).join(', '));
    check('both calls accounted for', !!rc['1000000000000000002'] && rc['1000000000000000003'] > 0, JSON.stringify(rc));
    if (slowMs) { check('the older call is marked skipped, not opened twice', rc['1000000000000000002'] < 0, JSON.stringify(rc));
      check('second notification says a tab is still opening', notes.some(t => /Second Coin \| A coin tab is still opening/.test(t)), notes.join(' || ')); }
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); if (bad.length) console.log('FAILED:\n  ' + bad.join('\n  '));
  process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
