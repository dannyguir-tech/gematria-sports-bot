// 5.2.1: the audit fixes on top of 5.2.0. Fees are demand evidence only, the insider bag needs the holder list,
// the monitor and the Bot row use one fixed set of limits, and records never mix rule sets.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const T0 = Date.UTC(2026, 11, 6, 12, 0);
const scoreIn = o => ({exit: {wallets: 0, pct: 0, coordinated: false}, devSellingNow: false, insiderHold: 12, devPct: 2, devSold: false, launches: 2, sameDev: false, funderSeen: 0, top10: 20, bundlerPct: 8, sniperPct: 3, cluster: {n: 0},
  launchBuyers: 1, platformRate: 40, freshRate: 10, smart: 0, holderGrowth: 2, volMc: 2, botShare: 5, botTrades: 10, orgShare: 60, orgN: 40, retention: 55, profitShare: 10, moveSinceCall: 5, exitCost: 4, conf: {},
  ageMin: 12, mc: 60000, realBuyers: 45, ...o});
const grade = (o, ctx = {}) => { const x = scoreIn(o); return V.adjustScore(V.scoreCoin(x), x, ctx); };
const pts = (a, key) => a.checks.find(k => k.key === key)?.pts;

test('fees paid never cancel holder risk: the same heavy bag grades the same at 0.5, 3, 9 or 50 SOL', () => {
  const heavy = {insiderHold: 26, top10: 38, bundlerPct: 26}, plain = grade(heavy);
  assert.equal(plain.grade, 'AVOID'); assert.equal(plain.risk, -4);
  for (const fee of [{feesSol: 0.5}, {feesSol: 3}, {feesSol: 9}, {feesSol: 50, dexPaid: true, dexBoosts: 40}, {dexPaid: true, dexBoosts: 30}]) {
    const a = grade({...heavy, feesComplete: true, ...fee}), why = JSON.stringify(fee);
    assert.equal(a.risk, plain.risk, why); assert.equal(a.grade, 'AVOID', why);
    assert.equal(pts(a, 'insiders'), -2, why); assert.equal(pts(a, 'top10'), -2, why);
    assert.equal('feeBacked' in a, false, 'the fee-backed state is gone');
  }
  // a repeat funder and a funder cluster stay a risk whatever was paid in fees
  assert.equal(pts(grade({funderSeen: 1, feesSol: 9, feesComplete: true}), 'repeat'), pts(grade({funderSeen: 1}), 'repeat'));
  assert.ok(pts(grade({funderSeen: 1, feesSol: 9, feesComplete: true}), 'repeat') < 0);
  const cl = {insiderHold: null, cluster: {n: 5, pct: 14}};
  assert.equal(pts(grade({...cl, feesSol: 9, feesComplete: true}), 'cluster'), pts(grade(cl), 'cluster'));
});

test('fees paid are demand points: +2 / +1 for real fees, -2 for almost none on a big coin, nothing when unknown', () => {
  const d0 = grade({}).demand;
  assert.equal(grade({feesSol: 9, feesComplete: true}).demand - d0, 2);
  assert.equal(grade({feesSol: 3, feesComplete: true}).demand - d0, 1);
  assert.equal(pts(grade({feesSol: 0.2, feesComplete: true}), 'fees'), -2, '$60K with 0.2 SOL of fees = wash pattern');
  assert.equal(grade({feesSol: 0.2, feesComplete: true}).lowFeeWash, true);
  assert.equal(grade({}).checks.some(k => k.key === 'fees'), false, 'no fee data: no check, no points');
  // a healthy volume/MC only earns its point when the bot share is known
  assert.equal(pts(grade({}), 'volmc'), 1); assert.equal(pts(grade({botTrades: null, botShare: null}), 'volmc'), 0);
  // fees do not stand in for buyers on the organic check
  assert.equal(pts(grade({orgShare: 52, feesSol: 9, feesComplete: true}), 'organic'), pts(grade({orgShare: 52}), 'organic'));
});

test('insider bag: without the holder list it is unknown (a floor is reported), never a pass', () => {
  const a = grade({insiderHold: null, bundlerPct: 34});
  assert.equal(a.total, null); assert.equal(a.bagFloor, 34);
  assert.equal(pts(a, 'bundlers'), -2);
  assert.notEqual(a.checks.find(k => k.key === 'insiders').status, 'pass');
  assert.equal(a.holding, false, 'no holding-bundle cap without the list');
  assert.notEqual(a.grade, 'CLEAN');
  // with the list, GMGN's own totals are a floor under what the list shows
  const b = grade({insiderHold: 6, ratPct: 18});
  assert.ok(b.total >= 18, 'total ' + b.total);
});

