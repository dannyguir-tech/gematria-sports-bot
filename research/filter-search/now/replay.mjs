// Feeds real trades through the script's own functions (VTCore from the userscript) from the call onward and records
// every verdict it would have shown, plus what a buy at that moment would have returned.
// usage: node replay.mjs <dir> <solUsd> <script.user.js> <part> <parts> <out.jsonl>
import fs from 'node:fs';
import { buildCalls, featuresAt } from './features.mjs';
import { POL, COST } from './lib.mjs';

const [dir, usdS, scriptPath, partS, partsS, out] = process.argv.slice(2), SOLUSD = +usdS, part = +partS, parts = +partsS;
const src = fs.readFileSync(scriptPath, 'utf8');
const VT = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const { calls, M, A, S } = buildCalls(dir, SOLUSD);
const { ts, sol, tok, q, b, buy, wi, dslot, idx, fee, amm } = A;

const TICKS = [0, 60, 300], T_ = [];
for (let s = 0; s <= 300; s += 30) T_.push(s);



// 5.4: who is buying, read once when the page opens at the call (crowd.mjs). Older scripts have no such check.
const crowd = VT.crowdLook && fs.existsSync(dir + '/crowd.json') ? JSON.parse(fs.readFileSync(dir + '/crowd.json', 'utf8')) : {};

