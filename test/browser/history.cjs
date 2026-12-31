// "Test my calls" and "Load channel history": a made-up Discord channel that loads old messages while you scroll up and drops the newest ones from
// the page, made-up GeckoTerminal prices, and a clock the test moves, so 40 minutes of price loading pass at once.
// node history.cjs <script>     (ONLY=<name> runs one scene)
const H = require('./harness.cjs'), fs = require('fs');
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
const SCRIPT = process.argv[2], OUT = process.argv[3], CH = 'https://discord.com/channels/123/1531866550968254514', T0 = Date.parse('2026-12-20T12:00:00Z');
const code = n => { let s = ''; for (let i = 0; i < 4; i++) { s = 'ABCDEFGHJKLMNPQRSTUVWXYZ'[n % 24] + s; n = Math.floor(n / 24); } return s; }, coinOf = n => H.mint('Past' + code(n));
// alert n of `total`, 20 minutes apart, the newest 3 h old. Discord groups messages of one sender: only every third one carries the name.
const message = (n, total) => { const at = T0 - 3 * 3600000 - (total - 1 - n) * 20 * 60000, id = String(BigInt(at - 1420070400000) << 22n), html = H.discordMsg(id, coinOf(n), 'Coin ' + n, 'C' + n, at);
  return {n, id, at, mint: coinOf(n), html: n % 3 ? html.replace(/<img[^>]*>/, '').replace(/<h3>.*?<time/s, '<h3><time') : html}; };
// The channel page: newest 50 first; near the top it adds 150 older ones and keeps at most 300 on the page, like Discord does.
const channel = ({list, page, keep, start = 0}) => {
  const sc = document.createElement('div'), ol = document.getElementById('msgs'), bar = document.createElement('div'); sc.className = 'scroller_a1'; sc.style.cssText = 'height:600px;width:600px;overflow-y:auto;color:#ccc';
  document.body.append(sc, bar); sc.append(ol); bar.innerHTML = '<button>You are viewing older messages</button><button>Jump To Present</button>';
  let to = list.length - start, from = Math.max(0, to - 50), busy = false; const st = window.__channel = {loads: 0, jumps: 0};
  const draw = () => { ol.innerHTML = list.slice(from, to).map(m => m.html).join(''); }, mark = () => { bar.className = to < list.length ? 'jumpToPresentBar_0f481' : ''; bar.style.display = to < list.length ? '' : 'none'; };
  bar.lastChild.onclick = bar.firstChild.onclick = () => { st.jumps++; from = Math.max(0, list.length - 50); to = list.length; draw(); mark(); sc.scrollTop = sc.scrollHeight; };
  sc.addEventListener('scroll', () => { if (busy || sc.scrollTop > 300 || !from) return; busy = true;
    setTimeout(() => { const next = Math.max(0, from - page), h = sc.scrollHeight; ol.insertAdjacentHTML('afterbegin', list.slice(next, from).map(m => m.html).join('')); from = next; sc.scrollTop += sc.scrollHeight - h;
      while (to - from > keep) { ol.lastElementChild.remove(); to--; } st.loads++; mark(); busy = false; }, 400); });
  window.__say = m => { list.push(m); if (to === list.length - 1) { to++; ol.insertAdjacentHTML('beforeend', m.html); sc.scrollTop = sc.scrollHeight; } mark(); };
  draw(); mark(); sc.scrollTop = sc.scrollHeight;
};
// Prices: every fourth coin goes to 3x within 10 minutes and stays, the others fall 80% in 5 minutes. Coins ending in …5 were never listed.
const prices = ({list, silentAfter}) => { const by = new Map(list.map(m => [m.mint, m])), was = window.__xhrReply; window.__gt = [];
  window.__xhrReply = o => { const u = new URL(o.url); if (u.hostname !== 'api.geckoterminal.com') return was(o); const p = u.pathname.split('/'); window.__gt.push(u.pathname); if (window.__gt.length > silentAfter) return {__status: 403};
    if (p[5] === 'tokens') { const m = by.get(p[6]); return m && m.n % 10 !== 5 ? {data: [{id: 'solana_Pool' + m.mint.slice(4), attributes: {address: 'Pool' + m.mint.slice(4), reserve_in_usd: '9000'}, relationships: {base_token: {data: {id: 'solana_' + m.mint}}, quote_token: {data: {id: 'solana_So11111111111111111111111111111111111111112'}}}}]} : {__status: 404}; }
    const m = by.get('Past' + p[6].slice(4)), s = Math.floor(m.at / 60000) * 60, rows = [];
    for (let i = -15; i <= 121; i++) { const x = i <= 0 ? 1 : m.n % 4 ? Math.max(0.2, 1 - 0.16 * i) : Math.min(3, 1 + 0.2 * i), y = i < 0 ? 1 : m.n % 4 ? Math.max(0.2, 1 - 0.16 * (i + 1)) : Math.min(3, 1 + 0.2 * (i + 1)); rows.unshift([s + i * 60, 1e-5 * x, 1e-5 * Math.max(x, y), 1e-5 * Math.min(x, y), 1e-5 * y, 500]); }
    return {data: {attributes: {ohlcv_list: rows}}}; }; };
