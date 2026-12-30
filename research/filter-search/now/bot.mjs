// The paper bot's own rules (VTCore.botDecide, same numbers as engine/src/rules.mjs) on every coin of the real days.
// One entry per coin: the first check (every 15 s, age 2-120 min) at which the rules say buy. Controls: the first and a
// random check at which only the basic size filters pass (age, market cap, buyers, volume), i.e. "any active coin".
// usage: node bot.mjs <dir> <solUsd> <script.user.js> <part> <parts> <out.jsonl>
import fs from 'node:fs';
import { load, makeSim, POL, rng } from './lib.mjs';
const [dir, usdS, scriptPath, partS, partsS, out] = process.argv.slice(2), SOLUSD = +usdS, part = +partS, parts = +partsS;
const src = fs.readFileSync(scriptPath, 'utf8');
const VT = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const P = { minAgeMin: 2, maxAgeMin: 120, minMcapUsd: 8000, maxMcapUsd: 300000, minUniqueBuyers: 40, minVol5mSol: 5 };
const { M, A } = load(dir), { ts, sol, tok, q, b, buy, wi, dslot, amm } = A, S = makeSim(A);
let DAY0 = Infinity; for (const c of M.coins) if (c.t0 < DAY0) DAY0 = c.t0;

const HUMAN = { slip: 0.005, tx: 0.001, buyDelay: 10, sellDelay: 5, size: 0.5 }, FAST = { slip: 0.005, tx: 0.001, buyDelay: 3, sellDelay: 3, size: 0.5 };
const coin = { pad: 'pump', provenance: true, mintInfo: { mintAuthority: null, freezeAuthority: null, extensions: [], transferFeeBps: 0 } };
const stream = fs.createWriteStream(out);
const result = (lo, hi, t, END = ts[lo] + 3600) => {
  const r = {};
  for (const n of ['runner', 'steady', 'h300', 'h600']) { r[n] = +S.trade(lo, hi, t + HUMAN.buyDelay, POL[n], END, HUMAN).ret.toFixed(4); const f = S.trade(lo, hi, t + FAST.buyDelay, POL[n], END, FAST); r[n + 'F'] = +f.ret.toFixed(4); r[n + 'W'] = f.why; }
  const e = S.at(lo, hi, t + HUMAN.buyDelay), p0 = q[e] / b[e]; let mx = 1, h = p0, hT = 0, crash = 0, race = 0;
  for (let j = e + 1; j < hi && ts[j] <= t + 14400; j++) { const p = q[j] / b[j], m = p / p0; if (m > mx) mx = m; if (p >= h || ts[j] - hT > 60) { h = p; hT = ts[j]; } if (!crash && p <= h * 0.4) crash = ts[j] - t; if (!race) race = m >= 2 ? 1 : m <= 0.5 ? -1 : 0; }
  const z = S.at(lo, hi, t + 14400), above4 = q[z] / b[z] > p0 && ts[z] >= t + 14400 - 900 ? 1 : 0;
  return { ...r, pool: amm[S.at(lo, hi, t)] ? 1 : 0, mx: +mx.toFixed(2), crash: Math.round(crash), race, above4 };
};
for (let c = 0; c < M.coins.length; c++) {
  if (c % parts !== part) continue;
  const C = M.coins[c], lo = M.starts[c], hi = M.starts[c + 1], t0 = C.t0, dev = C.dev, END = C.t0 + 3600, LAST = END - 660, R = rng(1000 + c);
  const hold = new Map(), buyers = new Set(), last20 = [];
  let k = lo, hiP = 0, devB = 0, devS = 0, bundle = 0, vB = 0, vS = 0, w = lo, nLight = 0; const res = {}, pick = {};
  let lastK = -1;
  for (let age = 120; age <= 7200; age += 15) {
    const t = t0 + age; if (t > LAST) break;
    for (; k < hi && ts[k] <= t; k++) {
      const x = wi[k], T = tok[k], cur = hold.get(x) || 0, p = q[k] / b[k]; if (p > hiP) hiP = p;
      if (buy[k]) { buyers.add(x); hold.set(x, cur + T); vB += sol[k]; if (x === dev) devB += T; if (dslot[k] === 0) bundle += T; last20.push(Math.round(sol[k] * 1000)); if (last20.length > 20) last20.shift(); }
      else { hold.set(x, Math.max(0, cur - T)); vS += sol[k]; if (x === dev) devS += T; }
    }
    if (k === lo) continue;
    while (w < k && ts[w] < t - 300) { if (buy[w]) vB -= sol[w]; else vS -= sol[w]; w++; }
    if (ts[k - 1] < t - 900) { if (k >= hi) break; continue; }
    if (k === lastK) continue; lastK = k;
    const p = q[k - 1] / b[k - 1], mc = p * 1e9 * SOLUSD, vol = Math.max(0, vB) + Math.max(0, vS);
    if (!(mc >= P.minMcapUsd && mc <= P.maxMcapUsd && buyers.size >= P.minUniqueBuyers && vol >= P.minVol5mSol)) continue;
    nLight++; if (!res.first) res.first = { s: age, mc: Math.round(mc), ...result(lo, hi, t) };
    if (R() < 1 / nLight) pick.rand = age;
    if (res.bot) continue;
    const j = S.at(lo, hi, t - 300), pAgo = j >= lo && ts[j] <= t - 300 ? q[j] / b[j] : 30 / 1073000191, top = [...hold.values()].filter(v => v > 100).sort((x, y) => y - x).slice(0, 10).reduce((x, y) => x + y, 0) / 1e9;
    let same = 0; const cnt = {}; for (const x of last20) cnt[x] = (cnt[x] || 0) + 1; for (const x in cnt) if (cnt[x] >= 3) same += cnt[x];
    const f = { ageMin: age / 60, mcapUsd: mc, uniqueBuyers: buyers.size, vol5m: vol, buyShare5m: vB / vol, priceChange5m: p / pAgo - 1, drawdownFromAth: 1 - p / hiP, top10Share: top, devShare: (hold.get(dev) || 0) / 1e9, devSoldFrac: devB > 0 ? devS / devB : 0, bundleShare: bundle / 1e9, organicShare: null, sameSizeShare: last20.length >= 10 ? same / last20.length : 0 };
    if (VT.botDecide(f, coin).buy) res.bot = { s: age, t, mc: Math.round(mc), dev: +(100 * f.devShare).toFixed(1), top: +(100 * top).toFixed(1), ...result(lo, hi, t) };
  }
  if (!res.first) continue;
  if (pick.rand) res.rand = { s: pick.rand, t: t0 + pick.rand, ...result(lo, hi, t0 + pick.rand) };
  stream.write(JSON.stringify({ c, t0, n: nLight, ...res }) + '\n');
}
stream.end();