test('insiders selling together: absorbed only by live buyers, and then WAIT, not green', () => {
  const ex = {wallets: 3, pct: 3.2, coordinated: true, roles: ['bundler'], devOrRat: false};
  assert.equal(V.exitAbsorbed(ex, {m5: 12, m1: 1, buyers: 40}), true);
  assert.equal(V.exitAbsorbed(ex, {m5: 12, m1: 1, buyers: 10}), false, 'ten buyers do not absorb a team');
  assert.equal(V.exitAbsorbed(ex, {m5: 12, m1: 1, buyers: 10, orgShare: 55, orgN: 30}), true);
  assert.equal(V.exitAbsorbed(ex, {m5: 12, m1: 1, buyers: 10, orgShare: 100, orgN: 3}), false, 'three trades are not an organic share');
  assert.equal(V.exitAbsorbed(ex, {m5: 5, buyers: 90}), false, 'price not rising');
  assert.equal(V.exitAbsorbed(ex, {m5: 30, m1: -8, buyers: 90}), false, 'falling this minute');
  assert.equal(V.exitAbsorbed({...ex, devOrRat: true}, {m5: 30, buyers: 90}), false, 'the dev or a rat wallet is among them');
  assert.equal(V.exitAbsorbed(ex, {m5: 30, buyers: 90, devSelling: true}), false);
  assert.equal(V.exitAbsorbed({...ex, coordinated: false}, {m5: 30, buyers: 90}), false);
  // 5.2.0 counted 9 SOL of lifetime fees as absorption: no dump alarm with 10 buyers. Now it is a dump.
  const weak = grade({exit: ex, realBuyers: 10, orgShare: 40, orgN: 30, feesSol: 9, feesComplete: true}, {m1Change: 2, m5Change: 12});
  assert.equal(weak.absorbedExit, false); assert.equal(weak.grade, 'AVOID');
  const strong = grade({exit: ex, feesSol: 1, feesComplete: true}, {m1Change: 2, m5Change: 12});
  assert.equal(strong.absorbedExit, true);
  const vin = {grade: 'CLEAN', share: 64, move: 10, smart: {holding: 0, dumping: 0}, curvePct: 40, migrated: false, total: 12, demand: 3, m1Change: 2, m5Change: 20, realBuyers: 50};
  assert.equal(V.verdict({...vin, coordinated: true, absorbedExit: false}).mode, 'dump');
  const w = V.verdict({...vin, coordinated: true, absorbedExit: true});
  assert.equal(w.mode, 'wait'); assert.match(w.why.join(' '), /Insiders are selling into buyers/);
  assert.equal(V.verdict(vin).mode, 'buy'); assert.equal(V.verdict(vin).kind, 'runner');
  // already in: tighten the trail instead of a green HOLD
  const held = V.verdict({...vin, userOpen: true, userPnl: 30, coordinated: true, absorbedExit: true});
  assert.equal(held.mode, 'wait'); assert.match(held.title, /TIGHTEN TRAIL/);
  assert.equal(V.verdict({...vin, userOpen: true, userPnl: 30}).kind, 'hold');
});

test('verdict: each green light says which kind it is; no "calibrated" claim', () => {
  const base = {grade: 'CLEAN', share: 64, move: 10, coordinated: false, smart: {holding: 1, dumping: 0}, curvePct: 40, migrated: false, total: 12};
  assert.equal(V.verdict(base).kind, 'rules'); assert.equal(V.verdict(base).title, 'GREEN LIGHT — passes your rules');
  assert.equal(V.verdict({...base, grade: 'RISKY', holding: true, total: 28, risk: -1}).kind, 'absorbed');
  assert.equal(V.verdict({...base, grade: 'RISKY', holding: true, total: 28, risk: -2}).mode, 'wait', 'a capped bag plus a second risk flag is not green');
  assert.equal(V.verdict({...base, grade: 'RISKY', holding: false, feeTier: 2, feeBacked: true, feesSol: 30}).mode, 'wait', 'fees do not turn RISKY green');
  assert.equal(V.verdict({...base, noSellRoute: true}).mode, 'avoid');
  assert.equal(V.verdict({...base, mintBad: ['freeze authority']}).mode, 'avoid');
  assert.equal(V.verdict({...base, lowFeeWash: true, total: 20, feesSol: 0.1}).mode, 'avoid');
  assert.equal(V.verdict({...base, lowFeeWash: true, total: 10, feesSol: 0.1}).mode, 'wait');
  for (const v of [V.verdict(base), V.verdict({...base, move: 60}), V.verdict({...base, grade: 'AVOID'})]) assert.doesNotMatch(v.title + v.why.join(' '), /calibrat|fee-backed/i);
  assert.equal(typeof V.RULES_VER, 'number'); assert.equal(V.RULES_NAME, '5.2.1');
  assert.equal(grade({}).rules, V.RULES_NAME);
});

