// The Scan tab's "STRONG" alert (VTCore.monEval, monPass, monAlertReasons at the default minimum score 6) on every coin.
// Lists are read every 10 s from launch to 4 h of age; one entry per coin, at the first moment the alert would go off.
// Unknown here, as in a list that does not carry them: smart wallets, winner wallets, VolTrak calls, hot themes.
// usage: node monitor.mjs <dir> <solUsd> <script.user.js> <part> <parts> <out.jsonl>
import fs from 'node:fs';
import { load, makeSim, POL, COST } from './lib.mjs';
const [dir, usdS, scriptPath, partS, partsS, out] = process.argv.slice(2), SOLUSD = +usdS, part = +partS, parts = +partsS;
const src = fs.readFileSync(scriptPath, 'utf8');
const VT = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const { M, A } = load(dir), { ts, sol, tok, q, b, buy, wi, dslot, idx, fee, amm } = A, S = makeSim(A);
let DAY0 = Infinity; for (const c of M.coins) if (c.t0 < DAY0) DAY0 = c.t0;
const stream = fs.createWriteStream(out);
const result = (lo, hi, t, END = ts[lo] + 3600) => {
  const r = {}; for (const n of ['runner', 'steady', 'h300', 'h600']) { r[n] = +S.trade(lo, hi, t + COST.buyDelay, POL[n], END).ret.toFixed(4); r[n + 'F'] = +S.trade(lo, hi, t + 3, POL[n], END).ret.toFixed(4); }
  const e = S.at(lo, hi, t + COST.buyDelay), p0 = q[e] / b[e]; let mx = 1, h = p0, hT = 0, crash = 0, race = 0;
  for (let j = e + 1; j < hi && ts[j] <= t + 14400; j++) { const p = q[j] / b[j], m = p / p0; if (m > mx) mx = m; if (p >= h || ts[j] - hT > 60) { h = p; hT = ts[j]; } if (!crash && p <= h * 0.4) crash = ts[j] - t; if (!race) race = m >= 2 ? 1 : m <= 0.5 ? -1 : 0; }
  return { ...r, pool: amm[S.at(lo, hi, t)] ? 1 : 0, mx: +mx.toFixed(2), crash: Math.round(crash), race };
};
for (let c = 0; c < M.coins.length; c++) {
  if (c % parts !== part) continue;
  const C = M.coins[c], lo = M.starts[c], hi = M.starts[c + 1], t0 = C.t0, dev = C.dev, LAST = C.t0 + 3600 - 660, hold = new Map(), snaps = [], hs = [], launch = new Set(), res = {};
  let k = lo, w = lo, w1 = lo, nB = 0, nS = 0, v5 = 0, v1 = 0, holders = 0, fees = 0, lastTx = '', lastK = -1;
  for (let age = 10; age <= 14400; age += 10) {
    const t = t0 + age; if (t > LAST) break;
    for (; k < hi && ts[k] <= t; k++) {
      const x = wi[k], T = tok[k], cur = hold.get(x) || 0, y = buy[k] ? cur + T : Math.max(0, cur - T), usd = sol[k] * SOLUSD, tx = dslot[k] + ':' + idx[k];
      if (cur <= 100 && y > 100) holders++; else if (cur > 100 && y <= 100) holders--;
      hold.set(x, y); if (buy[k]) { nB++; if (dslot[k] === 0 && x !== dev) launch.add(x); } else nS++; v5 += usd; v1 += usd; if (tx !== lastTx) { fees += fee[k]; lastTx = tx; }
    }
    if (k === lo) continue;
    while (w < k && ts[w] < t - 300) { if (buy[w]) nB--; else nS--; v5 -= sol[w++] * SOLUSD; }
    while (w1 < k && ts[w1] < t - 3600) v1 -= sol[w1++] * SOLUSD;
    if (ts[k - 1] < t - 900) { if (k >= hi) break; continue; }
    const now = t * 1000, mc = (q[k - 1] / b[k - 1]) * 1e9 * SOLUSD; snaps.push({ t: now, mc }); if (snaps.length > 40) snaps.shift();
    if (age % 30 === 0) { hs.push({ t: now, h: holders }); if (hs.length > 40) hs.shift(); }
    if (k === lastK || mc < 5500) continue; lastK = k;
    const x = { pad: 'pump', mc, snaps, buys5m: nB, sells5m: nS, vol5m: Math.max(0, v5), vol1h: Math.max(0, v1), holders, migrated: !!amm[k - 1], fees: M.hasFee === false ? null : fees, smart: null, rug: null, liq: null, dexAt: null, progress: null };
    // cheap test first: without the holder numbers the score can only be higher than with them
    let ev = VT.monEval({ ...x, top10: null, bundler: 0, dev: null }, now); if (ev.score < 4) continue;
    const top = [...hold.values()].filter(v => v > 100).sort((a, z) => z - a).slice(0, 10).reduce((a, z) => a + z, 0) / 1e7; let bun = 0; for (const l of launch) bun += hold.get(l) || 0;
    Object.assign(x, { top10: top, bundler: bun / 1e7, dev: (hold.get(dev) || 0) / 1e7 }); if (!VT.monPass(x)) continue;
    ev = x.ev = VT.monEval(x, now);
    const sp = VT.holderSpeed(hs, now), prog = VT.curveProgress(x, SOLUSD), sig = { holders: sp && sp.perMin >= 10 && sp.pctPerMin >= 3 ? Math.round(sp.perMin) : 0, leg: !!VT.secondLeg(snaps, now)?.ok, grad: !x.migrated && prog >= 70 && prog <= 95 && ev.buyShare >= 55 && !(ev.velPct < 0) ? Math.round(prog) : 0, theme: null, winners: 0, called: false };
    if (!res.pass) res.pass = { s: age, mc: Math.round(mc), ...result(lo, hi, t) };
    const al = (VT.monSignals || VT.monAlertReasons)(x, sig, 6);   // monSignals since 5.4.1, the same gate
    if (al.paper ?? al.strong) { res.strong = { s: age, mc: Math.round(mc), score: ev.score, why: al.reasons.map(z => z.replace(/ .*/, '')).join('+'), gain: Math.round(ev.gain ?? 0), hold: holders, ...result(lo, hi, t) }; break; }
  }
  if (res.pass || res.strong) stream.write(JSON.stringify({ c, t0, ...res }) + '\n');
}
stream.end();
