// Every verdict of the 5.4 rules on a real panel: one fake coin per verdict, on its own pump.fun tab, with a saved call.
// node verdicts.cjs <script> [outdir]     (DSF=2 for sharp screenshots)
const H = require('./harness.cjs'); const {discordMsg, mint, sleep} = H; const fs = require('fs');
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
const SCRIPT = process.argv[2], OUT = process.argv[3] || __dirname + '/shots'; fs.mkdirSync(OUT, {recursive: true});
const wild = {migrated: true, ageSec: 120, top10: 0.12, hold70: 0.82, price: 9e-5}, team = {migrated: true, devTeam: 0.72, price: 4e-4, holders: 102, ageSec: 300};
// Who is buying: 25 pages with a usual share of 40% known buyers, and either nobody or everybody of this coin's buyers seen before.
const seen = known => ({'vts3.crowd': {v: 1, once: '', known: known ? Array.from({length: 45}, (_, i) => 'W' + String(i).padStart(3, '0') + 'a11e').join('') : '', shares: {pump: Array(25).fill(40)}, coins: []}});
// name, coin, call, extra storage, expected {mode, title, why, facts, tiles, shield, crowd = the row "Known buyers"}
const CASES = [
  ['plain', {}, {}, {}, {mode: 'clear', title: /^🔵 NO TRAP SIGNS — crash odds \d+%$/, rec: /^Not a buy signal: nothing tested picks winners in advance\. Test on [\d,]+/, crowd: /^Known buyers0\.0% of 4\d · learning, 1 of 20 coins$/}],
  ['calm', {price: 1.5e-5, ageSec: 6000, hold70: 0.1}, {callMc: 14000}, {}, {mode: 'clear', title: /^🔵 LOW CRASH ODDS — \d+%$/, tile: ['Crash odds', 'calm'], rec: /^Not a buy signal/}],
  ['up 5x', {price: 1.6e-4, migrated: true, ageSec: 1500, hold70: 0.2}, {callMc: 30000}, {}, {mode: 'clear', title: /^🔵 NO TRAP SIGNS/, facts: /^Now [45]\.\d× the call price\. About 4 in 10 coins doubled again from here, at any level up to 50×$/}],
  ['up 60x', {price: 1.9e-3, migrated: true, ageSec: 1500, hold70: 0.2, holders: 4000}, {callMc: 30000}, {}, {mode: 'clear', facts: /^Now [56]\d× the call price$/}],
  ['crash risk', wild, {callMc: 60000}, {}, {mode: 'wait', title: /^🟡 HIGH CRASH RISK — \d\d%$/, why: /Raises it: already graduated/, tile: ['Crash odds', 'warn'], rec: /^Test on [\d,]+/}],
  ['strangers', {hold70: 0.2}, {}, seen(false), {mode: 'wait', title: /^🟡 DUMP RISK — mostly strangers are buying$/, why: /^None of the last 4\d buyers was seen on 2 or more of your other coins \(usual: 40%\)/, rec: /1 trade in \d lost half or more/, crowd: /^Known buyers0\.0% of 4\d · usual 40%$/}],
  ['strangers, high odds', {}, {}, seen(false), {mode: 'wait', title: /^🟡 DUMP RISK — mostly strangers are buying$/, why: /Crash odds (7[5-9]|8\d)%/, rec: /1 trade in \d lost half or more/}],
  ['known crowd', {}, {}, seen(true), {mode: 'clear', title: /^🔵 NO TRAP SIGNS/, crowd: /^Known buyers100% of 4\d · usual 40%$/}],
  ['one team', team, {callMc: 300000, holders: 90}, {}, {mode: 'avoid', title: /^🔴 STAY AWAY — one team controls this coin$/, why: /holds 72%/, tile: ['Dev side', 'bad'], shield: /STAY AWAY/, rec: /^Test on [\d,]+ .*9\d% crashed/}],
  ['team sells', {...team, devSells: true, usd: 8}, {callMc: 300000, holders: 90}, {}, {mode: 'dump', title: /^🚨 THE TEAM IS SELLING — get out, stay out$/, tile: ['Dev side', 'bad'], shield: /The team is selling/, insiders: 'bad', wait: 45000, alarm: true}],
  ['dev sells, small', {devSells: true}, {}, {}, {mode: 'clear', facts: /Dev side sold .*No worse in the test while the dev side holds only (1\.0|0\.\d+)%/, insiders: 'plain', wait: 30000}],
  ['hint only', {migrated: true, devHold: null, devTeam: null, price: 4.3e-4, holders: 102, ageSec: 300}, {callMc: 300000, holders: 90}, {}, {mode: 'avoid', title: /^🔴 STAY AWAY — looks controlled by one team$/, tile: ['Dev side', 'bad'], shield: /STAY AWAY/}],
  ['quiet', {usd: 0.005, vol5m: 300, vol1h: 9000}, {}, {}, {mode: 'wait', title: /^🟡 TOO QUIET — hardly any trading$/, why: /traded in 5 min/, rec: /^Test on [\d,]+/}],
  ['no dev data', {devHold: null, devTeam: null}, {}, {}, {mode: 'wait', title: /^🟡 NOT ENOUGH DATA YET$/, why: /Missing: dev side/, rec: /^$/}],
  ['costly', {cost: 15}, {}, {}, {mode: 'wait', title: /^🟡 EXPENSIVE TO EXIT — −15% round trip$/, tile: ['Round trip', 'warn']}],
  ['no way to sell', {noSell: true}, {}, {}, {mode: 'avoid', title: /^🔴 STAY AWAY — trap$/, why: /honeypot/, shield: /STAY AWAY/}],
  ['other launchpad', {launchpad: 'bags'}, {}, {}, {mode: 'avoid', title: /^⛔ SKIP — not Pumpfun, Bonk or Stonk\.fun$/, shield: /Not your launchpad/}, 'uJos'],
  ['you are in', {}, {}, {in: true}, {mode: 'clear', title: /^🔵 YOU ARE IN — crash odds \d+%$/, why: /Follow your exit plan/}],
  ['bar off', {devTeam: 0.72}, {}, {'vts3.vxOn': false}, {off: true}],
];
const read = p => p.evaluate(() => { const r = document.getElementById('vts-root'), q = k => r.querySelector('[data-vts="' + k + '"]'), t = k => q(k)?.textContent || '', bx = e => e.getBoundingClientRect();
  const over = [...r.querySelectorAll('.vx,.vx-facts,.parts .pt,.grade,.ck,.ck span,.ck b,.scale span,.lbl,.tag')].filter(e => bx(e).width > 0 && e.scrollWidth > e.clientWidth + 2).map(e => (e.className || e.tagName) + ': ' + e.textContent.slice(0, 40));
  return {hidden: q('vx').hidden, cls: q('vx').className, title: t('vx-title'), why: t('vx-why'), facts: [...q('vx-facts').children].map(e => e.textContent), rec: t('vx-rec'), grade: q('grade').className, gradeText: t('grade-text'), gradeNote: t('grade-note'), mini: t('mini-text'),
    tiles: [...q('parts').children].map(e => [e.querySelector('.lbl').textContent, e.className.replace(/^pt /, ''), e.querySelector('b').textContent, e.querySelector('small').textContent]), heads: [...r.querySelectorAll('.ckh')].map(e => e.textContent),
    red: [...r.querySelectorAll('.ck.fail,.ck.warn')].map(e => e.textContent), crowd: [...r.querySelectorAll('.ck')].map(e => e.textContent).find(t => /^.?Known buyers/.test(t))?.replace(/^.(?=Known)/, '') || '', ins: q('ins').hidden ? 'hidden' : q('ins').className, insLine: q('ins').querySelector('.exit')?.className, shield: document.getElementById('vts-shield')?.textContent || '', over, all: r.innerText}; });
