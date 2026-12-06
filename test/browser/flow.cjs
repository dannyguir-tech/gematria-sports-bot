// The whole "open it on pump.fun" flow across real tabs. node flow.cjs <script>
const H = require('./harness.cjs'); const {discordMsg, mint, sleep} = H;
const ok = [], bad = []; const check = (name, cond, extra = '') => { (cond ? ok : bad).push(name + (extra ? ' → ' + extra : '')); console.log((cond ? '  ok   ' : '  FAIL ') + name + (extra ? ' → ' + extra : '')); };
(async () => {
  const h = await H.make(process.argv[2], {store: {'vts3.authorId': '999'}});
  const M0 = mint('MxntZero'), M1 = mint('MxntFxrst'), M2 = mint('MxntSecond'), B1 = mint('BxnkCxxn', 'bonk'), M3 = mint('MxntThxrd'), M4 = mint('MxntFxurth');
  const txt = (p, key) => p.evaluate(k => document.querySelector('#vts-root [data-vts="' + k + '"]')?.textContent || null, key);
  const pages = () => h.context.pages().map(p => p.url().replace(/^https:\/\//, '').slice(0, 60));
  const say = async (id, m, name, sym) => { await discord.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg(id, m, name, sym, Date.now())); };
  // 1. Discord tab with one old message; no coin tab yet
  const discord = await h.open('https://discord.com/channels/123/1531866550968254514');
  await discord.evaluate(html => document.getElementById('msgs').insertAdjacentHTML('beforeend', html), discordMsg('1000000000000000001', M0, 'Old Coin', 'OLD', Date.now() - 3600000));
  await sleep(3500);
  console.log('1. Discord only');
  check('Discord panel is up', await discord.evaluate(() => !!document.getElementById('vts-root')));
  check('Discord says no pump.fun tab, next call opens one', /No pump\.fun tab is open: the next call opens one/.test(await txt(discord, 'receiver') || ''), await txt(discord, 'receiver'));
  check('old message did not open anything', h.log.filter(x => x.kind === 'open').length === 0);
  // 2. first live call for a pump coin → a pump.fun tab opens by itself and becomes the receiver
  await say('1000000000000000002', M1, 'First Coin', 'FRST'); await sleep(6000);
  console.log('2. first live call'); console.log('   tabs:', pages());
  const opens = () => h.log.filter(x => x.kind === 'open').map(x => x.text);
  check('Discord opened the coin on pump.fun', opens().length === 1 && opens()[0] === 'https://pump.fun/coin/' + M1, opens().join(', '));
  let pump = h.context.pages().find(p => /pump\.fun/.test(p.url()));
  check('pump.fun tab has the panel, site=pump', !!pump && await pump.evaluate(() => document.getElementById('vts-root')?.dataset.site) === 'pump');
  check('receiver is the pump.fun tab', h.shared['vts3.receiver']?.site === 'pump', JSON.stringify(h.shared['vts3.receiver']));
  check('call marked received', !!h.shared['vts3.receipts'] && Object.keys(h.shared['vts3.receipts']).includes('1000000000000000002'));
  const xhr = await pump.evaluate(() => window.__gm.xhr.map(x => x.url));
  check('GMGN data asked through Tampermonkey (not pump.fun’s own address)', xhr.some(u => /^https:\/\/gmgn\.ai\/api\/v1\/token_stat\/sol\//.test(u)) && xhr.some(u => /token_holders/.test(u)) && h.seen.pumpApi === 0, 'gmgn.ai requests ' + xhr.filter(u => /gmgn\.ai/.test(u)).length + ', pump.fun API requests ' + h.seen.pumpApi);
  check('no disguised headers on GMGN requests', await pump.evaluate(() => window.__gm.xhr.filter(x => /gmgn\.ai/.test(x.url)).every(x => !Object.keys(x.headers || {}).some(k => /^(referer|origin|user-agent|cookie)$/i.test(k)))));
  check('trades are read from GMGN’s list', xhr.filter(u => /token_trades_v2/.test(u)).length >= 2, xhr.filter(u => /token_trades_v2/.test(u)).length + ' requests');
  check('status line', /Receiving calls · GMGN trades every 4s/.test(await txt(pump, 'status') || ''), await txt(pump, 'status'));
  check('feed line', /GMGN trades \d+s ago \(read every 4s\)/.test(await txt(pump, 'feed') || ''), await txt(pump, 'feed'));
  check('a verdict is shown', !!(await txt(pump, 'vx-title')), await txt(pump, 'vx-title'));
  check('Discord now says a pump.fun tab is connected', /A pump\.fun tab is connected/.test(await txt(discord, 'receiver') || ''), await txt(discord, 'receiver'));
  // 3. second call → same pump.fun tab moves to the new coin, no new tab
  await say('1000000000000000003', M2, 'Second Coin', 'SCND'); await sleep(6000);
  console.log('3. second call'); console.log('   tabs:', pages());
  pump = h.context.pages().find(p => /pump\.fun/.test(p.url()));
  check('same tab moved to the new coin', h.context.pages().length === 2 && pump.url() === 'https://pump.fun/coin/' + M2, pump.url());
  check('still the receiver after moving', h.shared['vts3.receiver']?.site === 'pump' && /Receiving calls/.test(await txt(pump, 'status') || ''), await txt(pump, 'status'));
  check('Discord notification says sent to the pump.fun tab', h.log.some(x => x.kind === 'note' && /Second Coin \| Sent to your pump\.fun tab/.test(x.text)), h.log.filter(x => x.kind === 'note').map(x => x.text).slice(-2).join(' || '));
  // 4. a Bonk coin → pump.fun has no page: opens on GMGN in a new tab, pump.fun tab stays and stays receiver
  await say('1000000000000000004', B1, 'Bonk Coin', 'BNK'); await sleep(6000);
  console.log('4. Bonk call'); console.log('   tabs:', pages());
  let gm = h.context.pages().find(p => /gmgn\.ai/.test(p.url()));
  check('Bonk coin opened on GMGN in a new tab', !!gm && gm.url() === 'https://gmgn.ai/sol/token/' + B1 && h.context.pages().length === 3, gm?.url());
  pump = h.context.pages().find(p => /pump\.fun/.test(p.url()));
  check('pump.fun tab did not move and is still the receiver', pump.url() === 'https://pump.fun/coin/' + M2 && h.shared['vts3.receiver']?.site === 'pump');
  await sleep(1500);
  check('GMGN tab is display only', /Display only: calls open on pump\.fun/.test(await txt(gm, 'status') || ''), await txt(gm, 'status'));
  check('GMGN tab reads GMGN from its own page (same-site requests)', h.seen.gmgnFetch > 0 && await gm.evaluate(() => window.__gm.xhr.filter(x => /gmgn\.ai/.test(x.url)).length) === 0, h.seen.gmgnFetch + ' same-site requests');
  // 5. "Use this tab for calls" on the GMGN tab → the setting flips to GMGN, roles swap
  await gm.evaluate(() => document.querySelector('#vts-root [data-vts="claim"]').click()); await sleep(7000);
  console.log('5. claim on the GMGN tab');
  check('setting is now GMGN', h.shared['vts3.openOn'] === 'gmgn');
  check('receiver is the GMGN tab', h.shared['vts3.receiver']?.site === 'gmgn', JSON.stringify(h.shared['vts3.receiver']));
  check('pump.fun tab stepped down', /Display only: calls open on GMGN/.test(await txt(pump, 'status') || ''), await txt(pump, 'status'));
  check('Discord follows', /A GMGN tab is connected/.test(await txt(discord, 'receiver') || '') && await discord.evaluate(() => document.querySelector('#vts-root [data-vts="open-on"]').value) === 'gmgn', await txt(discord, 'receiver'));
  await say('1000000000000000005', M3, 'Third Coin', 'THRD'); await sleep(6000);
  gm = h.context.pages().find(p => /gmgn\.ai/.test(p.url()));
  console.log('   tabs:', pages());
  check('next pump coin opens in the GMGN tab, no new tab', h.context.pages().length === 3 && gm.url() === 'https://gmgn.ai/sol/token/' + M3, gm.url());
  // 6. back to pump.fun from the Discord settings
  await discord.evaluate(() => { const e = document.querySelector('#vts-root [data-vts="open-on"]'); e.value = 'pump'; e.onchange(); }); await sleep(7000);
  console.log('6. setting back to pump.fun (changed on Discord)');
  check('pump.fun tab took the role back', h.shared['vts3.receiver']?.site === 'pump' && /Receiving calls/.test(await txt(pump, 'status') || ''), JSON.stringify(h.shared['vts3.receiver']) + ' · ' + await txt(pump, 'status'));
  check('GMGN tab is display only again', /Display only: calls open on pump\.fun/.test(await txt(gm, 'status') || ''), await txt(gm, 'status'));
  await say('1000000000000000006', M4, 'Fourth Coin', 'FRTH'); await sleep(6000);
  pump = h.context.pages().find(p => /pump\.fun/.test(p.url()));
  check('next call opens in the pump.fun tab', pump.url() === 'https://pump.fun/coin/' + M4 && h.context.pages().length === 3, pump.url());
  // 7. Auto-open off and no receiver: nothing opens
  console.log('7. errors'); check('no page errors', h.errs.length === 0, h.errs.slice(0, 4).join(' | '));
  console.log('\nNOTIFICATIONS'); for (const x of h.log.filter(x => x.kind === 'note')) console.log('  [' + x.host + '] ' + x.text);
  console.log('\n' + ok.length + ' ok, ' + bad.length + ' failed'); if (bad.length) console.log('FAILED:\n  ' + bad.join('\n  '));
  await h.browser.close(); process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
