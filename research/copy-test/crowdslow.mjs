// How well does the self-learned reading work for somebody who opens few pages? Every step-th call is opened, all offsets.
import fs from 'node:fs';
import path from 'node:path';
const { buildCalls } = await import(path.resolve(process.env.REPLAY || '../coin-replay', 'features.mjs'));
const [dir, usdS, scriptPath, out] = process.argv.slice(2), src = fs.readFileSync(scriptPath, 'utf8');
const VT = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const { calls, M, A } = buildCalls(dir, +usdS), { ts, buy, wi } = A, w = fs.createWriteStream(out);
calls.sort((a, b) => a.t - b.t);
const B = calls.map(C => { const lo = M.starts[C.c], tr = []; for (let j = C.k; j >= lo && ts[j] > C.t - 330 && tr.length < 2500; j--) tr.push({ at: ts[j] * 1000, side: buy[j] ? 'buy' : 'sell', wallet: 'w' + wi[j] }); return VT.crowdBuyers(tr, C.t * 1000); });
for (const step of [1, 3, 8, 16, 24, 40]) for (let off = 0; off < step; off++) {
  let mem = null, page = 0;
  for (let i = off; i < calls.length; i += step) { const C = calls[i], r = VT.crowdLook(mem, C.mint, B[i], C.t * 1000); mem = r.mem; if (r.read) { w.write(JSON.stringify({ step, off, page, c: C.c, share: r.read.share, usual: r.read.usual, n: r.read.n, s: r.read.strangers }) + '\n'); page++; } }
}
w.end();
