// 5.4: who is buying. The browser learns which wallets buy coin after coin; a coin that mostly strangers buy is the one where
// buyers got dumped on (docs/voltrak-roadmap.md, section 20). Also: winner wallets no longer set off an alert.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const T0 = 1790000000000, coinOf = (i, end = 'pump') => ('C' + String(i).padStart(7, '0') + 'x'.repeat(28) + end), names = (tag, from, n) => Array.from({length: n}, (_, i) => (tag + (from + i)).padEnd(8, '.'));
const calm = {wallets: 0, pct: 0, coordinated: false, roles: []};
const coin = o => ({exit: calm, devSellingNow: false, insiderHold: 12, devPct: 2, devSold: false, launches: 2, sameDev: false, funderSeen: 0, top10: 20, bundlerPct: 8, sniperPct: 3, cluster: {n: 0}, launchBuyers: 1, platformRate: 40, freshRate: 10, smart: 0,
  holderGrowth: 2, volMc: 2, botShare: 5, botTrades: 10, orgShare: 60, orgN: 40, retention: 25, profitShare: 10, moveSinceCall: 5, exitCost: 4, conf: {}, ageMin: 12, mc: 30000, migrated: false, curvePct: 50, holders: 320, vol5mUsd: 20000, realBuyers: 45, ...o});
const judge = (o = {}, live = {}) => { const x = coin(o), s = V.adjustScore(V.scoreCoin(x), x, {}); return {s, v: V.verdict({...s, mc: x.mc, vol5mUsd: x.vol5mUsd, move: x.moveSinceCall, selling: false, insiderPct: 0, devSold: false, ...live})}; };
const STR = {at: T0, known: 3, n: 60, share: 5, usual: 31, pages: 40, strangers: true}, OKC = {at: T0, known: 24, n: 60, share: 40, usual: 31, pages: 40, strangers: false};
// n pages of an ordinary evening: 20 regulars on every coin plus 20 wallets nobody sees again
const evening = (n, mem = null, end = 'pump', from = 0) => { let read; for (let i = from; i < from + n; i++) ({mem, read} = V.crowdLook(mem, coinOf(i, end), [...names('reg', 0, 20), ...names('n' + i + '_', 0, 20)], T0 + i * 60000)); return {mem, read}; };

test('buyers of a page: buys only, each wallet once, the last 200 trades and at most 5.5 minutes back', () => {
  const t = (s, wallet, side = 'buy') => ({at: T0 - s * 1000, wallet, side});
  assert.deepEqual(V.crowdBuyers([t(10, 'AAAAAAAA1111'), t(20, 'BBBBBBBB2222'), t(30, 'AAAAAAAA1111'), t(40, 'CCCCCCCC3333', 'sell'), t(400, 'DDDDDDDD4444'), t(5, null), null, t(50, 'ab')], T0), ['ab......', 'BBBBBBBB', 'AAAAAAAA'].sort((a, b) => ['ab......', 'AAAAAAAA', 'BBBBBBBB'].indexOf(a) - ['ab......', 'AAAAAAAA', 'BBBBBBBB'].indexOf(b)));
  const many = Array.from({length: 260}, (_, i) => t(i, 'w' + i)); // unsorted input: the newest 200 count, whatever the order
  const got = V.crowdBuyers(many.reverse(), T0); assert.equal(got.length, 200); assert.ok(got.includes('w0......') && !got.includes('w200....'));
  assert.deepEqual(V.crowdBuyers(null, T0), []); assert.deepEqual(V.crowdBuyers(undefined, T0), []);
});