test('monitor: fees never widen the holder limits, and an unknown fee is not treated better than a low one', () => {
  const coin = o => ({mc: 26000, pad: 'pump', ...o});
  for (const fees of [undefined, null, 0.1, 3, 50]) {
    assert.equal(V.monPass(coin({top10: 36, fees})), false, 'top 10 36%, fees ' + fees);
    assert.equal(V.monPass(coin({bundler: 31, fees})), false, 'bundlers 31%, fees ' + fees);
    assert.equal(V.monPass(coin({top10: 35, bundler: 30, fees})), true, 'at the limit, fees ' + fees);
  }
  assert.equal(V.monPass(coin({mc: 60000, bundler: 25, fees: 0.1})), false, '$60K, 25% bundles and almost no fees = wash pattern');
  assert.equal(V.monPass(coin({mc: 60000, bundler: 25, fees: null})), true);
  const now = T0, snaps = [[90, 20000], [45, 22000], [5, 26000]].map(([ago, mc]) => ({t: now - ago * 1000, mc}));
  const ev = o => V.monEval({snaps, ...o}, now);
  const lo = ev({top10: 36, bundler: 29}), hi = ev({top10: 36, bundler: 29, fees: 50});
  assert.equal(hi.absorbed, 'watch', 'no fee-backed state'); assert.equal(lo.absorbed, 'watch');
  assert.equal(hi.score - lo.score, 2, 'fees add their two demand points and soften nothing: ' + lo.score + ' -> ' + hi.score);
  assert.equal(ev({bundler: 12}).absorbed, 'clean');
  assert.equal(ev({bundler: 24, buys5m: 60, sells5m: 40}).absorbed, 'absorbed');
  assert.equal(ev({bundler: 24, buys5m: 60, sells5m: 40, fees: 0.1, }).absorbed, 'absorbed', 'a $26K coin is too small for the low-fee rule');
  assert.doesNotMatch(V.AI_RULES, /fee-backed/);
});

test('Bot row: fees change nothing; same-size buys and dev selling as the paper bot counts them', () => {
  const f = {ageMin: 10, mcapUsd: 30000, uniqueBuyers: 120, vol5m: 9, buyShare5m: 0.62, priceChange5m: 0.1, drawdownFromAth: 0.1, top10Share: 0.38, devShare: 0.02, devSoldFrac: 0, bundleShare: 0.3, organicShare: null, sameSizeShare: 0.1};
  const coin = {pad: 'pump', mintInfo: {}};
  for (const feesSol of [undefined, 0.1, 3, 20]) { const d = V.botDecide({...f, feesSol}, coin); assert.equal(d.buy, false); assert.deepEqual(d.fails, ['top10', 'bundles'], 'fees ' + feesSol); }
  assert.deepEqual(V.BOT_FILTERS.filter(x => /fee/i.test(x[1])), []);
  // 12 buys of exactly 0.5 SOL (a quick-buy preset): the engine counts them as same-size, so the Bot row does too
  const now = T0, trades = Array.from({length: 12}, (_, i) => ({at: now - 200000 + i * 9000, side: 'buy', sol: 0.5, usd: 100, price: 2e-5 + i * 1e-7, wallet: 'W' + i}));
  const bf = V.botFeatures({trades, now, createdAt: now - 600000, mcUsd: 30000, holders: 90, top10Pct: 20, devPct: 1, bundlerPct: 5, devSoldFrac: 0, feesSol: 9, solUsd: 200});
  assert.equal(bf.sameSizeShare, 1); assert.equal('feesSol' in bf, false);
  assert.equal(V.slipPlan({x: 60, size: 0.5}).cap, 0.05, 'slippage hard cap stays at the agreed 5%');
});

