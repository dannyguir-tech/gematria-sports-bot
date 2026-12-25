// Fake answers for every outside service, shared by the page side (GM_xmlhttpRequest) and the Node side (same-site fetch on gmgn.ai).
// window.__world lets a test change the scenario: {gmgn: 'ok' | '403', tradeMode: 'steady' | 'burst', fail: {stat, quote}, chain}.
// fail: GMGN's token stats or Jupiter's sell quote do not answer. chain: a small ledger for the Helius calls, see rpc() below.
(function (root) {
  const WSOL = 'So11111111111111111111111111111111111111112';
  const world = root.__world = root.__world || {gmgn: 'ok', tradeMode: 'steady', t0: Date.now(), seq: 0};
  // The coin everybody reports on. A test changes it with world.coin: shares are fractions, usd scales the size of every trade,
  // cost is the round trip in percent, noSell = a buy quote but no way to sell, devSells = the dev side sells a little all the time.
  // past = seconds of trades before the page opened; extra = [{ago, side, share, by}] single trades, ago in seconds before that moment
  // (negative = later); dev = the dev's address; created = a fixed launch second instead of ageSec.
  const coin = () => ({past: 120, extra: [], price: 0.00004, holders: 240, devHold: 0.01, devTeam: 0, top10: 0.19, hold70: 0.5, vol5m: 14000, vol1h: 60000, ageSec: 900, migrated: false, launchpad: 'pump', usd: 1, cost: 4, noSell: false, devSells: false, ...world.coin});
  const w = i => ('W' + String(i).padStart(3, '0') + 'a11et').padEnd(43, 'x') + 'z';   // the first 8 letters differ, as on real addresses
  function trades(mint, cursor) {
    const now = Math.floor(Date.now() / 1000), rows = [], C = coin(), k = C.price / 0.00004;
    if (world.tradeMode === 'none') return {code: 0, data: {history: [], next: null}};
    if (world.tradeMode === 'burst') {            // 50 brand-new trades on every page, always more to fetch: nothing ever overlaps
      const page = cursor ? +cursor : 0;
      for (let i = 0; i < 50; i++) { const id = ++world.seq; rows.push({event: i % 3 ? 'buy' : 'sell', timestamp: now - page * 2, quote_address: WSOL, quote_amount: 0.4, amount_usd: 80, base_amount: 2000000, price_usd: 0.00004, maker: w(id % 60), tx_hash: 'burst' + id, token_address: mint}); }
      return {code: 0, data: {history: rows, next: String(page + 1)}};
    }
    // steady: one new trade a second since the page opened; the newest 50 come first, older ones through the cursor
    const total = C.past + Math.floor((Date.now() - world.t0) / 1000), from = cursor ? +cursor : total;
    for (let id = from; id > Math.max(0, from - 50); id--) {
      const dev = C.devSells && id % 10 === 0, x = C.extra.find(e => C.past - e.ago === id);
      if (x) { const tok = x.share * 1e9, usd = tok * C.price; rows.push({event: x.side, timestamp: now - (total - id), quote_address: WSOL, quote_amount: usd / 200, amount_usd: usd, base_amount: tok, price_usd: C.price, maker: x.by || C.dev || w(900), tx_hash: x.tx || 'extra' + id, token_address: mint}); continue; }
      rows.push({event: id % 4 && !dev ? 'buy' : 'sell', timestamp: now - (total - id), quote_address: WSOL, quote_amount: (0.3 + (id % 5) * 0.1) * C.usd, amount_usd: (60 + (id % 5) * 20) * C.usd, base_amount: (1500000 + id) * C.usd / k, price_usd: (0.00003 + Math.min(id, 400) * 4e-8) * k, maker: dev ? w(C.devTeam > 0 ? 901 + id / 10 % 6 : 900) : w(id % 45), tx_hash: 'tx' + id, token_address: mint});
    }
    return {code: 0, data: {history: rows, next: from - 50 > 0 ? String(from - 50) : null}};
  }
  function gmgn(path, body) {
    if (world.gmgn === '403') return {__status: 403, body: '<html>Just a moment...</html>'};
    const m = path.match(/\/sol\/([1-9A-HJ-NP-Za-km-z]{32,44})/), mint = m ? m[1] : (() => { try { return JSON.parse(body).addresses[0]; } catch (_) { return null; } })();
    const C = coin(), created = C.created || Math.floor(Date.now() / 1000) - C.ageSec, DEV = C.dev || w(900);
    if (/token_trades_v2/.test(path)) return trades(mint, (path.match(/[?&]cursor=([^&]+)/) || [])[1]);
    if (/token_holder_stat/.test(path)) return {code: 0, data: {smart_degen_count: 2, renowned_count: 0, insider_count: 1, bundler_count: 3, sniper_count: 2}};
    if (/token_stat/.test(path)) return world.fail?.stat ? {__status: 500, body: ''} : {code: 0, data: {holder_count: C.holders, top_10_holder_rate: C.top10, bot_degen_rate: 0.1, bot_degen_count: 20, fresh_wallet_rate: 0.12, bluechip_owner_percentage: 0.02, top_bundler_trader_percentage: 0.06, top_rat_trader_percentage: 0.01, top_entrapment_trader_percentage: 0, dev_team_hold_rate: C.devTeam, creator_hold_rate: C.devHold, top70_sniper_hold_rate: 0.03, creator_created_count: 2, total_fee: 6.5}};
    if (/top_buyers/.test(path)) return {code: 0, data: {holders: {holder_count: 70, statusNow: {hold: 30, bought_more: 8, sold_part: 12, sold: 20, holding_rate: C.hold70}}}};
    if (/mutil_window_token_info/.test(path)) return {code: 0, data: [{address: mint, symbol: 'TST', name: 'Test coin', launchpad: C.launchpad, total_supply: 1e9, circulating_supply: 1e9, holder_count: C.holders, liquidity: 21000, creation_timestamp: created, migrated_timestamp: C.migrated ? created + 60 : 0,
      price: {price: C.price, price_1m: C.price * 0.98, price_5m: C.price * 0.88, volume_1m: C.vol5m / 5, volume_5m: C.vol5m, volume_1h: C.vol1h, buys_1m: 30, sells_1m: 12, buys_5m: 160, sells_5m: 70},
      dev: {creator_address: C.gmCreator || DEV, creator_token_status: 'creator_hold', creator_open_count: 2, rug_ratio: 0.05, top_10_holder_rate: C.top10}}]};
    if (/token_holders/.test(path)) {
      const held = (address, share, tags) => ({address, addr_type: 0, amount_percentage: share, amount_cur: share * 1e9, usd_value: share * 1e9 * C.price, maker_token_tags: tags, tags: [], avg_cost: C.price * 0.1, open_timestamp: created + 1});
      const team = [...(C.devHold > 0 ? [held(DEV, C.devHold, ['creator'])] : []), ...(C.devTeam > 0 ? [1, 2, 3, 4, 5, 6].map(i => held(w(900 + i), C.devTeam / 6, ['dev_team'])) : [])];
      return {code: 0, data: {list: [...team, ...Array.from({length: 40}, (_, i) => ({address: w(100 + i), addr_type: 0, amount_percentage: i < 3 ? 0.02 : 0.004, amount_cur: (i < 3 ? 0.02 : 0.004) * 1e9, usd_value: (i < 3 ? 0.02 : 0.004) * 1e9 * C.price,
      maker_token_tags: i < 2 ? ['bundler'] : [], tags: [], avg_cost: C.price * 0.75, open_timestamp: created + 5 + i * 10}))]}};
    }
    return {code: 0, data: {}};
  }
  function other(url, mint) {
    const C = coin();
    if (/dexscreener/.test(url)) { const m = (url.match(/solana\/([^,?]+)/) || [])[1] || mint, p = m === WSOL ? 200 : C.price;
      const pair = {chainId: 'solana', dexId: C.migrated ? 'pumpswap' : 'pumpfun', pairAddress: 'PaxrAddressxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', baseToken: {address: m, symbol: 'TST', name: 'Test'}, quoteToken: {address: WSOL, symbol: 'SOL'},
        priceUsd: String(p), priceNative: String(p / 200), marketCap: p * 1e9, fdv: p * 1e9, liquidity: {usd: 21000}, txns: {m5: {buys: 160, sells: 70}}, volume: {m5: C.vol5m, h1: C.vol1h}, pairCreatedAt: C.created ? C.created * 1000 : Date.now() - C.ageSec * 1000};
      return /tokens\/v1/.test(url) ? [pair] : {pairs: [pair], pair}; }
    if (/lite-api\.jup\.ag|api\.jup\.ag/.test(url)) {   // buy: 1 lamport = 5 tokens; sell: the same back, minus the round-trip cost
      const q = new URL(url).searchParams, amount = +q.get('amount') || 5e8, sell = q.get('outputMint') === WSOL;
      if (sell && world.fail?.quote) return {__status: 500, body: ''};
      if (sell && C.noSell) return {__status: 400, body: '{"error":"No routes found"}'};
      return {outAmount: String(Math.round(sell ? amount / 5 * (1 - C.cost / 100) : amount * 5)), inAmount: String(amount), priceImpactPct: '0.01', routePlan: [{swapInfo: {label: 'Pump.fun'}}]};
    }
    if (/api\.telegram\.org/.test(url)) return {ok: true, result: {message_id: 1}};
    return null;
  }
  // ---- a small Solana ledger for one coin. chain = {mint, curve, dev, created, buy, events, ix, prog, bare}: the dev launches it at the second
  // `created` and buys `buy` percent; events = [[sec, 'buy' | 'sell' | 'burn', wallet, percent] or [sec, 'move', from, percent, to]] in order;
  // ix = the launch's own instruction; prog = addresses owned by the pump.fun program; bare = addresses without any account data.
  const PUMP = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P', TOKEN = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', ata = o => o.slice(0, 38) + 'ata';
  let built = null;
  function ledger(C) {
    if (built?.from === C) return built;
    const bal = new Map(), txs = [], owners = new Set(), tx = (sec, signer, moves, ins = []) => {
      const who = [...new Set(moves.map(m => m[0]))], pre = [], post = [];
      who.forEach((o, i) => { const was = bal.get(o) || 0, now = was + moves.filter(m => m[0] === o).reduce((t, m) => t + m[1], 0); bal.set(o, now); owners.add(o);
        const row = v => ({accountIndex: i + 1, mint: C.mint, owner: o, uiTokenAmount: {amount: String(Math.round(v * 1e13)), decimals: 6}}); if (was > 0) pre.push(row(was)); post.push(row(now)); });
      txs.push({slot: 1000 + txs.length * 5, blockTime: sec, transaction: {signatures: ['chain' + txs.length], message: {accountKeys: [{pubkey: signer, signer: true}, ...who.map(o => ({pubkey: ata(o), signer: false})), {pubkey: C.mint, signer: false}], instructions: ins}},
        meta: {err: null, fee: 5000, preTokenBalances: pre, postTokenBalances: post, innerInstructions: []}}); };
    tx(C.created, C.dev, [[C.curve, 100 - C.buy], [C.dev, C.buy]], [{program: 'spl-token', programId: TOKEN, parsed: {type: 'initializeMint2', info: {mint: C.mint}}}, ...(C.ix ? [C.ix] : [])]);
    for (const [sec, what, a, p, b] of C.events) tx(sec, a, what === 'buy' ? [[C.curve, -p], [a, p]] : what === 'sell' ? [[a, -p], [C.curve, p]] : what === 'move' ? [[a, -p], [b, p]] : [[a, -p]]);
    return built = {from: C, txs, owners: new Map([...owners].map(o => [ata(o), o]))};
  }
  function rpc(data) {
    const {method, params: p, id} = JSON.parse(data), C = world.chain, L = ledger(C), now = Math.floor(Date.now() / 1000), seen = L.txs.filter(t => t.blockTime <= now), slot = seen[seen.length - 1]?.slot || 1000;
    const held = () => { const b = new Map(); for (const t of seen) for (const x of t.meta.postTokenBalances) b.set(x.owner, +x.uiTokenAmount.amount / 1e6); return b; };
    const result = {
      getTransactionsForAddress: () => { const f = p[1].filters?.blockTime || {}, all = p[0] !== C.mint ? [] : seen.filter(t => (f.gte == null || t.blockTime >= f.gte) && (f.lte == null || t.blockTime <= f.lte)), i = +(p[1].paginationToken || 0); return {data: all.slice(i, i + 100), paginationToken: i + 100 < all.length ? String(i + 100) : null}; },
      getTokenSupply: () => ({value: {uiAmountString: String([...held().values()].reduce((a, b) => a + b, 0))}}),
      getTokenLargestAccounts: () => ({context: {slot}, value: [...held()].filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 20).map(([o, v]) => ({address: ata(o), uiAmountString: String(v)}))}),
      getTokenAccountsByOwner: () => ({context: {slot}, value: held().get(p[0]) > 0 ? [{account: {data: {parsed: {info: {tokenAmount: {uiAmountString: String(held().get(p[0]))}}}}}}] : []}),
      getMultipleAccounts: () => ({value: p[0].map(a => p[1].encoding === 'jsonParsed' ? (L.owners.has(a) ? {owner: TOKEN, data: {parsed: {info: {owner: L.owners.get(a)}}}} : null) : C.bare?.includes(a) ? null : {owner: C.prog?.includes(a) ? PUMP : '1'.repeat(32)})}),
      getAccountInfo: () => ({value: {owner: TOKEN, data: {program: 'spl-token', parsed: {type: 'mint', info: {mintAuthority: null, freezeAuthority: null, decimals: 6, supply: '1000000000000000'}}}}}),
      getPriorityFeeEstimate: () => ({priorityFeeLevels: {low: 1000, medium: 5000, high: 20000, veryHigh: 100000}}), getSlot: () => slot,
    }[method];
    return {jsonrpc: '2.0', id, ...(result ? {result: result()} : {error: {message: 'method not found ' + method}})};
  }
  root.__replies = {gmgn, other, trades};
  root.__xhrReply = o => { let u; try { u = new URL(o.url); } catch (_) { return null; }
    if (u.hostname === 'gmgn.ai') return gmgn(u.pathname + u.search, o.data);
    if (/helius-rpc/.test(u.hostname) && world.chain) return rpc(o.data);
    return other(o.url, null); };
})(typeof window !== 'undefined' ? window : globalThis);