test('a wallet is known from its third coin on, and a coin is counted once', () => {
  const buyers = names('reg', 0, 12); let mem = null, r;
  r = V.crowdLook(mem, coinOf(1), buyers, T0); assert.equal(r.learned, true); assert.equal(r.read.known, 0); assert.equal(r.read.strangers, null, 'nothing is usual yet'); mem = r.mem;
  // the same coin again: its first reading, nothing learned, so nobody becomes known by a reload
  r = V.crowdLook(mem, coinOf(1), names('other', 0, 30), T0 + 5000); assert.equal(r.learned, false); assert.equal(r.read.at, T0); assert.equal(r.read.n, 12); assert.equal(r.mem, mem);
  assert.deepEqual(V.crowdStored(mem, coinOf(1)), r.read); assert.equal(V.crowdStored(mem, coinOf(2)), null); assert.equal(V.crowdStored(null, coinOf(2)), null);
  r = V.crowdLook(mem, coinOf(2), buyers, T0 + 9000); assert.equal(r.read.known, 0, 'seen on one other coin is not known'); mem = r.mem;
  r = V.crowdLook(mem, coinOf(3), [...buyers, ...names('new', 0, 12)], T0 + 12000); assert.equal(r.read.known, 12); assert.equal(r.read.share, 50); mem = r.mem;
  // too few buyers: no reading and nothing learned, so a later look can still count
  r = V.crowdLook(mem, coinOf(4), buyers.slice(0, 9), T0); assert.equal(r.read, null); assert.equal(r.learned, false); assert.equal(r.mem, mem);
  assert.equal(V.crowdLook(mem, coinOf(4), undefined, T0).read, null);
});

test('mostly strangers = under 60% of what is usual, from the 21st page on, each launchpad for itself', () => {
  const {mem: m19} = evening(19), {mem} = evening(20);
  assert.equal(V.crowdLook(m19, coinOf(900), names('zz', 0, 40), T0).read.strangers, null, '19 pages: still learning');
  const none = V.crowdLook(mem, coinOf(900), names('zz', 0, 40), T0).read; assert.equal(none.share, 0); assert.equal(none.usual, 50); assert.equal(none.strangers, true);
  const mix = k => V.crowdLook(mem, coinOf(901), [...names('reg', 0, k), ...names('zz', 0, 40 - k)], T0).read;
  assert.equal(mix(11).strangers, true, '27.5% of 50%'); assert.equal(mix(12).strangers, false, '30% is exactly 60% of usual'); assert.equal(mix(20).strangers, false);
  assert.equal(V.crowdLook(mem, coinOf(902, 'bonk'), names('zz', 0, 40), T0).read.strangers, null, 'nothing is known about the usual crowd of Bonk coins yet');
  const both = evening(20, mem, 'bonk', 100).mem; assert.equal(V.crowdLook(both, coinOf(903, 'bonk'), names('zz', 0, 40), T0).read.strangers, true);
  assert.equal(both.shares.pump.length, 20); assert.equal(both.shares.bonk.length, 20);
});

test('the memory stays small, forgets the oldest wallets first and survives rubbish', () => {
  const C = V.CROWD; let mem = null;
  for (let i = 0; i < 700; i++) mem = V.crowdLook(mem, coinOf(i), [...names('reg', 0, 10), ...names('p' + (i >> 1) + '_', 0, 30)], T0 + i).mem;
  assert.equal(mem.known.length / C.key, C.keepKnown); assert.ok(mem.once.length / C.key <= C.keepOnce); assert.equal(mem.coins.length, C.keepCoins); assert.equal(mem.shares.pump.length, C.keepPages);
  assert.ok(JSON.stringify(mem).length < 180000); assert.ok(mem.known.endsWith(names('p349_', 29, 1)[0])); assert.ok(mem.known.includes('reg0....')); assert.ok(!mem.known.includes(names('p0_', 0, 1)[0]));
  for (const bad of [undefined, null, 5, 'x', {}, {v: 2}, {v: 1}, {v: 1, coins: 'no'}, {v: 1, coins: [null, 3], once: 7, known: null, shares: null}]) {
    const r = V.crowdLook(bad, coinOf(1), names('reg', 0, 12), T0); assert.equal(r.learned, true, JSON.stringify(bad)); assert.equal(r.read.n, 12); assert.equal(V.crowdLook(r.mem, coinOf(2), names('reg', 0, 12), T0).learned, true); }
});

