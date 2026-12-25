// 4.9.6 core: the browser copies of the paper bot's rules and exits must match the engine exactly.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {FILTERS, DEFAULT_PARAMS, safetyVetoes} from '../engine/src/rules.mjs';
import {makePosition, POLICIES, DEFAULT_COSTS} from '../engine/src/sim.mjs';
import {applyBuy, applySell, PADS} from '../engine/src/curve.mjs';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const MIN = 60000, T0 = Date.UTC(2026, 10, 26, 12, 0);
const rng = seed => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;

test('bot rules: same parameters and filters as the engine', () => {
  assert.deepEqual({...V.BOT_PARAMS}, DEFAULT_PARAMS);
  assert.deepEqual(V.BOT_FILTERS.map(f => f[0]), FILTERS.map(f => f[0]));
  const r = rng(3);
  for (let i = 0; i < 3000; i++) {
    const f = {ageMin: r() * 150, mcapUsd: r() * 400000, uniqueBuyers: r() * 100, vol5m: r() * 12, buyShare5m: r(), priceChange5m: r() - 0.5, drawdownFromAth: r(),
      top10Share: r() * 0.6, devShare: r() * 0.15, devSoldFrac: r() * 0.5, bundleShare: r() * 0.3, organicShare: r() < 0.2 ? null : r(), sameSizeShare: r(), feesSol: r() < 0.3 ? null : r() * 15};
    for (let k = 0; k < FILTERS.length; k++) assert.equal(V.BOT_FILTERS[k][2](f, V.BOT_PARAMS), FILTERS[k][1](f, DEFAULT_PARAMS), FILTERS[k][0]);
  }
  for (const coin of [{pad: 'pump', mintInfo: {}}, {pad: 'other'}, {pad: 'bonk', provenance: false, mintInfo: {mintAuthority: 'x', freezeAuthority: 'y', extensions: ['transferHook', 'metadataPointer'], transferFeeBps: 500}}])
    assert.deepEqual(V.botSafety(coin), safetyVetoes(coin));
});

test('botDecide: unknown data blocks BUY; all known and passing says BUY', () => {
  const f = {ageMin: 10, mcapUsd: 30000, uniqueBuyers: 120, vol5m: 9, buyShare5m: 0.62, priceChange5m: 0.1, drawdownFromAth: 0.1, top10Share: 0.2, devShare: 0.02, devSoldFrac: 0, bundleShare: 0.05, organicShare: null, sameSizeShare: 0.1};
  assert.equal(V.botDecide(f, {pad: 'pump', mintInfo: {}}).buy, true);
  const noMint = V.botDecide(f, {pad: 'pump', mintInfo: null});
  assert.equal(noMint.buy, false); assert.deepEqual(noMint.unknown, ['mint']);
  const gap = V.botDecide({...f, vol5m: null}, {pad: 'pump', mintInfo: {}});
  assert.deepEqual(gap.unknown, ['volume']); assert.equal(gap.buy, false);
  const bad = V.botDecide({...f, top10Share: 0.5}, {pad: 'pump', mintInfo: {freezeAuthority: 'z'}});
  assert.deepEqual(bad.fails, ['top10']); assert.deepEqual(bad.vetoes, ['freezeAuthority']);
});

test('botFeatures: from a GMGN tape and holder numbers', () => {
  const now = T0 + 20 * MIN, trades = [];
  for (let i = 0; i < 30; i++) trades.push({at: now - 6 * MIN + i * 12000, side: i % 3 ? 'buy' : 'sell', usd: 100, sol: 0.5, price: 1 + i * 0.01, wallet: 'w' + (i % 25)});
  const f = V.botFeatures({trades, now, createdAt: T0, mcUsd: 40000, holders: 90, top10Pct: 22, devPct: 1.5, bundlerPct: 4, devSoldFrac: 0, solUsd: 200});
  assert.equal(f.ageMin, 20); assert.equal(f.uniqueBuyers, 90); assert.equal(f.top10Share, 0.22); assert.equal(f.bundleShare, 0.04);
  assert.ok(f.vol5m > 5 && f.vol5m < 15); assert.ok(f.buyShare5m > 0.6 && f.buyShare5m < 0.7); assert.ok(f.priceChange5m > 0.2);
  assert.equal(f.drawdownFromAth, 0); assert.equal(f.sameSizeShare, 1, 'every buy the same 0.5 SOL');
  assert.equal(V.botFeatures({trades: [], now, createdAt: 0}).ageMin, null);
});

