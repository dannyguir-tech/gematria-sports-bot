// 5.2.2: fixes from an independent review of the pump.fun code in 5.2.1 (the scoring rules are still 5.2.1).
// The trade list read on pump.fun, who opens a call, and when Discord opens it itself.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const WSOL = 'So11111111111111111111111111111111111111112', MINT = 'CoxnTestMxntAddressxxxxxxxxxxxxxxxxxxxpump';
const KEEP = 360000, T0 = Date.UTC(2026, 11, 6, 12, 0);
const wallet = i => ('Wa11et' + String(i).padStart(3, '0')).padEnd(43, 'x') + 'z';
// One trade as the tab holds it, and the same trade as a row of GMGN's list.
const tr = (at, id, o = {}) => ({at, side: 'buy', usd: 60, sol: 0.3, amount: 1500000 + id, price: 0.00004, wallet: wallet(id % 40), hash: 'tx' + id, src: 'api', ...o});
const row = (at, id, o = {}) => ({event: id % 4 ? 'buy' : 'sell', timestamp: Math.floor(at / 1000), quote_address: WSOL, quote_amount: 0.3, amount_usd: 60, base_amount: 1500000 + id, price_usd: 0.00004, maker: wallet(id % 40), tx_hash: 'tx' + id, token_address: MINT, ...o});

test('who opens a call: a live coin tab takes it; with none Discord opens one tab per 20 s; Auto-open off opens nothing', () => {
  const plan = o => V.callPlan({alive: false, own: true, auto: true, sinceSpawn: Infinity, misses: 0, ...o});
  assert.equal(plan({alive: true}), 'receiver');
  assert.equal(plan({alive: true, own: false}), 'receiver', 'a Bonk coin goes through the live tab, which opens GMGN');
  assert.equal(plan({}), 'open');
  assert.equal(plan({sinceSpawn: 5000, misses: 1}), 'opening', 'the tab opened 5 s ago has not started yet: it takes this call');
  assert.equal(plan({sinceSpawn: 20001, misses: 1}), 'open', 'after 20 s it is not waited for');
  assert.equal(plan({sinceSpawn: 5000, misses: 0}), 'open', 'the tab opened 5 s ago did start and is gone again (closed): open a new one at once');
  assert.equal(plan({auto: false}), 'off'); assert.equal(plan({auto: false, alive: true}), 'off', 'a live tab does not open calls either while Auto-open is off');
});

test('a Bonk or Stonk.fun call never blocks the next call: its GMGN tab is not counted as "a tab is still opening"', () => {
  // 5.2.1: the GMGN tab opened for a Bonk coin armed the 20 s limiter, though that tab can never take a call for pump.fun.
  assert.equal(V.callPlan({alive: false, own: false, auto: true, sinceSpawn: 1000, misses: 0}), 'open', 'a second Bonk call 1 s later opens too');
  assert.equal(V.callPlan({alive: false, own: false, auto: true, sinceSpawn: 1000, misses: 9}), 'open', 'and is not held back by tabs that failed on the other site');
});

test('tabs that never start the script: after 3 in a row opening stops, with one more try every 30 min', () => {
  const plan = (misses, sinceSpawn) => V.callPlan({alive: false, own: true, auto: true, sinceSpawn, misses});
  assert.equal(V.SPAWN.maxMiss, 3); assert.equal(V.SPAWN.gapMs, 20000); assert.equal(V.SPAWN.retryMs, 1800000);
  assert.equal(plan(2, 60000), 'open'); assert.equal(plan(3, 60000), 'paused'); assert.equal(plan(7, 29 * 60000), 'paused');
  assert.equal(plan(3, 10000), 'opening', 'the third tab gets its 20 s like the others');
  assert.equal(plan(3, 30 * 60000 + 1), 'open', 'one more try after 30 min');
  assert.equal(V.callPlan({alive: true, own: true, auto: true, sinceSpawn: 1000, misses: 9}), 'receiver', 'a tab that did start takes calls again at once');
});

test('trade keys: by transaction hash, else time + side + wallet + size; a row with neither gets none', () => {
  assert.equal(V.tradeKey(tr(T0, 1)), 'tx1:buy:' + wallet(1) + ':1500001');
  assert.equal(V.tradeKey(tr(T0, 1, {hash: null})), 'n:' + T0 + ':buy:' + wallet(1) + ':1500001');
  assert.equal(V.tradeKey(tr(T0, 1, {hash: null, wallet: null})), null);
  assert.equal(V.tradeKey(tr(T0, 1, {hash: null, src: 'ws'})), null, 'only rows from the list get the fallback key');
});

