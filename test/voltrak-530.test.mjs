// 5.3: the checks and the verdict, rebuilt on a test with 4,288 pump.fun coins (docs/voltrak-roadmap.md, section 19).
// Red needs a team that holds half of the coin, a trap, or a coin that cannot be sold. Crash odds come from six numbers.
// Everything else is information: it must never change the verdict again, and nothing may warn against a coin for having run.
import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const calm = {wallets: 0, pct: 0, coordinated: false, roles: []};
// a plain active coin on the curve: 12 min old, dev side 2%, top 10 20%
const coin = o => ({exit: calm, devSellingNow: false, insiderHold: 12, devPct: 2, devSold: false, launches: 2, sameDev: false, funderSeen: 0, top10: 20, bundlerPct: 8, sniperPct: 3, cluster: {n: 0}, launchBuyers: 1, platformRate: 40, freshRate: 10, smart: 0,
  holderGrowth: 2, volMc: 2, botShare: 5, botTrades: 10, orgShare: 60, orgN: 40, retention: 25, profitShare: 10, moveSinceCall: 5, exitCost: 4, conf: {}, ageMin: 12, mc: 30000, migrated: false, curvePct: 50, holders: 320, vol5mUsd: 20000, realBuyers: 45, ...o});
const judge = (o = {}, live = {}, ctx = {}) => { const x = coin(o), s = V.adjustScore(V.scoreCoin(x), x, ctx); return {s, v: V.verdict({...s, mc: x.mc, vol5mUsd: x.vol5mUsd, ratPct: x.ratPct, entrapPct: x.entrapPct, move: x.moveSinceCall, selling: x.exit.coordinated || x.devSellingNow, insiderPct: x.exit.pct, devSold: x.devSellingNow, ...live})}; };
const words = v => [v.title, v.short, ...v.why, ...v.facts].join(' | ');

test('dev side: the dev wallet and its side wallets add up, GMGN’s dev team is a floor, nothing known is unknown', () => {
  assert.equal(V.teamShare({}), null);
  assert.equal(V.teamShare({devSidePct: 0}), null, 'no side wallets found is not a dev share of 0');
  assert.equal(V.teamShare({devPct: 0}), 0);
  assert.equal(V.teamShare({devPct: 30, devSidePct: 25}), 55);
  assert.equal(V.teamShare({devPct: 3, devTeamPct: 61}), 61);
  assert.equal(V.teamShare({devPct: 90, devSidePct: 30}), 100);
});

test('market cap per holder: a stand-in for the dev side, only for a young coin worth $100K or more', () => {
  assert.ok(Math.abs(V.teamHint(430000, 102, 5) - 4215.7) < 0.1);
  assert.equal(V.teamHint(150000, 100, null), 1500, 'at the limit, age unknown');
  assert.equal(V.teamHint(149000, 100, 5), null);
  assert.equal(V.teamHint(99000, 20, 5), null, 'a small coin with few holders is normal');
  assert.equal(V.teamHint(5e6, 1000, 60 * 24), null, 'the test had no such coin older than 4 hours');
  for (const [mc, h] of [[null, 100], [400000, null], [400000, 0], [undefined, undefined]]) assert.equal(V.teamHint(mc, h, 5), null);
});

test('crash odds: the fitted weights, an average for what is unknown, and no odds without stage, age and top 10', () => {
  const odds = o => V.crashOdds(coin(o)), sig = z => Math.round(100 / (1 + Math.exp(-z)));
  assert.equal(odds({}).pct, sig(-1.32 + 0.69), 'curve at 50%, nothing else raises it');
  assert.equal(odds({migrated: true}).pct, sig(-1.32 + 1.62));
  assert.equal(odds({migrated: true, ageMin: 2, top10: 12, retention: 82, realBuyers: 120}).pct, sig(-1.32 + 1.62 + 1.17 + 1.5 + 1.55 + 0.5));
  assert.equal(odds({curvePct: 20, ageMin: 100, volMc: 7}).pct, sig(-1.32 - 1.75 - 0.97));
  assert.equal(odds({retention: null, realBuyers: null, volMc: null}).pct, sig(-1.32 + 0.69 + 0.39 + 0.18 - 0.08), 'unknown: the average coin, neither good nor bad');
  for (const miss of [{migrated: null, curvePct: null}, {ageMin: null}, {top10: null}]) assert.equal(odds(miss), null, JSON.stringify(miss));
  assert.equal(odds({migrated: true, ageMin: 2, top10: 12, retention: 82}).high, true); assert.equal(odds({curvePct: 20, ageMin: 100}).low, true);
  assert.equal(odds({}).high || odds({}).low, false);
  const o = odds({migrated: true, ageMin: 2, top10: 12, retention: 82, realBuyers: 120, volMc: 8});
  assert.deepEqual(o.up, ['already graduated', 'first buyers still hold 82%', 'top 10 hold only 12%', 'only 2 min old', '120 net buyers in 5 min'], 'biggest first');
  assert.deepEqual(o.down, ['traded 8× its value in an hour']);
  assert.equal(odds({ageMin: 0.4}).up[0], 'under 1 min old');
  // younger, broader and fuller curves are never calmer
  const seq = (key, vals) => vals.map(v => odds({[key]: v}).pct);
  const up = a => a.every((v, i) => !i || v >= a[i - 1]);
  assert.ok(up(seq('ageMin', [200, 60, 30, 12, 5, 1]))); assert.ok(up(seq('top10', [40, 17, 10]))); assert.ok(up(seq('retention', [5, 35, 55, 90]))); assert.ok(up(seq('curvePct', [10, 45, 70])));
});

