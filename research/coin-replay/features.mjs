// Calls + what the script could have known at that moment (trades up to the call only) + what happened after.
import { load, makeSim, POL, COST } from './lib.mjs';

export function buildCalls(dir, SOLUSD, opt = {}) {
  const { M, A } = load(dir), { ts, sol, tok, q, b, buy, wi, dslot, idx, fee, amm } = A, S = makeSim(A);
  const minVol = opt.minVol ?? 10000, minHold = opt.minHold ?? 100, minMc = opt.minMc ?? 10000, minAge = opt.minAge ?? 60;
  let DAY0 = Infinity; for (const c of M.coins) if (c.t0 < DAY0) DAY0 = c.t0;
  const END = M.end ?? Math.floor(DAY0 / 86400) * 86400 + 86399, LAST = END - 4 * 3600;
  const devSeen = new Map(), out = [];
  for (let c = 0; c < M.coins.length; c++) {
    const C = M.coins[c], lo = M.starts[c], hi = M.starts[c + 1], t0 = C.t0;
    const nth = devSeen.get(C.dev) || 0; devSeen.set(C.dev, nth + 1);
    let w = lo, vol = 0, holders = 0, call = -1;
    const bal = new Map();
    for (let k = lo; k < hi; k++) {
      if (ts[k] > LAST) break;
      const x = bal.get(wi[k]) || 0, y = Math.max(0, x + (buy[k] ? tok[k] : -tok[k]));
      bal.set(wi[k], y);
      if (x <= 100 && y > 100) holders++; else if (x > 100 && y <= 100) holders--;
      vol += sol[k];
      while (ts[w] < ts[k] - 300) vol -= sol[w++];
      const mc = (q[k] / b[k]) * 1e9 * SOLUSD;
      if (ts[k] - t0 >= minAge && holders >= minHold && mc >= minMc && vol * SOLUSD >= minVol) { call = k; break; }
    }
    if (call < 0) continue;
    const f = featuresAt(A, lo, call, C, SOLUSD);
    f.nth = nth; f.mayhem = !!C.mayhem; f.hour = Math.floor((ts[call] % 86400) / 3600);
    const o = outcome(S, A, lo, hi, ts[call] + COST.buyDelay, END);
    out.push({ c, mint: C.mint, sym: C.sym, k: call, t: ts[call], ...f, ...o });
  }
  return { calls: out, M, A, S, END, LAST };
}

export function outcome(S, A, lo, hi, t, END, C = COST) {
  const { ts, q, b } = A, e = S.at(lo, hi, t), p0 = q[e] / b[e];
  let mx = 1, mxT = t, rug = false, h = p0, hT = t;
  for (let j = e + 1; j < hi && ts[j] <= END; j++) {
    const p = q[j] / b[j], m = p / p0;
    if (m > mx) { mx = m; mxT = ts[j]; }
    if (p >= h || ts[j] - hT > 60) { h = p; hT = ts[j]; }
    if (!rug && ts[j] <= t + 4 * 3600 && p <= h * 0.4 && ts[j] - hT <= 60) rug = true;
  }
  const r = { mx, mxMin: (mxT - t) / 60, rug };
  for (const [n, P] of Object.entries(POL)) r[n] = S.trade(lo, hi, t, P, END, C).ret;
  return r;
}