// start: how many messages above the newest the channel stands at the beginning; silentAfter: after so many answers the price site refuses
async function scene({total, store = {}, url = CH, start = 0, silentAfter = 1e9}) {
  const list = Array.from({length: total}, (_, n) => message(n, total)), h = await H.make(SCRIPT, {clock: T0, height: 1000, store: {'vts3.authorId': '999', ...store}}), d = await h.open(url), files = [];
  d.on('download', async f => files.push({name: f.suggestedFilename(), data: JSON.parse(fs.readFileSync(await f.path(), 'utf8'))}));
  await d.evaluate(channel, {list, page: 150, keep: 300, start}); await d.evaluate(prices, {list: list.map(({html, ...m}) => m), silentAfter});
  const run = async (sec, chunk = 500) => { for (let t = 0; t < sec * 1000; t += chunk) { await d.clock.runFor(chunk); await d.evaluate(() => navigator.locks.request('zz', () => 0)); } };
  const see = () => d.evaluate(() => { const q = k => document.querySelector('#vts-root [data-vts="' + k + '"]'), v = k => q(k)?.value; return {button: q('test-calls')?.textContent, shown: !!q('test-calls') && !q('test-row').hidden, note: q('test-note')?.textContent, status: q('bt-status')?.textContent,
    report: document.getElementById('vts-report')?.innerText || '', settings: [v('bt-delay'), v('bt-fill'), v('bt-cost')].join(' '), ...window.__channel, asked: window.__gt.length, bottom: !!document.querySelector('#msgs li:last-child')}; });
  const until = async (cond, max, chunk = 500) => { let s = await see(); for (let t = 0; t < max && !cond(s); t += 5) { await run(5, chunk); s = await see(); } return s; };
  await run(6); await d.click('#vts-root [data-tab="calls"]'); await run(1);
  return {h, d, list, files, run, see, until, press: k => d.click('#vts-root [data-vts="' + k + '"]'), saved: () => d.evaluate(() => window.__gm.store.get('vts3.calls') || []),
    end: async name => { check(name + ': no page errors', h.errs.length === 0, h.errs.slice(0, 3).join(' | ')); await h.browser.close(); }};
}
const SCENES = {
  // ---- a long channel, more alerts than the script saves ----
  'long channel': async name => { const S = await scene({total: 2300, store: {'vts3.gm.x': 1}}), newest = S.list[S.list.length - 1], live = S.list[S.list.length - 7];
    let s = await S.see(); check(name + ': the button is on top of the Calls tab', s.shown && s.button === 'Test my calls' && /about 3\d min/.test(s.note), s.note);
    await S.d.evaluate(([k, v]) => GM_setValue(k, v), ['vts3.gm.' + live.id, {x49: {rulesVer: 5.3, kind: 'team', odds: 91}, delay: 12, v: 2}]);
    await S.press('test-calls'); await S.run(6); s = await S.see(); check(name + ': step 1 says how far back it is', /^Step 1 of 2 · Loading: [\d,]+ alerts, back to \w+ \d+\. Keep this tab in front\. New calls are not opened until this step is done\.$/.test(s.note) && s.button === 'Skip the rest, get the prices', s.note);
    s = await S.until(x => /Step 2/.test(x.note), 120); const saved = await S.saved();
    check(name + ': it reads the channel to its start', /Reached the start of the channel: 2,300 alerts, back to Nov 18/.test(s.status), s.status.slice(0, 90) + ' · ' + s.loads + ' loads');
    check(name + ': the newest 2,000 are saved, not the oldest', saved.length === 2000 && new Set(saved.map(c => c.id)).size === 2000 && saved.every(c => +c.name.slice(5) >= 300) && saved[0].id === newest.id, saved.length + ' saved, oldest ' + Math.min(...saved.map(c => +c.name.slice(5))));
    check(name + ': alerts without a name line are read too', saved.filter(c => +c.name.slice(5) % 3).length > 1300 && saved.every(c => !c.unverified && c.historical));
    check(name + ': it goes back to the newest message', s.jumps === 1 && await S.d.evaluate(id => !!document.getElementById(id), 'chat-messages-1531866550968254514-' + newest.id));
    check(name + ': step 2 counts down', /^Step 2 of 2 · Scoring \d+ of 300 \(about \d+ min left in total\)\. You can use other tabs now; leave this one open\.$/.test(s.note) && s.button === 'Stop and show the result', s.note);
    if (OUT) await S.d.screenshot({path: OUT + '/history-step2.png'});
    // a call that comes in meanwhile is still seen and opened
    const M = H.mint('LiveNow'); await S.d.evaluate(([html, at]) => { const id = String(BigInt(Date.now() - 1420070400000) << 22n); window.__say({html: html.split('IDIDID').join(id).replace('ATATAT', new Date().toISOString())}); }, [H.discordMsg('IDIDID', M, 'Live Coin', 'LIVE', 0).replace(new Date(0).toISOString(), 'ATATAT')]); await S.run(4);
    check(name + ': a new call is still opened while prices load', S.h.log.some(x => x.kind === 'open' && x.text === 'https://pump.fun/coin/' + M));
    await S.run(60, 1000); await S.press('test-calls'); s = await S.until(x => x.report, 60);
    check(name + ': stopping shows the result so far', /Calls scored/i.test(s.report) && s.button === 'Test my calls' && /^Done\. Saved as voltrak-calls-2026-12-20\.json in your downloads, \d+ calls with prices/.test(s.note), s.note);
    check(name + ': buys a minute late, careful fills, all costs', s.settings === '1 cautious 7' && /buy at 1 min after the alert/.test(s.report) && /Costs 7%/.test(s.report));
    if (OUT) await S.d.screenshot({path: OUT + '/history-report.png'});
    const f = S.files[0], F = f?.data, got = Object.keys(F?.prices || {}), order = [...S.list].reverse().filter(m => m.n % 10 !== 5).map(m => m.id);
    check(name + ': one file, with every alert', S.files.length === 1 && f.name === 'voltrak-calls-2026-12-20.json' && F.calls.length === 2301 && F.calls[F.calls.length - 1].name === 'Coin 0', f && f.name + ', ' + F.calls.length + ' calls');
    check(name + ': prices of the newest calls first', got.length > 5 && got.every(id => order.slice(0, got.length).includes(id)) && F.prices[got[0]].length > 120 && F.prices[got[0]][0].length === 6 && F.pricesAt[got[0]] > 0, got.length + ' calls with prices');
    check(name + ': with the full text of every alert', F.calls.filter(c => /CA: Past/.test(c.text)).length === 2300 && saved.every(c => !('text' in c)));
    check(name + ': what the script said live is in it', F.live[live.id]?.x49?.kind === 'team' && F.version === S.h.version && F.rules);
    await S.d.evaluate(() => document.getElementById('vts-report').remove()); const loads = (await S.see()).loads; await S.press('test-calls'); await S.run(20, 1000); s = await S.see();
    check(name + ': pressing again goes on where it was', /Step 2 of 2/.test(s.note) && s.loads === loads, s.note); await S.end(name); },
  // ---- a short channel, to the end ----
  'short channel': async name => { const S = await scene({total: 60, store: {'vts3.tgToken': '1:secret', 'vts3.heliusKey': 'hk-secret', 'vts3.myWallet': 'WalletSecret', 'vts3.mine.x': [1]}});
    await S.press('test-calls'); let s = await S.until(x => x.report, 900, 1000);
    // 60 calls: 6 never listed, 54 scored; every fourth goes to 3x
    const win = S.list.filter(m => m.n % 10 !== 5 && m.n % 4 === 0).length;
    check(name + ': every call is scored, by itself', /CALLS SCORED\s+54/i.test(s.report) && /6 saved calls had no price data/.test(s.report), (s.report.match(/calls scored\s+\d+/i) || [''])[0]);
    check(name + ': the win rate is the share of coins that doubled', new RegExp('WIN RATE\\s+' + Math.round(100 * win / 54) + '%', 'i').test(s.report), (s.report.match(/win rate\s+\d+%/i) || [''])[0] + ', ' + win + ' of 54');
    check(name + ': says what the report is worth', /Losing: the whole 95% range/.test(s.report)); const F = S.files[0]?.data, text = JSON.stringify(F);
    check(name + ': the file has all prices and nothing private', Object.keys(F.prices).length === 54 && F.calls.length === 60 && !/secret/i.test(text) && !/authorId/.test(text), Math.round(text.length / 1024) + ' KB');
    check(name + ': the result is announced', S.h.log.some(x => x.kind === 'note' && /your calls are tested/.test(x.text))); await S.end(name); },
  // ---- things that go wrong ----
  'wrong channel and a hidden tab': async name => { const S = await scene({total: 400, url: 'https://discord.com/channels/123/999'}); await S.press('test-calls'); await S.run(3); let s = await S.see();
    check(name + ': says to open the VolTrak channel', s.note === 'Open the VolTrak channel first.' && s.button === 'Test my calls' && !S.files.length, s.note); await S.end(name);
    const Q = await scene({total: 1700}); await Q.d.evaluate(() => Object.defineProperty(document, 'hidden', {get: () => window.__hide, configurable: true})); await Q.press('test-calls'); await Q.run(3); await Q.d.evaluate(() => { window.__hide = true; }); await Q.run(3); const before = (await Q.see()).loads; await Q.run(30); s = await Q.see();
    check(name + ': a tab in the background waits', s.loads === before && before < 6 && /^Step 1 of 2 · Paused at [\d,]+ alerts, back to \w+ \d+\. Discord only loads old messages while you look at this tab/.test(s.note), s.note + ' · ' + s.loads + ' loads');
    await Q.d.evaluate(() => { window.__hide = false; }); s = await Q.until(x => /Step 2/.test(x.note), 60); check(name + ': and goes on when it is back in front', /start of the channel: 1,700 alerts/.test(s.status), s.status.slice(0, 70));
    await Q.end(name);
    const L = await scene({total: 1700}); await L.press('test-calls'); await L.run(3); await L.d.evaluate(() => history.pushState({}, '', '/channels/123/777')); await L.run(4); const was = (await L.see()).loads; await L.run(10); s = await L.see();
    check(name + ': clicking to another channel stops it', s.note === 'Stopped: you left the VolTrak channel. Open it and press again.' && s.button === 'Test my calls' && s.loads === was && !s.report, s.note); await L.end(name); },
  // ---- a call that comes in while the old alerts load, and a click too many ----
  'while the old alerts load': async name => { const S = await scene({total: 2600}), first = [];
    await S.press('test-calls'); first.push((await S.see()).note); for (let i = 0; i < 8; i++) { await S.run(.1, 100); first.push((await S.see()).note); }
    check(name + ': step 1 is announced from the first moment', first.every(x => /^Step 1 of 2/.test(x)), first.find(x => !/^Step 1/.test(x)) || first[0]);
    await S.press('test-calls'); await S.run(5); let s = await S.see(); check(name + ': a double click is one click', /^Step 1 of 2 · Loading/.test(s.note) && s.button === 'Skip the rest, get the prices', s.note);
    const M = H.mint('LateNow'); await S.d.evaluate(([html]) => { const id = String(BigInt(Date.now() - 1420070400000) << 22n); window.__say({html: html.split('IDIDID').join(id).replace('ATATAT', new Date().toISOString())}); }, [H.discordMsg('IDIDID', M, 'Late Coin', 'LATE', 0).replace(new Date(0).toISOString(), 'ATATAT')]);
    s = await S.until(x => /Step 2/.test(x.note), 200); const saved = await S.saved(), late = saved.find(c => c.mint === M);
    check(name + ': the old alerts are all there', saved.length === 2000 && /start of the channel: 2,60[01] alerts/.test(s.status), saved.length + ' saved'); check(name + ': the call that came in is saved and announced, not opened', !!late && S.h.log.some(x => x.kind === 'note' && /1 call came in while old alerts were loading/.test(x.text) && /Late Coin/.test(x.text)) && !S.h.log.some(x => x.kind === 'open'), s.status.slice(0, 150));
    await S.end(name); },
  // ---- the price site ----
  'price site refuses': async name => { const S = await scene({total: 320, silentAfter: 0}); await S.press('test-calls'); let s = await S.until(x => x.button === 'Test my calls' && /^No prices/.test(x.note), 400), F = S.files[0];
    check(name + ': it gives up after five calls, not after 300', s.asked === 5, s.asked + ' requests'); check(name + ': it does not say done', /^No prices: GeckoTerminal does not answer right now\. Saved 320 alerts without prices as voltrak-calls-2026-12-20\.json\. Press again later/.test(s.note) && !s.report, s.note);
    check(name + ': the alerts are in the file all the same', S.files.length === 1 && F.data.calls.length === 320 && Object.keys(F.data.prices).length === 0 && F.data.calls.every(c => c.text)); check(name + ': no false "your calls are tested"', !S.h.log.some(x => /your calls are tested/.test(x.text)) && S.h.log.some(x => /nothing was tested/.test(x.text))); await S.end(name);
    const Q = await scene({total: 320, silentAfter: 40}); await Q.press('test-calls'); s = await Q.until(x => x.report, 600); const n = Object.keys(Q.files[0].data.prices).length;
    check(name + ': half way it shows what it has', n > 10 && n < 25 && s.note.startsWith('Stopped early: GeckoTerminal does not answer right now. Saved as voltrak-calls-2026-12-20.json in your downloads, ' + n + ' calls with prices'), s.note); await Q.end(name); },
  // ---- where the channel stands, and what was saved before ----
  'an old message and saved alerts': async name => { const S = await scene({total: 900, start: 600}); await S.press('test-calls'); let s = await S.until(x => /Step 2/.test(x.note), 200), saved = await S.saved();
    check(name + ': it starts at the newest message', saved.length === 900 && saved[0].name === 'Coin 899', saved.length + ' saved, newest ' + saved[0].name); await S.end(name);
    const all = saved.map(c => ({...c, pinned: 1})), Q = await scene({total: 900, store: {'vts3.calls': all, 'vts3.recordedMints': ['MxntRec'], 'vts3.samples.MxntRec': [{t: 1}]}}); await Q.press('test-calls'); s = await Q.until(x => /Scoring [5-9] of/.test(x.note), 300); await Q.press('test-calls'); s = await Q.until(x => x.report, 60); const F = Q.files[0].data;
    check(name + ': alerts saved earlier come with their full text and keep what was saved', F.calls.length === 900 && F.calls.every(c => /CA: Past/.test(c.text) && c.pinned === 1)); check(name + ': the 10-second readings are not in this file', Object.keys(F.samples).length === 0);
    await Q.d.evaluate(() => document.getElementById('vts-report').remove()); await Q.press('export'); await Q.run(1); check(name + ': they are in "Export data"', Q.files[1]?.data.samples.MxntRec?.length === 1); await Q.end(name); },
  // ---- VolTrak posts from another account than the saved one ----
  'another sender': async name => { const S = await scene({total: 200, store: {'vts3.authorId': '111'}}); await S.press('test-calls'); let s = await S.until(x => /another account/.test(x.note), 100);
    check(name + ': says what to do instead of "done"', /^These alerts come from another account than the one saved as VolTrak\. Press “Re-learn VolTrak sender” in Settings/.test(s.note) && s.asked === 0 && !S.files.length && !s.report, s.note);
    await S.d.click('#vts-root [data-tab="settings"]'); await S.press('author-reset'); await S.run(10); const saved = await S.saved(); check(name + ': re-learning clears the mark on the saved alerts', saved.length === 200 && saved.every(c => !c.unverified && !c.authorId && !c.sender));
    await S.d.click('#vts-root [data-tab="calls"]'); await S.press('test-calls'); s = await S.until(x => /Scoring 3 of/.test(x.note), 100); check(name + ': then the test runs', /Scoring 3 of 200/.test(s.note) && s.asked > 0, s.note); await S.end(name); },
  // ---- the older button ----
  'load channel history': async name => { const S = await scene({total: 2300}); await S.press('bt-history'); const s = await S.until(x => /Reached the start/.test(x.status), 120), saved = await S.saved();
    check(name + ': keeps the newest 2,000', saved.length === 2000 && saved.every(c => +c.name.slice(5) >= 300), saved.length + ' saved, oldest ' + Math.min(...saved.map(c => +c.name.slice(5))));
    check(name + ': no prices are fetched', s.asked === 0 && !s.report && s.button === 'Test my calls'); await S.press('export'); await S.run(1);
    check(name + ': Export data has all of them', S.files[0]?.data.calls.length === 2300); await S.end(name); },
};
(async () => {
  const only = process.env.ONLY, part = /^(\d)\/(\d)$/.exec(only || ''); let list = Object.entries(SCENES); if (part) list = list.filter((_, i) => i % +part[2] === +part[1] - 1); else if (only) list = list.filter(([k]) => k === only);
  for (const [name, fn] of list) { console.log(name); await fn(name); }
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); if (bad.length) console.log('FAILED:\n  ' + bad.join('\n  ')); process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