test('red: a team with half of the coin, also when its share is spread, unknown or half sold; not once it is out', () => {
  for (const [why, o] of [['dev 50%', {devPct: 50}], ['dev 30% + side wallets 30%', {devPct: 30, devSidePct: 30}], ['GMGN dev team 72%', {devTeamPct: 72}], ['20% left of 55%, sold in 10 min', {devPct: 20, teamSoldPct: 35}],
    ['share unknown, $4.2K per holder', {devPct: null, mc: 430000, holders: 102, migrated: true}], ['share unknown, the alert said so', {devPct: null, holders: null, callHint: 4200}]]) {
    const {s, v} = judge(o);
    assert.equal(v.mode, 'avoid', why); assert.equal(v.kind, 'team', why); assert.equal(s.grade, 'AVOID', why); assert.equal(s.hard.length, 1, why); assert.match(v.title, /^STAY AWAY — .*one team/, why);
  }
  for (const [why, o] of [['49.9%', {devPct: 49.9}], ['sold out: 0.2% left of 80%', {devPct: 0.2, teamSoldPct: 80}], ['sold 60%, what is left is unknown (in the test: no worse than any coin)', {devPct: null, teamSoldPct: 60}], ['$4.2K per holder but the dev side is known to be small', {devPct: 3, mc: 430000, holders: 102}],
    ['the alert looked like it, the current holders do not', {devPct: null, callHint: 4200, mc: 430000, holders: 2900}]]) assert.notEqual(judge(o).v.mode, 'avoid', why);
  // selling makes it an alarm, but only while the team controls the coin
  const ex = {wallets: 3, pct: 3.2, coordinated: true, roles: ['bundler']};
  assert.equal(judge({devPct: 60, exit: ex}).v.mode, 'dump'); assert.equal(judge({devPct: 60, devSellingNow: true}).v.mode, 'dump');
  assert.match(judge({devPct: 60, devSellingNow: true}).v.title, /TEAM IS SELLING/);
  assert.equal(judge({devPct: 6, exit: ex, devSellingNow: true}).v.mode, 'clear');
  assert.match(judge({devPct: 6, exit: ex, devSellingNow: true, teamSoldPct: 4}).v.facts.join(), /Dev side sold 4\.0% in the last 10 min, insiders sold 3\.2% in 2 min\. No worse in the test while the dev side holds only 6\.0%/);
});

test('red: certain traps: mint settings, no way to sell, selling costs almost half', () => {
  for (const [ctx, o, re] of [[{mintBad: ['freeze authority']}, {}, /freeze authority/], [{noSellRoute: true}, {}, /honeypot/], [{}, {exitCost: 45}, /cost 45%/]]) {
    const {s, v} = judge(o, {}, ctx); assert.equal(v.mode, 'avoid'); assert.equal(v.kind, 'trap'); assert.equal(s.grade, 'AVOID'); assert.match(v.why.join(), re);
  }
});