export function featuresAt(A, lo, k1, C, SOLUSD) {
  const { ts, sol, tok, q, b, buy, wi, dslot, idx, fee, amm } = A, t = ts[k1], price = q[k1] / b[k1], SUPPLY = 1e9;
  const bal = new Map(), cost = new Map(), bought = new Map(), firstBuyers = new Map(), net5 = new Map(), buy1 = new Map(), sizes = new Map(), pair = new Map();
  let high = 0, devB = 0, devS = 0, launchW = new Set(), launchTok = 0, snipeTok = 0, fees = 0, lastTx = '', n = 0, buys = 0, volAll = 0;
  let b1 = 0, s1 = 0, b5 = 0, s5 = 0, n5 = 0, p1 = null, p5 = null, h1 = 0, h5 = 0, holders = 0, sells1 = 0, buysN1 = 0, quick = 0, quickVol = 0;
  const lastBuyAt = new Map();
  for (let k = lo; k <= k1; k++) {
    const w = wi[k], p = q[k] / b[k], x = bal.get(w) || 0, T = tok[k], y = buy[k] ? x + T : Math.max(0, x - T);
    if (ts[k] <= t - 60) { p1 = p; h1 = holders; }
    if (ts[k] <= t - 300) { p5 = p; h5 = holders; }
    if (x <= 100 && y > 100) holders++; else if (x > 100 && y <= 100) holders--;
    bal.set(w, y);
    if (p > high) high = p;
    n++; volAll += sol[k];
    const tx = dslot[k] + ':' + idx[k];
    if (tx !== lastTx) { fees += fee[k]; lastTx = tx; }
    if (buy[k]) {
      buys++;
      const c0 = cost.get(w) || 0, held = x;
      cost.set(w, held + T > 0 ? (c0 * held + sol[k]) / (held + T) : 0);
      bought.set(w, (bought.get(w) || 0) + T);
      if (firstBuyers.size < 70 && w !== C.dev && !firstBuyers.has(w)) firstBuyers.set(w, 0);
      if (w === C.dev) devB += T;
      else if (dslot[k] === 0) { launchW.add(w); launchTok += T; }
      if (w !== C.dev && dslot[k] <= 5) snipeTok += T;
      lastBuyAt.set(w, ts[k]);
    } else {
      if (w === C.dev) devS += T;
      if (lastBuyAt.has(w) && ts[k] - lastBuyAt.get(w) <= 60) { quick++; quickVol += sol[k]; }
    }
    if (ts[k] > t - 300) {
      n5++; if (buy[k]) b5 += sol[k]; else s5 += sol[k];
      net5.set(w, (net5.get(w) || 0) + (buy[k] ? sol[k] : -sol[k]));
      if (buy[k]) { const z = Math.round(sol[k] * 1e4); sizes.set(z, (sizes.get(z) || 0) + 1); }
    }
    if (ts[k] > t - 60) { if (buy[k]) { b1 += sol[k]; buysN1++; buy1.set(w, (buy1.get(w) || 0) + sol[k]); } else { s1 += sol[k]; sells1++; } }
  }
  const H = [...bal.entries()].filter(e => e[1] > 100).sort((x, y) => y[1] - x[1]), top = H.slice(0, 10).reduce((s, e) => s + e[1], 0);
  const top100 = H.slice(0, 100), all = top100.reduce((s, e) => s + e[1], 0), up = top100.reduce((s, e) => s + ((cost.get(e[0]) || 0) > 0 && price / cost.get(e[0]) >= 2 ? e[1] : 0), 0);
  const t12 = H.slice(0, 12).map(e => [cost.get(e[0]) || 0, e[1]]).filter(e => e[0] > 0).sort((x, y) => x[0] - y[0]);
  let half = t12.reduce((s, e) => s + e[1], 0) / 2, acc = 0, med = null;
  for (const [cst, sh] of t12) { acc += sh; if (acc >= half) { med = cst; break; } }
  let fb = 0, fh = 0;
  for (const w of firstBuyers.keys()) { fb += bought.get(w) || 0; fh += Math.min(bal.get(w) || 0, bought.get(w) || 0); }
  let netB = 0; for (const v of net5.values()) if (v * SOLUSD >= 15) netB++;
  const sameMax = Math.max(0, ...sizes.values()), top1 = b1 > 0 ? Math.max(...buy1.values()) / b1 : null;
  const mcSol = price * SUPPLY, mc = mcSol * SOLUSD;
  return {
    age: (t - C.t0) / 60, mc, holders, trades: n, vol5: (b5 + s5) * SOLUSD, volMc: (volAll * SOLUSD) / mc, share1: b1 + s1 > 0 ? b1 / (b1 + s1) : null, share5: b5 / (b5 + s5),
    m1: p1 ? price / p1 - 1 : null, m5: p5 ? price / p5 - 1 : null, dd: 1 - price / high, top10: top / SUPPLY, top1h: H.length ? H[0][1] / SUPPLY : 0,
    dev: (bal.get(C.dev) || 0) / SUPPLY, devSold: devB > 0 ? Math.min(1, devS / devB) : 0, devBuy: devB / SUPPLY, launchW: launchW.size, launchPct: launchTok / SUPPLY, snipePct: snipeTok / SUPPLY,
    retention: fb > 0 ? fh / fb : null, growth1: h1 > 0 ? holders / h1 - 1 : null, growth5: h5 > 0 ? holders / h5 - 1 : null, netBuyers: netB, fees,
    overhang: all > 0 ? up / all : null, floorX: med ? price / med : null, top1buy: top1, sameSize: b5 > 0 ? sameMax : 0, quickShare: quickVol / volAll,
    avgBuy: buys ? (volAll / n) * SOLUSD : null, amm: !!amm[k1], buysPerSell: sells1 ? buysN1 / sells1 : buysN1,
  };
}