test('one page of the trade list: new rows are taken, a held trade or a row older than the window ends the read', () => {
  const now = T0, edge = now - KEEP, known = new Set([V.tradeKey(tr(now - 30000, 3))]), seen = new Set();
  const page = [tr(now - 1000, 1), tr(now - 9000, 2), tr(now - 30000, 3), tr(now - 400000, 4), tr(now - 3600000, 5)];
  const p = V.tradePage(page, known, seen, edge);
  assert.deepEqual(p.fresh.map(t => t.hash), ['tx1', 'tx2']); assert.equal(p.joined, true); assert.equal(p.met, true); assert.equal(p.oldest, now - 9000);
  // nothing held, only old rows: the read ends, nothing is added (5.2.1 added tx4 and tx5 again after every clean-up)
  const q = V.tradePage([tr(now - 400000, 4), tr(now - 3600000, 5)], new Set(), new Set(), edge);
  assert.deepEqual(q.fresh, []); assert.equal(q.joined, true); assert.equal(q.met, false); assert.equal(q.oldest, null);
  // 50 new rows and nothing else: not joined, the next page is needed
  const r = V.tradePage(Array.from({length: 50}, (_, i) => tr(now - i * 100, 100 + i)), new Set(), new Set(), edge);
  assert.equal(r.fresh.length, 50); assert.equal(r.joined, false); assert.equal(r.oldest, now - 4900);
});

test('one page: a row repeated from the page before is not added twice and does not count as "reached a held trade"', () => {
  const now = T0, seen = new Set(), known = new Set();
  const p1 = V.tradePage([tr(now - 1000, 1), tr(now - 2000, 2)], known, seen, now - KEEP);
  const p2 = V.tradePage([tr(now - 2000, 2), tr(now - 3000, 3)], known, seen, now - KEEP);   // the list moved by one row between two pages
  assert.deepEqual(p1.fresh.map(t => t.hash), ['tx1', 'tx2']); assert.deepEqual(p2.fresh.map(t => t.hash), ['tx3']);
  assert.equal(p2.joined, false, '5.2.1 stopped here and reported no hole'); assert.equal(p2.met, false);
});

test('one page: a row that cannot be told apart is skipped instead of being added again on every read', () => {
  const now = T0, p = V.tradePage([tr(now - 1000, 1, {hash: null, wallet: null}), tr(now - 2000, 2)], new Set(), new Set(), now - KEEP);
  assert.deepEqual(p.fresh.map(t => t.hash), ['tx2']); assert.equal(p.oldest, now - 2000);
});

test('"whole since": a hole moves it up, the first read is whole from the window edge, a normal read leaves it alone', () => {
  const now = T0, first = now - 500000;
  assert.equal(V.tradeSince(first, {joined: true, met: true, oldest: now - 1000}, now - 4000, now, KEEP), first, 'reached a held trade: nothing missed');
  assert.equal(V.tradeSince(first, {joined: false, met: false, oldest: now - 20000}, now - 4000, now, KEEP), now - 20000, 'pages ran out: whole only from the oldest row read');
  assert.equal(V.tradeSince(first, {joined: true, met: false, oldest: null}, now - 4000, now, KEEP), first, 'quiet coin, read 4 s ago: still whole');
  assert.equal(V.tradeSince(0, {joined: true, met: false, oldest: now - 9000}, 0, now, KEEP), now - KEEP, 'first read that reached the edge: the whole window is known');
  assert.equal(V.tradeSince(first, {joined: true, met: false, oldest: now - 9000}, now - 700000, now, KEEP), now - KEEP, 'last read 11 min ago: only the window is whole');
  assert.equal(V.tradeSince(now - 100000, {joined: false, met: false, oldest: now - 200000}, now - 4000, now, KEEP), now - 100000, 'never moves back');
});