test('what the test found useless changes nothing: same verdict, same odds, same grade', () => {
  const plain = judge(), key = z => [z.v.mode, z.v.kind, z.v.title, z.s.grade, z.s.odds.pct, z.s.hard.length].join('|');
  assert.equal(plain.v.mode, 'clear'); assert.equal(plain.s.grade, 'CLEAN');
  const old = {'dev sold': {devSold: true, devSellingNow: true}, 'insiders leaving together': {exit: {wallets: 6, pct: 9, coordinated: true, roles: ['bundler', 'insider'], devOrRat: true}}, 'insider bag 45%': {insiderHold: 45, bundlerPct: 45},
    'top 10 at 46%': {top10: 46}, 'dev holds 18%': {devPct: 18}, 'same dev as an earlier call': {sameDev: true}, 'funder seen': {funderSeen: 4}, '60 launches': {launches: 60}, 'wallet cluster': {cluster: {n: 9, pct: 22}}, '12 launch-block buyers': {launchBuyers: 12},
    'fresh wallets 70%': {freshRate: 70}, 'holders falling': {holderGrowth: -20}, 'bots 80%': {botTrades: 80, botShare: 70}, 'organic buys 30%': {orgShare: 30}, 'holders in profit 80%': {profitShare: 80}, 'almost no fees': {feesSol: 0.05, feesComplete: true}, '50 SOL of fees': {feesSol: 50, dexPaid: true, dexBoosts: 40}};
  for (const [why, o] of Object.entries(old)) assert.equal(key(judge(o)), key(plain), why);
  const stealth = {stealthPct: 18, smart: {holding: 0, dumping: 5}};
  for (const [why, ctx] of Object.entries({'dev’s coins 90% rugged': {rugRatio: 0.9}, 'same-size buys': {traps: {clone: {count: 9}, zeroSell: false}}, 'no sells': {traps: {zeroSell: true, buys: 30, sells: 1}}, 'smart money selling, stealth bundle': {stealth}})) assert.equal(key(judge({}, {}, ctx)), key(plain), why);
  // they stay visible, with 0 points, under "no effect in the test"
  const s = judge({feesSol: 0.05, insiderHold: 45, dexPaid: true}, {}, {rugRatio: 0.9, stealth}).s, cat = k => s.checks.find(c => c.key === k);
  for (const k of ['fees', 'insiders', 'launches', 'smart']) { assert.equal(cat(k).cat, 'info', k); assert.equal(cat(k).pts, 0, k); assert.equal(cat(k).status, 'info', k); }
  assert.match(cat('launches').value, /90% rugged/); assert.match(cat('insiders').value, /45% \+ 18% untagged/); assert.equal(s.total, 63);
});

test('a coin is never warned against for having run, and never sold as a winner', () => {
  for (const move of [-80, -30, 0, 25, 45, 120, 420, 900, 4900, 9900, 60000]) for (const o of [{}, {migrated: true, ageMin: 2, top10: 12, retention: 80}, {curvePct: 10, ageMin: 100}, {vol5mUsd: 300}, {exitCost: 15}, {devPct: null}, {devPct: 70}]) {
    const {v} = judge({...o, moveSinceCall: move}), t = words(v), same = judge({...o, moveSinceCall: 0}).v;
    assert.equal(v.title, same.title, 'the move since the call never changes the verdict: ' + move); assert.deepEqual(v.why, same.why);
    assert.doesNotMatch(t, /chas|careful|fomo|too late|extended|overbought/i, t); assert.doesNotMatch(t, /green light|winner|buy now|safe\b|strong/i, t);
  }
  assert.match(judge({moveSinceCall: 420}).v.facts[0], /^Now 5\.2× the call price\. About 4 in 10 coins doubled again from here, at any level up to 50×$/);
  assert.equal(judge({moveSinceCall: 9900}).v.facts[0], 'Now 100× the call price', 'no claim above the 50× the data covers');
  assert.equal(judge({moveSinceCall: 25}).v.facts.length, 0);
  assert.doesNotMatch(src, /do not chase|DO NOT FOMO|Extended \+/i, 'nowhere in the script'); assert.doesNotMatch(V.AI_RULES, /rather than already up/); assert.match(V.AI_RULES, /do not reject a coin for having run/);
});