test('strangers make a dump warning only where the other signs say 30-74%', () => {
  const dump = o => V.crashOdds(coin({crowd: STR, ...o})).dump;
  // without the sign: 35% (curve at 50%), 21% (curve at 30%), 60% (curve at 70%, first buyers hold 35%), 75% and more
  assert.equal(V.crashOdds(coin()).pct, 35); assert.equal(dump({}), true); assert.equal(V.crashOdds(coin({curvePct: 30})).pct, 21); assert.equal(dump({curvePct: 30}), false, 'under 30% the sign told nothing in the test');
  const quietCoin = judge({crowd: STR, curvePct: 30}); assert.equal(quietCoin.v.mode, 'clear'); assert.equal(quietCoin.s.odds.pct, 40, 'it still counts in the crash odds'); assert.equal(quietCoin.s.grade, 'CLEAN');
  // 60% without it, 78% with it: the bar names the reason, not just "high crash risk"
  const mid = {curvePct: 70, retention: 35}; assert.equal(V.crashOdds(coin(mid)).pct, 60); assert.equal(V.crashOdds(coin({crowd: STR, ...mid})).pct, 78); assert.equal(judge({crowd: STR, ...mid}).v.kind, 'strangers'); assert.equal(judge({crowd: STR, ...mid}).s.because, 'crowd');
  const high = {migrated: true, ageMin: 5, top10: 25, retention: 55}; assert.ok(V.crashOdds(coin(high)).high); assert.equal(dump(high), false); assert.equal(judge({crowd: STR, ...high}).v.kind, 'crash');
  assert.equal(V.crashOdds(coin({crowd: OKC})).dump, false); assert.equal(V.crashOdds(coin({})).dump, false);
});

test('strangers raise the crash odds; a normal crowd, a missing or an old reading change nothing', () => {
  const sig = z => Math.round(100 / (1 + Math.exp(-z))), odds = o => V.crashOdds(coin(o)), base = -1.32 + 0.69;
  assert.equal(odds({}).pct, sig(base)); assert.equal(odds({crowd: OKC}).pct, sig(base)); assert.equal(odds({crowd: {...STR, strangers: null}}).pct, sig(base));
  assert.equal(odds({crowd: STR}).pct, sig(base + 0.9)); assert.deepEqual(odds({crowd: STR}).up, ['mostly strangers are buying', 'curve at 50%']);
  const plain = judge(), old = judge({crowdOld: STR}), learning = judge({crowd: {...STR, usual: null, strangers: null, pages: 6}});
  for (const j of [old, learning]) { assert.equal(j.v.title, plain.v.title); assert.equal(j.s.grade, 'CLEAN'); assert.deepEqual(j.s.confidence, plain.s.confidence, 'a check that is still learning does not make the data worse'); }
  const cell = j => j.s.checks.find(k => k.key === 'crowd');
  assert.equal(cell(plain).status, 'na'); assert.equal(cell(learning).value, '5.0% of 60 · learning, 7 of 20 coins'); assert.equal(cell(learning).status, 'info'); assert.equal(cell(old).value, '5.0% of 60 · usual 31%'); assert.match(cell(old).note, /no longer counts/); assert.equal(cell(old).status, 'info');
  assert.match(cell(learning).note, /Needs 20 coin pages of this launchpad first$/);
  // 20 pages read, but on most of them nobody was known; and a coin first opened while the browser was still learning
  const zero = cell(judge({crowd: {...STR, usual: 0, strangers: null, pages: 25}})); assert.equal(zero.value, '5.0% of 60 · usual 0.0%'); assert.match(zero.note, /nothing to compare with$/); assert.equal(zero.status, 'info');
  const early = cell(judge({crowdOld: {...STR, usual: null, strangers: null, pages: 6}})); assert.equal(early.value, '5.0% of 60'); assert.match(early.note, /still learning; a coin keeps its first reading$/);
  assert.equal(cell(judge({crowd: STR})).status, 'warn'); assert.equal(cell(judge({crowd: OKC})).status, 'info'); assert.match(cell(judge({crowd: OKC})).note, /does not move the crash odds$/);
});