test('GMGN holder list: a "bundler" tag is dropped from the bag only for a trading-app wallet that entered late or high', () => {
  const created = 1765000000, list = (rows) => ({info: {data: [{creation_timestamp: created, total_supply: 1e9, price: {price: 4e-5}, dev: {creator_address: 'DEV'}}]}, stat: {data: {}}, holders: {data: {list: rows}}});
  const h = (address, pct, o = {}) => ({address, addr_type: 0, amount_percentage: pct / 100, maker_token_tags: ['bundler'], tags: [], avg_cost: 1e-6, open_timestamp: created + 2, ...o});
  const bag = rows => { const G = V.gmgnParse(list(rows)); return {ins: G.insiders.map(x => x.w).sort(), jito: G.jitoWallets, launch: Math.round(G.launchBundlerPct * 100) / 100}; };
  // a team bundle 90 seconds after launch, no app tag: stays in the bag (5.2.0 dropped every bundler that opened 20s+ late)
  assert.deepEqual(bag([h('T1', 3, {open_timestamp: created + 90}), h('T2', 3, {open_timestamp: created + 91})]), {ins: ['T1', 'T2'], jito: 0, launch: 6});
  // an Axiom user who bought 5 minutes in: left out
  assert.deepEqual(bag([h('A1', 2, {tags: ['axiom'], open_timestamp: created + 300}), h('T1', 3)]), {ins: ['T1'], jito: 1, launch: 3});
  // an app-tagged wallet in the launch second at the launch price: still a launch bundler
  assert.deepEqual(bag([h('A2', 2, {tags: ['photon'], open_timestamp: created + 1})]), {ins: ['A2'], jito: 0, launch: 2});
  // an app-tagged wallet GMGN also calls a rat trader: stays
  assert.deepEqual(bag([h('A3', 2, {tags: ['axiom'], maker_token_tags: ['bundler', 'rat_trader'], open_timestamp: created + 300})]).ins, ['A3']);
  // fee field guesses: a lamport-sized or dollar-sized number is not SOL
  const G = V.gmgnParse({info: {data: [{total_fee: 3.2e9}]}, stat: {data: {total_fees: 4.5}}});
  assert.equal(G.totalFeeSol, 4.5);
  assert.equal(V.TIP_ACCOUNTS.size, 11); assert.equal(V.TIP_ACCOUNTS.has('AD291a3d8tS2DCbB1Y9R6k1vR4f5bX7m8Z2w3c4v5b6n'), false);
});

test('botFlow: a mirrored pair does not erase a slow round trip from the breakdown', () => {
  // wallet A buys 1000 tokens and sells them back 30s later at the same price; wallet B sells the same amount 1s after A's buy
  const t0 = T0, rows = [
    {at: t0, side: 'buy', wallet: 'A', amount: 1000, usd: 50, sol: 0.25, hash: 'h1'},
    {at: t0 + 1000, side: 'sell', wallet: 'B', amount: 1000, usd: 50, sol: 0.25, hash: 'h2'},
    {at: t0 + 30000, side: 'sell', wallet: 'A', amount: 1000, usd: 50, sol: 0.25, hash: 'h3'}];
  const r = V.botFlow(rows, t0 - 1000, t0 + 60000);
  assert.equal(r.byRule.slowTrip, 2, JSON.stringify(r.byRule));
  assert.equal(r.byRule.mirror, 1, 'only the leg that had no rule yet becomes a mirror');
});

test('absorbed bundle: the -1 cap needs every reading it rests on; a missing one never grants it', () => {
  const bundle = {insiderHold: 28, top10: 31, orgShare: 62, orgN: 40, retention: 60};
  const ok = grade(bundle);
  assert.equal(ok.holding, true); assert.equal(pts(ok, 'insiders'), -1); assert.equal(ok.grade, 'RISKY');
  for (const [why, o] of [['first buyers unknown', {retention: null}], ['first buyers mostly gone', {retention: 30}], ['organic share unknown', {orgShare: null}], ['too few organic trades', {orgN: 12}],
    ['top 10 unknown', {top10: null}], ['top 10 over 32%', {top10: 33}], ['bag over 30%', {insiderHold: 31}], ['coin too young and thin', {ageMin: 3, volMc: 1}]]) {
    const a = grade({...bundle, ...o});
    assert.equal(a.holding, false, why);
    if (o.insiderHold == null) assert.equal(pts(a, 'insiders'), -2, why + ': the full bag penalty stays');
  }
});