const mine = calls.filter((_, i) => i % parts === part), stream = fs.createWriteStream(out);
for (const C of mine) {
  const lo = M.starts[C.c], hi = M.starts[C.c + 1], coin = M.coins[C.c], t0 = coin.t0, dev = coin.dev, END = coin.t0 + 3600, callP = q[C.k] / b[C.k];
  // running state from launch, advanced tick by tick
  const bal = new Map(), cost = new Map(), bought = new Map(), first70 = [], first70set = new Set(), launchW = new Set(), sniperW = new Set(), openAt = new Map();
  let k = lo, devSold = 0, devLastSell = null, devMoves = [], fees = 0, lastTx = '', feeN = 0;
  const holdersAt = [];                                 // [sec, holders]
  let holders = 0;
  const step = upTo => {
    for (; k < hi && ts[k] <= upTo; k++) {
      const w = wi[k], x = bal.get(w) || 0, T = tok[k], y = buy[k] ? x + T : Math.max(0, x - T);
      if (x <= 100 && y > 100) holders++; else if (x > 100 && y <= 100) holders--;
      bal.set(w, y);
      const tx = dslot[k] + ':' + idx[k];
      if (tx !== lastTx) { fees += fee[k]; feeN++; lastTx = tx; }
      if (buy[k]) {
        const c0 = cost.get(w) || 0, px = (sol[k] * SOLUSD) / T;
        cost.set(w, x + T > 0 ? (c0 * x + px * T) / (x + T) : px);
        bought.set(w, (bought.get(w) || 0) + T);
        if (!openAt.has(w)) openAt.set(w, ts[k]);
        if (w !== dev && first70.length < 70 && !first70set.has(w)) { first70.push(w); first70set.add(w); }
        if (w !== dev && dslot[k] === 0) launchW.add(w);
        else if (w !== dev && dslot[k] <= 5) sniperW.add(w);
      } else if (w === dev) { devSold += T; devLastSell = ts[k]; }
      if (w === dev) devMoves.push({ at: ts[k], side: buy[k] ? 'buy' : 'sell', pct: T / 1e7 });
      const last = holdersAt[holdersAt.length - 1];
      if (!last || ts[k] - last[0] >= 5) holdersAt.push([ts[k], holders]);
    }
  };
  const rows = [], mcHist = [];
  let hiSeen = 0;
  for (const s of TICKS) {
    const t = C.t + s;
    if (t > END - 660) break;
    step(t);
    const e = S.at(lo, hi, t);
    if (ts[e] < t - 900 && s > 900) break;              // no trades for 15 minutes: the coin is dead
    const now = t * 1000, price = (q[e] / b[e]) * SOLUSD, mc = price * 1e9;
    // trades the page would hold: the last 5+ minutes
    const from = S.at(lo, hi, Math.max(t - 330, C.t - 330)) + 1, tr = [];
    for (let j = Math.max(lo, Math.max(from, e - 2500)); j <= e; j++) tr.push({ at: ts[j] * 1000, side: buy[j] ? 'buy' : 'sell', usd: sol[j] * SOLUSD, sol: sol[j], quote: sol[j], quoteMint: 'So11111111111111111111111111111111111111112', amount: tok[j], price: (sol[j] / tok[j]) * SOLUSD, wallet: 'w' + wi[j], hash: dslot[j] + ':' + idx[j], ex: amm[j] ? 'pump_amm' : 'pump', feeSol: fee[j], tags: null });
    for (const z of tr) z.price = z.price > 0 && Number.isFinite(z.price) ? z.price : price;
    if (tr.length) tr[tr.length - 1].price = price;
    const vb = VT.botFlow(tr, now - 300000, now, VT.VB, null);
    const L = VT.liveView(tr, null, now, now, Math.min(tr.length ? tr[0].at : now, (t - 330) * 1000), vb, 1e9);
    const call = { callMc: callP * SOLUSD * 1e9, holders: C.holders, messageAt: C.t * 1000 };
    const a = VT.assess(call, null, now, null, null, L);
    const H = [...bal.entries()].filter(z => z[1] > 100).sort((x, y) => y[1] - x[1]);
    const tagOf = w => (w === dev ? ['creator'] : launchW.has(w) ? ['bundler'] : sniperW.has(w) ? ['sniper'] : []);
    const list = H.slice(0, 100).map(([w, v]) => ({ address: 'w' + w, amount_percentage: v / 1e9, avg_cost: cost.get(w) || 0, open_timestamp: openAt.get(w) || 0, maker_token_tags: tagOf(w), tags: [], history_bought_amount: bought.get(w) || 0, history_sold_amount: 0, total_trade: 2 }));
    const st = VT.stealthScan(list, price, 1e9, t0 * 1000);
    let bag = 0, bundler = 0, sniper = 0;
    for (const [w, v] of H) { if (w === dev) bag += v; else if (launchW.has(w)) { bag += v; bundler += v; } else if (sniperW.has(w)) { bag += v; sniper += v; } }
    let all = 0, up = 0;
    for (const h of list) if (h.avg_cost > 0) { all += h.amount_percentage; if (price / h.avg_cost >= 2) up += h.amount_percentage; }
    let fb = 0, fh = 0;
    for (const w of first70) { fb += bought.get(w) || 0; fh += Math.min(bal.get(w) || 0, bought.get(w) || 0); }
    const exits = [];
    for (let j = e; j >= lo && ts[j] >= t - 130; j--) { const w = wi[j], role = w === dev ? 'dev' : launchW.has(w) ? 'bundler' : sniperW.has(w) ? 'sniper' : null; if (role) exits.push({ at: ts[j] * 1000, side: buy[j] ? 'buy' : 'sell', w: 'w' + w, pct: tok[j] / 1e7, role }); }
    const ex = VT.exitStats(exits, now);
    let old5 = null; for (const z of holdersAt) if (z[0] <= t - 270) old5 = z[1]; else break;
    let v1h = 0, v5 = 0; for (let j = e; j >= lo && ts[j] > t - 3600; j--) { v1h += sol[j]; if (ts[j] > t - 300) v5 += sol[j]; }
    const size = 0.5, f1 = amm[e] ? 0.012 : 0.0125, inS = size * (1 - f1), got = (b[e] * inS) / (q[e] + inS), back = ((q[e] + inS) * got) / (b[e] - got + got) * (1 - f1), rt = 100 * (1 - back / size);
    const move = 100 * ((q[e] / b[e]) / callP - 1), devPct = (bal.get(dev) || 0) / 1e7;
    const x = {
      exit: ex, devSellingNow: devLastSell != null && t - devLastSell < 600, insiderHold: bag / 1e7, devPct, devTeamPct: null, devSidePct: 0, ratPct: null, entrapPct: null, devSold: devSold > 0,
      launches: null, sameDev: false, funderSeen: 0, top10: H.slice(0, 10).reduce((z, h) => z + h[1], 0) / 1e7, bundlerPct: bundler / 1e7, launchBundlerPct: bundler / 1e7, sniperPct: sniper / 1e7, cluster: { n: 0 }, launchBuyers: launchW.size,
      platformRate: null, freshRate: null, smart: null, holderGrowth: old5 > 0 ? 100 * (holders / old5 - 1) : null, holderSpanSec: old5 > 0 ? 300 : null, ageMin: (t - t0) / 60, mc, migrated: !!amm[e], liquidity: amm[e] ? 2 * q[e] * SOLUSD : null,
      volMc: (v1h * SOLUSD) / mc, vol5mUsd: v5 * SOLUSD, feesSol: M.hasFee === false ? null : fees, feesComplete: M.hasFee !== false, avgTxFeeSol: M.hasFee === false ? null : feeN ? fees / feeN : null, dexPaid: null, dexBoosts: null,
      botShare: vb.botShare, botTrades: vb.botTradeShare, orgShare: vb.orgShare, realBuyers: vb.buyers, trades5m: vb.n, m1Change: a.m1Change, m5Change: a.m5Change, top10Approx: false,
      retention: fb > 0 ? (100 * fh) / fb : null, profitShare: all > 0 ? (100 * up) / all : null, moveSinceCall: move, exitCost: rt, allIn: rt, conf: { stale: [], unverified: [], conflict: [] }, orgN: vb.orgN, devSoldAgoMin: devLastSell != null ? (t - devLastSell) / 60 : null,
    };
    x.curvePct = amm[e] ? 100 : Math.min(99, Math.max(1, Math.round((100 * mc) / (418 * SOLUSD)))); x.holders = holders; { const d = devMoves.filter(m => t - m.at < 600); x.teamSoldPct = VT.soldFromPeak ? VT.soldFromPeak(d) : d.reduce((z, m) => z + (m.side === 'sell' ? m.pct : 0), 0); } x.callHint = null;
    { const r = crowd[C.c] || null, fresh = r && now - r.at <= VT.CROWD.validMs; x.crowd = fresh ? r : null; x.crowdOld = fresh ? null : r; }
    const base = VT.scoreCoin(x), traps = VT.tapeTraps(tr.slice(-300), now, 65, null);
    const sc = VT.adjustScore(base, x, { stealth: st, traps, rugRatio: null, devExitRecent: devLastSell != null && t - devLastSell < 600, m1Change: a.m1Change, m5Change: a.m5Change, mintBad: null, noSellRoute: false });
    mcHist.push({ t: now, v: mc }); hiSeen = Math.max(hiSeen, L?.highPrice || 0, price);
    const leg = mcHist.length >= 6 ? VT.secondLeg(mcHist.map(z => ({ t: z.t, mc: z.v })), now) : null;
    const curvePct = amm[e] ? 100 : Math.min(99, Math.max(1, Math.round((100 * mc) / (418 * SOLUSD))));
    const vin = {
      badPad: null, grade: sc.known ? sc.grade : null, risk: sc.risk, demand: sc.demand, entry: sc.entry, confidence: sc.confidence?.level, share: a.share, weakShare: false, orgShare: x.orgShare, orgN: x.orgN, buyWallets: L?.organic?.m1?.buyWallets || L?.flow?.m1?.buyWallets || null, realBuyers: x.realBuyers,
      m1Change: a.m1Change, m5Change: a.m5Change, drawdownPct: hiSeen > price ? 100 * (1 - price / hiSeen) : null, secondLeg: !!leg?.ok, caution: a.state === 'CAUTION' ? a.risks[0] || true : false, move, coordinated: !!ex.coordinated, absorbedExit: !!sc.absorbedExit, devSellingNow: x.devSellingNow, userOpen: false, userPnl: null,
      mintBad: null, noSellRoute: false, ratPct: null, entrapPct: null, feesSol: x.feesSol, lowFeeWash: !!sc.lowFeeWash, bundlerPct: sc.effBundler, smart: st?.smart, top1: traps?.top1, clone: traps?.clone, splitSpoof: traps?.splitSpoof, zeroSell: !!traps?.zeroSell, buys: traps?.buys, sells: traps?.sells, rugRatio: null, curvePct, migrated: !!amm[e], floor: st?.floor, holding: !!sc.holding, total: sc.total,
    };
    // in-and-out share: sells by a wallet within 60 s of its own buy, as a share of 5-minute volume
    let flip = 0, all5 = 0; { const lb = new Map(); for (const z of tr) { if (z.at < now - 300000) { if (z.side === 'buy') lb.set(z.wallet, z.at); continue; } all5 += z.usd; if (z.side === 'buy') lb.set(z.wallet, z.at); else if (lb.has(z.wallet) && z.at - lb.get(z.wallet) <= 60000) flip += z.usd; } }
    const devSoldNow = VT.soldFromPeak ? x.teamSoldPct >= 0.1 : x.devSellingNow;     // what the panel calls "the dev side sold"
    const live = { badPad: null, selling: !!(devSoldNow || ex.coordinated), insiderPct: ex.pct, devSold: devSoldNow, move, vol5mUsd: x.vol5mUsd, mc, userOpen: false, userPnl: null };
    const v = VT.verdict({ ...sc, ...live }), y = { ...x, devPct: null, devTeamPct: null, devSidePct: 0 }, s2 = VT.adjustScore(VT.scoreCoin(y), y, {}), v2 = VT.verdict({ ...s2, ...live }), r = {};
    for (const n of ['runner', 'steady', 'tp50', 'h300', 'h600']) { r[n] = +S.trade(lo, hi, t + COST.buyDelay, POL[n], END).ret.toFixed(4); r[n + 'F'] = +S.trade(lo, hi, t + 3, POL[n], END).ret.toFixed(4); }
    // best multiple from here (after the fill), and whether it more than halved within 60 s at any time in the next 4 h
    const e2 = S.at(lo, hi, t + COST.buyDelay), p0 = q[e2] / b[e2]; let mx = 1;
    let crash = 0, h = p0, hT = 0; const e10 = S.at(lo, hi, t + 610), hold10 = (q[e10] / b[e10]) / p0 - 1;
    // race: +100% or -50% first (4 h); rugFirst = a one-minute crash of 60%+ before it doubled; m3/m10/m30/h1/h4 = price multiple then
    let race = 0, rugFirst = 0, dbl = 0;
    for (let j = e2 + 1; j < hi; j++) { const p = q[j] / b[j], m = p / p0; if (m > mx) mx = m; if (p >= h || ts[j] - hT > 60) { h = p; hT = ts[j]; } if (!crash && ts[j] <= t + 14400 && p <= h * 0.4) { crash = ts[j] - t; if (!dbl) rugFirst = 1; } if (ts[j] <= t + 14400) { if (!race) race = m >= 2 ? 1 : m <= 0.5 ? -1 : 0; if (m >= 2) dbl = 1; } }
    const mult = d => { if (t + d > END) return null; const z = S.at(lo, hi, t + d); return +((q[z] / b[z]) / p0).toFixed(3); }, z4 = S.at(lo, hi, t + 14400), alive4 = t + 14400 > END ? null : ts[z4] >= t + 14400 - 900 ? 1 : 0;
    rows.push({ pool: amm[e] ? 1 : 0, odds: sc.odds?.pct ?? null, kb: x.crowd?.share ?? null, ku: x.crowd?.usual ?? null, strangers: x.crowd?.strangers ?? null, m2: v2.mode, k2: v2.kind, facts: v.facts.join(" | "), s, race, rugFirst, dbl, x1: mult(60), x3: mult(180), x30: mult(1800), h1: mult(3600), h4: mult(14400), alive4, move: +move.toFixed(1), mc: Math.round(mc), mode: v.mode, kind: v.kind || null, title: v.title, why: v.why, state: a.state, grade: sc.grade, risk: sc.risk, demand: sc.demand, entry: sc.entry, hard: sc.hard, because: sc.because,
      share: a.share, m1: a.m1Change, m5: a.m5Change, bag: +x.insiderHold.toFixed(1), dev: +devPct.toFixed(2), sold: +x.teamSoldPct.toFixed(2), top10: +x.top10.toFixed(1), ret70: x.retention, floor: st?.floor?.mult ?? null, over: x.profitShare, buyers: vb.buyers, dd: vin.drawdownPct, top1: traps?.top1?.share ?? null, clone: !!traps?.clone, holders, curvePct, mx: +mx.toFixed(2), crash: Math.round(crash), hold10: +hold10.toFixed(3), org: x.orgShare, orgN: x.orgN, bot: x.botShare, botT: x.botTrades, flip: all5 > 0 ? +(flip / all5).toFixed(3) : null, launchN: x.launchBuyers, bund: x.bundlerPct, snip: x.sniperPct, total: sc.total, stealth: sc.stealthPct, volMc: +x.volMc.toFixed(2), v5: Math.round(x.vol5mUsd), age: +x.ageMin.toFixed(1), mig: x.migrated, growth: x.holderGrowth, coord: !!ex.coordinated, absorbed: !!sc.absorbedExit, exPct: ex.pct, exW: ex.wallets, devSelling: x.devSellingNow, devSoldAgo: x.devSoldAgoMin, bw: vin.buyWallets, leg: vin.secondLeg, zero: vin.zeroSell, split: !!vin.splitSpoof, wash: vin.lowFeeWash, fees: x.feesSol, hold: !!sc.holding, caution: vin.caution, ...r,
      checks: Object.fromEntries(sc.checks.map(z => [z.key, z.status === 'na' ? null : z.pts])) });
  }
  stream.write(JSON.stringify({ c: C.c, sym: C.sym, mint: C.mint, mc: C.mc, age: C.age, mxCall: C.mx, mxMin: C.mxMin, rug: C.rug, nth: C.nth, rows }) + '\n');
}
stream.end();
