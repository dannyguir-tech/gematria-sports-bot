// All browser suites side by side: node run.cjs <script> [folder for logs and screenshots] [jobs at once, 8]
// Each job is its own process, because the made-up GMGN answers are shared inside one. Most of the time is waiting, not work.
const {spawn} = require('child_process'), fs = require('fs'), path = require('path');
const SCRIPT = path.resolve(process.argv[2]), OUT = path.resolve(process.argv[3] || path.join(__dirname, 'shots')), MAX = +process.argv[4] || 8;
const of = (suite, keys) => keys.map(k => [suite, k]);
const JOBS = [['review', 'P'], ['flow'], ['single/mon'], ...of('verdicts', ['1/4', '2/4', '3/4', '4/4', 'messages']), ['ui'], ...of('history', ['1/4', '2/4', '3/4', '4/4']), ...of('chain', ['1/4', '2/4', '3/4', '4/4']), ...of('edge', ['A', 'B', 'C', 'D', 'E', 'F', 'G-0', 'G-3000']), ...of('crowd', ['voice', 'background-strangers', 'background-known', 'record']), ...of('review', ['I-closed', 'I-frozen', 'J', 'M', 'L', 'R', 'H', 'K', 'Q', 'O'])];
fs.mkdirSync(OUT, {recursive: true});
const run = ([suite, only]) => new Promise(done => {
  const name = (only ? suite + '-' + only.replace('/', 'of') : suite.replace('single/', '')), t0 = Date.now(), p = spawn(process.execPath, [path.join(__dirname, suite + '.cjs'), SCRIPT, ...(/ui|verdicts|history/.test(suite) ? [OUT] : [])], {env: {...process.env, ...(only ? {ONLY: only} : {})}});
  let text = ''; p.stdout.on('data', d => { text += d; }); p.stderr.on('data', d => { text += d; });
  p.on('close', code => {
    fs.writeFileSync(path.join(OUT, name + '.log'), text); const m = text.match(/(\d+) ok, (\d+) failed/), r = {suite, name, code, ok: m ? +m[1] : 0, bad: m ? +m[2] : 1};
    console.log(name.padEnd(18) + (m ? m[0] : 'did not finish') + '  ' + Math.round((Date.now() - t0) / 1000) + ' s'); if (code || !m || r.bad) console.log(m ? text.split('\n').filter(l => /FAIL/.test(l)).join('\n') : text.slice(-1500)); done(r);
  });
});
(async () => {
  const left = [...JOBS], res = []; await Promise.all(Array.from({length: MAX}, async () => { while (left.length) res.push(await run(left.shift())); }));
  const sum = s => res.filter(r => !s || r.suite === s).reduce((a, r) => a + r.ok, 0), bad = res.filter(r => r.bad || r.code);
  console.log('\n' + ['flow', 'edge', 'ui', 'review', 'verdicts', 'crowd', 'chain', 'history', 'single/mon'].map(s => s.replace('single/', '') + ' ' + sum(s)).join(', ') + '\n' + sum() + ' ok, ' + bad.reduce((a, r) => a + r.bad, 0) + ' failed' + (bad.length ? ' in ' + bad.map(r => r.name).join(', ') : ''));
  process.exit(bad.length ? 1 : 0);
})();
