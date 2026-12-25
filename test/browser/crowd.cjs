// 5.4: when is "who is buying" read, and does everything that announces the verdict wait for it? Found by an independent review.
// node crowd.cjs <script>     (ONLY=voice | background-strangers | background-known | record runs one case)
const H = require('./harness.cjs'); const {mint, sleep} = H;
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
const SCRIPT = process.argv[2], ONLY = process.env.ONLY, want = k => !ONLY || ONLY === k;
// Before the script starts: a tab that can be hidden, slow answers, and an own trade list (50 per page, newest first) instead of the harness's.
const head = ({lat = 0, hidden = false, trades}) => `<script>(() => {
  window.__hidden = ${hidden}; Object.defineProperty(document, 'hidden', {configurable: true, get: () => !!window.__hidden});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => window.__hidden ? 'hidden' : 'visible'});
  const list = ${trades}, old = window.__xhrReply;
  window.__xhrReply = r => { const u = String(r.url); if (!/token_trades_v2/.test(u)) return old ? old(r) : null;
    const m = u.match(/\\/sol\\/([1-9A-HJ-NP-Za-km-z]{32,44})/)[1], from = +((u.match(/[?&]cursor=([^&]+)/) || [])[1] || 0), now = Date.now(), all = list(now).filter(t => t.at <= now).sort((a, b) => b.at - a.at);
    return {code: 0, data: {history: all.slice(from, from + 50).map(t => ({event: t.side, timestamp: Math.floor(t.at / 1000), quote_address: 'So11111111111111111111111111111111111111112', quote_amount: .35, amount_usd: 70, base_amount: 2000000 + t.n, price_usd: 0.00004, maker: t.w.padEnd(43, 'x') + 'z', tx_hash: 'tx' + m.slice(0, 8) + t.n, token_address: m})), next: from + 50 < all.length ? String(from + 50) : null}}; };
  const X = window.GM_xmlhttpRequest; window.GM_xmlhttpRequest = r => setTimeout(() => X(r), ${lat});
})();</script>`;
const names = (tag, n) => Array.from({length: n}, (_, i) => tag + String(i).padStart(4, 'a'));
const memory = known => ({v: 1, once: '', known: known.join(''), shares: {pump: Array(25).fill(40)}, coins: []});
const call = (m, id, at) => ({mint: m, name: 'Test Coin', symbol: 'TST', callMc: 38000, callLiq: null, ageSeconds: 840, migrated: false, curvePct: null, volume5m: null, partialVolume: false, conflict: false, topHolder: 3.2, clusters: [], holders: 220, experienced: null, bots: null, fresh: null, snipers: null, id, messageAt: at, receivedAt: at + 500});
const read = p => p.evaluate(() => { const r = document.getElementById('vts-root'), t = k => r?.querySelector('[data-vts="' + k + '"]')?.textContent || ''; return {title: t('vx-title'), why: t('vx-why'), rec: t('vx-rec'), row: [...(r?.querySelectorAll('.ck') || [])].map(e => e.textContent).find(x => /Known buyers/.test(x)) || '', said: [...window.__gm.said], mem: window.__gm.store.get('vts3.crowd'), tg: window.__gm.xhr.filter(x => /telegram/.test(x.url)).map(x => JSON.parse(x.data).text)}; });
(async () => {
  // A busy coin (3 trades a second) whose history takes many slow pages; none of its buyers is known.
  if (want('voice')) {
    const m = mint('Voyce'), id = '100000000000000101', at = Date.now() - 5000, t0 = Date.now() - 1200000;
    const trades = `now => { const out = []; for (let i = 0; ${t0} + i * 334 <= now; i++) out.push({n: i, at: ${t0} + i * 334, side: i % 4 ? 'buy' : 'sell', w: 'Strn' + String(i % 60).padStart(4, 'a')}); return out; }`;
    const h = await H.make(SCRIPT, {coin: {hold70: 0.2}, height: 1500, head: head({lat: 700, trades}), store: {'vts3.authorId': '999', 'vts3.briefingOn': true, 'vts3.tgToken': '1:x', 'vts3.tgChat': '5', 'vts3.tgOn': true, ['vts3.tg.' + id]: {chat: '5', id: 7, at: Date.now(), last: ''}, 'vts3.calls': [call(m, id, at)], 'vts3.crowd': memory([])}});
    const p = await h.open('https://pump.fun/coin/' + m); await sleep(19000); const s = await read(p), g = h.shared['vts3.gm.' + id]?.x49;
    console.log('A busy coin with slow answers');
    check('the bar says DUMP RISK', /DUMP RISK/.test(s.title), s.title);
    check('the voice says it too, once, and no all-clear before it', s.said.length === 1 && /DUMP RISK/.test(s.said[0]) && !/NO TRAP SIGNS/.test(s.said[0]), s.said.join(' // '));
    check('the saved record says it too', g?.kind === 'strangers' && g.crowd === 0, JSON.stringify([g?.kind, g?.say, g?.crowd]));
    check('the Telegram message says it too', /DUMP RISK/.test(s.tg[s.tg.length - 1] || ''), (s.tg[s.tg.length - 1] || '').split('\n').slice(3, 4).join(''));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // Opened in a background tab, looked at 3 minutes later: the buyers since then count, not the ones from before.
  for (const [key, before, after, expected] of [['background-strangers', 'Strn', 'Knwn', false], ['background-known', 'Knwn', 'Strn', true]].filter(x => want(x[0]))) {
    const m = mint('Backgrnd'), T0 = Date.parse('2026-12-20T12:00:00Z'), known = names('Knwn', 60);
    const trades = `now => { const out = []; for (let i = 0; ${T0} - 1200000 + i * 1000 <= now; i++) { const at = ${T0} - 1200000 + i * 1000; out.push({n: i, at, side: i % 4 ? 'buy' : 'sell', w: (at < ${T0} ? '${before}' : '${after}') + String(i % 60).padStart(4, 'a')}); } return out; }`;
    const h = await H.make(SCRIPT, {clock: T0, coin: {hold70: 0.2, created: T0 / 1000 - 600}, height: 1500, head: head({lat: 300, hidden: true, trades}), store: {'vts3.authorId': '999', 'vts3.receiver': {id: 'another-tab', at: T0 + 1e9, site: 'pump'}, 'vts3.crowd': memory(known)}});
    const p = await h.open('https://pump.fun/coin/' + m), run = async sec => { for (let t = 0; t < sec * 1000; t += 500) { await p.clock.runFor(500); await p.evaluate(() => navigator.locks.request('zz', () => 0)); } };
    await run(240); const hid = await read(p); await p.evaluate(() => { window.__hidden = false; document.dispatchEvent(new Event('visibilitychange')); }); await run(12);
    const s = await read(p), c = s.mem.coins[0] || [];
    console.log('Opened in the background, looked at 4 min later; since then ' + (expected ? 'only strangers bought' : 'only known wallets bought'));
    check('[' + key + '] nothing is read while nobody looks', hid.mem.coins.length === 0);
    check('[' + key + '] the reading is made of the buyers since then', c[3] >= 40 && (expected ? c[2] <= 0.1 * c[3] : c[2] >= 0.6 * c[3]), c[2] + ' known of ' + c[3]);
    check('[' + key + '] the bar follows it', /DUMP RISK/.test(s.title) === expected, s.title);
    check('[' + key + '] no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // The record of the verdicts was made by the rules of 5.3: it is not the record of today's verdict.
  if (want('record')) for (const [ver, shown] of [[5.3, false], [5.4, true]]) {
    const m = mint('Recxrd'), h = await H.make(SCRIPT, {coin: {}, height: 1500, store: {'vts3.authorId': '999', 'vts3.calls': [call(m, '100000000000000102', Date.now() - 60000)], 'vts3.bt.vx': {clear: {n: 41, winRate: 44, ev: 3.2}}, 'vts3.bt.summary': {n: 41, winRate: 44, ev: 3.2, evLo: -5, evHi: 11, be: 40, tp: 40, sl: 25, cost: 7, delay: 1, at: Date.now(), rulesVer: ver, rules: []}}});
    const p = await h.open('https://pump.fun/coin/' + m); await sleep(9000); const s = await read(p);
    check('record made by rules ' + ver + ': ' + (shown ? 'shown' : 'not shown, the test is'), /NO TRAP SIGNS/.test(s.title) && /Your calls with this verdict: 41/.test(s.rec) === shown && /Test on [\d,]+ pump\.fun coins/.test(s.rec) !== shown, s.rec);
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); process.exit(bad.length ? 1 : 0);
})();