// ---- the page's own tradePoll, run as written, against a fake GMGN list and a fake clock ----
function pollRig(coin) {
  const a = src.indexOf('  let tpBusy=false, tpAt=0, tpFail=0;'), mark = 'tpFail+1;}\n  }\n', b = src.indexOf(mark, a) + mark.length;
  const c = src.indexOf('  function pruneLive(now){'), prune = src.slice(c, src.indexOf('\n  }\n', c) + 5);
  assert.ok(a > 0 && b > a && c > 0, 'tradePoll and pruneLive found in the page code');
  const env = {clock: T0, requests: [], fed: [], dev: [], reply: null, PUMP: true, current: MINT, isReceiver: true, TP_MS: 4000, KEEP_MS: KEEP, RUG_SALE_MS: 600000, solUsd: null, solAt: 0,
    document: {hidden: false}, gmS: {pauseTill: 0}, tradeKey: V.tradeKey, rugLive: new Map([[MINT, {status: 'ok'}]]),
    live: {mint: MINT, first: 0, at: 0, trades: [], keys: new Set(), log: [], logKeys: new Set(), prunedAt: T0, fill: null, gapAt: 0},
    get: (k, d) => d, putProf() {}, mineAdd() {}, devAlert() {}, latMark() {}, soon() {}};
  env.Date = {now: () => env.clock};
  env.idle = () => env.document.hidden && !env.isReceiver;
  env.rugFeed = (L, t) => { env.dev.push(t.hash); return null; };
  env.gmOnTrade = t => { env.fed.push(t.hash); };
  env.gmGet = async path => {
    env.requests.push(path);
    if (env.reply) return env.reply(path);
    const cur = (path.match(/[?&]cursor=([^&]+)/) || [])[1], list = coin.rows(env.clock), from = cur ? +cur : 0;
    return {status: 200, data: {code: 0, data: {history: list.slice(from, from + 50), next: from + 50 < list.length ? String(from + 50) : null}}};
  };
  const tradePoll = new Function('VTCore', 'env', 'with(env){' + prune + src.slice(a, b) + ';return tradePoll;}')(V, env);
  env.round = async (ms = 4000) => { env.clock += ms; await tradePoll(); };
  return env;
}
// A coin as GMGN lists it at time `now`: newest first.
const coinOf = times => ({rows: now => times.map((at, i) => [at, i]).filter(([at]) => at <= now).sort((x, y) => y[0] - x[0]).map(([at, i]) => row(at, i))});

test('pump.fun trade list, slow coin: old trades are not added again after each clean-up, and no trade is handed on twice', async () => {
  // one trade every 40 s for the last hour and for the next 3 minutes
  const env = pollRig(coinOf(Array.from({length: 96}, (_, i) => T0 - 3600000 + i * 40000)));
  const sizes = [];
  for (let i = 0; i < 45; i++) { await env.round(); sizes.push(env.live.trades.length);
    assert.ok(env.live.trades.every(t => env.clock - t.at <= KEEP + 10000), 'round ' + i + ': a trade older than the window is listed'); }
  assert.ok(Math.max(...sizes) <= 10 && Math.min(...sizes) >= 8, 'the list holds the last 6 minutes: ' + sizes.join(' '));   // 5.2.1: 50, 50, 9, 50, 50, 9 ...
  assert.equal(new Set(env.fed).size, env.fed.length, 'every trade went to the insider-exit tracker once');
  assert.equal(new Set(env.dev).size, env.dev.length, 'and to the dev tracker once');
  assert.equal(env.requests.length, 45, 'one request a round');
  assert.equal(env.live.first, T0 + 4000 - KEEP, 'whole from the window edge of the first read'); assert.equal(env.live.gapAt, 0);
});

test('pump.fun trade list, silent coin: the list stays empty, the feed stays current, one request a round', async () => {
  const env = pollRig(coinOf(Array.from({length: 50}, (_, i) => T0 - 7200000 + i * 60000)));   // last trade 71 min ago
  for (let i = 0; i < 8; i++) await env.round();
  assert.equal(env.live.trades.length, 0); assert.equal(env.fed.length, 0); assert.equal(env.requests.length, 8);
  assert.equal(env.live.at, env.clock, 'the feed is current: no fallback source is needed'); assert.equal(env.live.gapAt, 0);
});

test('pump.fun trade list, burst after silence: pages are read back to the window edge and nothing is reported missing', async () => {
  const times = Array.from({length: 50}, (_, i) => T0 - 7200000 + i * 60000);
  const env = pollRig(coinOf(times));
  await env.round(); await env.round();
  const first = env.live.first;
  for (let i = 0; i < 120; i++) times.push(env.clock + 1000 + i * 20);   // 120 trades inside the next 4 s
  env.requests.length = 0; await env.round();
  assert.equal(env.live.trades.length, 120); assert.equal(env.requests.length, 3, '50 + 50 + 20, then rows older than the window end the read');
  assert.equal(env.live.gapAt, 0); assert.equal(env.live.first, first, '5.2.1 read one page here and called the list whole');
});