test('exit coach: same exits, reasons and times as the engine on 200 random price paths', () => {
  const cfg = PADS.pump, r = rng(11), seen = new Set();
  for (let run = 0; run < 200; run++) {
    const slow = run % 4 === 2, trend = run % 4 === 3; // tiny trades (no move) / a steady climb (held to the time limit)
    let res = {vSol: cfg.vSol0 + 10, vTok: cfg.vTok0 * 30 / (cfg.vSol0 + 10)};
    const pol = run % 2 ? POLICIES.steady : POLICIES.runner, entryT = T0;
    const eng = makePosition({pad: 'pump', entryT, vSol: res.vSol, vTok: res.vTok, size: 0.1, policy: pol, costs: DEFAULT_COSTS});
    const coach = V.exitNew(entryT, res.vSol / res.vTok), evE = [], evC = [];
    let t = entryT, drift = (r() - 0.5) * 0.6;
    for (let k = 0; k < 400 && eng.state.open; k++) {
      t += Math.floor(5000 + r() * 90000);
      const sol = slow ? 0.002 + r() * 0.02 : trend ? 0.05 + r() * 0.15 : Math.min(res.vSol * 0.3, r() * 3 + 0.05);
      res = r() < (trend ? 0.7 : 0.5 + drift * 0.3) ? applyBuy(res, sol, cfg.fee) : applySell(res, sol * res.vTok / res.vSol, cfg.fee);
      if (!slow && !trend && r() < 0.01) res = applySell(res, res.vTok * 1.5, cfg.fee); // an occasional rug
      const tr = {t, vSol: res.vSol, vTok: res.vTok};
      for (const e of eng.onTrade(tr)) evE.push([e.type, e.reason || '', e.t]);
      for (const e of V.exitStep(coach, t, res.vSol / res.vTok, pol)) evC.push([e.type, e.reason || '', e.t]);
    }
    assert.deepEqual(evC, evE, 'run ' + run);
    for (const e of evE) seen.add(e[0] + ':' + e[1]);
  }
  assert.deepEqual([...seen].sort(), ['exit:maxHold', 'exit:noMove', 'exit:rug', 'exit:stop', 'exit:trail', 'partial:'], 'every exit kind compared');
});

test('mintRisk: revoked SPL mint is clean; Token-2022 traps are flagged', () => {
  const clean = V.mintRisk({owner: 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', data: {parsed: {info: {mintAuthority: null, freezeAuthority: null, decimals: 6}}}});
  assert.deepEqual(clean.bad, []); assert.equal(clean.program, 'spl');
  const bad = V.mintRisk({owner: 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb', data: {parsed: {info: {mintAuthority: 'A', freezeAuthority: 'B', extensions: [
    {extension: 'transferHook'}, {extension: 'metadataPointer'}, {extension: 'transferFeeConfig', state: {newerTransferFee: {transferFeeBasisPoints: 500}}}, {extension: 'defaultAccountState', state: {accountState: 'initialized'}}]}}}});
  assert.equal(bad.program, 'token2022'); assert.deepEqual(bad.extensions, ['transferHook']); assert.equal(bad.transferFeeBps, 500);
  assert.equal(bad.bad.length, 4);
  assert.deepEqual(V.botSafety({pad: 'pump', mintInfo: bad}), ['mintAuthority', 'freezeAuthority', 'ext:transferHook', 'transferFee']);
  assert.equal(V.mintRisk({data: {parsed: {}}}), null);
});

test('slipPlan: the roadmap example (60 SOL pool, 0.5 SOL buy)', () => {
  const calm = V.slipPlan({x: 60, size: 0.5, sigma: 0.008, q: 0.3}), crowded = V.slipPlan({x: 60, size: 0.5, sigma: 0.008, q: 2});
  assert.ok(Math.abs(calm.impact - 0.0181) < 1e-3); assert.ok(Math.abs(calm.sd - 0.0118) < 1e-3); assert.ok(Math.abs(calm.sc - 0.0098) < 1e-3);
  assert.ok(Math.abs(calm.s - 0.0221) < 1e-3); assert.equal(calm.skip, false);
  assert.ok(Math.abs(crowded.sc - 0.0626) < 1e-3); assert.equal(crowded.skip, true);
  const r = V.pumpReserves(28); assert.ok(Math.abs(r.vSol - 30) < 0.05);
});

test('tapeSigma and tapeCrowd', () => {
  const now = T0, flat = Array.from({length: 10}, (_, i) => ({at: now - 100000 + i * 10000, price: 1, side: 'buy', sol: 1}));
  assert.equal(V.tapeSigma(flat, now), 0); assert.equal(V.tapeSigma(flat.slice(0, 3), now), null);
  assert.ok(Math.abs(V.tapeCrowd(flat, now, 'buy') - 6 / 60 * 0.8 * 1.5) < 1e-9);
});

test('organicShare: clusters that buy and sell back are wash; shared funders are not clusters', () => {
  const tr = [{wallet: 'a', side: 'buy', usd: 100}, {wallet: 'b', side: 'sell', usd: 100}, {wallet: 'c', side: 'buy', usd: 200}];
  const f = new Map([['a', 'X'], ['b', 'X'], ['c', 'Y']]);
  const o = V.organicShare(tr, f);
  assert.equal(o.share, 1 - 200 / 400); assert.equal(o.clusters, 1);
  const shared = new Map([...'abcdefg'].map(w => [w, 'CEX']));
  assert.equal(V.organicShare(tr, shared).share, 1);
  assert.equal(V.organicShare([], f), null);
});