test('liquid runner: a coin is only called liquid on a live quote; without one the Entry flag stands', () => {
  const runner = {migrated: true, realBuyers: 50, moveSinceCall: 60};
  const quoted = grade({...runner, exitCost: 3});
  assert.equal(quoted.liquidRunner, true); assert.equal(quoted.entry, -1); assert.equal(quoted.grade, 'CLEAN', 'up 60% on a liquid, busy, migrated coin is not a flag by itself');
  const blind = grade({...runner, exitCost: null});
  assert.equal(blind.liquidRunner, false, 'no quote, no "liquid"'); assert.equal(blind.grade, 'RISKY');
  assert.equal(grade({...runner, exitCost: 8}).liquidRunner, false, 'an 8% round trip is not liquid');
  assert.equal(grade({...runner, exitCost: 3, allIn: 12}).liquidRunner, false, 'nor is a 12% all-in cost');
});

test('coin pages: pump.fun and GMGN addresses give the same mint, and nothing else does', () => {
  const M = 'CoxnTestMxntAddressxxxxxxxxxxxxxxxxxxxpump';
  for (const u of ['https://gmgn.ai/sol/token/' + M, 'https://gmgn.ai/zh/sol/token/abc_' + M + '?x=1', 'https://pump.fun/coin/' + M, 'https://www.pump.fun/coin/' + M + '?include-nsfw=true',
    'https://pump.fun/advanced/coin/' + M, 'https://pump.fun/en/coin/' + M + '/', 'https://pump.fun/' + M]) assert.equal(V.mintFromURL(u), M, u);
  for (const u of ['https://pump.fun/board', 'https://pump.fun/profile/' + M, 'https://pump.fun/coin/' + M + '/trades', 'https://evil.com/https://pump.fun/coin/' + M,
    'https://pump.fun.evil.com/coin/' + M, 'http://pump.fun/coin/' + M, 'https://pump.fun/coin/short', 'https://discord.com/channels/1/2']) assert.equal(V.mintFromURL(u), null, u);
});

test('"Open coins on": pump.fun for its own coins, GMGN for everything pump.fun has no page for', () => {
  const P = 'CoxnTestMxntAddressxxxxxxxxxxxxxxxxxxxpump', B = 'CoxnTestMxntAddressxxxxxxxxxxxxxxxxxxxbonk', S = '7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU';
  assert.equal(V.coinURL(P, 'pump'), 'https://pump.fun/coin/' + P);
  assert.equal(V.coinURL(B, 'pump'), 'https://gmgn.ai/sol/token/' + B);   // Bonk
  assert.equal(V.coinURL(S, 'pump'), 'https://gmgn.ai/sol/token/' + S);   // no "pump" ending (Stonk.fun and others)
  assert.equal(V.coinURL(P, 'gmgn'), 'https://gmgn.ai/sol/token/' + P);
  assert.equal(V.coinURL(P), 'https://gmgn.ai/sol/token/' + P);           // unknown setting: the old behaviour
  assert.deepEqual([V.coinSite(P, 'pump'), V.coinSite(B, 'pump'), V.coinSite(P, 'gmgn')], ['pump', 'gmgn', 'gmgn']);
  assert.equal(V.mintFromURL(V.coinURL(P, 'pump')), P); assert.equal(V.mintFromURL(V.coinURL(B, 'pump')), B);
  assert.throws(() => V.coinURL('not-a-mint', 'pump'));
});

test('one version everywhere: the header name, the header version and the in-script fallback agree', () => {
  const ver = src.match(/^\/\/ @version\s+(\S+)$/m)[1], name = src.match(/^\/\/ @name\s+(.+)$/m)[1].trim();
  assert.match(ver, /^\d+\.\d+\.\d+$/);
  assert.equal(name, 'VolTrak Steroids ' + ver);
  assert.equal(src.match(/String\(GM_info\.script\.version\) : '([^']+)'/)[1], ver, 'fallback used outside Tampermonkey');
  // the panel reads the version from that one place: no hard-coded copy left in the UI code
  const page = src.slice(src.indexOf('/* CORE END */'));
  assert.equal(/content:"\d+\.\d+\.\d+"/.test(page), false, 'version chip is not hard-coded');
  assert.equal(/vtsVer\s*={1,3}\s*'\d/.test(page), false, 'dock/panel version is not hard-coded');
  assert.deepEqual([...page.matchAll(/'[^'\n]*\b\d\.\d\.\d\b[^'\n]*'/g)].map(m => m[0]).filter(t => /VOLTRAK|Paper trades/i.test(t)), []);
  // the pump.fun pages are matched, and the rules version saved with graded calls is the running one
  assert.match(src, /^\/\/ @match\s+https:\/\/pump\.fun\/\*$/m); assert.match(src, /^\/\/ @grant\s+GM_addStyle$/m);
  assert.equal(V.RULES_NAME, '5.2.1'); assert.equal(V.RULES_VER, 5.21);
});
