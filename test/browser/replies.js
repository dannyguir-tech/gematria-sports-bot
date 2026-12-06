// Fake answers for every outside service, shared by the page side (GM_xmlhttpRequest) and the Node side (same-site fetch on gmgn.ai).
// window.__world lets a test change the scenario: {gmgn: 'ok' | '403', tradeMode: 'steady' | 'burst'}.
(function (root) {
  const WSOL = 'So11111111111111111111111111111111111111112';
  const world = root.__world = root.__world || {gmgn: 'ok', tradeMode: 'steady', t0: Date.now(), seq: 0};
  const w = i => ('Wa11et' + String(i).padStart(3, '0')).padEnd(43, 'x') + 'z';
  function trades(mint, cursor) {
    const now = Math.floor(Date.now() / 1000), rows = [];
    if (world.tradeMode === 'none') return {code: 0, data: {history: [], next: null}};
    if (world.tradeMode === 'burst') {            // 50 brand-new trades on every page, always more to fetch: nothing ever overlaps
      const page = cursor ? +cursor : 0;
      for (let i = 0; i < 50; i++) { const id = ++world.seq; rows.push({event: i % 3 ? 'buy' : 'sell', timestamp: now - page * 2, quote_address: WSOL, quote_amount: 0.4, amount_usd: 80, base_amount: 2000000, price_usd: 0.00004, maker: w(id % 60), tx_hash: 'burst' + id, token_address: mint}); }
      return {code: 0, data: {history: rows, next: String(page + 1)}};
    }
    // steady: one new trade a second since the page opened; the newest 50 come first, older ones through the cursor
    const total = 120 + Math.floor((Date.now() - world.t0) / 1000), from = cursor ? +cursor : total;
    for (let id = from; id > Math.max(0, from - 50); id--) rows.push({event: id % 4 ? 'buy' : 'sell', timestamp: now - (total - id), quote_address: WSOL, quote_amount: 0.3 + (id % 5) * 0.1, amount_usd: 60 + (id % 5) * 20, base_amount: 1500000 + id, price_usd: 0.00003 + id * 4e-8, maker: w(id % 45), tx_hash: 'tx' + id, token_address: mint});
    return {code: 0, data: {history: rows, next: from - 50 > 0 ? String(from - 50) : null}};
  }
  function gmgn(path, body) {
    if (world.gmgn === '403') return {__status: 403, body: '<html>Just a moment...</html>'};
    const m = path.match(/\/sol\/([1-9A-HJ-NP-Za-km-z]{32,44})/), mint = m ? m[1] : (() => { try { return JSON.parse(body).addresses[0]; } catch (_) { return null; } })();
    const created = Math.floor(Date.now() / 1000) - 900;
    if (/token_trades_v2/.test(path)) return trades(mint, (path.match(/[?&]cursor=([^&]+)/) || [])[1]);
    if (/token_holder_stat/.test(path)) return {code: 0, data: {smart_degen_count: 2, renowned_count: 0, insider_count: 1, bundler_count: 3, sniper_count: 2}};
    if (/token_stat/.test(path)) return {code: 0, data: {holder_count: 240, top_10_holder_rate: 0.19, bot_degen_rate: 0.1, bot_degen_count: 20, fresh_wallet_rate: 0.12, bluechip_owner_percentage: 0.02, top_bundler_trader_percentage: 0.06, top_rat_trader_percentage: 0.01, top_entrapment_trader_percentage: 0, dev_team_hold_rate: 0, creator_hold_rate: 0.01, top70_sniper_hold_rate: 0.03, creator_created_count: 2, total_fee: 6.5}};
    if (/top_buyers/.test(path)) return {code: 0, data: {holders: {holder_count: 70, statusNow: {hold: 30, bought_more: 8, sold_part: 12, sold: 20, holding_rate: 0.5}}}};
    if (/mutil_window_token_info/.test(path)) return {code: 0, data: [{address: mint, symbol: 'TST', name: 'Test coin', launchpad: 'pump', total_supply: 1e9, circulating_supply: 1e9, holder_count: 240, liquidity: 21000, creation_timestamp: created,
      price: {price: 0.00004, price_1m: 0.000039, price_5m: 0.000035, volume_1m: 2500, volume_5m: 14000, volume_1h: 60000, buys_1m: 30, sells_1m: 12, buys_5m: 160, sells_5m: 70},
      dev: {creator_address: w(900), creator_token_status: 'creator_hold', creator_open_count: 2, rug_ratio: 0.05, top_10_holder_rate: 0.19}}]};
    if (/token_holders/.test(path)) return {code: 0, data: {list: Array.from({length: 40}, (_, i) => ({address: w(100 + i), addr_type: 0, amount_percentage: i < 3 ? 0.02 : 0.004, amount_cur: (i < 3 ? 0.02 : 0.004) * 1e9, usd_value: (i < 3 ? 0.02 : 0.004) * 1e9 * 0.00004,
      maker_token_tags: i < 2 ? ['bundler'] : [], tags: [], avg_cost: 0.00003, open_timestamp: created + 5 + i * 10}))}};
    return {code: 0, data: {}};
  }
  function other(url, mint) {
    if (/dexscreener/.test(url)) { const m = (url.match(/solana\/([^,?]+)/) || [])[1] || mint, p = 0.00004;
      const pair = {chainId: 'solana', dexId: 'pumpfun', pairAddress: 'PaxrAddressxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', baseToken: {address: m, symbol: 'TST', name: 'Test'}, quoteToken: {address: WSOL, symbol: 'SOL'},
        priceUsd: String(p), priceNative: String(p / 200), marketCap: p * 1e9, fdv: p * 1e9, liquidity: {usd: 21000}, txns: {m5: {buys: 160, sells: 70}}, volume: {m5: 14000, h1: 60000}, pairCreatedAt: Date.now() - 900000};
      return /tokens\/v1/.test(url) ? [pair] : {pairs: [pair], pair}; }
    if (/lite-api\.jup\.ag|api\.jup\.ag/.test(url)) return {outAmount: '2500000000', inAmount: '500000000', priceImpactPct: '0.01', routePlan: [{swapInfo: {label: 'Pump.fun'}}]};
    if (/api\.telegram\.org/.test(url)) return {ok: true, result: {message_id: 1}};
    return null;
  }
  root.__replies = {gmgn, other, trades};
  root.__xhrReply = o => { let u; try { u = new URL(o.url); } catch (_) { return null; }
    if (u.hostname === 'gmgn.ai') return gmgn(u.pathname + u.search, o.data);
    return other(o.url, null); };
})(typeof window !== 'undefined' ? window : globalThis);