test('verdict: mostly strangers is yellow, below red and above every other yellow', () => {
  const {s, v} = judge({crowd: STR});
  assert.equal(v.mode, 'wait'); assert.equal(v.kind, 'strangers'); assert.equal(v.title, 'DUMP RISK — mostly strangers are buying'); assert.equal(v.short, 'DUMP RISK'); assert.equal(s.grade, 'RISKY'); assert.equal(s.because, 'crowd');
  assert.deepEqual(v.why, ['Only 5.0% of the last 60 buyers were seen on 2 or more of your other coins (usual: 31%)', 'Crash odds ' + s.odds.pct + '%']);
  assert.equal(V.crowdLine({known: 0, n: 48, share: 0, usual: 2.4}), 'None of the last 48 buyers was seen on 2 or more of your other coins (usual: 2.4%)');
  assert.equal(judge({crowd: OKC}).v.mode, 'clear'); assert.equal(judge({crowd: OKC}).s.grade, 'CLEAN');
  assert.equal(judge({crowd: STR, devPct: 60}).v.kind, 'team'); assert.equal(judge({crowd: STR, exitCost: 60}).v.kind, 'trap');
  assert.equal(judge({crowd: STR, migrated: true, ageMin: 2, top10: 12, retention: 82}).v.kind, 'crash'); assert.equal(judge({crowd: STR, vol5mUsd: 900}).v.kind, 'quiet');
  assert.equal(judge({crowd: STR, devPct: null}).v.kind, 'strangers'); assert.equal(judge({crowd: STR, devPct: null}).s.grade, 'RISKY'); assert.equal(judge({devPct: null}).v.kind, 'data'); assert.equal(judge({crowd: STR, top10: null}).v.kind, 'data'); assert.equal(judge({crowd: STR, exitCost: 20}).v.kind, 'strangers');
  const inIt = judge({crowd: STR}, {userOpen: true, userPnl: 12}).v; assert.equal(inIt.mode, 'wait'); assert.equal(inIt.kind, 'hold'); assert.match(inIt.why[0], /^Mostly strangers are buying/);
  assert.equal(judge({}, {userOpen: true}).v.mode, 'clear');
  for (const [k, t] of Object.entries(V.TESTED)) assert.ok(t.half > 0 && t.half < 100, k + ' says how many trades lost half');
  assert.match(V.testedLine('strangers'), /^Test on [\d,]+ pump\.fun coins like this, next 4 hours: \d+% crashed .* 1 trade in \d+ lost half or more, average trade −\d+% after costs\.$/);
  assert.ok(V.TESTED.strangers.half >= 3 * V.TESTED.clear.half, 'the reason this check exists');
});

test('winner wallets are a note: they set off no alert and lower no bar', () => {
  assert.equal(V.monAlertReasons({ev: {wake: false, score: 9}}, {winners: 6}).strong, false);
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 5}}, {winners: 6}).strong, false); assert.equal(V.monAlertReasons({ev: {wake: true, score: 5}}, {winners: 6, leg: true}).strong, false);
  assert.deepEqual(V.monAlertReasons({ev: {wake: true, score: 7}}, {winners: 3}), {strong: true, reasons: ['score 7', '3 winner wallets']});
  assert.match(src, /20,754 such alerts lost 12% per trade/); assert.doesNotMatch(src, /10,179 such alerts|6\.5% per trade on average/);
});

test('report: calls judged by 5.3 stay readable after the update, blue ones too', () => {
  const old = (n, verdict, kind) => Array.from({length: n}, (_, i) => ({call: {messageAt: T0 + i * 6e4, callMc: 20000, gm: {v: 2, x49: {rulesVer: 5.3, grade: 'CLEAN', verdict, kind, odds: 50, team: 2, pad: 'pump'}}}, score: {outcome: 'win', ret: 5, peakPct: 10, peakMin: 3, r5: 0, r15: 0, r60: 0}}));
  const rows = name => V.backtestReport([...old(20, 'clear', 'clear'), ...old(10, 'wait', 'crash'), ...old(10, 'avoid', 'team')], 5).features.find(f => f.name === name).rows.map(r => [r.label, r.n]);
  assert.deepEqual(rows('Verdict at the call (older rule sets, mixed)'), [['buy or no trap signs', 20], ['wait', 10], ['avoid', 10]]);
  assert.deepEqual(rows('Verdict at the call (current rules)'), [['unknown', 40]]);
});
