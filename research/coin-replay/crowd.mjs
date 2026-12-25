// Who is buying (5.4): plays a browser that opens every call of a period, in time order, and learns the wallets by itself.
// Starts with an empty memory. Uses the script's own crowdBuyers and crowdLook. Run it before replay.mjs, which picks the
// readings up from <dir>/crowd.json. step 1 = every call is opened, 24 = every 24th (a slow day: about 40 pages in 24 hours).
// usage: node crowd.mjs <dir> <solUsd> <script.user.js> [step] [offset]
import fs from 'node:fs';
import { buildCalls } from './features.mjs';
const [dir, usdS, scriptPath, stepS = '1', offS = '0'] = process.argv.slice(2), step = +stepS;
const src = fs.readFileSync(scriptPath, 'utf8');
const VT = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const { calls, M, A } = buildCalls(dir, +usdS), { ts, sol, tok, buy, wi } = A, out = {};
let mem = null, n = 0, strangers = 0, read = 0;
for (const C of calls.sort((a, b) => a.t - b.t).filter((_, i) => i % step === +offS)) {
  const lo = M.starts[C.c], tr = [];
  for (let j = C.k; j >= lo && ts[j] > C.t - 330 && tr.length < 2500; j--) tr.push({ at: ts[j] * 1000, side: buy[j] ? 'buy' : 'sell', wallet: 'w' + wi[j] });
  const r = VT.crowdLook(mem, C.mint, VT.crowdBuyers(tr, C.t * 1000), C.t * 1000); mem = r.mem; n++;
  if (r.read) { out[C.c] = r.read; read++; if (r.read.strangers) strangers++; }
}
fs.writeFileSync(dir + (step === 1 ? '/crowd.json' : `/crowd-${step}-${offS}.json`), JSON.stringify(out));
console.log(dir, 'pages', n, 'readings', read, 'mostly strangers', strangers, 'memory', JSON.stringify(mem).length, 'bytes, known wallets', mem.known.length / VT.CROWD.key);