test('themes, second leg, holder speed, curve progress', () => {
  const hot = V.hotThemes([{key: 1, text: 'CatWifHat'}, {key: 2, text: 'cat king'}, {key: 3, text: 'SOL CAT'}, {key: 4, text: 'dog'}, {key: 3, text: 'cat again'}]);
  assert.deepEqual(hot, [{word: 'cat', n: 3}]);
  assert.equal(V.themeOf('Super Cat Coin', hot), 'cat'); assert.equal(V.themeOf('Doge', hot), null);
  assert.deepEqual(V.themeWords('the PumpFun Token'), []);
  const mk = arr => arr.map((mc, i) => ({t: T0 - (arr.length - 1 - i) * 30000, mc}));
  assert.equal(V.secondLeg(mk([10, 10, 12, 18, 20, 16, 14, 14.5, 16.5, 17.5]), T0).ok, true);
  assert.equal(V.secondLeg(mk([10, 10, 12, 18, 20, 16, 9, 9.5, 11, 12]), T0).ok, false, 'fell below base × 1.2');
  assert.equal(V.secondLeg(mk([10, 12, 14, 16, 18, 20, 22]), T0), null, 'still at its peak');
  const hs = V.holderSpeed([{t: T0 - 180000, h: 100}, {t: T0 - 60000, h: 130}, {t: T0, h: 160}], T0);
  assert.equal(hs.perMin, 20);
  assert.equal(V.curveProgress({mc: 418 * 150 * 0.8}, 150), 80); assert.equal(V.curveProgress({progress: 0.42}), 42); assert.equal(V.curveProgress({migrated: true}), 100);
});

test('winner wallets: early buyers, learning once per coin, hits', () => {
  const rows = [{at: 0, side: 'buy', wallet: 'sniper'}, {at: 4000, side: 'buy', wallet: 'dev'}, {at: 15000, side: 'buy', wallet: 'w1'}, {at: 16000, side: 'sell', wallet: 'w9'}, {at: 20000, side: 'buy', wallet: 'w2'}];
  assert.deepEqual(V.earlyBuyers(rows, 'dev'), ['w1', 'w2']);
  let s = V.learnWinners({}, ['w1', 'w2'], 'coinA', 1);
  s = V.learnWinners(s, ['w1'], 'coinA', 2);
  s = V.learnWinners(s, ['w1'], 'coinB', 3);
  assert.equal(s.w1.n, 2); assert.equal(s.w2.n, 1);
  assert.deepEqual(V.winnerHits(s, ['w1', 'w2', 'w1']), [{wallet: 'w1', n: 2}]);
  const big = V.learnWinners(Object.fromEntries(Array.from({length: 10}, (_, i) => ['x' + i, {n: i, c: [], t: i}])), ['new'], 'c', 99, 5);
  assert.equal(Object.keys(big).length, 5); assert.ok(big.x9 && !big.x0);
});

test('alert reasons and daily discipline', () => {
  const w = {ev: {wake: true, score: 6}};
  assert.equal(V.monAlertReasons(w, {}).strong, true);
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 3}}, {theme: 'cat'}).strong, false);
  // 5.2: two reasons need a score of 5+. 5.4: winner wallets are a note, they set off nothing
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 3}}, {theme: 'cat', leg: true}).strong, false);
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 5}}, {theme: 'cat', leg: true}).strong, true);
  assert.equal(V.monAlertReasons({ev: {wake: false, score: 1}}, {winners: 2}).strong, false);
  assert.equal(V.monAlertReasons({ev: {wake: false, score: 4}}, {winners: 2}).strong, false);
  // never a strong alert on a concentrated, dev-heavy or dumping coin, whatever the score and the reasons
  for (const bad of [{top10: 36}, {bundler: 31}, {dev: 9}, {rug: 0.4}]) assert.equal(V.monAlertReasons({...bad, ev: {wake: true, score: 9}}, {winners: 3}).strong, false, JSON.stringify(bad));
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 9, buyShare: 45}}, {}).strong, false);
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 9, drawdown: 40}}, {}).strong, false);
  assert.equal(V.monAlertReasons({ev: {wake: true, score: 9, drawdown: 40}}, {leg: true}).strong, true, 'a second leg may sit 40% under the first high');
  const tz = 0, now = T0, trades = [{t: now - 3600000, pnl: -0.6}, {t: now - 1000, pnl: -0.5}, {t: now - 86400000 * 2, pnl: 5}];
  const st = V.dayStats(trades, now, tz);
  assert.equal(st.n, 2); assert.ok(Math.abs(st.pnl + 1.1) < 1e-9);
  assert.equal(V.discipline({bankroll: 10, lossCap: 0.1, maxTrades: 15}, st).blocked, 'loss');
  assert.equal(V.discipline({bankroll: 10, lossCap: 0.1, maxTrades: 2}, {pnl: 0, n: 2}).blocked, 'trades');
  assert.equal(V.discipline({bankroll: 10, lossCap: 0.1, maxTrades: 15}, {pnl: -0.2, n: 1}).left, 14);
});