(async () => {
  const run = async ([name, coin, call, extra, want, suffix], i) => {
    const m = mint('Case' + 'ABCDEFGHJKLMNPQRSTUVWXYZ'[i], suffix || 'pump'), id = '10000000000000001' + String(i).padStart(2, '0'), at = Date.now() - 60000, {in: isIn, ...store} = extra;
    const rec = {mint: m, name: 'Coin ' + name, symbol: 'C' + i, callMc: 38000, callLiq: null, ageSeconds: Math.max(30, (coin.ageSec || 900) - 60), migrated: !!coin.migrated, curvePct: null, volume5m: null, partialVolume: false, conflict: false, topHolder: 3.2, clusters: [], holders: 220, experienced: null, bots: null, fresh: null, snipers: null, id, messageAt: at, receivedAt: at + 500, ...call};
    const h = await H.make(SCRIPT, {coin, dsf: +process.env.DSF || 1, height: 1500, store: {'vts3.authorId': '999', 'vts3.calls': [rec], ...(isIn ? {'vts3.coach': {open: [{mint: m, sym: rec.symbol, entryPrice: 3.4e-5, entryT: at + 5000, size: 0.5, auto: false, s: {entryT: at + 5000, entryPrice: 3.4e-5, peakM: 1, tpDone: false, open: true, reason: null, exitT: null, win: [[at + 5000, 3.4e-5]], m: 1}, lastPrice: 3.4e-5, lastAt: at + 5000, said: [], partSold: null}], closed: []}} : {}), ...store}});
    const p = await h.open('https://pump.fun/coin/' + m); await sleep(want.wait || 12000);
    const s = await read(p); await p.screenshot({path: OUT + '/v-' + name.replace(/\W+/g, '-') + '.png', clip: {x: 1300 - 460, y: 0, width: 460, height: 1500}});
    await p.click('#vts-root [data-vts="collapse"]'); await sleep(500);
    s.bar = await p.evaluate(() => { const r = document.getElementById('vts-root'), t = k => r.querySelector('[data-vts="' + k + '"]').textContent, sym = r.querySelector('.m-sym'); return {chip: t('mini-state'), sym: t('mini-sym'), cut: sym.scrollWidth > sym.clientWidth + 1, bg: getComputedStyle(r.querySelector('.m-state')).backgroundColor}; });
    await p.click('#vts-root [data-vts="tuck"]'); await sleep(1500);
    s.corner = await p.evaluate(() => { const l = document.getElementById('vts-launch'); return {title: l.title, ring: l.style.borderColor}; });
    return {name, h, p, s, want, id, m};
  };
  // ONLY=<name> runs one case, ONLY=1/3 the first of three equal parts, ONLY=messages the Telegram and desktop messages alone
  const O = process.env.ONLY || '', part = O.match(/^(\d)\/(\d)$/), list = part ? CASES.filter((_, i) => i % part[2] === part[1] - 1) : O ? CASES.filter(c => c[0] === O) : CASES, res = [];
  if (O && O !== 'messages' && !list.length) throw new Error('no case ' + O);
  for (let i = 0; i < list.length; i += 4) res.push(...await Promise.all(list.slice(i, i + 4).map(c => run(c, CASES.indexOf(c)))));
  for (const {name, h, s, want, id} of res) {
    console.log(name + '\n   ' + [s.title, s.why, ...s.facts, s.rec].join('\n   ') + '\n   grade: ' + s.gradeText + ' | ' + s.gradeNote + '\n   mini: ' + s.mini + '\n   tiles: ' + s.tiles.map(t => t.join(' / ')).join('   ') + (s.shield ? '\n   shield: ' + s.shield : ''));
    const say = [s.title, s.why, ...s.facts, s.rec, s.gradeText, s.gradeNote, s.mini].join(' | ');
    if (want.off) {
      check(name + ': the bar is hidden, the old grade and its three tiles are shown, nothing broke', s.hidden && ['Risk', 'Demand', 'Entry', 'Data'].every((t, i) => s.tiles[i]?.[0] === t) && /AVOID|RISKY|CLEAN/.test(s.gradeText), s.gradeText);
    } else {
      check(name + ': verdict', new RegExp('\\b' + want.mode + '\\b').test(s.cls) && (!want.title || want.title.test(s.title)), s.title);
      if (want.why) check(name + ': reason', want.why.test(s.why), s.why);
      check(name + ': facts', want.facts ? s.facts.some(f => want.facts.test(f)) : s.facts.length === 0, s.facts.join(' | '));
      if (want.rec) check(name + ': what the test showed', want.rec.test(s.rec), s.rec);
      check(name + ': tiles', s.tiles.map(t => t[0]).join() === 'Dev side,Crash odds,Round trip,Data' && (want.tile ? s.tiles.find(t => t[0] === want.tile[0])[1] === want.tile[1] : true) && s.tiles.filter(t => /bad|warn/.test(t[1])).length <= (want.tile ? 2 : 1), s.tiles.map(t => t[0] + ' ' + t[1]).join(', '));
      check(name + ': red box over the page only for red verdicts', want.shield ? want.shield.test(s.shield) : s.shield === '', s.shield);
      if (want.crowd) { const M = h.shared['vts3.crowd'], g = h.shared['vts3.gm.' + id]?.x49; check(name + ': who is buying', want.crowd.test(s.crowd), s.crowd);
        check(name + ': the coin is learned once, its buyers and its share kept', M?.coins?.length === 1 && M.shares.pump.length === (want.mode === 'wait' || /usual/.test(s.crowd) ? 26 : 1) && M.once.length + M.known.length >= 40 * 8 && g?.crowdN >= 40, JSON.stringify({coins: M?.coins, pages: M?.shares?.pump?.length, crowd: g?.crowd, usual: g?.crowdUsual, n: g?.crowdN})); }
      if (want.insiders) check(name + ': insider box', want.insiders === 'bad' ? /bad/.test(s.ins) : s.ins === 'ins' && s.insLine === 'exit', s.ins + ' / ' + s.insLine);
      const red = /avoid|dump/.test(want.mode) && name !== 'other launchpad', RED = 'rgb(255, 84, 104)';
      check(name + ': collapsed bar and corner button ' + (red ? 'turn red and say it' : 'show the odds or the reason'), !s.bar.cut && (red ? s.bar.bg === RED && s.corner.ring === RED && /^(STAY AWAY|TEAM SELLING)$/.test(s.bar.chip) && s.corner.title.includes(s.bar.chip) : s.corner.ring !== RED && (/^CRASH ODDS \d+%$|^TOO QUIET$|^NO DATA YET$|^COSTLY EXIT$|^DUMP RISK$|^SKIP$/.test(s.bar.sym)) && s.corner.title.includes(s.bar.sym)), JSON.stringify(s.bar) + ' ' + s.corner.ring);
      check(name + ': no "careful / don’t chase / FOMO" anywhere on the panel', !/chas(e|ing)\b|careful|fomo|too late|green light/i.test(s.all));
      check(name + ': "no effect" numbers are never red or yellow', s.heads.includes('Other numbers · no effect in the test') || s.heads.length === 0, s.heads.join(', '));
    }
    const alarms = h.log.filter(x => x.kind === 'note' && /team is selling/i.test(x.text));
    check(name + ': "team is selling" notification ' + (want.alarm ? 'sent once' : 'not sent'), alarms.length === (want.alarm ? 1 : 0), alarms.map(x => x.text).join(' || '));
    check(name + ': nothing is cut off', s.over.length === 0, s.over.join(' || '));
    check(name + ': no page errors', h.errs.length === 0, h.errs.slice(0, 3).join(' | '));
    const g = h.shared['vts3.gm.' + id];
    if (!want.off && name !== 'other launchpad') check(name + ': saved with the call', !!g?.x49?.kind && s.title.includes(g.x49.say) || name === 'you are in' && g?.x49?.kind === 'clear' || name === 'team sells' && g?.x49?.kind === 'team', JSON.stringify(g?.x49 || null).slice(0, 230));
    await h.browser.close();
  }
  // The phone and the desktop notification: the alert alone (market cap and holders) already shows a likely one-team coin.
  if (!O || O === 'messages') await Promise.all([['one-team alert', team, '$380K', '104'], ['normal alert', {}, '$24.5K', '1,204']].map(async ([name, coin, mc, holders], i) => {
    const h = await H.make(SCRIPT, {coin, store: {'vts3.authorId': '999', 'vts3.tgToken': '1:x', 'vts3.tgChat': '5', 'vts3.tgOn': true}}), M = mint('Tg' + 'AB'[i]), d = await h.open('https://discord.com/channels/123/1531866550968254514');
    const say = html => d.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), html);
    await say(discordMsg('1000000000000000001', mint('MxntZero'), 'Old Coin', 'OLD', Date.now() - 3600000)); await sleep(3000);
    await say(discordMsg('1000000000000000002', M, 'First Coin', 'FRST', Date.now()).replace('$24.5K', mc).replace('1,204', holders)); await sleep(16000);
    const sent = (await Promise.all(h.context.pages().map(p => p.evaluate(() => window.__gm.xhr.filter(x => /telegram/.test(x.url)).map(x => ({how: x.url.split('/').pop(), text: JSON.parse(x.data).text})))))).flat();
    const first = sent.find(x => x.how === 'sendMessage')?.text || '', last = sent.filter(x => x.how === 'editMessageText').pop()?.text || '', note = h.log.find(x => x.kind === 'note' && /First Coin/.test(x.text))?.text || '', WARN = /⚠ \$3\.7K of market cap per holder: almost every coin like this was held by one team/;
    console.log(name + '\n' + [first, last, note].map(t => '   ' + t.replace(/\n/g, '\n   ')).join('\n   --\n'));
    check(name + ': first Telegram message and desktop notification ' + (i ? 'carry no warning' : 'warn at once'), i ? first && note && !/⚠/.test(first + note) : WARN.test(first) && WARN.test(note));
    check(name + ': the message is updated with the verdict', i ? /\nNO TRAP SIGNS — crash odds \d+%\nDev side 1\.0% · fees 6\.5 SOL\nRound trip at 0\.1 SOL: −4\.0% pool/.test(last) : /\nSTAY AWAY — one team controls this coin\nDev side 72% · crash odds \d+% · fees 6\.5 SOL\n/.test(last), last.split('\n').slice(3).join(' | '));
    check(name + ': no page errors', h.errs.length === 0, h.errs.slice(0, 3).join(' | ')); await h.browser.close();
  }));
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); if (bad.length) console.log('FAILED:\n  ' + bad.join('\n  '));
  process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