test('verdict order: scan, team selling, launchpad, red, position, crash odds, quiet, data, cost, clear', () => {
  assert.equal(V.verdict({}).mode, 'scan'); assert.equal(V.verdict({known: 0, hard: []}).mode, 'scan');
  assert.equal(judge({devPct: 70}, {badPad: 'raydium', selling: true}).v.mode, 'dump', 'a dump comes before the launchpad');
  assert.equal(judge({devPct: 70}, {badPad: 'raydium'}).v.mode, 'skip'); assert.equal(judge({}, {badPad: 'raydium'}).v.kind, null);
  const wild = {migrated: true, ageMin: 2, top10: 12, retention: 80};
  const say = (o, live) => { const {v} = judge(o, live); return [v.mode, v.kind, v.title]; };
  assert.deepEqual(say({devPct: 70}, {userOpen: true}), ['avoid', 'team', 'GET OUT — one team controls this coin'], 'red counts when you are in, too');
  assert.deepEqual(say({}, {userOpen: true, userPnl: -12.4}), ['clear', 'hold', 'YOU ARE IN — crash odds 35%']); assert.equal(say({...wild}, {userOpen: true})[0], 'wait', 'in a coin that is likely to crash');
  assert.match(judge({}, {userOpen: true, userPnl: -12.4}).v.why[0], /−12%/);
  assert.deepEqual(say({...wild, exitCost: 15, devPct: null}), ['wait', 'crash', 'HIGH CRASH RISK — 99%']);
  assert.deepEqual(say({...wild, vol5mUsd: 900}), ['wait', 'quiet', 'TOO QUIET — hardly any trading'], 'no odds for a coin nobody trades'); assert.equal(judge({mc: 6000}).v.kind, 'quiet');
  // unknown trading is not "too quiet", and not blue either: the test only covers coins with a known volume
  for (const [o, miss] of [[{vol5mUsd: null}, '5 min volume'], [{mc: null}, 'market cap'], [{vol5mUsd: null, mc: null}, '5 min volume, market cap']]) {
    const {s, v} = judge(o); assert.equal(v.kind, 'data', miss); assert.equal(s.grade, 'PARTIAL', miss); assert.equal(v.why[0], 'Missing: ' + miss); assert.equal(s.confidence.level, 'low', miss);
  }
  assert.deepEqual(judge({vol5mUsd: null, mc: 6000}).s.missing, [], 'already known to be quiet: nothing more to wait for');
  assert.deepEqual(say({devPct: null, exitCost: 15}), ['wait', 'data', 'NOT ENOUGH DATA YET']); assert.match(judge({devPct: null, top10: null}).v.why[0], /Missing: dev side, top 10/);
  assert.match(judge({conf: {conflict: ['GMGN names a different creator']}}).v.why.join(), /different creator/);
  assert.deepEqual(say({exitCost: 15}), ['wait', 'cost', 'EXPENSIVE TO EXIT — −15% round trip']); assert.match(judge({exitCost: 15}).v.why[0], /rise 18%/); assert.equal(judge({exitCost: null, migrated: true, liquidity: 9000}).v.kind, 'cost', 'a thin pool without a quote');
  assert.deepEqual(say({}), ['clear', 'clear', 'NO TRAP SIGNS — crash odds 35%']); assert.deepEqual(say({curvePct: 20, ageMin: 100}), ['clear', 'low', 'LOW CRASH ODDS — 4%']);
  assert.equal(judge({exitCost: null}).v.mode, 'clear', 'no quote yet is not a costly exit');
});

test('who is in already is told the yellow reasons first, and gets a verdict on every launchpad', () => {
  const inIt = (o, live) => { const {v} = judge(o, {userOpen: true, userPnl: 5, ...live}); return [v.mode, v.title.replace(/\d+%/, 'N%'), v.why[0]]; };
  assert.deepEqual(inIt({}), ['clear', 'YOU ARE IN — crash odds N%', 'Open position +5%'], 'nothing wrong: the position comes first');
  assert.deepEqual(inIt({vol5mUsd: 300}), ['wait', 'YOU ARE IN — follow your exit plan', 'Hardly any trading: selling moves the price']);
  assert.deepEqual(inIt({devPct: null, top10: null}), ['wait', 'YOU ARE IN — follow your exit plan', 'Not known: dev side, top 10']);
  assert.deepEqual(inIt({exitCost: 30}), ['wait', 'YOU ARE IN — crash odds N%', 'Expensive to exit: a round trip costs 30%']);
  assert.deepEqual(inIt({exitCost: null, migrated: true, liquidity: 9000})[2], 'Thin pool: selling moves the price');
  assert.deepEqual(inIt({conf: {conflict: ['GMGN names a different creator']}})[2], 'GMGN names a different creator');
  assert.equal(inIt({migrated: true, ageMin: 2, top10: 12, retention: 80})[0], 'wait', 'high crash odds, as before');
  // SKIP is a rule for buying: someone who holds the coin still has to hear that the team is selling
  const pad = {badPad: 'raydium'};
  assert.equal(judge({}, pad).v.title, V.SKIP_TITLE); assert.equal(judge({}, {...pad, userOpen: true}).v.kind, 'hold');
  assert.equal(judge({devPct: 70}, {...pad, userOpen: true}).v.title, 'GET OUT — one team controls this coin'); assert.equal(judge({devPct: 70}, {...pad, userOpen: true, selling: true}).v.mode, 'dump');
});