test('pump.fun trade list, more than 4 pages between two reads: the hole is reported, not hidden', async () => {
  const times = Array.from({length: 10}, (_, i) => T0 - 60000 + i * 5000);
  const env = pollRig(coinOf(times));
  await env.round();
  assert.equal(env.live.trades.length, 10);
  for (let i = 0; i < 260; i++) times.push(env.clock + 500 + i * 10);
  env.requests.length = 0; await env.round();
  assert.equal(env.requests.length, 4, 'at most 4 pages a round'); assert.equal(env.live.trades.length, 210);
  assert.equal(env.live.gapAt, env.clock, 'the chain is asked sooner'); assert.equal(env.live.first, Math.min(...env.live.trades.slice(10).map(t => t.at)), 'minute windows are whole only from the oldest row read');
});

test('pump.fun trade list, GMGN not answering: reads slow down to 8, 16, 32, 60 s and return to 4 s after an answer', async () => {
  const env = pollRig(coinOf([T0 - 5000]));
  env.reply = () => ({status: 500, data: null});
  const at = []; for (let s = 1; s <= 130; s++) { const n = env.requests.length; await env.round(1000); if (env.requests.length > n) at.push(s); }
  assert.deepEqual(at, [1, 9, 25, 57, 117], 'a failing address is not asked every 4 s');
  env.reply = null; await env.round(60000); assert.equal(env.live.trades.length, 1);
  const n = env.requests.length; await env.round(4000); assert.equal(env.requests.length, n + 1, 'back to every 4 s');
});

test('pump.fun trade list, GMGN refuses (403 or 429): every GMGN read in the tab pauses for 60 s', async () => {
  const env = pollRig(coinOf([T0 - 5000]));
  env.reply = () => ({status: 429, limited: true, data: null});
  await env.round();
  assert.equal(env.gmS.pauseTill, env.clock + 60000); assert.equal(env.live.at, 0, 'no answer is not a current feed');
});

test('the page keeps one window length: both trade paths clean up with the same constant the read uses', () => {
  assert.match(src, /TP_MS=4000, KEEP_MS=360000;/);
  assert.equal((src.match(/\.filter\(t=>now-t\.at<=KEEP_MS\)\.slice\(-3000\)/g) || []).length, 1, 'one clean-up');
  assert.equal((src.match(/^ +pruneLive\((?:at|now)\);$/gm) || []).length, 2, 'used by the socket and by the trade list');
  assert.ok(!/t\.at<=360000/.test(src));
});

test('grades are not made without bot data: stats are counted while the panel is hidden, and a background tab with no job saves no record', () => {
  assert.ok(src.includes("if(on&&key!==botCache.key&&!idle())botCache={key,at:now,"), 'the hidden-to-the-corner state no longer stops the bot count');
  assert.ok(!src.includes('key!==botCache.key&&!root.hidden'));
  assert.ok(src.includes("&&now-botCache.at<=20000?botCache.vb:null;"), 'a stale count is not used');
  assert.ok(src.includes("now-c.messageAt>180000||idle()||get('gm.'+c.id,null))return;"));
});

