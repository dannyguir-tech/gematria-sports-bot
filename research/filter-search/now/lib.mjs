// Real-day replay: loads the exported trades and simulates buys and sells on the true price path.
import fs from 'node:fs';

export function load(dir) {
  const M = JSON.parse(fs.readFileSync(dir + '/meta.json')), A = {};
  const T = { ci: Int32Array, ts: Float64Array, dslot: Int32Array, idx: Int32Array, amm: Uint8Array, buy: Uint8Array, wi: Int32Array,
    sol: Float64Array, tok: Float64Array, q: Float64Array, b: Float64Array, fee: Float64Array };
  for (const k of Object.keys(T)) {
    const path = dir + '/' + k + '.bin';
    if (!fs.existsSync(path)) continue;
    const buf = fs.readFileSync(path);
    A[k] = new T[k](buf.buffer, buf.byteOffset, buf.byteLength / T[k].BYTES_PER_ELEMENT);
  }
  return { M, A };
}

// pump.fun fee per side: 1.25% on the curve, PumpSwap tiers by market cap in SOL (1B supply)
const TIERS = [[420, 0.0125], [1470, 0.012], [2460, 0.0115], [3440, 0.011], [4420, 0.0105], [9820, 0.01], [14740, 0.0095],
  [19650, 0.009], [24560, 0.0085], [29470, 0.008], [34380, 0.0075], [39300, 0.007], [44210, 0.0065], [49120, 0.006],
  [54030, 0.0055], [98240, 0.005], [Infinity, 0.003]];
export function feeAt(q, b, amm) {
  if (!amm) return 0.0125;
  const mc = (q / b) * 1e9;
  for (const [m, f] of TIERS) if (mc < m) return f;
  return 0.003;
}

// buyDelay / sellDelay: seconds between the signal and the fill. size in SOL (0.5 SOL was about $50 that day).
export const COST = { slip: 0.005, tx: 0.001, buyDelay: 10, sellDelay: 5, size: 0.5 };
export const POL = {
  runner: { stop: -0.25, tp: 0.40, tpFrac: 0.5, trail: 0.25, trailFrom: 0.40, earlyMin: 60, earlyNeed: 0.15, maxMin: 240 },
  steady: { stop: -0.20, tp: 0.30, tpFrac: 0.7, trail: 0.15, trailFrom: 0.30, earlyMin: 45, earlyNeed: 0.10, maxMin: 120 },
  letrun: { stop: -0.50, tp: 1.0, tpFrac: 0.5, trail: 0.50, trailFrom: 1.0, maxMin: 1440 },
  hold1h: { stop: -9, maxMin: 60 },
  h300: { stop: -9, maxMin: 5 }, h600: { stop: -9, maxMin: 10 },
  target100: { stop: -0.50, tp: 1.0, tpFrac: 1, maxMin: 120 },
  quick25: { stop: -0.15, tp: 0.25, tpFrac: 1, maxMin: 15 },
  tp50: { stop: -0.30, tp: 0.50, tpFrac: 1, maxMin: 60 },
  trail30: { stop: -0.30, trailAlways: 0.30, maxMin: 240 },
  trail50: { stop: -0.50, trailAlways: 0.50, maxMin: 1440 },
};

