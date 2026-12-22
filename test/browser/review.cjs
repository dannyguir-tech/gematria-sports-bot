// 5.2.2: the cases an independent review found in 5.2.1's pump.fun code, two found while fixing them (P, Q), and one worry measured (R). node review.cjs <script>
const H = require('./harness.cjs'); const {discordMsg, mint, sleep} = H;
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
const txt = (p, key) => p.evaluate(k => document.querySelector('#vts-root [data-vts="' + k + '"]')?.textContent || null, key);
const SCRIPT = process.argv[2], CH = 'https://discord.com/channels/123/1531866550968254514';
const ONLY = process.env.ONLY, want = k => !ONLY || ONLY === k;   // ONLY=H runs one case; run.cjs starts them side by side
const M0 = mint('MxntZero'), M1 = mint('MxntFxrst'), M2 = mint('MxntSecond'), M3 = mint('MxntThxrd'), B1 = mint('BxnkCxxn', 'bonk');
const discordTab = async h => { const d = await h.open(CH);
  await d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000001', M0, 'Old Coin', 'OLD', Date.now() - 3600000)); await sleep(3200); return d; };
const say = (d, id, m, name, sym) => d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg(id, m, name, sym, Date.now()));
const opens = h => h.log.filter(x => x.kind === 'open').map(x => x.text), notes = h => h.log.filter(x => x.kind === 'note').map(x => x.text);
(async () => {
  // H. no coin tab; a Bonk call, then a pump.fun call 3 s later: both open (5.2.1 lost the second one)
  if (want('H')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}}); const d = await discordTab(h);
    await say(d, '1000000000000000002', B1, 'Bonk Coin', 'BNK'); await sleep(3000);
    await say(d, '1000000000000000003', M1, 'First Coin', 'FRST'); await sleep(7000);
    console.log('H. Bonk call, then a pump.fun call 3 s later, no coin tab open');
    check('the Bonk coin opened on GMGN', opens(h)[0] === 'https://gmgn.ai/sol/token/' + B1, opens(h).join(', '));
    check('the pump.fun coin opened too', opens(h)[1] === 'https://pump.fun/coin/' + M1 && opens(h).length === 2, opens(h).join(', '));
    check('second notification says it was opened', notes(h).some(t => /First Coin \| Opened on pump\.fun/.test(t)), notes(h).join(' || '));
    const rc = h.shared['vts3.receipts'] || {};
    check('both calls are signed for (the Bonk one by Discord)', rc['1000000000000000002'] > 0 && rc['1000000000000000003'] > 0, JSON.stringify(rc));
    check('the pump.fun tab is the receiver', h.shared['vts3.receiver']?.site === 'pump', JSON.stringify(h.shared['vts3.receiver']));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // I. the receiving tab is gone but still counts as alive: the call is opened from Discord after a few seconds
  for (const how of ['closed', 'frozen'].filter(x => want('I') || want('I-' + x))) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}}); const d = await discordTab(h);
    await say(d, '1000000000000000002', M1, 'First Coin', 'FRST'); await sleep(6000);
    const pump = h.context.pages().find(p => /pump\.fun/.test(p.url())), old = h.shared['vts3.receiver']?.id;
    await pump.close(); await sleep(300);
    // closed: the tab said goodbye (20 s of grace). frozen: it said nothing, so its last heartbeat keeps it "alive" for 90 s.
    await d.evaluate(([how]) => { const r = GM_getValue('vts3.receiver', null); GM_setValue('vts3.receiver', how === 'closed' ? {...r, leaving: Date.now()} : {...r, at: Date.now()}); }, [how]);
    await sleep(500);
    check('[' + how + '] Discord still believes a pump.fun tab is connected', /A pump\.fun tab is connected/.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await say(d, '1000000000000000003', M2, 'Second Coin', 'SCND'); await sleep(2500);
    console.log('I. the receiving tab was ' + how + ' just before a call');
    check('[' + how + '] nothing opened in the first seconds (handed to the tab)', opens(h).length === 1, opens(h).join(', '));
    await sleep(10000);
    check('[' + how + '] Discord opened the call itself', opens(h).length === 2 && opens(h)[1] === 'https://pump.fun/coin/' + M2, opens(h).join(', '));
    check('[' + how + '] and said so', notes(h).some(t => /Second Coin \| No coin tab took this call: opened on pump\.fun/.test(t)), notes(h).slice(-2).join(' || '));
    const r = h.shared['vts3.receiver'];
    check('[' + how + '] the new tab holds the role', r?.site === 'pump' && r.id !== old && !r.leaving, JSON.stringify(r));
    check('[' + how + '] the call is signed for once', h.shared['vts3.receipts']?.['1000000000000000003'] > 0 && h.context.pages().filter(p => /pump\.fun/.test(p.url())).length === 1);
    await say(d, '1000000000000000004', M3, 'Third Coin', 'THRD'); await sleep(5000);
    const now = h.context.pages().filter(p => /pump\.fun/.test(p.url()));
    check('[' + how + '] the next call goes straight to that tab', now.length === 1 && now[0].url() === 'https://pump.fun/coin/' + M3 && opens(h).length === 2, now.map(p => p.url()).join(', '));
    check('[' + how + '] no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // J. three opened tabs in a row never started the script: opening stops and says why; a tab that does start clears it
  if (want('J')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999', 'vts3.spawnMiss': 3, 'vts3.spawnAt': Date.now() - 60000}}); const d = await discordTab(h);
    console.log('J. the last 3 opened tabs never started the script');
    check('Discord line says opening is paused and how to fix it', /never started this script/.test(await txt(d, 'receiver') || '') && /Open coins on/.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await say(d, '1000000000000000002', M1, 'First Coin', 'FRST'); await sleep(3000);
    check('a new call opens no tab', opens(h).length === 0 && h.context.pages().length === 1, opens(h).join(', '));
    check('its notification says why', notes(h).some(t => /First Coin \| Not opened: the last 3 coin tabs never started the script/.test(t)), notes(h).join(' || '));
    check('the call is still saved', (h.shared['vts3.calls'] || []).some(c => c.id === '1000000000000000002'));
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(7000);
    check('a pump.fun tab opened by hand starts the script and clears the pause', h.shared['vts3.spawnMiss'] === 0 && h.shared['vts3.receiver']?.site === 'pump', 'spawnMiss ' + h.shared['vts3.spawnMiss']);
    check('Discord line is back to connected', /A pump\.fun tab is connected/.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await say(d, '1000000000000000003', M2, 'Second Coin', 'SCND'); await sleep(5000);
    check('the next call opens in that tab', p.url() === 'https://pump.fun/coin/' + M2 && opens(h).length === 0, p.url());
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // K. panel hidden to the corner from the start: bot stats are still counted, so the corner button and the record use them
  if (want('K')) { const h = await H.make(SCRIPT, {store: {'vts3.tucked.pump': true}});
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(11000);
    const s = await p.evaluate(() => ({hidden: document.getElementById('vts-root').hidden, pct: document.querySelector('#vts-root [data-vts="bots-pct"]').textContent, lvl: document.querySelector('#vts-root [data-vts="bots-level"]').textContent,
      launch: document.getElementById('vts-launch')?.title || '', buyers: document.querySelector('#vts-root [data-vts="vol-bots"]').title}));
    console.log('K. panel hidden to the corner when the page loads');
    check('panel is hidden, corner button is there', s.hidden && /click to open/.test(s.launch), s.launch);
    check('bot stats are counted while hidden', s.pct !== '—' && s.lvl !== 'No data' && /wallets bought \$15\+/.test(s.buyers), 'bots ' + s.pct + ' · ' + s.lvl);
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // L. Auto-open: the switch is on the Discord panel too, and while it is off no text claims a call was sent
  if (want('L')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}}); const d = await discordTab(h);
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(6500);
    console.log('L. Auto-open switched off on Discord, a pump.fun tab is open');
    check('Discord shows the Auto-open switch, not the "Use this tab" button', await d.evaluate(() => { const a = document.querySelector('#vts-root [data-vts="autoload"]'), c = document.querySelector('#vts-root [data-vts="claim"]'); return !!a && a.offsetParent !== null && c.hidden; }));
    await d.evaluate(() => { const a = document.querySelector('#vts-root [data-vts="autoload"]'); a.checked = false; a.onchange(); }); await sleep(1500);
    check('the setting is saved and the coin tab follows', h.shared['vts3.autoload'] === false && await p.evaluate(() => document.querySelector('#vts-root [data-vts="autoload"]').checked) === false);
    check('Discord line: connected, but Auto-open is off', /connected, but Auto-open is off/.test(await txt(d, 'receiver') || ''), await txt(d, 'receiver'));
    await say(d, '1000000000000000002', M2, 'Second Coin', 'SCND'); await sleep(9000);
    check('the call is not opened anywhere', p.url() === 'https://pump.fun/coin/' + M1 && opens(h).length === 0, p.url());
    check('notification says Auto-open is off (5.2.1 said "Sent to your pump.fun tab")', notes(h).some(t => /Second Coin \| Auto-open is off/.test(t)) && !notes(h).some(t => /Sent to your/.test(t)), notes(h).join(' || '));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // M. "Use this tab for calls" on one of two GMGN tabs while a pump.fun tab holds the role: the pressed tab keeps it
  if (want('M')) { const h = await H.make(SCRIPT);
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(6500);
    const g1 = await h.open('https://gmgn.ai/sol/token/' + M2), g2 = await h.open('https://gmgn.ai/sol/token/' + M3); await sleep(6500);
    const id1 = await g1.evaluate(() => sessionStorage.getItem('vts3.tab'));
    await g1.evaluate(() => document.querySelector('#vts-root [data-vts="claim"]').click()); await sleep(800);
    const soon = h.shared['vts3.receiver'];
    await sleep(7000);
    console.log('M. "Use this tab for calls" pressed on one of two GMGN tabs');
    check('the role is never dropped on the way', soon?.id === id1, JSON.stringify(soon));
    check('the pressed tab holds the role', h.shared['vts3.receiver']?.id === id1 && h.shared['vts3.openOn'] === 'gmgn', JSON.stringify(h.shared['vts3.receiver']));
    check('pressed tab says it receives; the other two are display only', /Receiving calls/.test(await txt(g1, 'status') || '') && /Display only: another tab receives calls/.test(await txt(g2, 'status') || '') && /Display only: calls open on GMGN/.test(await txt(p, 'status') || ''),
      [await txt(g1, 'status'), await txt(g2, 'status'), await txt(p, 'status')].join(' | '));
    // N. what each page can see of the panel
    check('pump.fun’s page gets no verdict object; GMGN’s page still does', await p.evaluate(() => typeof window.__VTS48_CURRENT__) === 'undefined' && await g1.evaluate(() => typeof window.__VTS48_CURRENT__) === 'object');
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // O. the open tab of the panel is remembered per site: pump.fun does not overwrite GMGN's
  if (want('O')) { const h = await H.make(SCRIPT, {store: {'vts3.tab.gmgn': 'scanner'}});
    const p = await h.open('https://pump.fun/coin/' + M1); await sleep(3000);
    console.log('O. panel tab memory');
    check('pump.fun keeps its own, GMGN’s is untouched', h.shared['vts3.tab.gmgn'] === 'scanner' && h.shared['vts3.tab.pump'] === 'live', JSON.stringify({gmgn: h.shared['vts3.tab.gmgn'], pump: h.shared['vts3.tab.pump']}));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // P. calls open on pump.fun; a Bonk call opens in a GMGN tab, and the owner goes back to another tab at once.
  //    No tab holds the receiver role on GMGN, so that tab keeps the call's records itself for 3 minutes, in front or not.
  if (want('P')) { const HIDE = `<script>if(location.hostname==='gmgn.ai')setTimeout(()=>{window.__gmLog('hide',String(GM_getValue('vts3.gmIds',[]).length));
      Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'hidden'});
      document.dispatchEvent(new Event('visibilitychange'));},700);</script>`;
    const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}, head: HIDE}); const d = await discordTab(h), ID = '1000000000000000002';
    const t0 = Date.now(); await say(d, ID, B1, 'Bonk Coin', 'BNK'); await sleep(9000);
    const g = h.context.pages().find(p => /gmgn\.ai/.test(p.url())), f1 = h.seen.gmgnFetch;
    // GMGN's own trade socket keeps sending while the tab is in the background: trades stamped from..to, one every 2 s
    const feed = (from, to) => g.evaluate(([mint, from, to]) => { const ws = window.__feed || (window.__feed = new WebSocket('wss://ws.gmgn.ai/quotation?x=1')), rows = [];
      for (let at = from, i = 0; at <= to; at += 2000, i++) rows.push({a: mint, e: i % 4 ? 'buy' : 'sell', t: Math.floor(at / 1000), au: 60 + (i % 5) * 20, qa: 0.3 + (i % 5) * 0.1, qad: 'So11111111111111111111111111111111111111112',
        ba: 1500000 + i, pu: 0.00004, m: ('Feeder' + String(i % 17).padStart(2, '0')).padEnd(43, 'x') + 'z', h: 'feed' + at});
      const e = new Event('message'); e.data = JSON.stringify({channel: 'token_activity', data: rows}); ws.dispatchEvent(e); }, [B1, from, to]);
    await feed(t0 + 2000, Date.now());
    console.log('P. Bonk call opened on GMGN, tab sent to the background 0.7 s after it loaded');
    check('the tab went to the background before anything was saved', !!g && h.log.find(x => x.kind === 'hide')?.text === '0' && await g.evaluate(() => document.hidden), JSON.stringify(h.log.filter(x => x.kind === 'hide')));
    check('it does not hold the receiver role', !h.shared['vts3.receiver'] && /Display only: calls open on pump\.fun/.test(await txt(g, 'status') || ''), await txt(g, 'status'));
    await sleep(Math.max(0, 40000 - (Date.now() - t0))); await feed(t0 + 12000, Date.now());
    const rec = h.shared['vts3.gm.' + ID], f2 = h.seen.gmgnFetch;
    check('it kept reading GMGN in the background', f2 > f1 + 3, f1 + ' → ' + f2 + ' requests');
    check('the verdict is saved, with the bot reading and the sell check in it', !!rec && rec.x49?.grade && rec.exitCost != null && (h.shared['vts3.gmIds'] || []).includes(ID), rec ? JSON.stringify({grade: rec.x49?.grade, delay: rec.delay, exitCost: rec.exitCost}) : 'no record');
    await sleep(Math.max(0, 68000 - (Date.now() - t0)));
    const feat = h.shared['vts3.feat.' + ID];
    check('bot stats 60 s after the call are recorded from the trades that came in meanwhile', feat?.vb60?.n >= 15 && feat.vb60.wallets >= 10, JSON.stringify(feat?.vb60 ? {n: feat.vb60.n, wallets: feat.vb60.wallets, complete: feat.vb60.complete} : null));
    // the call turns 3 minutes old: the tab rests again
    await d.evaluate(id => { const c = GM_getValue('vts3.calls', []); for (const x of c) if (x.id === id) { x.messageAt -= 200000; x.receivedAt -= 200000; } GM_setValue('vts3.calls', c); }, ID);
    await sleep(3000); const f3 = h.seen.gmgnFetch; await sleep(12000);
    check('after 3 minutes the background tab stops asking', h.seen.gmgnFetch === f3, f3 + ' → ' + h.seen.gmgnFetch + ' requests');
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // Q. the page rebuilds its <head> and <body> after loading (single-page apps can): the panel comes back with all of its styles
  if (want('Q')) { const h = await H.make(SCRIPT); const p = await h.open('https://pump.fun/coin/' + M1); await sleep(4000);
    const look = () => p.evaluate(() => { const r = document.getElementById('vts-root'), t = r?.querySelector('.tools'), l = document.getElementById('vts-launch');
      return {there: !!r && r.isConnected, fixed: !!r && getComputedStyle(r).position === 'fixed', tools: t ? getComputedStyle(t).borderTopLeftRadius : null, launch: !!l && l.isConnected && getComputedStyle(l).display !== 'none'}; });
    const wipe = () => p.evaluate(() => { document.head.replaceChildren(); document.body.replaceChildren(); });
    const before = await look(); await wipe(); await sleep(2500); const after = await look();
    console.log('Q. the page rebuilds its <head> and <body>');
    check('before: panel there, main styles and tools-box styles applied', before.there && before.fixed && before.tools === '10px', JSON.stringify(before));
    check('after: the panel is back', after.there, JSON.stringify(after));
    check('after: both style blocks are back with it', after.fixed && after.tools === '10px', JSON.stringify(after));
    await p.keyboard.down('Alt'); await p.keyboard.press('KeyV'); await p.keyboard.up('Alt'); await sleep(500); await wipe(); await sleep(2500);
    const tucked = await look();
    check('hidden to the corner, rebuilt again: the corner button is back', tucked.there && tucked.launch, JSON.stringify(tucked));
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  // R. two Discord tabs are open on the VolTrak channel and both see the same call: it is saved, announced and opened once
  if (want('R')) { const h = await H.make(SCRIPT, {store: {'vts3.authorId': '999'}}); const d1 = await discordTab(h), d2 = await discordTab(h), ID = '1000000000000000002';
    const html = discordMsg(ID, M1, 'First Coin', 'FRST', Date.now());
    await Promise.all([d1, d2].map(d => d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), html))); await sleep(14000);
    console.log('R. two Discord tabs see the same call');
    check('opened once', opens(h).length === 1 && h.context.pages().filter(p => /pump\.fun/.test(p.url())).length === 1, opens(h).join(', '));
    check('announced once', notes(h).filter(t => /First Coin/.test(t)).length === 1, notes(h).join(' || '));
    check('saved once, signed for by the coin tab', (h.shared['vts3.calls'] || []).filter(c => c.id === ID).length === 1 && h.shared['vts3.receipts']?.[ID] > 0);
    check('no page errors', h.errs.length === 0, h.errs.join(' | ')); await h.browser.close(); }
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); if (bad.length) console.log('FAILED:\n  ' + bad.join('\n  '));
  process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