test('a Bonk or Stonk.fun call keeps its records: its GMGN tab works for the call\'s first 3 minutes, in front or not', () => {
  // With calls opening on pump.fun, a Bonk coin opens in a GMGN tab that can never hold the receiver role. Before this,
  // that tab stopped all work the moment it went to the background and never recorded bot stats at all.
  const T = Date.UTC(2026, 11, 6, 12, 0), BONK = 'BxnkCxxnxxxxxxxxxxxxxxxxxxxxxxxxxxxxxbonk', call = {id: '1', mint: BONK, messageAt: T};
  const duty = (site, want, mint, c, now) => V.callDuty(site, want, mint, c, now);
  assert.equal(duty('gmgn', 'pump', BONK, call, T + 2000), true, 'the Bonk coin\'s GMGN tab, 2 s after the call');
  assert.equal(duty('gmgn', 'pump', BONK, call, T + 180000), true, 'still at 3 minutes');
  assert.equal(duty('gmgn', 'pump', BONK, call, T + 180001), false, 'not after: the tab rests in the background again');
  assert.equal(duty('gmgn', 'pump', BONK, call, T - 1), false, 'a call dated in the future is not one');
  assert.equal(duty('gmgn', 'pump', MINT, {...call, mint: MINT}, T + 2000), false, 'a pump.fun coin opened on GMGN by hand: the pump.fun tab that receives calls keeps its records');
  assert.equal(duty('pump', 'gmgn', MINT, {...call, mint: MINT}, T + 2000), false, 'calls open on GMGN: a pump.fun tab is never the one');
  assert.equal(duty('gmgn', 'gmgn', BONK, call, T + 2000), false, 'calls open on GMGN: the GMGN tab that receives calls does it, as before');
  assert.equal(duty('pump', 'pump', MINT, {...call, mint: MINT}, T + 2000), false);
  assert.equal(duty('gmgn', 'pump', BONK, null, T + 2000), false, 'no call for the coin on screen');
  assert.equal(duty('gmgn', 'pump', null, call, T + 2000), false, 'no coin on screen');
  assert.equal(duty('gmgn', 'pump', BONK, {...call, historical: true}, T + 2000), false, 'calls loaded from history are not live calls');
  assert.equal(duty('gmgn', 'pump', BONK, {...call, manual: true}, T + 2000), false, 'nor are coins added by hand');
  assert.equal(V.DUTY_MS, 180000, 'the same 3 minutes in which the verdict can be saved');
  // The page: one rule for "a background tab with no job", used by everything that reads data or saves records.
  assert.ok(src.includes('const idle=()=>document.hidden&&!isReceiver&&!onCall;'));
  assert.equal(src.split('document.hidden&&!isReceiver').length - 1, 1, 'no place decides this on its own any more');
  assert.equal(src.split('idle()').length - 1, 8, 'GMGN data, sell check, DEX data, saved verdict, trades (both sources), bot count, who is buying');
  assert.ok(src.includes("onCall=!isReceiver&&!!current&&VTCore.callDuty(SITE,wantSite(),current,callFor(current),Date.now());"));
  assert.ok(src.includes("if(!COIN||!(isReceiver||onCall)||!live?.mint)return;"), 'bot stats at 60 s and 120 s are recorded by that tab too');
  assert.ok(src.includes("visible=!document.hidden||onCall;"), 'and the price of the coin keeps being read');
  assert.ok(src.includes("now-c.messageAt>180000||idle()"), 'the verdict window and the duty window are the same length');
});

test('two Discord tabs on the channel: the call\'s own browser lock decides which one announces and opens it', async () => {
  // The page's claimCall, run as written against a stand-in for navigator.locks shared by two "tabs".
  const a = src.indexOf('    const claimCall=id=>'), b = src.indexOf('    });\n', a) + '    });\n'.length;
  assert.ok(a > 0 && b > a, 'claimCall found in the page code');
  const held = new Set(), asked = [], timers = [];
  const locks = {request: (name, opt, fn) => { asked.push([name, opt.ifAvailable]); if (held.has(name)) return Promise.resolve(fn(null)); held.add(name); return Promise.resolve(fn({name})).then(() => { held.delete(name); }); }};
  const tab = (hasLocks, nav) => new Function('hasLocks', 'navigator', 'PREFIX', 'setTimeout', src.slice(a, b) + ';return claimCall;')(hasLocks, nav, 'vts3.', (fn, ms) => { timers.push([fn, ms]); });
  const A = tab(true, {locks}), B = tab(true, {locks});
  const [first, second] = await Promise.all([A('111'), B('111')]);
  assert.deepEqual([first, second], [true, false], 'the first tab takes the call, the second stays quiet');
  assert.deepEqual(asked, [['vts3.call.111', true], ['vts3.call.111', true]], 'one lock per call, never waited for');
  assert.deepEqual(timers.map(t => t[1]), [10000], 'the winner keeps the lock for 10 s');
  assert.equal(await B('222'), true, 'another call is free');
  timers[0][0](); await new Promise(r => setImmediate(r));
  assert.equal(await B('111'), true, 'the lock is given back afterwards (by then the saved call itself stops a second tab)');
  assert.equal(await tab(false, {})('111'), true, 'a browser without Web Locks behaves as before');
  assert.equal(await tab(true, {locks: {request: () => { throw new Error('refused'); }}})('111'), true, 'a refused lock never loses a call');
  assert.equal(await tab(true, {locks: {request: () => Promise.reject(new Error('refused'))}})('111'), true);
  // in the loop over new messages: old alerts leave first, then the lock, and only after it anything a person notices
  const loop = src.slice(src.indexOf('if(historical){old.push('), src.indexOf('if(old.length){')), lock = loop.indexOf('if(!await claimCall(id))continue;');
  for (const w of ['GM_notification(', 'GM_setClipboard(', 'announce(call)', 'openCall(', 'tgCall(']) assert.ok(lock > 0 && loop.indexOf(w) > lock, 'asked before anything is announced, pinged or opened: ' + w);
});