test('figures from the alert are not used on a coin older than the test covers, and a missing number is not a low number', () => {
  const old = {devPct: null, holders: null, callHint: 4200};
  assert.equal(judge({...old, ageMin: 30}).v.kind, 'team'); assert.equal(judge({...old, ageMin: 60 * 72}).v.mode, 'wait', 'the alert is 3 days old: the coin has other holders now'); assert.equal(judge({...old, ageMin: null}).v.kind, 'team', 'age unknown: the alert was about a young coin');
  assert.deepEqual(judge({vol5mUsd: null, mc: 6000}).v.why, ['Market cap $6.0K'], 'not "Only $0 traded" when the volume is unknown');
  assert.deepEqual(judge({vol5mUsd: 0, mc: null}).v.why, ['Only $0 traded in 5 min']); assert.deepEqual(judge({vol5mUsd: 900, mc: 6000}).v.why.length, 2);
  assert.match(V.AI_RULES, /dev holds half of the supply or more/); assert.match(V.AI_RULES, /If the dev share is unknown, the same goes for a coin under 4 hours old worth \$100K or more with \$1,500 or more/, 'the AI gets the rule with its limits');
});

test('grade and data confidence follow the same rules as the verdict', () => {
  const g = o => judge(o).s.grade;
  assert.deepEqual([g({}), g({devPct: 60}), g({migrated: true, ageMin: 2, top10: 12}), g({exitCost: 12}), g({top10: null}), g({vol5mUsd: 100}), g({mc: 6000}), g({vol5mUsd: 100, top10: null})], ['CLEAN', 'AVOID', 'RISKY', 'RISKY', 'PARTIAL', 'RISKY', 'RISKY', 'RISKY'], 'a coin nobody trades is not CLEAN');
  assert.equal(judge({vol5mUsd: 100}).s.because, null, 'and not because of the exit cost');
  const c = o => judge(o).s.confidence;
  assert.equal(c({}).level, 'high'); assert.equal(c({devPct: null}).level, 'low'); assert.equal(c({retention: null}).level, 'medium'); assert.deepEqual(c({retention: null}).reasons, ['no first buyers data']);
  assert.equal(c({conf: {stale: ['GMGN token stats 70s old']}}).level, 'medium');
  const s = judge({}).s; assert.equal(s.rules, V.RULES_NAME); assert.equal(s.baseGrade, V.scoreCoin(coin({})).grade); assert.equal(s.effBundler, 8, 'the Bot row reads it');
  // without the holder list the insider bag is only known from below
  const u = judge({insiderHold: null, bundlerPct: 34}).s; assert.equal(u.total, null); assert.equal(u.bagFloor, 34);
  const base = V.scoreCoin(coin({insiderHold: 41, top10: 46})), before = JSON.stringify(base); V.adjustScore(base, coin({insiderHold: 41, top10: 46}), {}); assert.equal(JSON.stringify(base), before, 'the frozen 4.3 baseline is not touched');
});

test('the test’s numbers under each verdict', () => {
  for (const [k, t] of Object.entries(V.TESTED)) { assert.ok(t.n > 0 && t.crash > 0 && t.crash <= 100 && t.dbl > 0 && t.x10 > 0 && Number.isFinite(t.ev), k); assert.match(V.testedLine(k), new RegExp('^Test on ' + t.n.toLocaleString('en-US') + ' pump\\.fun coins')); }
  assert.match(V.testedLine('team'), /96% crashed \(half of them within 6 min\), 25% doubled before they halved, 1 in 112 went 10×, 1 trade in 2 lost half or more, average trade −48% after costs\.$/);
  assert.doesNotMatch(V.testedLine('low'), /half of them/); assert.equal(V.testedLine('data'), ''); assert.equal(V.testedLine(null), '');
});

test('chain-only grade and Telegram line: only a dev with half of the coin is a warning', () => {
  const r = {top10: 41, devPct: 12, devSold: true, launchBuyers: 9, launchPct: 14, funder: 'F'}, seen = {dev: 1, fund: 3};
  assert.equal(V.rugGradeAt(r, seen).grade, 'CLEAN'); assert.equal(V.rugGradeAt(r, seen).reasons.length, 6, 'all of it is still listed');
  assert.equal(V.rugGradeAt({...r, devPct: 61}, null).grade, 'AVOID'); assert.equal(V.rugGradeAt({top10: 20}, null).grade, 'PARTIAL');
  assert.equal(V.rugLine(r, seen), 'Dev 12% (sold) · Top 10 41% · Launch 9 wallets / 14% · Funder same dev as an earlier call');
  assert.match(V.rugLine({...r, devPct: 61}, null), /^Dev 61% \(sold\) ⚠ one team holds it/);
});
