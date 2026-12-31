// GMGN coin page: the 4.9.6 tools box (bot rules, mint check, sell check, slippage + fee, organic, exit coach, daily limit).
const {chromium} = require('playwright'); const fs = require('fs');
const SRC = fs.readFileSync(process.argv[2], 'utf8'), STUBS = fs.readFileSync(__dirname + '/stubs.js', 'utf8');
const MINT = 'CoxnTestMxntAddressxxxxxxxxxxxxxxxxxxxpump', WSOL = 'So11111111111111111111111111111111111111112';
(async () => {
  const browser = await chromium.launch(); const page = await browser.newPage({viewport: {width: 1400, height: 1000}}); const errs = [];
  page.on('pageerror', e => errs.push(String(e).slice(0, 300)));
  await page.addInitScript(STUBS);
  await page.addInitScript(([MINT, WSOL]) => {
    window.__price = 0.00004;
    window.__xhrReply = o => {
      const u = o.url;
      if (/helius-rpc/.test(u)) { const b = JSON.parse(o.data);
        if (b.method === 'getAccountInfo') return {jsonrpc: '2.0', id: b.id, result: {value: {owner: 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', data: {parsed: {info: {mintAuthority: null, freezeAuthority: 'FrzAuthxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}}}}}};
        if (b.method === 'getPriorityFeeEstimate') return {jsonrpc: '2.0', id: b.id, result: {priorityFeeLevels: {min: 0, low: 1000, medium: 50000, high: 200000, veryHigh: 1e6, unsafeMax: 5e6}}};
        return {jsonrpc: '2.0', id: b.id, result: []}; }
      if (/lite-api\.jup\.ag/.test(u)) return /inputMint=So111/.test(u) ? {outAmount: '2500000000', routePlan: [{swapInfo: {label: 'Pump.fun'}}]} : null; // buy works, sell has no route
      if (/dexscreener/.test(u)) { const pair = {chainId: 'solana', dexId: 'pumpfun', pairAddress: 'PaxrAddressxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', baseToken: {address: MINT, symbol: 'TST', name: 'Test'}, quoteToken: {address: WSOL, symbol: 'SOL'},
        priceUsd: String(window.__price), priceNative: String(window.__price / 200), marketCap: window.__price * 1e9, fdv: window.__price * 1e9, liquidity: {usd: 20000}, txns: {m5: {buys: 50, sells: 20}}, volume: {m5: 9000, h1: 30000}, pairCreatedAt: Date.now() - 1200000};
        return /tokens\/v1/.test(u) ? [pair] : {pairs: [pair], pair}; }
      return null;
    };
  }, [MINT, WSOL]);
  await page.route(u => u.href.startsWith('https://'), r => r.request().url().startsWith('https://gmgn.ai/sol/token/') ? r.fulfill({contentType: 'text/html', body: '<!doctype html><html><body style="background:#0b0e11;color:#9aa">coin page</body></html>'})
    : r.request().url().startsWith('https://gmgn.ai/') ? r.fulfill({status: 404, body: '{}'}) : r.abort());
  await page.goto('https://gmgn.ai/sol/token/' + MINT);
  await page.evaluate(() => { GM_setValue('vts3.rpcKey', 'testkey'); GM_setValue('vts3.tgToken', 'T'); GM_setValue('vts3.tgChat', '1'); GM_setValue('vts3.tradeSol', 0.5); GM_setValue('vts3.discBank', 1); });
  await page.addScriptTag({content: SRC});
  await page.waitForTimeout(800);
  // GMGN's own socket, opened by "the page" after the script is in.
  const push = trades => page.evaluate(([MINT, WSOL, trades]) => {
    const ws = window.__gmws || (window.__gmws = new WebSocket('wss://ws.gmgn.ai/quotation?x=1'));
    const e = new Event('message'); e.data = JSON.stringify({channel: 'token_activity', data: trades.map(t => ({a: MINT, e: t.side, t: Math.floor(t.at / 1000), au: t.sol * 200, qa: t.sol, qad: WSOL, ba: t.sol * 200 / t.price, pu: t.price, m: t.w, h: 'h' + Math.random()}))});
    ws.dispatchEvent(e);
  }, [MINT, WSOL, trades]);
  await page.waitForTimeout(300);
  const now = Date.now(), tr = [];
  for (let i = 0; i < 60; i++) tr.push({at: now - 290000 + i * 4800, side: i % 4 ? 'buy' : 'sell', sol: 0.3 + (i % 5) * 0.1, price: 0.00003 + i * 1.6e-7, w: 'Wallet' + (i % 30) + 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'});
  await push(tr); await page.waitForTimeout(4500);
  const tools = () => page.evaluate(() => [...document.querySelectorAll('#vts-root [data-vts="tools"] .tr, #vts-root [data-vts="tools"] .coach')].map(e => e.textContent.replace(/\s+/g, ' ').trim()));
  console.log('TOOLS\n  ' + (await tools()).join('\n  '));
  console.log('BOT tooltip:', await page.evaluate(() => [...document.querySelectorAll('#vts-root [data-vts="tools"] .tr')].find(e => /^Bot/.test(e.textContent))?.title.split('\n').slice(0, 14).join(' | ')));
  // I'm in, then the price crashes 35%: the coach says SELL ALL (stop), on the desktop and Telegram.
  const inBtn = await page.$('#vts-root [data-vts="tools"] button:has-text("I’m in")');
  console.log('I’m in button:', !!inBtn); if (inBtn) await inBtn.click();
  await page.waitForTimeout(1200);
  const t2 = Date.now(), p0 = 0.00003 + 59 * 1.6e-7;
  await push([{at: t2, side: 'sell', sol: 2, price: p0 * 0.92, w: 'Seller1xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]); await page.waitForTimeout(1500);
  await push([{at: t2 + 1500, side: 'sell', sol: 3, price: p0 * 0.65, w: 'Seller2xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]); await page.evaluate(() => { window.__price = 0.65 * window.__price; }); await page.waitForTimeout(6500);   // the coach looks every 5 s
  console.log('AFTER CRASH\n  ' + (await tools()).join('\n  '));
  const g = await page.evaluate(() => ({notes: window.__gm.notes.filter(n => /Exit coach/.test(n)), tg: window.__gm.xhr.filter(x => /telegram/.test(x.url)).map(x => JSON.parse(x.data).text.split('\n')[0])}));
  console.log('COACH ALERTS', g.notes, '| TELEGRAM', g.tg); if (!g.notes.length || !g.tg.some(x => /Exit coach|SELL/i.test(x))) { console.log('FAIL: the exit coach said nothing'); process.exitCode = 1; }
  const sold = await page.$('#vts-root [data-vts="tools"] button:has-text("Sold all")'); if (sold) await sold.click(); await page.waitForTimeout(1500);
  console.log('AFTER SOLD ALL\n  ' + (await tools()).join('\n  '));
  console.log('VERDICT TITLE', await page.evaluate(() => document.querySelector('#vts-root [data-vts="vx-title"]')?.textContent), '| disc', JSON.stringify(await page.evaluate(() => GM_getValue('vts3.disc', null))));
  // Settings: the 4.9.6 section is there and saves.
  const set = await page.evaluate(() => { const e = document.querySelector('#vts-root [data-vts="photon-click"]'); if (!e) return 'missing'; e.value = 'ca'; e.onchange(); return GM_getValue('vts3.photonClick', null); });
  console.log('SETTINGS photon click saved as', set, '| version', await page.evaluate(() => getComputedStyle(document.querySelector('#vts-root .brand'), '::after').content));
  console.log('ERRORS', errs.length ? errs : 'none');
  await browser.close();
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