export function makeSim(A) {
  const { ts, q, b, amm } = A;
  // last trade at or before time t inside [lo, hi)
  function at(lo, hi, t) {
    let l = lo, r = hi;
    while (l < r) { const m = (l + r) >> 1; if (ts[m] <= t) l = m + 1; else r = m; }
    return l - 1;
  }
  function sell(k, tok, C) {
    const f = feeAt(q[k], b[k], amm[k]);
    return ((q[k] * tok) / (b[k] + tok)) * (1 - f) * (1 - C.slip) - C.tx;
  }
  // buy at time t (state then), run the exit policy on the real path; dataEnd = last second of data
  function trade(lo, hi, t, P, dataEnd, C = COST) {
    const e = at(lo, hi, t);
    if (e < lo) return null;
    // nothing left to buy on the curve, or a pool that one party has emptied (price 100 times the opening price or more): no purchase
    if ((!amm[e] && b[e] - 279.9e6 <= 1.05 * (C.size / (q[e] / b[e]))) || (amm[e] && b[e] < 20.7e6)) return { ret: 0, why: 'none', peak: 1, p0: q[e] / b[e], e, pool: amm[e] };
    const f = feeAt(q[e], b[e], amm[e]), a = (C.size - C.tx) * (1 - f);
    const tok0 = ((b[e] * a) / (q[e] + a)) * (1 - C.slip), p0 = q[e] / b[e];
    let tok = tok0, got = 0, peak = 1, tpDone = false, why = 'end', exitT = null;
    const end = Math.min(dataEnd, t + P.maxMin * 60), early = P.earlyMin ? t + P.earlyMin * 60 : Infinity;
    for (let k = e + 1; k < hi && ts[k] <= end; k++) {
      // same rule as in the filter search: a coin that leaves the curve is sold 3 s later at 98% of the pool's opening price
      if (!amm[e] && amm[k]) { const Q = 84.99, B = 206.9e6; got += 0.98 * ((Q * tok) / (B + tok)) * (1 - 0.0125) * (1 - C.slip) - C.tx; tok = 0; why = 'pool'; break; }
      const m = q[k] / b[k] / p0;
      if (!tpDone && ts[k] > early && peak < 1 + P.earlyNeed) { why = 'noMove'; exitT = early; break; }
      if (m > peak) peak = m;
      if (P.trailAlways && m <= peak * (1 - P.trailAlways)) { why = 'trail'; exitT = ts[k] + C.sellDelay; break; }
      if (m <= 1 + P.stop) { why = 'stop'; exitT = ts[k] + C.sellDelay; break; }
      if (P.tp && !tpDone && m >= 1 + P.tp) {
        const j = at(lo, hi, ts[k] + C.sellDelay), part = tok0 * P.tpFrac;
        got += sell(j, part, C); tok -= part; tpDone = true;
        if (tok <= tok0 * 1e-9) { why = 'tp'; tok = 0; break; }
      }
      if (P.trail && tpDone && peak >= 1 + P.trailFrom && m <= peak * (1 - P.trail)) { why = 'trail'; exitT = ts[k] + C.sellDelay; break; }
    }
    if (tok > 0) {
      if (exitT == null) {
        if (P.earlyMin && !tpDone && peak < 1 + P.earlyNeed && early <= end) { why = 'noMove'; exitT = early; } else { why = 'time'; exitT = end; }
      }
      got += sell(at(lo, hi, exitT), tok, C);
    }
    return { ret: Math.min(10, got / C.size - 1), why, peak, p0, e, pool: amm[e] };
  }
  return { at, trade };
}

export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
// mean with a 95% bootstrap range, median, share of winners, and the mean without the best 1% of trades
export function stats(v, seed = 1) {
  const n = v.length;
  if (!n) return { n };
  const s = [...v].sort((x, y) => x - y), mean = v.reduce((x, y) => x + y, 0) / n, k = Math.max(1, Math.round(n * 0.01)), r = rng(seed), B = [];
  for (let i = 0; i < 400; i++) { let z = 0; for (let j = 0; j < n; j++) z += v[(r() * n) | 0]; B.push(z / n); }
  B.sort((x, y) => x - y);
  return { n, mean, med: s[n >> 1], win: v.filter(x => x > 0).length / n, lo: B[10], hi: B[389], trim: s.slice(0, n - k).reduce((x, y) => x + y, 0) / (n - k) };
}
export const pc = (x, d = 0) => (x == null || !Number.isFinite(x) ? 'n/a' : (x >= 0 ? '+' : '') + (100 * x).toFixed(d) + '%');
