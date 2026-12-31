// ==UserScript==
// @name         VolTrak Steroids 5.4.1
// @namespace    voltrak-alert
// @version      5.4.1
// @description  VolTrak calls from Discord open on pump.fun (or GMGN) with a live panel: GMGN holder data and trades (read-only), rug checks (dev, dev team, rat/insider tags, mint traps, top 10, launch block, funder), crash odds, team-selling alerts, a verdict bar (rules 5.4: tested on 8,553 pump.fun coins; it flags coins held by one team, coins that mostly strangers are buying and the odds of a crash, it does not pick winners) on top of the 4.3 baseline grade, Telegram pings, market-wide pump.fun activity, call backtest, and a coin monitor for GMGN and Photon lists. Hide it to a corner with Alt+V. Analysis only: it submits no trades (the quick-trade hotkeys press GMGN's own buttons and are off unless you turn them on).
// @match        https://discord.com/*
// @match        https://gmgn.ai/*
// @match        https://pump.fun/*
// @match        https://www.pump.fun/*
// @match        https://photon-sol.tinyastro.io/*
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_addValueChangeListener
// @grant        GM_xmlhttpRequest
// @grant        GM_setClipboard
// @grant        GM_notification
// @grant        GM_openInTab
// @grant        GM_addStyle
// @grant        unsafeWindow
// @connect      api.dexscreener.com
// @connect      api.geckoterminal.com
// @connect      mainnet.helius-rpc.com
// @connect      rpc.helius.xyz
// @connect      solana-mainnet.g.alchemy.com
// @connect      api.telegram.org
// @connect      gmgn.ai
// @connect      lite-api.jup.ag
// @connect      api.jup.ag
// @connect      api.rugcheck.xyz
// @noframes
// @run-at       document-start
// ==/UserScript==
/* CORE START — pure functions, also used by offline regression tests. */
const VTCore = (() => {
  'use strict';
  const RULES_VER = 5.4, RULES_NAME = '5.4.0'; // version of adjustScore + verdict; the number is saved with every graded call so records never mix rule sets
  // Limits of the 5.3 / 5.4 rules (see adjustScore): percent of supply, dollars, minutes and percent odds.
  const RISK = Object.freeze({team: 50, left: 5, perHolder: 1500, hintMc: 100000, hintMaxAge: 240, high: 75, low: 30, minVol5m: 5000, minMc: 10000, costHigh: 10, costBroken: 45});
  const MINT = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/, TRADE_CAP = 300;
  const number = v => v === null || v === undefined || v === '' ? null : Number.isFinite(+v) ? +v : null;
  function money(v) {
    const m = String(v || '').replace(/,/g, '').match(/\$?\s*(\d+(?:\.\d+)?)\s*([KMB])?/i);
    return m ? +m[1] * ({K: 1e3, M: 1e6, B: 1e9}[(m[2] || '').toUpperCase()] || 1) : null;
  }
  function parseAlert(text) {
    const title = String(text || '').match(/^\s*([^\n]+?)\s*\(\$([^\n)]+)\)(?:\s*[^\w\n].*)?\s*$/m);
    if (!title) return null;
    const tail = text.slice(title.index + title[0].length);
    // Prefer an explicitly labelled contract (or /token/ /coin/ link) so pool, creator or tx URLs earlier in the embed are never taken as the mint.
    const labelled = tail.match(/(?:^|\n)\s*(?:CA|Contract(?:\s+Address)?|Mint|Token(?:\s+Address)?)(?:\s*:\s*|\s+)[`'"]*([1-9A-HJ-NP-Za-km-z]{32,44})[`'"]*(?![1-9A-HJ-NP-Za-km-z])/i);
    const tokenUrl = !labelled && tail.match(/\/(?:token|coin)\/(?:[A-Za-z0-9]+_)?([1-9A-HJ-NP-Za-km-z]{32,44})(?![1-9A-HJ-NP-Za-km-z])/i);
    const stripped = labelled || tokenUrl ? '' : tail.replace(/https?:\/\/\S*\/(?:solana|lp|pair|pairs|pool|pools|account|address|tx|wallet)\/[1-9A-HJ-NP-Za-km-z]{32,88}/gi, ' ');
    const ca = labelled ? labelled[1] : tokenUrl ? tokenUrl[1] : stripped.match(/(?<![1-9A-HJ-NP-Za-km-z/])[1-9A-HJ-NP-Za-km-z]{32,44}(?![1-9A-HJ-NP-Za-km-z])/)?.[0];
    if (!ca) return null;
    const field = name => tail.match(new RegExp('(?:^|\\n)\\s*(?:' + name + ')(?:\\s*\\n\\s*|\\s*:\\s*)([^\\n]+)', 'i'));
    const mc = tail.match(/(?:^|\n)\s*(?:MC|Market\s*Cap)(?:\s*\n\s*|\s*:\s*)(\$?[\d.,]+\s*[KMB]?)/i);
    const liq = tail.match(/(?:^|\n)\s*(?:Liq(?:uidity)?)(?:\s*\n\s*|\s*:\s*)(\$[\d.,]+\s*[KMB]?)/i);
    const age = field('Age');
    const ageParts = age ? Array.from(age[1].matchAll(/(\d+(?:\.\d+)?)\s*([dhms])/gi)) : [];
    const bond = field('Bonding\\s+Curve');
    const volume = field('Volume\\s*\\(5M\\)');
    const holder = tail.match(/#1 holder:\s*([\d.]+)%/i);
    const clusters = Array.from(tail.matchAll(/Cluster\s+\d+\s*:\s*([\d.]+)%/gi), m => +m[1]);
    const count = label => { const m = tail.match(new RegExp(label + ':\\s*([\\d,]+)', 'i')); return m ? +m[1].replace(/,/g, '') : null; };
    const migrated = bond ? /not\s+migrated/i.test(bond[1]) ? false : /migrated/i.test(bond[1]) ? true : null : null;
    const curvePct = bond ? number(bond[1].match(/([\d.]+)\s*%/)?.[1]) : null;
    return {mint: ca, name: title[1].trim(), symbol: title[2].trim(), callMc: mc ? money(mc[1]) : null, callLiq: liq ? money(liq[1]) : null,
      ageSeconds: ageParts.length ? ageParts.reduce((t, m) => t + +m[1] * {s:1,m:60,h:3600,d:86400}[m[2].toLowerCase()], 0) : null,
      migrated, curvePct, volume5m: volume && /\$/.test(volume[1]) ? money(volume[1]) : null,
      partialVolume: !!(volume && /since launch|younger/i.test(volume[1])),
      conflict: !!(migrated === true && volume && /still on bonding curve/i.test(volume[1])),
      topHolder: holder ? +holder[1] : null, clusters,
      holders: count('Total Holders'), experienced: count('Experienced Traders'),
      bots: count('Bots/High-Risk'), fresh: count('Fresh Wallets'), snipers: count('Sniper Wallets')};
  }
  // The coin a page is showing. GMGN: /sol/token/<mint> (also with a language or a "pool_" prefix).
  // pump.fun: /coin/<mint>, /advanced/coin/<mint>, and the old bare /<mint>.
  function mintFromURL(value) {
    const s = String(value);
    const g = s.match(/^https:\/\/(?:www\.)?gmgn\.ai\/(?:[a-z]{2}(?:-[a-z]{2})?\/)?sol\/token\/([^/?#]+)\/?(?:[?#].*)?$/i);
    const p = g ? null : s.match(/^https:\/\/(?:www\.)?pump\.fun\/(?:[a-z]{2}(?:-[a-z]{2})?\/)?(?:(?:advanced\/)?coin\/)?([^/?#]+)\/?(?:[?#].*)?$/i);
    const id = g ? g[1].split('_').pop() : p ? p[1] : '';
    return MINT.test(id) ? id : null;
  }
  const gmgnURL = mint => { if (!MINT.test(mint)) throw Error('Invalid contract'); return 'https://gmgn.ai/sol/token/' + mint; };
  const pumpURL = mint => { if (!MINT.test(mint)) throw Error('Invalid contract'); return 'https://pump.fun/coin/' + mint; };
  // Where a coin can be opened. pump.fun only has pages for its own launches, and those addresses end in "pump";
  // every other coin (Bonk, Stonk.fun) opens on GMGN whatever the setting says.
  const coinSite = (mint, want) => want === 'pump' && /pump$/.test(String(mint)) ? 'pump' : 'gmgn';
  const coinURL = (mint, want) => coinSite(mint, want) === 'pump' ? pumpURL(mint) : gmgnURL(mint);
  // What Discord does with a new call. A coin tab on the wanted site that holds the receiver role takes it ('receiver').
  // With none, Discord opens the coin itself ('open'). misses = tabs it opened on the wanted site since a coin tab last
  // held the role; a tab that starts the script takes the role and clears the count. While the tab opened last is less
  // than 20 s old and has not started yet, a new call waits for it instead of opening a second tab ('opening'). After
  // 3 tabs in a row that never started, nothing more is opened ('paused'), with one more try every 30 min.
  // A coin the wanted site has no page for (Bonk or Stonk.fun with pump.fun wanted) always gets its own tab.
  // confirmMs: how long a tab has to sign for a call handed to it before Discord opens the call itself.
  const SPAWN = Object.freeze({gapMs: 20000, maxMiss: 3, retryMs: 1800000, confirmMs: 6000});
  function callPlan({alive, own, auto, sinceSpawn, misses}) {
    if (!auto) return 'off';
    if (alive) return 'receiver';
    if (!own) return 'open';
    if (misses > 0 && sinceSpawn <= SPAWN.gapMs) return 'opening';
    if (misses >= SPAWN.maxMiss && sinceSpawn <= SPAWN.retryMs) return 'paused';
    return 'open';
  }
  // A call for a coin the receiving site has no page for lands in a tab on the other site, and no tab holds the receiver
  // role there. For the call's first 3 minutes that tab does the record keeping a receiver would do (callDuty).
  // site = the tab's own site, want = where calls open, call = the newest call for the coin on screen.
  const DUTY_MS = 180000;
  function callDuty(site, want, mint, call, now) {
    if (!mint || !call || site === want || coinSite(mint, want) !== site) return false;
    const age = now - call.messageAt;
    return !call.historical && !call.manual && age >= 0 && age <= DUTY_MS;
  }
  const poolsFor = (rows, mint) => (Array.isArray(rows) ? rows : []).filter(p => p?.chainId === 'solana' && p.baseToken?.address === mint && number(p.priceUsd) > 0);
  // Deepest pool wins. The previous pool is kept only while it is at least half as deep, so a token that migrates
  // off its bonding curve moves to the new pool instead of staying pinned to the dead one.
  function selectPair(rows, mint, pinned) {
    const eligible = poolsFor(rows, mint);
    if (!eligible.length) return null;
    const liq = p => number(p.liquidity?.usd) || 0, best = eligible.reduce((a, b) => liq(b) > liq(a) ? b : a);
    const pin = eligible.find(p => p.pairAddress === pinned);
    return pin && liq(pin) >= liq(best) / 2 ? pin : best;
  }
  // Price, market cap and pool identity come from the selected pool. Swap counts, volume and liquidity are summed
  // over every indexed pool for the token, so flow on a second pool is not missed.
  function normalize(p, at, rows) {
    if (!p) return null;
    const all = rows ? poolsFor(rows, p.baseToken?.address) : [], list = all.length ? all : [p];
    const sum = f => list.reduce((t, x) => { const v = f(x); return v == null ? t : (t ?? 0) + v; }, null);
    const created = list.map(x => number(x.pairCreatedAt)).filter(v => v > 0);
    return {at, pair: p.pairAddress, dex: p.dexId, pools: list.length, price: number(p.priceUsd), symbol: typeof p.baseToken?.symbol === 'string' ? p.baseToken.symbol.slice(0, 20) : null,
      marketCap: number(p.marketCap) ?? number(p.fdv), fdv: number(p.fdv), liquidity: sum(x => number(x.liquidity?.usd)),
      buys5m: sum(x => number(x.txns?.m5?.buys)), sells5m: sum(x => number(x.txns?.m5?.sells)),
      volume5m: sum(x => number(x.volume?.m5)), volume1h: sum(x => number(x.volume?.h1)),
      priceChange5m: number(p.priceChange?.m5), pairCreatedAt: created.length ? Math.min(...created) : null,
      source: 'DEX Screener snapshot', sourceTime: null};
  }
  // GeckoTerminal token→pools response: the pool to read trades from when the DEX Screener pair id is unknown there.
  function gtPool(json, mint, preferred) {
    const rows = (Array.isArray(json?.data) ? json.data : []).filter(p => p?.attributes?.address);
    const base = rows.filter(p => p.relationships?.base_token?.data?.id === 'solana_' + mint);
    const list = base.length ? base : rows;
    return (list.find(p => p.attributes.address === preferred) || list[0])?.attributes.address || null;
  }
  // GeckoTerminal token→pools response → every pool whose base token is this mint, in GeckoTerminal's order.
  const gtPools = (json, mint) => (Array.isArray(json?.data) ? json.data : []).filter(p => p?.attributes?.address && p.relationships?.base_token?.data?.id === 'solana_' + mint).map(p => p.attributes.address);
  // Trades [{at, side, usd, wallet}] → 1m/5m buy/sell counts, USD and unique wallets (overall and per side).
  // complete(ms) says whether the source can be missing trades in that window.
  function windows(trades, now, complete) {
    const window = ms => {
      const w = trades.filter(t => now - t.at <= ms && t.at <= now + 5000), buys = w.filter(t => t.side === 'buy'), sells = w.filter(t => t.side === 'sell');
      const usd = list => list.reduce((s, t) => s + t.usd, 0);
      return {buys: buys.length, sells: sells.length, buyUsd: usd(buys), sellUsd: usd(sells),
        wallets: new Set(w.map(t => t.wallet).filter(Boolean)).size,
        buyWallets: new Set(buys.map(t => t.wallet).filter(Boolean)).size,
        sellWallets: new Set(sells.map(t => t.wallet).filter(Boolean)).size,
        complete: complete(ms)};
    };
    return {at: now, trades: trades.length, lastTradeAt: trades.length ? Math.max(...trades.map(t => t.at)) : null, m1: window(60000), m5: window(300000)};
  }
  // GeckoTerminal pool trades (latest ≤300 in 24h).
  function tradeFlow(rows, mint, now) {
    const trades = [];
    for (const row of Array.isArray(rows) ? rows : []) {
      const a = row?.attributes || row || {}, at = Date.parse(a.block_timestamp);
      const side = a.to_token_address === mint ? 'buy' : a.from_token_address === mint ? 'sell' : a.kind === 'buy' || a.kind === 'sell' ? a.kind : null;
      if (Number.isFinite(at) && side) trades.push({at, side, usd: number(a.volume_in_usd) || 0, wallet: a.tx_from_address || null});
    }
    const oldest = trades.reduce((m, t) => Math.min(m, t.at), Infinity);
    return windows(trades, now, ms => trades.length < TRADE_CAP || oldest <= now - ms);
  }
  // GMGN page websocket frame → {channel, items}. Items may be flat or carry their payload in `d`.
  function gmgnFrame(raw) {
    let msg;
    try { msg = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (_) { return null; }
    if (!msg || typeof msg.channel !== 'string') return null;
    const data = Array.isArray(msg.data) ? msg.data : msg.data && typeof msg.data === 'object' ? [msg.data] : [];
    return {channel: msg.channel, items: data.filter(x => x && typeof x === 'object').map(x => x.d && typeof x.d === 'object' && !Array.isArray(x.d) ? {...x, ...x.d} : x)};
  }
  const addrOf = x => x?.a || x?.address || x?.token_address || null;
  const WSOL_MINT = 'So11111111111111111111111111111111111111112';
  const millis = v => { const n = number(v); return n == null ? null : n < 1e12 ? n * 1000 : n; };
  // token_activity item → trade, or null for anything that is not a buy or sell.
  function gmgnTrade(x) {
    const side = {buy: 'buy', b: 'buy', sell: 'sell', s: 'sell'}[String(x?.e).toLowerCase()], at = millis(x?.t) ?? millis(x?.ts);
    if (!side || at == null) return null;
    const tags = [x.maker_tags, x.makerTags, x.maker_tag, x.tags].find(v => v != null);
    // The quote side is SOL only when GMGN says so (qad = quote mint). Pump coins can be paired with USDC, USDT or other
    // coins; their quote amount is not SOL and must never set the SOL price.
    const quoteMint = x.qad || null, quote = number(x.qa);
    const gasSol = number(x.g ?? x.gas_native ?? x.tx_fee), tipSol = number(x.tip_fee ?? x.priority_fee ?? x.jito_tip);
    const feeSol = gasSol != null || tipSol != null ? (gasSol || 0) + (tipSol || 0) : null;
    return {at, side, usd: number(x.au) || 0, sol: quoteMint === WSOL_MINT ? quote : null, quote, quoteMint, amount: number(x.ba), price: number(x.pu), wallet: x.m || null, hash: x.h || null, mint: addrOf(x), ex: x.ex || null,
      feeSol, feeUsd: number(x.gu ?? x.gas_usd),
      tags: Array.isArray(tags) ? tags.map(String) : typeof tags === 'string' && tags ? tags.split(',') : null};
  }
  // token_stat item → GMGN's own rolling windows (b/s = buy/sell count, bv/sv = buy/sell volume, v = volume, p = price then).
  function gmgnStat(x, at) {
    const w = k => ({buys: number(x['b' + k]), sells: number(x['s' + k]), buyUsd: number(x['bv' + k]), sellUsd: number(x['sv' + k]), volume: number(x['v' + k]), priceAgo: number(x['p' + k] ?? x['price_' + k])});
    const totalFeeSol = number(x.total_fee ?? x.total_fees ?? x.total_gas_fee ?? x.total_tx_fee ?? x.global_fee ?? x.tf);
    return {at, mint: addrOf(x), price: number(x.p) ?? number(x.pu) ?? number(x.price), totalFeeSol, m1: w('1m'), m5: w('5m'), h1: w('1h')};
  }
  // Live GMGN view for assess(): trades seen since the first live message (`since`) plus GMGN's token_stat rollup.
  // Priced trades require >= $1 (or >= 0.005 SOL) when available so a $0.01 dust swap on a thin side pool never spikes
  // or crashes the live price, market cap, ATH drawdown, or exit coach.
  function liveView(trades, stat, at, now, since, bots, supply = null) {
    if (!at) return null;
    const list = Array.isArray(trades) ? trades : [];
    const last = list.reduce((a, b) => !a || b.at >= a.at ? b : a, null);
    const real = list.filter(t => t.price > 0 && ((t.usd || 0) >= 1 || (t.sol || 0) >= 0.005));
    const priced = (real.length ? real : list.filter(t => t.price > 0)).sort((a, b) => a.at - b.at);
    const pLast = priced[priced.length - 1] || null;
    const price = pLast?.price > 0 && (!(stat?.price > 0) || pLast.at >= (stat.at ?? 0) - 2000) ? pLast.price : stat?.price ?? pLast?.price ?? null;
    const exHint = last?.ex || list.find(t => t?.ex)?.ex || '';
    const marketCap = price > 0 ? (supply > 0 ? price * supply : /pump|bonk|stonk/i.test(exHint) ? price * 1e9 : null) : null;
    const agoAt = (ms, minSpan) => {
      for (let i = priced.length - 1; i >= 0; i--) if (priced[i].at <= now - ms) return priced[i].price;
      return priced[0] && now - priced[0].at >= minSpan ? priced[0].price : null;
    };
    const high = priced.reduce((m, t) => t.price > m ? t.price : m, 0);
    return {at, stat, flow: list.length ? windows(list, now, ms => since <= now - ms) : null, price, marketCap, last,
      m1PriceAgo: agoAt(60000, 15000), m5PriceAgo: agoAt(300000, 90000), highPrice: high > 0 ? high : null,
      organic: bots?.organic?.length ? windows(bots.organic, now, ms => since <= now - ms) : null, botShare: bots?.botShare ?? null};
  }
  function assess(call, s, now, error, flow, live) {
    // risks block the state (CAUTION); flags are call-time review notes shown next to the live state.
    const reasons = [], risks = [], flags = [], missing = [];
    if (call?.conflict) risks.push('Alert has conflicting migration/volume fields');
    if (call?.holders > 0 && (call.fresh != null || call.bots != null)) reasons.push([call.fresh != null && Math.round(call.fresh/call.holders*100) + '% fresh-wallet', call.bots != null && Math.round(call.bots/call.holders*100) + '% bot/high-risk'].filter(Boolean).join(' and ') + ' labels of ' + call.holders + ' holders at call; categories can overlap');
    if (!call?.clusters?.length) missing.push('Call-time wallet clusters missing');
    const fresh = (x, ms) => !!x && now - x.at <= ms && x.at <= now + 1000;
    const L = fresh(live, 15000) ? live : null, st = L && fresh(L.stat, 15000) ? L.stat : null, lf = L?.flow || null, lo = L?.organic || null;
    const f = fresh(flow, 30000) ? flow : null, dex = !error && fresh(s, 30000) ? s : null;
    if (!st && !lf && !f) missing.push('1m trade flow unavailable');
    if (!lf && !f) missing.push('Unique trading wallets unavailable');
    if (!dex && !st && !lf) {
      return {state:'UNKNOWN', side:'NO CURRENT SNAPSHOT', share:null, basis:null, risks, flags, missing,
        reasons:[error || (s ? 'Snapshot fetch is stale' : 'No live or indexed data yet'), ...reasons]};
    }
    if (error) missing.push(error);
    // Gauge source, best first: bot-free live 1m trades (10+ trades, or 6+ trades with $150+ real volume), bot-free 5m
    // trades when bots are 35%+ of volume (so heavy wash bots never pull the 1m gauge back to 50%), GMGN's 1m rollup,
    // live 1m trades, GeckoTerminal 1m, GMGN 5m, DEX Screener 5m swap counts.
    const usdShare = (w, min, minUsd = 0) => {
      if (!w) return null;
      const n = (w.buys || 0) + (w.sells || 0), vol = (w.buyUsd || 0) + (w.sellUsd || 0);
      return vol > 0 && (n >= min || minUsd > 0 && n >= 6 && vol >= minUsd) ? 100 * (w.buyUsd || 0) / vol : null;
    };
    const dexWindow = dex && {buys: dex.buys5m, sells: dex.sells5m};
    const botHeavy = (L?.botShare ?? 0) >= 35;
    const pick = [
      [lo ? usdShare(lo.m1, 10, 150) : null, lo?.m1.complete ? 'organic 1m trades ($, bots excluded)' : 'organic trades since open ($, bots excluded)', 1, lo?.m1],
      [botHeavy && lo ? usdShare(lo.m5, 10) : null, lo?.m5.complete ? 'organic 5m trades ($, bots excluded)' : 'organic trades since open ($, bots excluded)', 5, lo?.m5],
      [st ? usdShare(st.m1, 10) : null, 'GMGN 1m $ volume', 1, st?.m1],
      [lf ? usdShare(lf.m1, 10, 150) : null, lf?.m1.complete ? 'live 1m trades ($)' : 'live trades since open ($)', 1, lf?.m1],
      [f ? usdShare(f.m1, 10) : null, 'GeckoTerminal 1m $ volume', 1, f?.m1],
      [st ? usdShare(st.m5, 1) : null, 'GMGN 5m $ volume', 5, st?.m5],
      [dex && dex.buys5m >= 0 && dex.sells5m >= 0 && dex.buys5m + dex.sells5m > 0 ? 100 * dex.buys5m / (dex.buys5m + dex.sells5m) : null, 'DEX Screener 5m swap count', 5, dexWindow],
    ].find(o => o[0] != null);
    const share = pick ? pick[0] : null, basis = pick ? pick[1] : null;
    const side = share === null ? 'UNKNOWN' : share >= 60 ? 'BUY SIDE' : share <= 40 ? 'SELL SIDE' : 'MIXED';
    if (share != null) reasons.push(Math.round(share) + '% of ' + basis + ' is buys; not a win probability');
    if (pick?.[2] === 5 && (pick[3].buys || 0) + (pick[3].sells || 0) < 20) risks.push('Fewer than 20 swaps in the 5m window; weak sample');
    // Momentum: GMGN's p1m/p5m when valid, else live trade-derived 1m/5m price ago, else DEX Screener 5m change.
    const price = L?.price ?? dex?.price ?? null, change = ago => price > 0 && ago > 0 && price / ago < 50 && ago / price < 50 ? (price/ago - 1) * 100 : null, pct = v => (v >= 0 ? '+' : '') + v.toFixed(1) + '%';
    const m1Change = change(st?.m1.priceAgo) ?? change(L?.m1PriceAgo), m5Change = change(st?.m5.priceAgo) ?? change(L?.m5PriceAgo) ?? dex?.priceChange5m ?? null;
    const momentum = pick?.[2] === 1 && m1Change != null ? m1Change : m5Change ?? m1Change;
    if (m1Change != null) reasons.push('1m price change ' + pct(m1Change));
    if (m5Change != null) reasons.push('5m price change ' + pct(m5Change));
    if (lo) reasons.push('Organic (bot-like trades excluded): ' + lo.m1.buys + ' buys / ' + lo.m1.sells + ' sells from ' + lo.m1.wallets + ' wallets in 1m');
    if (L?.botShare >= 40) flags.push('Bot-like trades are ' + Math.round(L.botShare) + '% of recent $ volume: volume and trade counts overstate demand');
    const bw = (lo?.m1.buys >= 8 ? lo.m1 : lf?.m1) || null;
    if (bw && bw.buys >= 12 && bw.buyWallets > 0 && bw.buys / bw.buyWallets >= 4.5) flags.push('Split-order buying: ' + bw.buys + ' buys from only ' + bw.buyWallets + ' wallet' + (bw.buyWallets === 1 ? '' : 's') + ' in 1m');
    if (lf) reasons.push('Live trades: ' + lf.m1.buys + ' buys / ' + lf.m1.sells + ' sells from ' + lf.m1.wallets + ' wallets in 1m' + (lf.m1.complete ? '' : ' (listening under 1m)'));
    else if (f) reasons.push('1m trades: ' + f.m1.buys + ' buys / ' + f.m1.sells + ' sells from ' + f.m1.wallets + ' wallets' + (f.m1.complete ? '' : ' (partial: feed returns latest 300)'));
    const lastAt = lf?.lastTradeAt ?? f?.lastTradeAt;
    if (lastAt) reasons.push('Last trade ' + Math.max(0, Math.round((now-lastAt)/1000)) + 's ago');
    const mc = L?.marketCap ?? dex?.marketCap;
    if (call?.callMc > 0 && mc > 0) {
      const move = (mc/call.callMc-1)*100;
      reasons.push(pct(move) + ' market-cap change since alert (' + (L?.marketCap ? 'live price × supply' : 'provider definitions may differ') + ')');
    }
    if (dex) {
      if (dex.pairCreatedAt && now-dex.pairCreatedAt < 300000 && basis?.startsWith('DEX')) reasons.push('Pool younger than 5m: this window is partial');
      if (dex.liquidity == null) missing.push('Indexed liquidity missing');
      else if (dex.liquidity <= 0) risks.push('No positive indexed liquidity');
    } else missing.push('No DEX Screener pool yet: liquidity unknown');
    reasons.push(L ? 'Live from GMGN\'s own page feed' : (dex?.pools > 1 ? 'DEX flow summed over ' + dex.pools + ' indexed pools' : 'Single indexed pool') + '; upstream update delay is unknown');
    const shallowDip = m5Change != null && m5Change >= 15 && m1Change != null && m1Change > -6 && share > 30;
    const state = risks.length ? 'CAUTION' : share === null ? 'UNKNOWN' : side === 'SELL SIDE' && momentum < 0 && !shallowDip ? 'FADE / REVIEW EXIT' : (side === 'BUY SIDE' || (share >= 57 && (m5Change ?? 0) >= 15)) && momentum > 0 ? 'WATCH BUY SETUP' : 'WAIT';
    return {state,side,share,basis,window:pick?.[3]||null,reasons,risks,flags,missing,momentum,m1Change,m5Change,momentumWindow:momentum==null?null:momentum===m1Change?'1m':'5m'};
  }
  // Adds alerts to the saved list and keeps the newest `cap` by alert time, newest first: loading old alerts never pushes out newer ones.
  function mergeCalls(all, list, cap) {
    const have = new Set(all.map(c => c.id)), fresh = list.filter(c => !have.has(c.id) && have.add(c.id));
    const next = [...fresh, ...all].sort((a, b) => b.messageAt - a.messageAt).slice(0, cap), kept = new Set(next);
    return {list: next, added: fresh.filter(c => kept.has(c)).length};
  }
  // ---- Backtest: score past calls from 1m candles ----
  function candles(list) {
    return (Array.isArray(list) ? list : []).map(r => ({t: millis(r?.[0]), o: number(r?.[1]), h: number(r?.[2]), l: number(r?.[3]), c: number(r?.[4]), v: number(r?.[5]) || 0}))
      .filter(k => k.t != null && k.o > 0 && k.h > 0 && k.l > 0 && k.c > 0).sort((a, b) => a.t - b.t);
  }
  function mergeCandles(lists) {
    const byMinute = new Map();
    for (const list of lists) for (const k of list) { const o = byMinute.get(k.t); if (!o || k.v > o.v) byMinute.set(k.t, k); }
    return [...byMinute.values()].sort((a, b) => a.t - b.t);
  }
  const STALE_MARK_MIN = 15;
  function scoreCall(cs, alertAt, opt = {}) {
    const tp = opt.tp ?? 100, sl = opt.sl ?? -50, horizon = opt.horizon ?? 120, at = alertAt + (opt.delay ?? 0) * 60000;
    if (opt.dataEnd != null && opt.dataEnd < alertAt + horizon * 60000) return {status: 'incomplete'};
    const early = opt.earlyExit ?? null, cautious = opt.fill === 'cautious', trail = opt.trail ?? null;
    const minute = Math.floor(at / 60000) * 60000, end = alertAt + horizon * 60000, i0 = cs.findIndex(k => k.t >= minute);
    if (i0 < 0 || cs[i0].t - at > 5 * 60000) return {status: 'no-trades'};
    const own = cs[i0].t === minute, entry = opt.entryPrice > 0 ? opt.entryPrice : own ? cs[i0].c : cs[i0].o, path = cs.slice(own ? i0 + 1 : i0).filter(k => k.t < end);
    const pct = p => (p / entry - 1) * 100, stop = entry * (1 + sl / 100), target = entry * (1 + tp / 100);
    let peak = entry, peakAt = at, trough = entry, troughAt = at, outcome = 'open', exitKind = null, ret = null, outcomeAt = null, checked = early == null, held = entry;
    for (const k of path) {
      if (k.h > peak) { peak = k.h; peakAt = k.t; }
      if (k.l < trough) { trough = k.l; troughAt = k.t; }
      if (outcome !== 'open') continue;
      const floor = trail && pct(held) >= trail.arm ? Math.max(stop, held * (1 - trail.drop / 100)) : stop;
      if (k.l <= floor) { exitKind = floor > stop ? 'trail' : 'stop'; outcome = floor > stop ? 'exit' : 'loss'; ret = pct(cautious ? Math.min(floor, k.o, k.c) : Math.min(floor, k.o)); outcomeAt = k.t; }
      else if (cautious ? k.c >= target || k.h >= target * 1.1 : k.h >= target) { exitKind = 'target'; outcome = 'win'; ret = tp; outcomeAt = k.t; }
      else if (!checked && k.t + 60000 >= at + early * 60000) { checked = true; if (k.c <= entry) { exitKind = 'early'; outcome = 'exit'; ret = pct(k.c); outcomeAt = k.t; } }
      held = Math.max(held, k.h);
    }
    if (outcome === 'open' && !path.some(k => k.t > cs[i0].t)) return {status: 'no-exit', entry};
    const priceAt = min => { let p = entry; for (const k of path) { if (k.t + 60000 <= at + min * 60000) p = k.c; else break; } return pct(p); };
    const rEnd = priceAt((end - at) / 60000), lastT = path.length ? path[path.length - 1].t + 60000 : at, markAge = Math.max(0, (end - lastT) / 60000);
    const exit = exitKind || (markAge > STALE_MARK_MIN ? 'stale-mark' : 'mark');
    return {status: 'scored', entry, outcome, exit, ret: ret ?? rEnd, outcomeMin: outcomeAt == null ? null : (outcomeAt - at) / 60000, exitAgeMin: outcomeAt != null ? 0 : markAge,
      peakPct: pct(peak), peakMin: (peakAt - at) / 60000, troughPct: pct(trough), troughMin: (troughAt - at) / 60000,
      r1: priceAt(1), r2: priceAt(2), r3: priceAt(3), r5: priceAt(5), r10: priceAt(10), r15: priceAt(15), r30: priceAt(30), r60: priceAt(60), rEnd};
  }
  function preAlert(cs, alertAt, covered) {
    const minute = Math.floor(alertAt / 60000) * 60000, before = cs.filter(k => k.t < minute), last = before[before.length - 1];
    if (!last) return {close: null, runUp15: null};
    const first = covered ? before.find(k => k.t >= minute - 15 * 60000) : null;
    return {close: last.c, runUp15: first ? (last.c / first.o - 1) * 100 : null};
  }
  const SPEED_AT = [2, 5, 10, 15, 30, 60];
  function pricePath(rows, alertAt) {
    const ok = (rows || []).filter(r => r && r.sol >= 0.02 && r.amount > 0 && Number.isFinite(r.at)).sort((a, b) => a.at - b.at);
    const vwap = (from, to) => { let s = 0, a = 0; for (const r of ok) if (r.at >= from && r.at < to) { s += r.sol; a += r.amount; } return a > 0 && s >= 0.05 ? s / a : null; };
    const lastBefore = t => { let any = null, i = ok.length - 1; while (i >= 0 && ok[i].at >= t) i--;
      while (i >= 0) { const sec = ok[i].at; let sol = 0, amt = 0; while (i >= 0 && ok[i].at === sec) { sol += ok[i].sol; amt += ok[i].amount; i--; } if (sol >= 0.05) return sol / amt; any = any ?? sol / amt; }
      return any; };
    const at = t => vwap(t, t + 3000) ?? lastBefore(t);
    const pre = vwap(alertAt - 10000, alertAt) ?? lastBefore(alertAt);
    if (!(pre > 0)) return null;
    const pct = {}, entry = {};
    for (const s of SPEED_AT) {
      const t = alertAt + s * 1000, p = at(t), end = (Math.floor(t / 60000) + 1) * 60000, close = lastBefore(end), ratio = p > 0 && close > 0 ? p / close : null;
      pct[s] = p > 0 ? (p / pre - 1) * 100 : null;
      entry[s] = ratio > 0.2 && ratio < 5 ? ratio : null;
    }
    return {pre, pct, entry, n: ok.filter(r => r.at >= alertAt && r.at < alertAt + 60000).length};
  }
  function position(rows, price, latest = false) {
    const list = (rows || []).filter(t => t && (t.side === 'buy' || t.side === 'sell') && t.usd > 0 && tradeTokens(t) > 0 && Number.isFinite(t.at))
      .sort((a, b) => a.at - b.at || (b.side === 'buy') - (a.side === 'buy') || tradeTokens(a) - tradeTokens(b) || a.usd - b.usd);
    let tokIn = 0, tokOut = 0, usdIn = 0, usdOut = 0, entryAt = null, last = null, n = 0, partial = false;
    for (const t of list) {
      const tok = tradeTokens(t), left = tokIn - tokOut;
      if (t.side === 'buy') {
        if (latest && tokIn > 0 && left <= tokIn * 0.01) { tokIn = tokOut = usdIn = usdOut = n = 0; entryAt = null; partial = false; }
        tokIn += tok; usdIn += t.usd; entryAt = entryAt ?? t.at;
      } else {
        if (!(tokIn > 0)) continue;
        const part = left > tokIn * 1e-12 ? Math.min(1, left / tok) : 0;
        if (part < 0.98) partial = true;
        if (!part) continue;
        tokOut += tok * part; usdOut += t.usd * part;
      }
      n++; last = t.at;
    }
    if (!(usdIn > 0) || !(tokIn > 0)) return null;
    const held = Math.max(0, tokIn - tokOut), avg = usdIn / tokIn, open = held > tokIn * 0.01, value = price > 0 ? held * price : null;
    return {n, entryAt, last, usdIn, usdOut, avg, held, heldFrac: held / tokIn, open, partial, mark: price > 0 ? (price / avg - 1) * 100 : null,
      pnl: !open ? (usdOut / usdIn - 1) * 100 : value == null ? null : ((value + usdOut) / usdIn - 1) * 100};
  }
  const breakeven = (tp, sl, cost = 0) => 100 * (cost - sl) / (tp - sl);
  const median = a => { const s = a.filter(Number.isFinite).sort((x, y) => x - y), m = s.length >> 1; return !s.length ? null : s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  function wilson(wins, n, z = 1.96) {
    if (!n) return [null, null];
    const p = wins / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
    return [100 * Math.max(0, c - h), 100 * Math.min(1, c + h)];
  }
  function summarize(scores, cost = 0) {
    const n = scores.length, wins = scores.filter(s => s.outcome === 'win').length, losses = scores.filter(s => s.outcome === 'loss').length, [lo, hi] = wilson(wins, n);
    const ev = n ? scores.reduce((t, s) => t + s.ret, 0) / n - cost : null, sd = n > 1 ? Math.sqrt(scores.reduce((t, s) => t + (s.ret - cost - ev) ** 2, 0) / (n - 1)) : null;
    return {n, wins, losses, open: n - wins - losses, winRate: n ? 100 * wins / n : null, lo, hi, ev, sd,
      evLo: sd == null ? null : ev - 1.96 * sd / Math.sqrt(n), evHi: sd == null ? null : ev + 1.96 * sd / Math.sqrt(n), medianPeak: median(scores.map(s => s.peakPct))};
  }
  function zFor(p) {
    const erf = x => { const t = 1 / (1 + 0.3275911 * Math.abs(x)), y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x); return x < 0 ? -y : y; };
    let lo = 0, hi = 10;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (0.5 * (1 - erf(m / Math.SQRT2)) > p) lo = m; else hi = m; }
    return (lo + hi) / 2;
  }
  function tFor(p, df) {
    const z = zFor(p), z3 = z ** 3, z5 = z ** 5, z7 = z ** 7;
    return z + (z3 + z) / (4 * df) + (5 * z5 + 16 * z3 + 3 * z) / (96 * df * df) + (3 * z7 + 19 * z5 + 17 * z3 - 15 * z) / (384 * df ** 3);
  }
  const g43 = c => c.gm?.v >= 2 && gmBase(c.gm) ? c.gm : null;
  const FEATURES = [
    ['Largest cluster', c => c.clusters?.length ? Math.max(...c.clusters) : null, [10, 20, 30], '%'],
    ['Bot/high-risk share', c => c.holders > 0 && c.bots != null ? 100 * c.bots / c.holders : null, [20, 40], '%'],
    ['Fresh-wallet share', c => c.holders > 0 && c.fresh != null ? 100 * c.fresh / c.holders : null, [20, 40], '%'],
    ['Top holder', c => c.topHolder, [3, 5], '%'],
    ['Market cap at call', c => c.callMc, [10000, 20000, 50000], '$'],
    ['Age at call', c => c.ageSeconds == null ? null : c.ageSeconds / 60, [5, 15, 60], 'm'],
    ['Holders', c => c.holders, [100, 300, 1000], ''],
    ['Experienced traders', c => c.experienced, [1, 5], ''],
    ['Sniper wallets', c => c.snipers, [1], ''],
    ['Migrated at call', c => c.migrated == null ? null : +c.migrated, [1], 'bool'],
    ['Hour of call (UTC)', c => Number.isFinite(c.messageAt) ? new Date(c.messageAt).getUTCHours() : null, [6, 12, 18], ':00'],
    ['Move into entry', c => c.entryMove, [0, 10, 25], '%', 1],
    ['Run-up in the 15 min before the alert', c => c.runUp15, [0, 50, 200], '%', 1],
    ['Top 10 holders at call (excl. curve/pool)', c => c.rug?.top10 ?? null, [15, 25, 35], '%'],
    ['Dev holding at call', c => c.rug?.devPct ?? null, [1, 5, 20, 50], '%', 1],
    ['Market cap per holder at the call', c => c.callMc > 0 && c.holders > 0 ? c.callMc / c.holders : null, [150, 500, 1500], '$', 1],
    ['Dev sold or moved tokens before the call', c => c.rug?.devSold == null ? null : +c.rug.devSold, [1], 'bool'],
    ['Launch-block buyers besides the dev', c => c.rug?.launchBuyers ?? null, [1, 4], ''],
    ['Supply bought in the launch block', c => c.rug?.launchPct ?? null, [5, 15, 30], '%'],
    ['Dev or its funder on an earlier call', c => c.rug?.seen == null ? null : +c.rug.seen, [1], 'bool'],
    ['Live grade at the call (4.3 rules)', c => g43(c)?.code ?? null, [1, 2], 'grade', 1],
    ['Risk score at the call', c => g43(c)?.risk ?? null, [-3, -1, 0], ''],
    ['Demand score at the call', c => g43(c)?.demand ?? null, [-1, 0, 1], ''],
    ['Entry score at the call', c => g43(c)?.entry ?? null, [-2, -1, 0], ''],
    ['Data confidence at the call', c => ({high: 0, medium: 1, low: 2})[g43(c)?.conf] ?? null, [1, 2], 'conf'],
    ['Round trip at your size (Jupiter)', c => c.gm?.exitCost ?? null, [5, 10, 25], '%', 1],
    ['First 70 buyers still holding', c => c.gm?.retention ?? null, [25, 50, 75], '%'],
    ['Holders at 2×+ profit (by supply)', c => c.gm?.profitShare ?? null, [25, 50], '%'],
    ['Move since the call when graded', c => c.gm?.move ?? null, [25, 100], '%'],
    ['Insider bag at the call', c => c.gm?.insiderHold ?? null, [15, 25, 40], '%'],
    ['Bundlers hold at the call', c => c.gm?.bundlerPct ?? null, [10, 20], '%'],
    ['Real traders (app buyers) at the call', c => c.gm?.platformRate ?? null, [20, 50], '%'],
    ['Fresh wallets at the call', c => c.gm?.freshRate ?? null, [20, 40], '%'],
    ['Dev launches', c => c.gm?.launches ?? null, [10, 50], ''],
    ['Volume / MC (1h) at the call', c => c.gm?.volMc ?? null, [3, 10], '×'],
    ['Smart money at the call', c => c.gm?.smart ?? null, [1, 3], ''],
    ['Verdict at the call (current rules)', c => c.gm?.x49?.rulesVer === RULES_VER ? ({clear: 0, low: 0, crash: 1, strangers: 1, quiet: 2, data: 2, cost: 2, trap: 3, team: 3})[c.gm.x49.kind] ?? null : null, [1, 2, 3], 'verdict', 1],
    ['Crash odds at the call', c => c.gm?.x49?.odds ?? null, [30, 50, 75], '%', 1],
    ['Dev side at the call', c => c.gm?.x49?.team ?? null, [5, 20, 50], '%', 1],
    ['Known buyers at the call, against your usual', c => c.gm?.x49?.crowdUsual > 0 && c.gm.x49.crowd != null ? c.gm.x49.crowd / c.gm.x49.crowdUsual : null, [0.6, 1.2], '×', 1],
    ['Verdict at the call (older rule sets, mixed)', c => c.gm?.x49 && c.gm.x49.rulesVer !== RULES_VER ? ({buy: 0, clear: 0, wait: 1, avoid: 2, dump: 3})[c.gm.x49.verdict] ?? null : null, [1, 2, 3], 'verdict52'],
    ['Holding bundle at the call (rules before 5.3)', c => c.gm?.x49?.holding == null ? null : +c.gm.x49.holding, [1], 'bool'],
    ['Untagged stealth bundles at the call', c => c.gm?.x49?.stealth ?? null, [3, 10], '%'],
    ['Smart money holding minus dumping', c => c.gm?.x49?.smartNet ?? null, [0, 1], ''],
    ['Same-size buys at the call', c => c.gm?.x49 ? +!!c.gm.x49.clone : null, [1], 'bool'],
    ['Top buyer share of the last minute', c => c.gm?.x49?.top1 ?? null, [40, 65], '%'],
    ['Launchpad at the call', c => ({pump: 0, bonk: 1, stonk: 2, other: 3})[c.gm?.x49?.pad] ?? null, [1, 2, 3], 'pad'],
  ];
  const edgeLabel = (v, unit) => unit === '$' ? '$' + (v >= 1000 ? v / 1000 + 'K' : v) : v + unit;
  function bucketOf(v, cuts, unit) {
    if (unit === 'bool') return v >= cuts[0] ? 'yes' : 'no';
    if (unit === 'grade') return v < 1 ? 'clean' : v < 2 ? 'risky' : 'avoid';
    if (unit === 'conf') return v < 1 ? 'high' : v < 2 ? 'medium' : 'low';
    if (unit === 'pad') return ['pump', 'bonk', 'stonk', 'other'][Math.min(3, Math.max(0, Math.round(v)))];
    if (unit === 'verdict') return v < 1 ? 'no trap signs' : v < 2 ? 'high crash or dump risk' : v < 3 ? 'quiet, costly or no data' : 'stay away';
    if (unit === 'verdict52') return v < 1 ? 'buy or no trap signs' : v < 2 ? 'wait' : v < 3 ? 'avoid' : 'dump';
    const i = cuts.findIndex(x => v < x);
    if (i === 0) return unit === '' && cuts[0] === 1 ? '0' : '<' + edgeLabel(cuts[0], unit);
    if (i < 0) return '≥' + edgeLabel(cuts[cuts.length - 1], unit);
    return edgeLabel(cuts[i - 1], unit) + '–' + edgeLabel(cuts[i], unit);
  }
  function backtestReport(items, cost = 0) {
    const scores = items.map(i => i.score), all = summarize(scores, cost);
    const sums = list => list.reduce((a, s) => [a[0] + s.ret, a[1] + s.ret * s.ret], [0, 0]), T = sums(scores);
    const features = FEATURES.map(([name, get, cuts, unit, primary]) => {
      const order = [bucketOf(-Infinity, cuts, unit), ...cuts.map(x => bucketOf(x, cuts, unit)), 'unknown'], groups = new Map(order.map(l => [l, []]));
      for (const i of items) { const v = get(i.call); groups.get(v == null || !Number.isFinite(v) ? 'unknown' : bucketOf(v, cuts, unit)).push(i.score); }
      return {name, primary: !!primary, rows: order.map(label => ({label, list: groups.get(label), ...summarize(groups.get(label), cost)})).filter(r => r.n)};
    });
    const testable = r => r.label !== 'unknown' && r.n >= 15 && all.n - r.n >= 15;
    const count = prim => features.filter(f => f.primary === prim).reduce((n, f) => n + f.rows.filter(testable).length, 0), tested = {primary: count(true), explore: count(false)};
    for (const f of features) { const p = (f.primary ? 0.02 : 0.005) / Math.max(1, f.primary ? tested.primary : tested.explore); f.rows = f.rows.map(({list, ...r}) => {
      let diff = null, t = null, bar = null;
      if (testable(r)) {
        const [s, q] = sums(list), n2 = all.n - r.n, m1 = s / r.n, m2 = (T[0] - s) / n2;
        const ss1 = Math.max(0, q - r.n * m1 * m1), ss2 = Math.max(0, T[1] - q - n2 * m2 * m2), a = ss1 / (r.n - 1) / r.n, b = ss2 / (n2 - 1) / n2;
        const pooledV = (ss1 + ss2) / (r.n + n2 - 2) * (1 / r.n + 1 / n2);
        const se = Math.sqrt(Math.max(a + b, pooledV));
        const welchDf = a + b > 0 ? (a + b) ** 2 / (a * a / (r.n - 1) + b * b / (n2 - 1)) : r.n + n2 - 2;
        const df = Math.min(welchDf, r.n + n2 - 2);
        diff = m1 - m2; t = se > 0 ? diff / se : diff ? Math.sign(diff) * Infinity : 0; bar = tFor(p, Math.max(2, df));
      }
      return {...r, few: r.n < 15, diff, t, bar, standsOut: t != null && Math.abs(t) > bar ? t > 0 ? 'above' : 'below' : null};
    }); }
    const within = m => scores.length ? 100 * scores.filter(s => s.peakMin <= m).length / scores.length : null;
    return {all, features, tested, timing: {r5: median(scores.map(s => s.r5)), r15: median(scores.map(s => s.r15)), r60: median(scores.map(s => s.r60)),
      peakMin: median(scores.map(s => s.peakMin)), peakWithin5: within(5), peakWithin15: within(15), peakWithin60: within(60)}};
  }
  // ---- Volume bots: wash-trading and bump-bot patterns in per-trade rows ----
  const VB = Object.freeze({fastSec: 10, suspectSec: 60, flatTol: 0.04, tokFrac: 0.8, churnN: 6, churnNet: 0.15, microUsd: 3, microN: 3, buyerUsd: 15,
    heavyTt: 100, heavyAny: 300, heavyFlat: 0.7, lifeTt: 25, lifeFlat: 0.85, mirrorSec: 3, mirrorTol: 0.005, dustUsd: 3, dustSol: 0.022, bumpN: 3, bumpTt: 10, bumpTtUsd: 1});
  const APP_TAG = /^(gmgn|gmgn_go|axiom|photon|padre|trojan|bullx|maestro|bonkbot|banana|bloom|nova|pepeboost|ave|okx|binance|fomo_app|tg_bot|moonshot)/i;
  const WASH_TAG = /wash|volume_bot|bump_bot|maker_bot/i, MEV_TAG = /sandwich|mev|arbitrage|arb_bot|jito_bot/i;
  const BOT_RULES = ['washTag', 'mev', 'heavy', 'lifeChurn', 'bump', 'txWash', 'washRing', 'mirror', 'fastTrip', 'churn', 'slowTrip'];
  const BOT_SURE = new Set(['washTag', 'mev', 'bump', 'txWash', 'washRing', 'fastTrip']);
  function gmgnMaker(x) {
    const w = x?.m ?? x?.maker;
    if (!w) return null;
    const list = v => Array.isArray(v) ? v.map(String) : typeof v === 'string' && v ? v.split(',') : [];
    return {wallet: w, at: millis(x.t ?? x.timestamp) ?? 0, tags: list(x.ts ?? x.maker_tags), tokenTags: list(x.tts ?? x.maker_token_tags), eventTags: list(x.maker_event_tags),
      tt: number(x.tt ?? x.total_trade), bought: number(x.hba ?? x.history_bought_amount), sold: number(x.hsa ?? x.history_sold_amount), bal: number(x.b ?? x.balance)};
  }
  function gmgnApiTrade(x) {
    const side = {buy: 'buy', sell: 'sell'}[String(x?.event).toLowerCase()], at = millis(x?.timestamp);
    if (!side || at == null) return null;
    const quoteMint = x.quote_address || null, quote = number(x.quote_amount);
    const gasSol = number(x.gas_native ?? x.tx_fee), tipSol = number(x.tip_fee ?? x.priority_fee ?? x.jito_tip);
    const feeSol = gasSol != null || tipSol != null ? (gasSol || 0) + (tipSol || 0) : null;
    return {at, side, usd: number(x.amount_usd) || 0, sol: quoteMint === WSOL_MINT ? quote : null, quote, quoteMint, amount: number(x.base_amount), price: number(x.price_usd), wallet: x.maker || null,
      feeSol, feeUsd: number(x.gas_usd),
      hash: x.tx_hash || null, mint: x.token_address || null, ex: null, tags: null, src: 'api'};
  }
  // One key per trade, so the same trade is never listed twice. A row from GMGN's list without a transaction hash
  // falls back to time + side + wallet + size; with neither a hash nor a wallet it cannot be told apart: no key.
  const tradeKey = t => t.hash ? t.hash + ':' + t.side + ':' + t.wallet + ':' + t.amount : t.src === 'api' && t.wallet ? 'n:' + t.at + ':' + t.side + ':' + t.wallet + ':' + t.amount : null;
  // One page of GMGN's trade list (newest first) against the trades a tab already holds (`known` keys) and the ones
  // taken from earlier pages of the same read (`seen`). `edge` is the oldest moment the tab keeps: a row before it is
  // never added and ends the read, because everything the tab keeps is then covered (5.2.1 added such rows again after
  // every clean-up, so a slow coin's list kept switching between its last 50 trades and its last 6 minutes).
  // met = a trade already held was reached, so nothing was missed since the last read. A row with no key is skipped.
  function tradePage(rows, known, seen, edge) {
    const fresh = []; let joined = false, met = false, oldest = null;
    for (const t of Array.isArray(rows) ? rows : []) {
      if (!t || !Number.isFinite(t.at)) continue;
      const key = tradeKey(t);
      if (key && known.has(key)) { joined = met = true; continue; }
      if (t.at < edge) { joined = true; continue; }
      oldest = Math.min(oldest ?? t.at, t.at);
      if (!key || seen.has(key)) continue;
      seen.add(key); fresh.push(t);
    }
    return {fresh, joined, met, oldest};
  }
  // From when the kept list is whole after a read started at `now` (r = the pages' results put together). A read that
  // ran out of pages before it met a held trade or the window's edge is whole only from its oldest row. One that
  // reached the edge without meeting a held trade is whole from that edge when it is the first read, or the one before
  // it is older than the window (`keep` ms); otherwise the earlier reads already cover what lies before the edge.
  function tradeSince(first, r, lastAt, now, keep) {
    if (!r.joined) return r.oldest != null ? Math.max(first || 0, r.oldest) : first || 0;
    if (!r.met && (!lastAt || now - lastAt > keep)) return Math.max(first || 0, now - keep);
    return first || 0;
  }
  function tradeFeeStats(trades, solUsd = null) {
    const seen = new Set();
    let gasSol = 0, feeTxs = 0;
    for (const t of Array.isArray(trades) ? trades : []) {
      if (!t) continue;
      const f = t.feeSol > 0 ? t.feeSol : solUsd > 0 && t.feeUsd > 0 ? t.feeUsd / solUsd : null;
      if (!(f > 0)) continue;
      const k = t.hash || (t.at + '|' + (t.wallet || ''));
      if (seen.has(k)) continue;
      seen.add(k); gasSol += f; feeTxs++;
    }
    return feeTxs ? {gasSol, feeTxs, avgFeeSol: feeTxs >= 5 ? gasSol / feeTxs : null} : null;
  }
  const isApp = p => !!p?.tags?.some(t => APP_TAG.test(t));
  const flatness = p => p?.bought > 0 && p?.sold > 0 ? Math.min(p.bought, p.sold) / Math.max(p.bought, p.sold) : 0;
  function botFlow(trades, from, to, o = VB, prof = null) {
    const seen = new Set(), rows = [];
    for (const t of Array.isArray(trades) ? trades : []) {
      if (!t || !(t.at >= from && t.at <= to) || (t.side !== 'buy' && t.side !== 'sell')) continue;
      const key = t.hash ? t.hash + '|' + t.side + '|' + t.wallet + '|' + t.amount : t.wallet + '|' + t.at + '|' + t.side + '|' + t.amount + '|' + t.usd;
      if (!seen.has(key)) { seen.add(key); rows.push(t); }
    }
    rows.sort((a, b) => a.at - b.at);
    const P = w => prof?.get?.(w) || null;
    const rule = new Map(), mark = (t, r) => { if (!rule.has(t)) rule.set(t, r); }, group = (list, f) => { const m = new Map(); for (const t of list) { const k = f(t); if (k) (m.get(k) || m.set(k, []).get(k)).push(t); } return m; };
    let profiled = 0;
    for (const t of rows) {
      const p = P(t.wallet);
      if (!p) continue;
      profiled++;
      if (p.tags.some(x => MEV_TAG.test(x))) mark(t, 'mev');
      else if (p.tags.some(x => WASH_TAG.test(x)) || p.eventTags.some(x => WASH_TAG.test(x))) mark(t, 'washTag');
    }
    // Bump bots: repeated sub-$3 or <=0.022 SOL micro-swaps from one wallet (SOL-price invariant when SOL > $150).
    const dust = t => (t.usd || 0) < o.dustUsd || (t.sol > 0 && t.sol <= (o.dustSol ?? 0.022)), dustBy = new Map();
    for (const t of rows) if (dust(t)) dustBy.set(t.wallet, (dustBy.get(t.wallet) || 0) + 1);
    for (const t of rows) if (dust(t) && (dustBy.get(t.wallet) >= o.bumpN || P(t.wallet)?.tt >= o.bumpTt && (t.usd || 0) < o.bumpTtUsd)) mark(t, 'bump');
    let arb = 0, suspectUsd = 0; const arbLegs = new Set();
    for (const legs of group(rows, t => t.hash).values()) {
      const buys = legs.filter(t => t.side === 'buy'), sells = legs.filter(t => t.side === 'sell');
      if (!buys.length || !sells.length) continue;
      if (legs.some(t => t.ex == null)) continue;
      const buyEx = new Set(buys.map(t => t.ex)), sellEx = new Set(sells.map(t => t.ex));
      if ([...buyEx].some(e => sellEx.has(e))) legs.forEach(t => mark(t, 'txWash')); else { arb++; legs.forEach(t => arbLegs.add(t)); }
    }
    const tokens = t => t.amount > 0 ? t.amount : null, byWallet = group(rows.filter(t => !arbLegs.has(t)), t => t.wallet);
    for (const list of byWallet.values()) {
      const used = new Set();
      for (const win of [o.fastSec, o.suspectSec]) for (const b of list) {
        if (b.side !== 'buy' || rule.has(b) || !(b.usd > 0)) continue;
        let tok = 0, usd = 0, end = null; const legs = [];
        for (const s of list) {
          if (s.side !== 'sell' || used.has(s) || rule.has(s) || s.at < b.at - 999) continue;
          if (s.at - b.at > win * 1000) break;
          legs.push(s); tok += tokens(s) ?? 0; usd += s.usd || 0; end = s.at;
          if (tokens(b) ? tok >= o.tokFrac * tokens(b) : usd >= (1 - o.flatTol) * b.usd) break;
        }
        const back = tokens(b) ? tok >= o.tokFrac * tokens(b) && tok <= (2 - o.tokFrac) * tokens(b) : legs.length > 0;
        const flat = tokens(b) && tok > 0 ? Math.abs((usd / tok) / (b.usd / tokens(b)) - 1) <= o.flatTol : Math.abs(usd - b.usd) <= o.flatTol * b.usd;
        if (!back || !flat) continue;
        const fast = end - b.at <= o.fastSec * 1000;
        if (!fast && isApp(P(b.wallet))) continue;
        legs.forEach(s => used.add(s));
        if (fast) { mark(b, 'fastTrip'); legs.forEach(s => mark(s, 'fastTrip')); } else { suspectUsd += b.usd + usd; mark(b, 'slowTrip'); legs.forEach(s => mark(s, 'slowTrip')); }
      }
    }
    for (const t of rows) {
      const p = P(t.wallet);
      if (!p || rule.has(t)) continue;
      if (p.tt >= o.heavyAny || p.tt >= o.heavyTt && flatness(p) >= o.heavyFlat) mark(t, 'heavy');
      else if (p.tt >= o.lifeTt && flatness(p) >= o.lifeFlat && !isApp(p)) mark(t, 'lifeChurn');
    }
    const taken = t => rule.has(t) && rule.get(t) !== 'slowTrip';
    const pairHits = new Map(), mirrorPairs = [];
    for (let i = 0; i < rows.length; i++) {
      const a = rows[i];
      if (taken(a) || arbLegs.has(a) || !(a.amount > 0) || isApp(P(a.wallet))) continue;
      for (let j = i + 1; j < rows.length && rows[j].at - a.at <= o.mirrorSec * 1000; j++) {
        const b = rows[j];
        if (b.side === a.side || b.wallet === a.wallet || taken(b) || arbLegs.has(b) || !(b.amount > 0) || isApp(P(b.wallet))) continue;
        if (Math.abs(b.amount / a.amount - 1) <= o.mirrorTol) {
          mark(a, 'mirror'); mark(b, 'mirror');
          const pk = a.wallet < b.wallet ? a.wallet + '|' + b.wallet : b.wallet + '|' + a.wallet;
          pairHits.set(pk, (pairHits.get(pk) || 0) + 1);
          mirrorPairs.push([a, b, pk]);
          break;
        }
      }
    }
    // 3+ exact-amount opposite-side swaps within 3s between the same two non-app wallets = confirmed 2-wallet wash ring.
    for (const [a, b, pk] of mirrorPairs) if ((pairHits.get(pk) || 0) >= 3) { rule.set(a, 'washRing'); rule.set(b, 'washRing'); }
    for (const list of byWallet.values()) {
      const buys = list.filter(t => t.side === 'buy'), sells = list.filter(t => t.side === 'sell');
      const bought = buys.reduce((x, t) => x + (tokens(t) ?? 0), 0), sold = sells.reduce((x, t) => x + (tokens(t) ?? 0), 0);
      const inUsd = buys.reduce((x, t) => x + (t.usd || 0), 0), outUsd = sells.reduce((x, t) => x + (t.usd || 0), 0);
      if (list.length >= o.churnN && buys.length >= 2 && sells.length >= 2 && bought > 0 && Math.abs(bought - sold) <= o.churnNet * bought
        && inUsd > 0 && Math.abs(outUsd - inUsd) <= o.churnNet * inUsd) list.forEach(t => mark(t, 'churn'));
    }
    const sure = t => BOT_SURE.has(rule.get(t)), maybe = t => rule.has(t) && !sure(t);
    const usd = rows.reduce((x, t) => x + (t.usd || 0), 0), flagged = rows.filter(sure), botUsd = flagged.reduce((x, t) => x + (t.usd || 0), 0);
    const possible = rows.filter(maybe), possibleUsd = possible.reduce((x, t) => x + (t.usd || 0), 0);
    const byRule = Object.fromEntries(BOT_RULES.map(r => [r, 0])), usdByRule = Object.fromEntries(BOT_RULES.map(r => [r, 0]));
    for (const [t, r] of rule) { byRule[r]++; usdByRule[r] += t.usd || 0; }
    const botWallets = new Set(flagged.map(t => t.wallet).filter(Boolean));
    let buyers = 0, buyersNet = 0;
    for (const [w, list] of byWallet) {
      if (botWallets.has(w)) continue;
      const b = list.filter(t => t.side === 'buy'), s = list.filter(t => t.side === 'sell'), bUsd = b.reduce((x, t) => x + (t.usd || 0), 0), sUsd = s.reduce((x, t) => x + (t.usd || 0), 0);
      const net = b.some(t => tokens(t)) ? b.reduce((x, t) => x + (tokens(t) ?? 0), 0) - s.reduce((x, t) => x + (tokens(t) ?? 0), 0) : bUsd - sUsd;
      if (bUsd >= o.buyerUsd && net > 0) { buyers++; buyersNet += bUsd - sUsd; }
    }
    const organic = rows.filter(t => !sure(t) && !arbLegs.has(t)), orgUsd = organic.reduce((x, t) => x + (t.usd || 0), 0);
    const orgBuyUsd = organic.reduce((x, t) => x + (t.side === 'buy' ? t.usd || 0 : 0), 0);
    const appUsd = prof ? organic.reduce((x, t) => x + (isApp(P(t.wallet)) && !rule.has(t) ? t.usd || 0 : 0), 0) : null;
    const dustN = rows.filter(dust).length;
    return {n: rows.length, usd, botUsd, botShare: usd > 0 ? 100 * botUsd / usd : null, botTradeShare: rows.length ? 100 * flagged.length / rows.length : null,
      possibleShare: usd > 0 ? 100 * possibleUsd / usd : null, possibleTradeShare: rows.length ? 100 * possible.length / rows.length : null,
      wallets: byWallet.size, botWallets: botWallets.size, byRule, usdByRule, arb, suspectShare: usd > 0 ? 100 * suspectUsd / usd : null,
      buyers, buyersNet, organic, orgN: organic.length, orgShare: orgUsd > 0 ? 100 * orgBuyUsd / orgUsd : null, first: rows[0]?.at ?? null, last: rows[rows.length - 1]?.at ?? null,
      appShare: appUsd != null && usd > 0 ? 100 * appUsd / usd : null, dustShare: rows.length ? 100 * dustN / rows.length : null, profiled: rows.length ? 100 * profiled / rows.length : null,
      flagged: [...rule].slice(-50).map(([t, r]) => ({wallet: t.wallet, hash: t.hash, rule: r, sure: BOT_SURE.has(r)}))};
  }
  // ---- Solana transactions (getTransactionsForAddress, jsonParsed) → per-trade rows for one mint ----
  // Supports Pump.fun, PumpSwap, LaunchLab (Bonk), Stonk.fun, plus Raydium AMM v4 / Raydium CPMM / Meteora DAMM v2 for migrated coins.
  const PUMP_PROGRAM = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P', PUMPSWAP_PROGRAM = 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA', LAUNCHLAB_PROGRAM = 'LanMV9sAd7wArD4vJFi2qDdfnVhFxYSUg6eADduJ3uj', WSOL = 'So11111111111111111111111111111111111111112';
  const RAYDIUM_V4 = '675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8', RAYDIUM_CPMM = 'CPMMoo8L3F4NbTegBCKVNunggL7H1ZpdTHKxQB5qKP1C', METEORA_DAMM2 = 'cpamdpZCGKUy5JxQXB4dcpGPiikHawvSWAd6mEn1sGG', METEORA_DYN = 'Eo7WjKq67rjJQSZxS6z3YkapzY3eMj6Xy8X5EQVn5UaB';
  function txTrades(tx, mint, solUsd) {
    const meta = tx?.meta, msg = tx?.transaction?.message;
    if (!meta || !msg || meta.err) return [];
    const keys = (msg.accountKeys || []).map(k => typeof k === 'string' ? {pubkey: k} : k || {}), nSig = msg.header?.numRequiredSignatures;
    const every = keys.map(k => k.pubkey).concat(meta.loadedAddresses?.writable || [], meta.loadedAddresses?.readonly || []);
    const isStonk = every.includes('6BwHHDg3u1854jC8PDLXvR4spTcLNaoBxLJNGC4nTESt') || every.includes('4E876qZTE9FJMrBzgVtBrSrzz2TLivB5Y5QXPjB4gZL7') || every.includes('5CEbueQnq1Ym2uSSx2xXds3jQAqT1BDnkA59RZobSPAG');
    const ex = every.includes(PUMP_PROGRAM) ? 'pump' : isStonk ? 'stonk' : every.includes(LAUNCHLAB_PROGRAM) ? 'bonk' : every.includes(PUMPSWAP_PROGRAM) ? 'pump_amm'
      : every.includes(RAYDIUM_CPMM) ? 'raydium_cpmm' : every.includes(RAYDIUM_V4) ? 'raydium' : every.includes(METEORA_DAMM2) || every.includes(METEORA_DYN) ? 'meteora' : null;
    if (!ex) return [];
    const signers = new Set(keys.filter((k, i) => k.signer ?? (nSig != null ? i < nSig : i === 0)).map(k => k.pubkey));
    const bal = (list, m) => { const o = new Map(); for (const b of list || []) if (b?.mint === m && b.owner) o.set(b.owner, (o.get(b.owner) || 0) + Number(b.uiTokenAmount?.amount || 0) / 10 ** (b.uiTokenAmount?.decimals ?? 6)); return o; };
    const pre = bal(meta.preTokenBalances, mint), post = bal(meta.postTokenBalances, mint), wPre = bal(meta.preTokenBalances, WSOL), wPost = bal(meta.postTokenBalances, WSOL);
    const at = (number(tx.blockTime) ?? 0) * 1000, hash = tx.transaction?.signatures?.[0] || null, price = solUsd > 0 ? solUsd : 150, rows = [];
    const acct = new Map(), dec = new Map();
    for (const b of [...(meta.preTokenBalances || []), ...(meta.postTokenBalances || [])]) { const k = keys[b?.accountIndex]?.pubkey; if (k && b.mint) { acct.set(k, {mint: b.mint, owner: b.owner}); dec.set(b.mint, b.uiTokenAmount?.decimals ?? 6); } }
    const moved = new Map(), ins = [...(msg.instructions || []), ...(meta.innerInstructions || []).flatMap(x => x?.instructions || [])];
    for (const ix of ins) {
      const t = ix?.parsed?.type, info = ix?.parsed?.info;
      if (!info || (t !== 'transfer' && t !== 'transferChecked')) continue;
      const src = acct.get(info.source), dst = acct.get(info.destination);
      if ((info.mint || src?.mint || dst?.mint) !== mint) continue;
      const amt = Number(info.tokenAmount?.amount ?? info.amount ?? 0) / 10 ** (dec.get(mint) ?? 6);
      for (const [who, side] of [[src?.owner, 'out'], [dst?.owner, 'in']]) if (who && signers.has(who)) { const m = moved.get(who) || {in: 0, out: 0}; m[side] += amt; moved.set(who, m); }
    }
    for (const [owner, m] of moved) if (m.in > 0 && m.out > 0 && Math.abs(m.in - m.out) <= 0.05 * Math.max(m.in, m.out))
      rows.push({at, side: 'buy', amount: m.in, sol: null, usd: null, wallet: owner, hash, ex}, {at, side: 'sell', amount: m.out, sol: null, usd: null, wallet: owner, hash, ex});
    const washed = new Set(rows.map(r => r.wallet));
    for (const owner of new Set([...pre.keys(), ...post.keys()])) {
      if (!signers.has(owner) || washed.has(owner)) continue;
      const d = (post.get(owner) || 0) - (pre.get(owner) || 0);
      if (!d) continue;
      const i = keys.findIndex(k => k.pubkey === owner);
      let sol = i >= 0 && meta.preBalances && meta.postBalances ? (meta.postBalances[i] - meta.preBalances[i] + (i === 0 ? meta.fee || 0 : 0)) / 1e9 : 0;
      sol += (wPost.get(owner) || 0) - (wPre.get(owner) || 0);
      rows.push({at, side: d > 0 ? 'buy' : 'sell', amount: Math.abs(d), sol: Math.abs(sol), usd: Math.abs(sol) * price, wallet: owner, hash, ex});
    }
    return rows;
  }
  const LATE = {down: -30};
  const LATE_LEGACY = {BUY: 'ABOVE', WAIT: 'BELOW', FADE: 'DOWN30', DEAD: 'NOTRADES'};
  function lateGrade(change, traded) {
    if (!traded) return 'NOTRADES';
    if (change == null) return 'NOPRICE';
    return change <= LATE.down ? 'DOWN30' : change >= 0 ? 'ABOVE' : 'BELOW';
  }
  // ---- Market-wide pump.fun activity (PumpPortal data socket) ----
  function ppEvent(raw) {
    let m;
    try { m = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (_) { return {kind: 'other'}; }
    const type = String(m?.txType ?? m?.type ?? '').toLowerCase();
    if (type === 'buy' || type === 'sell') return {kind: 'trade', side: type, sol: number(m.solAmount) || 0, wallet: m.traderPublicKey || null, mint: m.mint || null};
    if (type === 'create') return {kind: 'create', mint: m.mint || null};
    if (/migrat/.test(type) || (!type && m?.mint && /migrat/i.test(JSON.stringify(m)))) return {kind: 'migrate', mint: m.mint || null};
    return {kind: 'other'};
  }
  function marketTape() {
    const secs = new Map(), wallets = new Map(), mints = new Map();
    return {
      add(ev, now) {
        const s = Math.floor(now / 1000);
        if (!secs.has(s)) secs.set(s, {trades: 0, sol: 0, creates: 0, migrations: 0});
        const b = secs.get(s);
        if (ev.kind === 'trade') { b.trades++; b.sol += ev.sol || 0; if (ev.wallet) wallets.set(ev.wallet, now); if (ev.mint) mints.set(ev.mint, now); }
        else if (ev.kind === 'create') b.creates++;
        else if (ev.kind === 'migrate') b.migrations++;
      },
      windows(now, since, solUsd, mins = [1, 5, 10, 30]) {
        const out = {}, nowS = Math.floor(now / 1000);
        for (const m of mins) out[m] = {trades: 0, sol: 0, creates: 0, migrations: 0, traders: 0, tokens: 0, complete: since <= now - m * 60000};
        for (const [s, b] of secs) for (const m of mins) if (nowS - s < m * 60) { const o = out[m]; o.trades += b.trades; o.sol += b.sol; o.creates += b.creates; o.migrations += b.migrations; }
        for (const t of wallets.values()) for (const m of mins) if (now - t < m * 60000) out[m].traders++;
        for (const t of mints.values()) for (const m of mins) if (now - t < m * 60000) out[m].tokens++;
        for (const m of mins) out[m].usd = solUsd > 0 ? out[m].sol * solUsd : null;
        return out;
      },
      prune(now) {
        const cut = Math.floor(now / 1000) - 1800;
        for (const s of secs.keys()) if (s < cut) secs.delete(s);
        for (const map of [wallets, mints]) for (const [k, t] of map) if (now - t >= 1800000) map.delete(k);
      },
    };
  }
  function initials(cost, proceeds, bag, feePct=0, fixed=0) {
    if (![cost,proceeds,bag,feePct,fixed].every(Number.isFinite) || cost<0 || proceeds<0 || bag<0 || feePct<0 || feePct>=100 || fixed<0) return {error:'Enter non-negative amounts in one currency; fee must be below 100%.'};
    const need=Math.max(0,cost-proceeds);
    if (!need) return {need:0,pct:0,covered:true,already:true};
    const netAll=bag*(1-feePct/100)-fixed;
    if (netAll < need) return {need,pct:100,covered:false,shortfall:need-Math.max(0,netAll)};
    return {need,pct:Math.min(100,100*(need+fixed)/(bag*(1-feePct/100))),covered:true};
  }
  function handoff(call, receipts, current, now, maxAge=30000) {
    if (!call || !MINT.test(call.mint) || !call.id || !Number.isFinite(call.messageAt)) return 'invalid';
    if (receipts[call.id]) return 'duplicate';
    if (call.messageAt > now+5000 || now-call.messageAt > maxAge || call.historical) return 'old';
    return current === call.mint ? 'already-open' : 'navigate';
  }
  // ---- Rug checks: who holds the coin, rebuilt from its own transactions (launch → now) ----
  const RUG = Object.freeze({top10: 25, dev: 5, launch: 3, soldFrac: 0.0001, outFrac: 0.0005});
  const SYSTEM_PROGRAM = '11111111111111111111111111111111', BURN_ADDRESS = '1nc1nerator11111111111111111111111111111111';
  // Pool and curve accounts: Raydium AMM v4, Raydium CPMM, Meteora DAMM v2, Raydium LaunchLab (the curve of Bonk and Stonk.fun coins).
  const NOT_HOLDERS = new Set(['5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1', 'GpMZbSM2GgvTKHJirzeGfMFoaZ8UR2X7F4v8vHTvxFbL', 'HLnpSz9h2S4hiLQ43rnSD9XkcUThA7B8hQMKmDaiTLcC', 'WLHv2UAZm6z4KyaaELi5pjdbJh6RESMva1Rnn8pJVVh', BURN_ADDRESS]);
  const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  function b58decode(str) {
    const n = [0];
    for (const c of String(str)) { let v = B58.indexOf(c); if (v < 0) return null; for (let i = 0; i < n.length; i++) { v += n[i] * 58; n[i] = v & 255; v >>= 8; } while (v) { n.push(v & 255); v >>= 8; } }
    for (const c of String(str)) { if (c === '1') n.push(0); else break; }
    return Uint8Array.from(n.reverse());
  }
  // Only an address that is a point on the ed25519 curve can have a private key. Curve, pool, vault and lock accounts are made
  // so that they are not one: what they hold or receive is not held by a person. true also when the address cannot be read.
  const P255 = 2n ** 255n - 19n, D255 = 37095705934669439343138083508754565189542113879843219016388785533085940283555n;
  function onCurve(addr) {
    const b = b58decode(addr);
    if (!b || b.length !== 32) return true;
    let y = 0n; for (let i = 31; i >= 0; i--) y = y << 8n | BigInt(i === 31 ? b[i] & 127 : b[i]);
    const mul = (a, c) => a * c % P255, y2 = mul(y, y);
    let z = mul((y2 - 1n + P255) % P255, (D255 * y2 + 1n) % P255), e = (P255 - 1n) / 2n, r = 1n;   // x² = u/v is a square exactly when u·v is one
    while (e > 0n) { if (e & 1n) r = mul(r, z); z = mul(z, z); e >>= 1n; }
    return r === 1n || r === 0n;
  }
  function b58encode(bytes) {
    const d = [0];
    for (const x of bytes) { let c = x; for (let i = 0; i < d.length; i++) { c += d[i] << 8; d[i] = c % 58; c = (c / 58) | 0; } while (c) { d.push(c % 58); c = (c / 58) | 0; } }
    let out = ''; for (const x of bytes) { if (x === 0) out += '1'; else break; }
    return out + d.reverse().map(i => B58[i]).join('');
  }
  const PUMP_CREATE = {'181ec828051c0777': 7, 'd6904cec5f8b31b4': 5};
  function pumpCreator(ix, mint) {
    if (ix?.programId !== PUMP_PROGRAM || typeof ix.data !== 'string' || !Array.isArray(ix.accounts) || ix.accounts[0] !== mint) return null;
    const d = b58decode(ix.data);
    if (!d || d.length < 8) return null;
    const userAt = PUMP_CREATE[[...d.slice(0, 8)].map(x => x.toString(16).padStart(2, '0')).join('')];
    if (userAt == null) return null;
    let o = 8;
    for (let k = 0; k < 3; k++) { if (o + 4 > d.length) return null; const len = d[o] | d[o + 1] << 8 | d[o + 2] << 16 | d[o + 3] << 24; o += 4 + len; if (len < 0 || o > d.length) return null; }
    // About one new coin in ten names a program account as its creator, a different one for each coin. None of the 2,764 in
    // the test data ever traded, while the wallet that made the coin did on all but 13: that wallet is the dev.
    return [o + 32 <= d.length ? b58encode(d.slice(o, o + 32)) : null, ix.accounts[userAt]].find(a => a && onCurve(a)) || null;
  }
  const TIP_ACCOUNTS = new Set([
    '96gYZGLnJYVFmbjzopPSU6QiEV5fGqZNyN9nmNhvrZU5', 'HFqU5x63VTqvQss8hp11i4wVV8bD44PvwucfZ2bU7gRe',
    'Cw8CFyM9FkoMi7K7Crf6HNQqf4uEMzpKw6QNghXLvLkY', 'ADaUMid9yfUytqMBgopwjb2DTLSokTSzL1zt6iGPaS49',
    'DfXygSm4jCyNCybVYYK6DwvWqjKee8pbDmJGcLWNDXjh', 'ADuUkR4vqLUMWXxW9gh6D6L8pMSawimctcNZ5pGwDcEt',
    'DttWaMuVvTiduZRnguLF7jNxTgiMBZ1hyAumKUiL2KRL', '3AVi9Tg9Uo68tJfuvoKvqKNWKkC5wPdSSdeBnizKZ6jT',
    'TEMPaMeCRFAS9EKF53Jd6KpHxgL47uWLcpFArU1Fanq', 'noz3jAjPiHuBPqiSPkkugaJDkJscPuRhYnSpbi8UvC4',
    'NextbLoCkVtMGcV47JzewQdvBpLqT9TxQFozQkN98pE']);
  function txMint(tx, mint) {
    const meta = tx?.meta, msg = tx?.transaction?.message;
    if (!meta || !msg || meta.err) return null;
    const keys = (msg.accountKeys || []).map(k => typeof k === 'string' ? {pubkey: k} : k || {}), nSig = msg.header?.numRequiredSignatures;
    const extra = [...(meta.loadedAddresses?.writable || []), ...(meta.loadedAddresses?.readonly || [])];
    const key = i => keys[i]?.pubkey ?? extra[i - keys.length] ?? null;
    const read = list => {
      const m = new Map();
      for (const b of list || []) {
        if (b?.mint !== mint) continue;
        const a = key(b.accountIndex);
        if (a) m.set(a, {owner: b.owner || null, amt: Number(b.uiTokenAmount?.amount || 0) / 10 ** (b.uiTokenAmount?.decimals ?? 6)});
      }
      return m;
    };
    const ins = [...(msg.instructions || []), ...(meta.innerInstructions || []).flatMap(x => x?.instructions || [])];
    const init = ins.some(ix => /^initializeMint2?$/.test(ix?.parsed?.type || '') && ix.parsed.info?.mint === mint);
    let declared = null; for (const ix of ins) if ((declared = pumpCreator(ix, mint))) break;
    let tipLam = 0;
    for (const ix of ins) {
      if (ix?.parsed?.type === 'transfer' && (ix.program === 'system' || ix.programId === SYSTEM_PROGRAM) && TIP_ACCOUNTS.has(ix.parsed.info?.destination)) {
        tipLam += number(ix.parsed.info.lamports) || 0;
      }
    }
    const feeSol = ((number(meta.fee) || 0) + tipLam) / 1e9;
    return {sig: tx.transaction?.signatures?.[0] || null, sec: number(tx.blockTime), slot: number(tx.slot), payer: keys[0]?.pubkey || null, init, declared, feeSol,
      signers: new Set(keys.filter((k, i) => k.signer ?? (nSig != null ? i < nSig : i === 0)).map(k => k.pubkey)),
      pre: read(meta.preTokenBalances), post: read(meta.postTokenBalances)};
  }
  function rugState(mint) {
    return {mint, creator: null, creatorSrc: null, payer: null, createSec: null, slot: null, supply: null, verified: false, ver: 0, txs: 0, feeSol: 0, lastSec: null, crossed: false, cutSec: null, atCall: null, devFlows: [],
      acct: new Map(), acctOwner: new Map(), hold: new Map(), adj: new Map(), adjSig: new Map(), adjBy: new Map(), sigs: new Set(),
      launch: new Map(), devBuy: null, devPeak: 0, devSales: []};
  }
  const rugHolding = (S, o) => (S.hold.get(o) || 0) + (S.adjBy.get(o) || 0);
  function dropAdj(S, key) {
    const x = S.adj.get(key);
    if (!x) return;
    S.adj.delete(key);
    const v = (S.adjBy.get(x.wallet) || 0) - x.d;
    if (Math.abs(v) < 1e-6) S.adjBy.delete(x.wallet); else S.adjBy.set(x.wallet, v);
  }
  function devFlow(S, d, at, sig, slot) {
    if (!S.creator || !d) return;
    const f = sig ? S.devFlows.find(x => x.sig === sig) : null;
    if (f) { if (slot != null) { f.slot = slot; f.d = d; } return; }
    S.devFlows.push({at, slot: slot ?? null, d, sig: sig || null});
  }
  function devTrack(S, d, at, sig, src, to = null, slot = null, burned = false) {
    if (!S.creator) return null;
    const dev = rugHolding(S, S.creator);
    S.devPeak = Math.max(S.devPeak, dev);
    if (!(d < 0) || burned || !S.supply || -d < RUG.soldFrac * S.supply) return null;
    if (sig && S.devSales.some(x => x.sig === sig)) return null;
    const ev = {at, slot, amt: -d, sig: sig || null, src, left: Math.max(0, dev), to: to || [], kind: src === 'live' ? 'sale' : 'out'};
    S.devSales.push(ev);
    return ev;
  }
  function rugTx(S, t) {
    if (!t || (t.sig && S.sigs.has(t.sig))) return null;
    if (t.sig) S.sigs.add(t.sig);
    S.txs++;
    S.feeSol += t.feeSol || 0;
    const first = S.creator == null && t.post.size > 0;
    if (first) { S.payer = t.payer; S.creator = t.declared || t.payer; S.creatorSrc = t.declared ? 'pump' : 'payer'; S.createSec = t.sec; S.slot = t.slot; S.verified = !!t.init; }
    if (t.sec != null) S.lastSec = Math.max(S.lastSec ?? t.sec, t.sec);
    if (t.sig && S.adjSig.has(t.sig)) { for (const k of S.adjSig.get(t.sig)) dropAdj(S, k); S.adjSig.delete(t.sig); }
    if (t.sig) for (const e of S.devSales) if (e.sig === t.sig && e.slot == null) e.slot = t.slot;
    const delta = new Map();
    for (const a of new Set([...t.pre.keys(), ...t.post.keys()])) {
      const p = t.pre.get(a), q = t.post.get(a), o = q?.owner ?? p?.owner ?? S.acctOwner.get(a) ?? null;
      if (!o) continue;
      const old = S.acct.get(a) ?? 0, now = q ? q.amt : 0;
      S.acct.set(a, now); S.acctOwner.set(a, o);
      S.hold.set(o, (S.hold.get(o) || 0) + now - old);
      delta.set(o, (delta.get(o) || 0) + now - (p ? p.amt : 0));
    }
    if (first) {
      let s = 0; for (const v of S.acct.values()) s += v;
      S.supply = s > 0 ? s : null;
      S.devBuy = S.supply ? 100 * (S.hold.get(S.creator) || 0) / S.supply : null;
    }
    const block = S.slot != null && t.slot != null ? t.slot === S.slot : t.sec != null && t.sec === S.createSec;
    if (block) for (const [o, d] of delta) if (d > 0 && o !== S.creator && t.signers.has(o)) S.launch.set(o, (S.launch.get(o) || 0) + d);
    // Tokens that vanish from the transaction, or go to the burn address, were destroyed: the dev holds less and nobody was paid.
    const mine = delta.get(S.creator), gone = Math.max(0, -[...delta.values()].reduce((a, b) => a + b, 0)) + Math.max(0, delta.get(BURN_ADDRESS) || 0);
    devFlow(S, mine, t.sec != null ? t.sec * 1000 : null, t.sig, t.slot);
    devTrack(S, mine, t.sec != null ? t.sec * 1000 : null, t.sig, 'chain', [...delta].filter(([o, d]) => d > 0 && o !== S.creator).map(x => x[0]), t.slot, mine < 0 && gone >= -0.9 * mine);
    S.ver++;
    return delta;
  }
  function tradeTokens(t) {
    const r = t?.amount > 0 && t.usd > 0 && t.price > 0 ? t.usd / (t.amount * t.price) : null;
    if (r != null && r > 0.5 && r < 2) return t.amount;
    if (t?.usd > 0 && t.price > 0) return t.usd / t.price;
    return r == null && t?.amount > 0 ? t.amount : null;
  }
  function rugTrade(S, t) {
    if (!S?.supply || !t?.wallet || !(t.tokens > 0) || t.tokens > S.supply || (t.hash && S.sigs.has(t.hash))) return null;
    const d = t.side === 'buy' ? t.tokens : t.side === 'sell' ? -t.tokens : 0, key = (t.hash || 't' + t.at) + '|' + t.wallet + '|' + t.side + '|' + t.tokens;
    if (!d || S.adj.has(key)) return null;
    S.adj.set(key, {wallet: t.wallet, d, sig: t.hash || null, at: t.at});
    if (t.hash) (S.adjSig.get(t.hash) || S.adjSig.set(t.hash, []).get(t.hash)).push(key);
    S.adjBy.set(t.wallet, (S.adjBy.get(t.wallet) || 0) + d);
    S.ver++;
    if (t.wallet === S.creator) devFlow(S, d, t.at, t.hash, null);
    return t.wallet === S.creator ? devTrack(S, d, t.at, t.hash, 'live') : null;
  }
  function rugPrune(S, sec) {
    for (const [k, x] of [...S.adj]) if (x.at != null && x.at < (sec - 30) * 1000) { dropAdj(S, k); if (x.sig) S.adjSig.delete(x.sig); }
  }
  function rugCatch(S, txs) {
    const before = S.devSales.length;
    for (const tx of Array.isArray(txs) ? txs : []) {
      const t = txMint(tx, S.mint);
      if (t && !S.crossed && S.cutSec != null && t.sec != null && t.sec > S.cutSec) { S.atCall = rugSnap(S); S.crossed = true; }
      rugTx(S, t);
    }
    if (!S.crossed && S.cutSec != null) S.atCall = rugSnap(S);
    if (S.lastSec != null) rugPrune(S, S.lastSec);
    return S.devSales.slice(before);
  }
  function rugVerify(S, accounts, supply) {
    const sup = supply > 0 ? supply : S.supply, by = new Map();
    if (!(sup > 0) || !Array.isArray(accounts) || !accounts.length) return null;
    let gap = 0;
    for (const x of accounts) {
      if (!x?.owner || !(x.amt >= 0)) continue;
      gap += Math.abs((S.acct.get(x.acct) ?? 0) - x.amt);
      by.set(x.owner, (by.get(x.owner) || 0) + x.amt);
    }
    return {diff: 100 * gap / sup, supply: sup, ranked: [...by].filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]), n: accounts.length, approx: true};
  }
  // How far a holding is below its highest point of the stretch these trades cover: the largest sum of sells minus buys over
  // any part that ends now. So a launch buy 5 minutes ago does not hide the dump after it, and what was bought back is not
  // counted as sold. rows: [{at, side, pct}]; trades of the same second are taken together.
  function soldFromPeak(rows) {
    const by = new Map(); let run = 0, best = 0;
    for (const r of rows || []) by.set(r.at, (by.get(r.at) || 0) + (r.side === 'buy' ? -r.pct : r.pct));
    for (const [, v] of [...by].sort((a, b) => b[0] - a[0])) { run += v; if (run > best) best = run; }
    return best;
  }
  // The same for the dev wallet's own transactions. moved(e) = this one only went to another wallet, which is counted there.
  function devSoldNet(S, now, windowMs, moved = () => false) {
    if (!(S?.supply > 0)) return null;
    const id = e => e.sig || 'at' + e.at, sold = new Set(S.devSales.filter(e => !moved(e)).map(id));
    return soldFromPeak(S.devFlows.filter(f => f.at != null && now - f.at < windowMs && (f.d > 0 || sold.has(id(f)))).map(f => ({at: f.at, side: f.d > 0 ? 'buy' : 'sell', pct: 100 * Math.abs(f.d) / S.supply})));
  }
  // A wallet's tokens from the chain's list of largest accounts plus its trades seen since: for coins whose history is too long to read.
  const heldAt = (S, ver, w) => Math.max(0, (ver?.ranked?.find(r => r[0] === w)?.[1] || 0) + [...S.adj.values()].reduce((t, x) => t + (x.wallet === w && x.at > (ver?.at || 0) ? x.d : 0), 0));
  // What a wallet or a group holds now, from a source that answers every few seconds and can lag behind the trades. For each answer:
  // up to which trade does it count already? The cut that fits best with the answer before it, looking back 2 min at most. The
  // trades after that cut are added. Otherwise a sale seen just before the answer counts as held and as sold.
  // readings: [{at, v}] oldest first, trades: [{at, side, pct}]; everything in % of the supply.
  function heldNow(readings, trades) {
    const rows = (trades || []).slice().sort((a, b) => a.at - b.at), net = (from, to) => rows.reduce((t, e) => t + (e.at > from && e.at <= to ? (e.side === 'buy' ? e.pct : -e.pct) : 0), 0);
    let last = null, cut = 0;
    for (const r of readings || []) {
      if (r.v == null) continue;
      let best = r.at - 2000;
      if (last) {
        const from = Math.max(cut, r.at - 120000); let miss = Infinity;
        for (const c of [from, ...rows.filter(e => e.at > from && e.at <= r.at).map(e => e.at)]) { const m = Math.abs(last.v + net(cut, c) - r.v); if (m <= miss + 1e-9) { miss = m; best = c; } }
      }
      last = r; cut = best;
    }
    return last ? Math.min(100, Math.max(0, last.v + net(cut, Infinity))) : null;
  }
  const HOLDER_GAP_MAX = 2;
  const holderTrust = (complete, gap) => !complete || gap == null ? 'unchecked' : gap > HOLDER_GAP_MAX ? 'mismatch' : 'verified';
  function devNowVerified(ver, flows, supply) {
    if (ver?.devPct == null || !(supply > 0)) return null;
    const after = (flows || []).filter(e => e.slot != null && ver.slot != null ? e.slot > ver.slot : e.at != null && e.at > ver.startedAt);
    return Math.max(0, ver.devPct + 100 * after.reduce((t, e) => t + (e.d || 0), 0) / supply);
  }
  // Creator verification: if the creation tx initialized the mint AND GMGN's creator_address matches S.creator, that confirms
  // Bonk (LaunchLab) and Stonk.fun deployers just like Pump.fun's declared creator.
  const creatorCheck = (S, gmCreator) => !S?.verified || !S.creator ? 'none'
    : gmCreator && gmCreator === S.creator ? 'confirmed'
    : S.creatorSrc === 'pump' ? (gmCreator ? 'conflict' : 'pump')
    : 'payer';
  const creatorUsable = c => c === 'confirmed' || c === 'pump';
  const senderTrust = (aid, trusted, mode) => mode === 'name-only' ? 'ok' : !trusted ? 'unknown' : !aid ? 'no-id' : aid === trusted ? 'ok' : 'mismatch';
  function rugRanked(S, n = 40) {
    const all = new Map(S.hold);
    for (const [o, d] of S.adjBy) all.set(o, (all.get(o) || 0) + d);
    return [...all].filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, n);
  }
  function rugTop(ranked, supply, programs, n = 10) {
    if (!(supply > 0) || !Array.isArray(ranked)) return null;
    let s = 0, k = 0;
    for (const [o, a] of ranked) { if (programs?.has(o) || NOT_HOLDERS.has(o)) continue; s += a; if (++k >= n) break; }
    return 100 * s / supply;
  }
  function rugLaunch(S) {
    let bought = 0, held = 0, sold = 0;
    for (const [o, b] of S.launch) { const h = Math.max(0, rugHolding(S, o)); bought += b; held += h; if (h < b / 2) sold++; }
    const p = v => S.supply ? 100 * v / S.supply : null;
    return {wallets: S.launch.size, bought: p(bought), held: p(held), sold};
  }
  function rugSnap(S) {
    const dev = S.supply && S.creator ? 100 * Math.max(0, rugHolding(S, S.creator)) / S.supply : null;
    return {devPct: dev, devSold: S.devSales.length > 0, devSoldPct: S.supply ? 100 * S.devSales.reduce((t, x) => t + x.amt, 0) / S.supply : null,
      holders: rugRanked(S, 40), launch: rugLaunch(S)};
  }
  function rugScan(txs, mint, cutMs) {
    const S = rugState(mint), cut = Math.floor(cutMs / 1000);
    S.cutSec = cut;
    for (const tx of Array.isArray(txs) ? txs : []) {
      const t = txMint(tx, mint);
      if (!t) continue;
      if (!S.atCall && t.sec != null && t.sec > cut) { S.atCall = rugSnap(S); S.crossed = true; }
      rugTx(S, t);
    }
    if (!S.atCall) S.atCall = rugSnap(S);
    return S;
  }
  function funderOf(txs, wallet) {
    for (const tx of Array.isArray(txs) ? txs : []) {
      if (!tx?.meta || tx.meta.err) continue;
      const msg = tx.transaction?.message, ins = [...(msg?.instructions || []), ...(tx.meta.innerInstructions || []).flatMap(x => x?.instructions || [])];
      for (const ix of ins) {
        const p = ix?.parsed, info = p?.info;
        if (!info || (ix.program !== 'system' && ix.programId !== SYSTEM_PROGRAM) || !/^(transfer|transferWithSeed|createAccount)$/.test(p.type)) continue;
        const to = info.destination ?? info.newAccount, from = info.source, lam = number(info.lamports), sec = number(tx.blockTime);
        if (to === wallet && from && from !== wallet) return {funder: from, sol: lam == null ? null : lam / 1e9, at: sec == null ? null : sec * 1000};
      }
    }
    return null;
  }
  // Chain-only grade. AVOID needs a dev holding half of the coin (RISK.team); the rest is listed as notes, because none of it
  // changed the result in the 5.3 test.
  function rugGrade(x) {
    const p = v => (v < 10 ? v.toFixed(1) : v.toFixed(0)) + '%', team = x.devPct >= RISK.team, notes = [];
    if (x.devSoldRecent || x.devSoldBefore) notes.push('Dev sold');
    if (x.sameDev) notes.push('Same dev as an earlier call');
    if (x.top10 > RUG.top10) notes.push('Top 10 hold ' + p(x.top10));
    if (!team && x.devPct > RUG.dev) notes.push('Dev holds ' + p(x.devPct));
    if (x.launchBuyers > RUG.launch) notes.push(x.launchBuyers + ' launch-block wallets');
    if (x.funderSeen > 0) notes.push('Dev funder seen on ' + x.funderSeen + ' earlier call' + (x.funderSeen === 1 ? '' : 's'));
    if (x.botShare >= 40) notes.push('Volume bots ' + p(x.botShare) + ' of volume');
    const grade = team ? 'AVOID' : x.devPct != null ? 'CLEAN' : 'PARTIAL';
    return {grade, code: {CLEAN: 0, AVOID: 2}[grade] ?? null, reasons: [...(team ? ['Dev holds ' + p(x.devPct)] : []), ...notes]};
  }
  const rugGradeAt = (r, seen) => rugGrade({top10: r?.top10, devPct: r?.devPct, devSoldRecent: !!r?.devSold, sameDev: seen?.dev > 0, funderSeen: seen?.fund || 0, launchBuyers: r?.launchBuyers});
  // ---- GMGN's own token data ----
  const INSIDER_TAG = /dev|creator|bundl|rat_trader|insider|snip|entrap/i;
  const roleOfTags = tags => {
    const t = (tags || []).join(' ');
    return /dev|creator/i.test(t) ? 'dev team' : /bundl/i.test(t) ? 'bundler' : /snip/i.test(t) ? 'sniper' : /entrap/i.test(t) ? 'entrapment' : /rat_trader|insider/i.test(t) ? 'insider' : null;
  };
  function gmgnParse(r, fb = null) {
    const n = v => v == null || v === '' ? null : Number.isFinite(+v) ? +v : null, pc = v => n(v) == null ? null : 100 * n(v);
    const st = r?.stat?.data || {}, hs = r?.holderStat?.data || {}, tb = r?.topBuyers?.data?.holders || {};
    const info = (Array.isArray(r?.info?.data) ? r.info.data : [])[0] || {}, dev = info.dev || {}, pr = info.price || {};
    const list = Array.isArray(r?.holders?.data?.list) ? r.holders.data.list : null;
    const sampleH = list ? list.find(h => n(h?.usd_value) > 0 && n(h?.amount_cur ?? h?.balance) > 0 && n(h?.amount_percentage) > 0.001) : null;
    const hAmt = sampleH ? n(sampleH.amount_cur ?? sampleH.balance) : null;
    const supply = n(info.circulating_supply) ?? n(info.total_supply) ?? n(fb?.supply) ?? (sampleH ? hAmt / n(sampleH.amount_percentage) : null);
    const price = n(pr.price) ?? n(fb?.price) ?? (sampleH ? n(sampleH.usd_value) / hAmt : null);
    const launches = Math.max(n(st.creator_created_count) ?? -1, n(dev.creator_open_count) ?? -1);
    const createdRaw = n(info.creation_timestamp ?? info.open_timestamp ?? info.created_timestamp) ?? n(fb?.createdAt);
    const costOf = h => n(h.avg_cost ?? h.buy_avg_price) ?? (n(h.history_bought_cost) > 0 && n(h.history_bought_amount) > 0 ? n(h.history_bought_cost) / n(h.history_bought_amount) : null);
    const feeCand = [st.total_fee, st.total_fees, st.total_gas_fee, st.total_tx_fee, st.global_fee, st.fees_sol,
      info.total_fee, info.total_fees, info.total_gas_fee, info.total_tx_fee, info.global_fee, info.fees_sol, info.pool?.total_fee].map(n).filter(v => v != null && v >= 0 && v < 1e5);
    // The same goes for GMGN's creator: a program account says nothing about what the dev holds or sold.
    const dev0 = dev.creator_address || null, creator = dev0 && onCurve(dev0) ? dev0 : null, noDev = !!dev0 && !creator;
    const G = {holders: n(st.holder_count) ?? n(info.holder_count), top10: pc(st.top_10_holder_rate ?? dev.top_10_holder_rate),
      platformRate: pc(st.bot_degen_rate), platformCount: n(st.bot_degen_count), freshRate: pc(st.fresh_wallet_rate),
      bluechipRate: pc(st.bluechip_owner_percentage),
      bundlerPct: pc(st.top_bundler_trader_percentage), ratPct: pc(st.top_rat_trader_percentage), entrapPct: pc(st.top_entrapment_trader_percentage),
      devTeamPct: pc(st.dev_team_hold_rate), devPct: noDev ? null : pc(st.creator_hold_rate), sniperPct: pc(st.top70_sniper_hold_rate ?? tb.top70_sniper_hold_rate),
      rugRatio: n(dev.rug_ratio ?? st.rug_ratio),
      launches: launches < 0 ? null : launches, devStatus: noDev ? null : dev.creator_token_status || null, creator, cto: n(dev.cto_flag),
      smart: n(hs.smart_degen_count), renowned: n(hs.renowned_count), insiderCount: n(hs.insider_count), bundlerCount: n(hs.bundler_count), sniperCount: n(hs.sniper_count),
      first70Hold: pc(tb.statusNow?.holding_rate), first70Sold: n(tb.statusNow?.sold), first70N: n(tb.holder_count),
      first70: tb.statusNow ? {hold: n(tb.statusNow.hold), added: n(tb.statusNow.bought_more), part: n(tb.statusNow.sold_part), out: n(tb.statusNow.sold)} : null, profitShare: null,
      supply, price, price1m: n(pr.price_1m), price5m: n(pr.price_5m),
      mc: price > 0 && supply > 0 ? price * supply : null, liquidity: n(info.liquidity),
      createdAt: createdRaw > 0 ? (createdRaw < 1e12 ? createdRaw * 1000 : createdRaw) : null,
      migrated: info.migrated_timestamp != null ? n(info.migrated_timestamp) > 0 : (fb?.migrated ?? null),
      vol1m: n(pr.volume_1m), vol5m: n(pr.volume_5m), vol1h: n(pr.volume_1h),
      buys1m: n(pr.buys_1m), sells1m: n(pr.sells_1m), buys5m: n(pr.buys_5m), sells5m: n(pr.sells_5m),
      totalFeeSol: feeCand.length ? Math.max(...feeCand) : null,
      launchBundlerPct: null, jitoPct: 0, jitoWallets: 0,
      insiders: [], cluster: null, listed: false};
    if (list) {
      G.listed = true;
      const people = list.filter(h => h?.address && n(h.addr_type) !== 2);
      let launchBundlerPct = 0, jitoPct = 0, jitoWallets = 0;
      for (const h of people) {
        const pct = pc(h.amount_percentage) || 0, tagsStr = (h.maker_token_tags || []).join(' ');
        const role = G.creator && h.address === G.creator ? 'dev' : roleOfTags(h.maker_token_tags);
        if (!role) continue;
        // GMGN tags any wallet whose buy landed in a shared Jito slot as "bundler", and that includes ordinary
        // Axiom/GMGN/Photon buyers during a rally. Such a holder leaves the insider bag only with positive evidence:
        // GMGN's own trading-app tag on the wallet, AND a late or expensive entry, AND no dev/rat/insider/bait tag.
        // 5.2.0 dropped every bundler or sniper who opened 20s+ after launch, which also erased a team's delayed bundle.
        const appUser = (Array.isArray(h.tags) ? h.tags : []).some(t => APP_TAG.test(String(t)));
        if (appUser && (role === 'bundler' || role === 'sniper') && !/dev|creator|rat_trader|insider|entrap/i.test(tagsStr)) {
          const openRaw = n(h.open_timestamp ?? h.start_holding_at ?? h.created_at), openMs = openRaw > 0 ? (openRaw < 1e12 ? openRaw * 1000 : openRaw) : null;
          const avgCost = costOf(h);
          const midRallyJito = (G.createdAt > 0 && openMs != null && openMs - G.createdAt > 20000)
            || ((G.migrated === true || (G.mc != null && G.mc >= 35000)) && price > 0 && avgCost > 0 && avgCost > price * 0.35);
          if (midRallyJito) { jitoPct += pct; jitoWallets++; continue; }
        }
        G.insiders.push({w: h.address, role, pct});
        if (role === 'bundler') launchBundlerPct += pct;
      }
      G.launchBundlerPct = launchBundlerPct; G.jitoPct = jitoPct; G.jitoWallets = jitoWallets;
      if (price > 0) {
        let all = 0, up = 0;
        for (const h of people) { const c = costOf(h), q = pc(h.amount_percentage) || 0; if (!(c > 0) || !(q > 0)) continue; all += q; if (price / c >= 2) up += q; }
        G.profitShare = all > 0 ? 100 * up / all : null;
      }
      const byFunder = new Map();
      for (const h of people) { const f = h.native_transfer?.from_address; if (f && f !== h.address && !h.native_transfer?.name) (byFunder.get(f) || byFunder.set(f, []).get(f)).push(h); }
      for (const [funder, hs] of byFunder) {
        if (hs.length < 3) continue;
        const pct = hs.reduce((t, h) => t + (pc(h.amount_percentage) || 0), 0);
        if (!G.cluster || pct > G.cluster.pct) G.cluster = {funder, n: hs.length, pct, wallets: hs.map(h => ({w: h.address, pct: pc(h.amount_percentage) || 0}))};
      }
    }
    return G;
  }
  function insiderGroup(G, extra = []) {
    const m = new Map();
    for (const x of G?.insiders || []) m.set(x.w, {role: x.role, pct: x.pct, src: 'gmgn'});
    for (const x of G?.cluster?.wallets || []) if (!m.has(x.w)) m.set(x.w, {role: 'cluster', pct: x.pct, src: 'gmgn'});
    for (const x of extra) { const o = m.get(x.w); if (!o) m.set(x.w, {role: x.role, pct: x.pct || 0, src: 'chain'}); else if (x.role === 'dev') o.role = 'dev'; }
    const byRole = {};
    let total = 0;
    for (const v of m.values()) { total += v.pct; byRole[v.role] = (byRole[v.role] || 0) + v.pct; }
    return {wallets: m, total, byRole, complete: !!G?.listed};
  }
  const EXIT = Object.freeze({wallets: 3, walletMs: 60000, walletMinPct: 0.1, pct: 3, pctMs: 120000});
  function exitStats(events, now) {
    const net60 = new Map(), net120 = new Map();
    for (const e of events || []) {
      if (!(e.at <= now + 5000)) continue;
      const sgn = e.side === 'buy' ? -1 : 1, dp = sgn * (e.pct || 0);
      if (now - e.at <= EXIT.walletMs) net60.set(e.w, (net60.get(e.w) || 0) + dp);
      if (now - e.at <= EXIT.pctMs) {
        const cur = net120.get(e.w) || {pct: 0, role: e.role, last: null};
        cur.pct += dp; cur.role = e.role || cur.role;
        if (sgn > 0) cur.last = Math.max(cur.last ?? 0, e.at);
        net120.set(e.w, cur);
      }
    }
    const w60 = new Set(), roles = new Set();
    let pct = 0, last = null;
    for (const [w, v] of net60) if (v >= EXIT.walletMinPct) w60.add(w);
    for (const v of net120.values()) if (v.pct > 0.01) { pct += v.pct; if (v.role) roles.add(v.role); if (v.last != null) last = Math.max(last ?? 0, v.last); }
    const devOrRat = [...roles].some(r => /^(dev|dev team|dev wallet|insider|entrapment)$/i.test(r));
    return {wallets: w60.size, pct, roles: [...roles], last, devOrRat, coordinated: w60.size >= EXIT.wallets || pct >= EXIT.pct};
  }
  // ---- Coin grade (4.3 baseline — frozen for forward-test comparability via gmBase) ----
  const SCORE_CORE = ['insiders', 'top10', 'dev'];
  function scoreCoin(x) {
    const checks = [], hard = [], p = v => (v < 10 ? v.toFixed(1) : v.toFixed(0)) + '%';
    const add = (cat, key, label, value, pts, note, info) => checks.push({cat, key, label, value, pts, status: value == null ? 'na' : info ? 'info' : pts < 0 ? (pts <= -2 ? 'fail' : 'warn') : 'pass', note: note || ''});
    const band = (v, rules) => { if (v == null) return 0; for (const [test, pts] of rules) if (test(v)) return pts; return 0; };
    if (x.exit?.coordinated) hard.push('Insiders selling together: ' + x.exit.wallets + ' wallet' + (x.exit.wallets === 1 ? '' : 's') + ', ' + p(x.exit.pct) + ' of supply in 2 min');
    if (x.devSellingNow) hard.push('Dev is selling');
    const bag = x.insiderHold != null;
    // Risk
    add('risk', 'insiders', 'Insider bag', x.insiderHold == null ? null : p(x.insiderHold), band(x.insiderHold, [[v => v >= 40, -3], [v => v >= 25, -2], [v => v >= 15, -1], [v => v < 10, 1]]), 'dev, team, bundlers, snipers, insiders, launch block, funder cluster');
    add('risk', 'dev', 'Dev holds', x.devPct == null ? null : p(x.devPct) + (x.devSold ? ' · sold' : ''), band(x.devPct, [[v => v >= 10, -2], [v => v > 5, -1]]));
    add('risk', 'launches', 'Dev launches', x.launches == null ? null : String(x.launches), band(x.launches, [[v => v >= 50, -2], [v => v >= 10, -1]]), 'coins this dev created before');
    add('risk', 'repeat', 'Dev seen before', x.sameDev == null && x.funderSeen == null ? null : x.sameDev ? 'same dev' : x.funderSeen ? x.funderSeen + ' earlier call' + (x.funderSeen === 1 ? '' : 's') : 'new', x.sameDev ? -2 : x.funderSeen ? -1 : 0, 'on earlier VolTrak calls');
    add('risk', 'top10', 'Top 10', x.top10 == null ? null : (x.top10Approx ? '≈' : '') + p(x.top10), band(x.top10, [[v => v > 35, -2], [v => v > 25, -1], [v => v < 15, 1]]));
    add('risk', 'bundlers', 'Bundlers hold', x.bundlerPct == null ? null : p(x.bundlerPct), bag ? 0 : band(x.bundlerPct, [[v => v >= 20, -2], [v => v >= 10, -1]]), bag ? 'counted in the insider bag' : '', bag);
    add('risk', 'snipers', 'Snipers hold', x.sniperPct == null ? null : p(x.sniperPct), bag ? 0 : band(x.sniperPct, [[v => v >= 20, -1]]), bag ? 'counted in the insider bag' : '', bag);
    add('risk', 'cluster', 'Funder cluster', x.cluster == null ? null : x.cluster.n ? x.cluster.n + ' wallets · ' + p(x.cluster.pct) : 'none', bag || !x.cluster?.n ? 0 : x.cluster.pct >= 10 || x.cluster.n >= 5 ? -2 : -1, bag ? 'counted in the insider bag' : 'top holders funded by the same wallet', bag);
    add('risk', 'launch', 'Launch block', x.launchBuyers == null ? null : x.launchBuyers + ' wallet' + (x.launchBuyers === 1 ? '' : 's'), band(x.launchBuyers, [[v => v > 3, -1]]));
    // Demand
    add('demand', 'app', 'App traders', x.platformRate == null ? null : p(x.platformRate), 0, 'holders whose wallets use a trading app (a tool, not proof of a person)', true);
    add('demand', 'fresh', 'Fresh wallets', x.freshRate == null ? null : p(x.freshRate), band(x.freshRate, [[v => v >= 40, -1]]));
    add('demand', 'smart', 'Smart money', x.smart == null ? null : String(x.smart), band(x.smart, [[v => v >= 3, 1]]));
    add('demand', 'growth', 'Holders 5m', x.holderGrowth == null ? null : (x.holderGrowth >= 0 ? '+' : '') + p(x.holderGrowth).replace('-', '−'), band(x.holderGrowth, [[v => v >= 10, 1], [v => v <= -5, -1]]));
    add('demand', 'retention', 'First buyers hold', x.retention == null ? null : p(x.retention), band(x.retention, [[v => v >= 50, 1], [v => v < 10, -1]]), 'share of the first 70 buyers' + String.fromCharCode(8217) + ' tokens still held');
    add('demand', 'bots', 'Bots', x.botShare == null && x.botTrades == null ? null : (x.botTrades == null ? '' : p(x.botTrades) + ' trades · ') + (x.botShare == null ? '' : p(x.botShare) + ' $'),
      Math.min(band(x.botTrades, [[v => v >= 60, -2], [v => v >= 30, -1]]), band(x.botShare, [[v => v >= 40, -1]])), 'bot share of trades and of dollar volume');
    add('demand', 'organic', 'Organic buys', x.orgShare == null ? null : p(x.orgShare), band(x.orgShare, [[v => v >= 60, 1]]), 'buy share with bot trades removed');
    add('demand', 'volmc', 'Volume / MC', x.volMc == null ? null : x.volMc.toFixed(1) + '×', band(x.volMc, [[v => v >= 10, -1]]), '1h volume vs market cap');
    // Entry
    add('entry', 'exitcost', 'Round trip', x.exitCost == null ? null : '−' + p(Math.max(0, x.exitCost)), band(x.exitCost, [[v => v >= 50, -3], [v => v >= 25, -2], [v => v >= 10, -1]]), 'buy then sell at your size (Jupiter quote: fees and price impact)');
    add('entry', 'overhang', 'Holders in profit', x.profitShare == null ? null : p(x.profitShare) + ' at 2×+', band(x.profitShare, [[v => v >= 50, -1]]), 'share of top-holder supply bought at half the price or less');
    add('entry', 'move', 'Since the call', x.moveSinceCall == null ? null : (x.moveSinceCall >= 0 ? '+' : '−') + p(Math.abs(x.moveSinceCall)), band(x.moveSinceCall, [[v => v >= 100, -1]]), 'price move since the alert (chasing after +100%)');
    const known = checks.filter(c => c.status !== 'na').length, sum = c => checks.filter(k => k.cat === c).reduce((t, k) => t + k.pts, 0);
    const risk = sum('risk'), demand = sum('demand'), entry = sum('entry'), score = risk + demand + entry;
    const missing = SCORE_CORE.filter(k => checks.find(c => c.key === k)?.status === 'na');
    const g0 = hard.length || risk <= -4 || entry <= -3 ? 'AVOID' : known < 5 ? 'PARTIAL' : risk <= -1 || demand <= -2 || entry <= -1 ? 'RISKY' : 'CLEAN';
    const grade = g0 === 'CLEAN' && missing.length ? 'PARTIAL' : g0;
    const worstIn = cat => checks.filter(k => k.cat === cat && k.pts < 0).sort((a, b) => a.pts - b.pts)[0] || null;
    const because = hard.length ? null : g0 === 'AVOID' ? worstIn(risk <= -4 ? 'risk' : 'entry') : g0 === 'RISKY' ? worstIn(risk <= -1 ? 'risk' : demand <= -2 ? 'demand' : 'entry') : null;
    const c = x.conf || {}, reasons = [...missing.map(k => 'no ' + checks.find(q => q.key === k).label.toLowerCase()), ...(c.conflict || []), ...(c.stale || []), ...(c.unverified || [])];
    const level = missing.length || c.conflict?.length ? 'low' : c.stale?.length || c.unverified?.length || known < 10 ? 'medium' : 'high';
    return {grade, score, risk, demand, entry, confidence: {level, reasons}, known, hard, checks, missing, because: because?.key ?? null, code: {CLEAN: 0, RISKY: 1, AVOID: 2}[grade] ?? null};
  }
  function rugLine(r, seen) {
    if (!r || r.empty) return 'Rug checks: no chain data';
    const p = v => v == null ? '?' : (v < 10 ? v.toFixed(1) : v.toFixed(0)) + '%';
    return ['Dev ' + p(r.devPct) + (r.devSold ? ' (sold)' : '') + (r.devPct >= RISK.team ? ' ⚠ one team holds it' : ''), 'Top 10 ' + p(r.top10),
      'Launch ' + (r.launchBuyers ?? '?') + ' wallet' + (r.launchBuyers === 1 ? '' : 's') + (r.launchPct != null ? ' / ' + p(r.launchPct) : ''),
      'Funder ' + (!r.funder ? '?' : seen?.dev ? 'same dev as an earlier call' : seen?.fund ? 'seen on ' + seen.fund + ' earlier call' + (seen.fund === 1 ? '' : 's') : 'new')].join(' · ');
  }
  // ================= 5.x add-on rules: stealth/preset detection, the 5.3 checks and the verdict =================
  function gmBase(g) {
    if (!g || !(g.v >= 2) || !g.checks) return true;
    if ((g.hard || []).some(h => /^Inorganic tape/.test(String(h)))) return false;
    const c = g.checks, bad = (key, v, edges, pts) => c[key] != null && v != null && !edges.some(e => Math.abs(v - e) < 0.006) && c[key] !== pts, ih = g.insiderHold, t10 = g.top10, dv = g.devPct, bp = g.bundlerPct;
    return !(bad('insiders', ih, [10, 15, 25, 40], ih >= 40 ? -3 : ih >= 25 ? -2 : ih >= 15 ? -1 : ih < 10 ? 1 : 0)
      || bad('top10', t10, [15, 25, 35], t10 > 35 ? -2 : t10 > 25 ? -1 : t10 < 15 ? 1 : 0)
      || bad('dev', dv, [5, 10], dv >= 10 ? -2 : dv > 5 ? -1 : 0)
      || bad('bundlers', bp, [10, 20], ih != null ? 0 : bp >= 20 ? -2 : bp >= 10 ? -1 : 0)
      || bad('smart', g.smart, [], g.smart >= 3 ? 1 : 0)
      || bad('volmc', g.volMc, [10], g.volMc >= 10 ? -1 : 0)
      || bad('move', g.move, [100], g.move >= 100 ? -1 : 0)
      || c.organic < 0);
  }
  // Standard quick-buy presets across GMGN, Photon, Axiom, BullX, Padre, Trojan — both SOL buttons AND USD buttons!
  // Prevents flagging 5 retail humans clicking "$50" or "0.25 SOL" as a clone-bot swarm.
  const SOL_PRESETS = [0.01, 0.02, 0.025, 0.03, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 10];
  const USD_PRESETS = [5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 250, 300, 500, 1000];
  function roundSol(sol, usd = null) {
    if (sol >= 0.0095) {
      for (const p of SOL_PRESETS) if (sol / p >= 0.98 && sol / p <= 1.015) return true;
      const step = sol < 0.1 ? 0.01 : sol < 1 ? 0.05 : sol < 5 ? 0.25 : 1;
      for (const k of [Math.floor(sol / step), Math.ceil(sol / step)]) { const p = k * step; if (p > 0 && sol / p >= 0.982 && sol / p <= 1.015) return true; }
    }
    if (usd >= 4.8) {
      for (const u of USD_PRESETS) if (usd / u >= 0.975 && usd / u <= 1.02) return true;
    }
    return false;
  }
  function tapeTraps(trades, now, n = 65, prof = null) {
    const rows = (Array.isArray(trades) ? trades : []).filter(t => t && (t.side === 'buy' || t.side === 'sell') && t.usd > 0.03 && Number.isFinite(t.at)).sort((a, b) => a.at - b.at).slice(-n);
    const buys = rows.filter(t => t.side === 'buy'), sells = rows.length - buys.length;
    // Clone-buy swarm: 5+ buys of one non-preset SOL/USD size (within 1.5% of each other) from 4+ wallets.
    // App-tagged wallets require a tighter burst (6+ buys within 45s) before counting as scripted clones.
    let clone = null;
    const sized = buys.filter(t => t.sol > 0 && !roundSol(t.sol, t.usd)).sort((a, b) => a.sol - b.sol);
    for (let i = 0, j = 0; i < sized.length; i++) {
      while (sized[i].sol > sized[j].sol * 1.015) j++;
      const grp = sized.slice(j, i + 1), nonApp = prof ? grp.filter(t => !isApp(prof.get?.(t.wallet))) : grp;
      const wallets = new Set(grp.map(t => t.wallet || t.hash || t.at)).size, nonAppW = new Set(nonApp.map(t => t.wallet || t.hash || t.at)).size;
      const spanMs = grp.reduce((m, t) => Math.max(m, t.at), 0) - grp.reduce((m, t) => Math.min(m, t.at), Infinity);
      const minN = grp[0].sol < 0.0095 ? 8 : 5;
      const hit = (nonApp.length >= minN && nonAppW >= 4) || (grp.length >= minN + 2 && wallets >= 5 && spanMs <= 45000);
      if (hit && (!clone || grp.length > clone.count)) { const mid = grp[grp.length >> 1]; clone = {count: grp.length, wallets, sol: mid.sol, usd: mid.usd}; }
    }
    const recent = buys.filter(t => now - t.at <= 60000), total = recent.reduce((s, t) => s + t.usd, 0), by = new Map();
    for (const t of recent) if (t.wallet) by.set(t.wallet, (by.get(t.wallet) || 0) + t.usd);
    const top = by.size ? Math.max(...by.values()) : 0;
    const splitSpoof = recent.length >= 12 && by.size > 0 && recent.length / by.size >= 4.5 ? {buys: recent.length, wallets: by.size} : null;
    return {n: rows.length, buys: buys.length, sells, zeroSell: rows.length >= 40 && (sells <= 2 || buys.length / rows.length >= 0.94),
      clone, splitSpoof, buyWallets1m: by.size, top1: total >= 200 && by.size ? {share: 100 * top / total, usd: top, total} : null};
  }
  // ---- Holder list: untagged stealth bundles, smart-money net flow, outlier-resistant cost floor ----
  // Fixes the 10-minute CEX birthday-paradox bug: random traders funding wallets within any 10m window in history no longer
  // trigger standalone stealth flags. Standalone funding requires 4+ wallets funded from the SAME source within 3 min (and
  // near token launch when known); otherwise 5-min funding cluster counts as 1 corroborating signature alongside equal bags,
  // same-second entry, or single-trade fresh wallets (requiring 2+ signatures).
  function stealthScan(list, price, supply, createdAt = null) {
    const people = (Array.isArray(list) ? list : []).filter(h => h?.address && number(h.addr_type) !== 2);
    if (!people.length) return null;
    const pc = h => (number(h.amount_percentage) || 0) * 100, tagged = h => INSIDER_TAG.test((h.maker_token_tags || []).join(' '));
    let hold = 0, dump = 0, smCost = 0, smW = 0;
    const topPairs = [];
    people.forEach((h, i) => {
      const p = pc(h), cost = number(h.avg_cost) || 0, tags = [...(h.maker_token_tags || []), ...(h.tags || [])].join(' ');
      if (i < 12 && cost > 0 && p > 0) topPairs.push([cost, p]);
      if (!/(^|\s)(smart|smart_degen|smart_money|renowned|kol)(\s|$)/i.test(tags)) return;
      const b = number(h.history_bought_amount) || 0, s = number(h.history_sold_amount) || 0;
      if (b > 0 && s / b >= 0.8) dump++; else hold++;
      if (cost > 0 && p > 0) { smCost += cost * p; smW += p; }
    });
    // Supply-weighted median of top-12 holders' avg_cost so one top-blasting whale never skews the holder floor.
    let topMed = null;
    if (topPairs.length) {
      topPairs.sort((a, b) => a[0] - b[0]);
      const half = topPairs.reduce((s, x) => s + x[1], 0) / 2;
      let acc = 0; for (const [c, w] of topPairs) { acc += w; if (acc >= half) { topMed = c; break; } }
    }
    const floorPrice = smW > 0 ? smCost / smW : topMed;
    const un = people.filter(h => !tagged(h)), taggedPct = people.filter(tagged).reduce((s, h) => s + pc(h), 0);
    const run = (rows, key, span, min) => { let best = {n: 0, pct: 0, set: new Set(), src: null};
      for (let i = 0; i < rows.length; i++) { const g = []; for (let j = i; j < rows.length && key(rows[j]) - key(rows[i]) <= span; j++) g.push(rows[j]);
        const pct = g.reduce((s, x) => s + x.pct, 0); if (g.length >= min && pct > best.pct) best = {n: g.length, pct, set: new Set(g.map(x => x.w)), src: g.map(x => x.cex).find(Boolean) || null}; }
      return best; };
    const fundedAll = un.map(h => ({w: h.address, pct: pc(h), t: millis(h.native_transfer?.timestamp) || 0,
      from: h.native_transfer?.from_address || '', cex: h.native_transfer?.name || null})).filter(x => x.t > 0 && x.pct >= 0.25).sort((a, b) => a.t - b.t);
    // Tight same-source staging (within 3 min, and within 90 min before launch + 15 min after when launch time is known).
    const staged = createdAt > 0 ? fundedAll.filter(x => x.t >= createdAt - 5400000 && x.t <= createdAt + 900000) : fundedAll;
    const bySrc = new Map();
    for (const x of staged) { const k = x.cex ? 'cex:' + x.cex.toLowerCase() : x.from ? 'w:' + x.from : ''; if (k) (bySrc.get(k) || bySrc.set(k, []).get(k)).push(x); }
    let fundTight = {n: 0, pct: 0, set: new Set(), src: null};
    for (const rows of bySrc.values()) { const r = run(rows, x => x.t, 180000, 4); if (r.pct > fundTight.pct) fundTight = r; }
    // Looser 5-min funding cluster (corroborating signal only — must pair with equal bags, sync entry, or fresh ghost).
    const fundLoose = run(staged, x => x.t, 300000, 4);
    const fund = fundTight.n >= 4 ? fundTight : fundLoose;
    const top = un.slice(0, 35).map(h => ({w: h.address, pct: pc(h)})).filter(x => x.pct >= 0.4).sort((a, b) => a.pct - b.pct);
    let equal = {n: 0, pct: 0, set: new Set()};
    for (let i = 0; i < top.length; i++) { const g = top.filter(x => x.pct >= top[i].pct && x.pct <= top[i].pct * 1.03), pct = g.reduce((s, x) => s + x.pct, 0); if (g.length >= 5 && pct > equal.pct) equal = {n: g.length, pct, set: new Set(g.map(x => x.w))}; }
    const timed = un.slice(0, 50).map(h => ({w: h.address, pct: pc(h), t: millis(h.open_timestamp ?? h.created_at ?? h.start_holding_at) || 0})).filter(x => x.t > 0 && x.pct >= 0.3).sort((a, b) => a.t - b.t);
    const entry = run(timed, x => x.t, 2000, 4);
    const ghost = {n: 0, pct: 0, set: new Set()};
    for (const h of un.slice(0, 45)) { const p = pc(h), tt = number(h.total_trade); if (p >= 0.35 && tt != null && tt <= 1 && /fresh_wallet/i.test((h.maker_token_tags || []).join(' '))) { ghost.n++; ghost.pct += p; ghost.set.add(h.address); } }
    if (ghost.n < 3) { ghost.n = 0; ghost.pct = 0; ghost.set.clear(); }
    let stealthPct = 0, wallets = 0;
    for (const h of un) {
      const w = h.address;
      const k = fundLoose.set.has(w) + equal.set.has(w) + entry.set.has(w) + ghost.set.has(w);
      if (fundTight.set.has(w) || k >= 2) { stealthPct += pc(h); wallets++; }
    }
    const kind = !wallets ? '' : fundTight.n >= 4 ? fundTight.n + 'w staged together' + (fundTight.src ? ' (' + fundTight.src + ')' : '') : equal.n >= 5 ? equal.n + 'w equal bags' : entry.n >= 4 ? entry.n + 'w same-second entry' : ghost.n >= 3 ? ghost.n + 'w fresh' : fundLoose.n + 'w synced';
    const strip = d => ({n: d.n, pct: d.pct});
    return {stealthPct, wallets, kind, taggedPct, total: stealthPct + taggedPct, smart: {holding: hold, dumping: dump},
      floor: floorPrice > 0 ? {price: floorPrice, basis: smW > 0 ? 'smart-money average cost' : 'top-12 holders’ median cost', mc: supply > 0 ? floorPrice * supply : null, mult: price > 0 ? price / floorPrice : null} : null,
      det: {fund: {...strip(fund), src: fund.src || null}, equal: strip(equal), entry: strip(entry), ghost: strip(ghost)}};
  }
  // (RULES_VER is defined at the top of the core.) Rules version of adjustScore + verdict. Saved with each call (gm.x49.rulesVer); the verdict's record and the report's
  // verdict tables only count calls judged by this version. Change it whenever a rule in either function changes.
  // ---- 5.3 rules: only what a test on real trades supports ----
  // The test: 4,288 pump.fun coins from three periods of 2026 (Sep 15-17, Oct 3-5, Oct 15), judged from the moment a call
  // would come in until two hours later, with the paper bot's exit rules and costs; plus 16,465 public calls with their peak.
  //  1. One team holding half the supply or more is the only sign with a clearly worse result: 1 coin in 5, about -50% per
  //     trade, 97% crashed. The old alarms (dev sold, insiders leaving together, a dev whose earlier coins crashed, low fees,
  //     same-size buys, a big insider bag, a heavy top 10, up a lot since the call) changed nothing below that. Once such a
  //     team has sold out (under 5% left) the coin rarely crashes any more (8%); with 20-50% left 74% did, on 28 coins only.
  //  2. A crash (price down 60%+ within a minute, in the next 4 hours) can be estimated from six numbers: crashOdds.
  //  3. Nothing tested marks winners in advance, and how far a coin already ran says nothing about its next double: 36-41%
  //     at every level from the call to 50x. So there is no green light, and no warning for a coin that has already run.
  // Red needs a tested sign or something certain (cannot be sold, selling costs half). Everything else is shown as
  // information and moves nothing. The tables are in docs/voltrak-roadmap.md, section 19.
  const pctTxt = v => (v < 10 ? v.toFixed(1) : v.toFixed(0)) + '%';
  const usdTxt = n => !(n > 0) ? '?' : n >= 1e6 ? '$' + (n / 1e6).toFixed(1) + 'M' : n >= 1e4 ? '$' + Math.round(n / 1e3) + 'K' : n >= 1e3 ? '$' + (n / 1e3).toFixed(1) + 'K' : '$' + Math.round(n);
  // Supply held by the dev side: the dev wallet plus the wallets it sent tokens to, or GMGN's dev-team total if that is higher.
  const teamShare = x => x.devPct == null && x.devTeamPct == null && !(x.devSidePct > 0) ? null : Math.min(100, Math.max((x.devPct ?? 0) + (x.devSidePct ?? 0), x.devTeamPct ?? 0));
  // Stand-in while the dev side is unknown, and all an alert gives: market cap per holder. A dev who buys out the whole curve
  // leaves a coin "worth" $400K with 100 holders. From $1,500 per holder up, 96% of the coins were held by one team, and this
  // catches 84% of such coins. Returns that figure, or null when it is not suspicious.
  const teamHint = (mc, holders, ageMin = null) => mc >= RISK.hintMc && holders > 0 && !(ageMin > RISK.hintMaxAge) && mc / holders >= RISK.perHolder ? mc / holders : null;
  // ---- Who is buying? (5.4) ----
  // Known = a wallet this browser has already seen buying on two or more other coins. That says nothing about how good the
  // wallet is. It tells people and bots who trade coin after coin from wallets nobody has seen before, often a coin's own team.
  // In the test (six periods, 8,553 calls, the browser learning by itself) this was the one sign that told apart the coins
  // where a buyer gets dumped on: where the bar would be blue, but mostly strangers were buying, 1 trade in 4 lost half or
  // more, else 1 in 16, and at least twice as many in each period. It works for somebody who opens 25 coins a day as well as for
  // 1,000. It does not find better coins: the average trade was the same (docs/voltrak-roadmap.md, section 20). One reading per
  // coin, when its page has its trades; it counts for 10 minutes, as later it told little. Usual = the middle of the last 30
  // pages, because the share of known wallets grows as it learns.
  const CROWD = Object.freeze({buyers: 10, pages: 20, low: 0.6, pts: 0.9, validMs: 600000, windowMs: 330000, trades: 200, keepPages: 30, keepOnce: 8000, keepKnown: 6000, keepCoins: 500, key: 8});
  const crowdKey = w => String(w ?? '').slice(0, CROWD.key).padEnd(CROWD.key, '.');
  const crowdSplit = t => { const out = [], v = typeof t === 'string' ? t : ''; for (let i = 0; i + CROWD.key <= v.length; i += CROWD.key) out.push(v.slice(i, i + CROWD.key)); return out; };
  // Different launchpads draw different crowds: what is usual is kept apart by the ending of the coin's address.
  const crowdKind = mint => /pump$/.test(mint) ? 'pump' : /bonk$/.test(mint) ? 'bonk' : 'other';
  // Everyone who bought in the last 200 trades, at most 5.5 minutes back.
  const crowdBuyers = (trades, now) => [...new Set((trades || []).filter(t => t?.wallet && now - t.at <= CROWD.windowMs).sort((a, b) => a.at - b.at).slice(-CROWD.trades).filter(t => t.side === 'buy').map(t => crowdKey(t.wallet)))];
  // strangers: true / false, or null while there are too few buyers or too few pages to say what is usual.
  function crowdRead(c) {
    if (!Array.isArray(c) || !(c[3] > 0)) return null;
    const share = 100 * c[2] / c[3], usual = c[4] ?? null;
    return {at: c[1], known: c[2], n: c[3], share, usual, pages: c[5] || 0, strangers: usual > 0 ? share < CROWD.low * usual : null};
  }
  const crowdStored = (mem, mint) => crowdRead(mem?.v === 1 && Array.isArray(mem.coins) ? mem.coins.find(c => c?.[0] === crowdKey(mint)) : null);
  // Reads a coin's buyers against the memory, then adds them to it. A coin counts once: asked again, it returns the first reading.
  function crowdLook(mem, mint, buyers, now) {
    const m = mem?.v === 1 && Array.isArray(mem.coins) ? mem : {v: 1, once: '', known: '', shares: {}, coins: []}, old = crowdStored(m, mint);
    if (old || !(buyers?.length >= CROWD.buyers)) return {mem: m, read: old, learned: false};
    const once = new Set(crowdSplit(m.once)), known = new Set(crowdSplit(m.known)), n = buyers.length, k = buyers.filter(w => known.has(w)).length;
    const kind = crowdKind(mint), list = Array.isArray(m.shares?.[kind]) ? m.shares[kind] : [], usual = list.length >= CROWD.pages ? median(list) : null;
    // Seen again: moved to the end, so that the wallets nobody has met for longest are forgotten first.
    for (const w of buyers) { if (known.delete(w)) known.add(w); else if (once.delete(w)) known.add(w); else once.add(w); }
    const rec = [crowdKey(mint), now, k, n, usual, list.length], cut = (set, cap) => [...set].slice(-cap).join('');
    return {mem: {v: 1, once: cut(once, CROWD.keepOnce), known: cut(known, CROWD.keepKnown), shares: {...m.shares, [kind]: [...list, Math.round(1000 * k / n) / 10].slice(-CROWD.keepPages)}, coins: [...m.coins, rec].slice(-CROWD.keepCoins)}, read: crowdRead(rec), learned: true};
  }
  const crowdLine = c => (c.known ? 'Only ' + pctTxt(c.share) + ' of the last ' + c.n + ' buyers were' : 'None of the last ' + c.n + ' buyers was') + ' seen on 2 or more of your other coins (usual: ' + pctTxt(c.usual) + ')';
  // The seven crash signs. pts = what each adds to the log-odds; an unknown one counts as the average coin (avg).
  // Logistic fit on 41,372 moments of 3,384 coins whose dev side held under half; every period was also predicted by a fit on
  // the other two: a coin that crashed was ranked above one that did not 81-84% of the time. On three periods it had never
  // seen (5.4) that was 75-82%, and what it said came true: of the coins it gave 69%, 84% and 95% on average, 72%, 88% and
  // 94% crashed. The seventh, who is buying, was fitted on those later periods.
  const CRASH_BASE = -1.32;
  function crashSigns(x) {
    const r = v => Math.round(v), age = x.ageMin ?? null, top = x.top10 ?? null, first = x.retention ?? null, buyers = x.realBuyers ?? null, vol = x.volMc ?? null;
    const stage = x.migrated === true ? 100 : x.curvePct ?? null, ageTxt = age == null ? null : age < 1 ? 'under 1 min' : age < 90 ? r(age) + ' min' : age < 2880 ? (age / 60).toFixed(age < 600 ? 1 : 0) + ' h' : r(age / 1440) + ' d', c = x.crowd ?? null;
    const sign = (key, label, value, pts, avg, text) => ({key, label, value, known: value != null, pts: value == null ? avg : pts, text: value == null ? '' : text});
    return [
      sign('stage', 'Stage', stage == null ? null : stage >= 100 ? 'graduated' : 'curve ' + r(stage) + '%', stage >= 100 ? 1.62 : stage >= 60 ? 1.28 : stage >= 40 ? 0.69 : 0, 0.78, stage >= 100 ? 'already graduated' : 'curve at ' + r(stage) + '%'),
      sign('age', 'Coin age', ageTxt, age < 3 ? 1.17 : age < 8 ? 0.67 : age < 20 ? 0 : age < 45 ? -0.67 : age < 90 ? -0.91 : -1.75, 0.51, (age >= 1 && age < 8 ? 'only ' : '') + ageTxt + ' old'),
      sign('top10', 'Top 10', top == null ? null : (x.top10Approx ? '≈' : '') + pctTxt(top), top < 15 ? 1.5 : top < 18 ? 0.93 : 0, 0.14, 'top 10 hold only ' + r(top) + '%'),
      sign('retention', 'First buyers', first == null ? null : pctTxt(first) + ' hold', first >= 70 ? 1.55 : first >= 50 ? 0.98 : first >= 30 ? 0.43 : 0, 0.39, 'first buyers still hold ' + r(first) + '%'),
      sign('buyers', 'Net buyers', buyers == null ? null : buyers + ' wallet' + (buyers === 1 ? '' : 's'), buyers >= 100 ? 0.5 : 0, 0.18, buyers + ' net buyers in 5 min'),
      sign('volmc', 'Volume / MC', vol == null ? null : vol.toFixed(1) + '×', vol >= 6 ? -0.97 : 0, -0.08, 'traded ' + r(vol) + '× its value in an hour'),
      sign('crowd', 'Known buyers', c?.strangers == null ? null : pctTxt(c.share) + ' of ' + c.n + ' · usual ' + pctTxt(c.usual), c?.strangers ? CROWD.pts : 0, 0, 'mostly strangers are buying'),
    ];
  }
  // Chance in percent that the price falls 60%+ within one minute in the next 4 hours. Stage, age and top 10 must be known.
  // dump: mostly strangers are buying a coin the other signs put between 30% and 75%. Under 30% the sign told nothing (1 of 55
  // trades lost half); from 75% the bar is yellow anyway and strangers made little difference.
  function crashOdds(x, signs = crashSigns(x)) {
    if (signs.slice(0, 3).some(s => !s.known)) return null;
    const chance = list => Math.round(100 / (1 + Math.exp(-list.reduce((t, s) => t + s.pts, CRASH_BASE)))), pct = chance(signs), without = chance(signs.filter(s => s.key !== 'crowd')), pick = (keep, dir) => signs.filter(s => s.known && keep(s.pts)).sort((a, b) => dir * (b.pts - a.pts)).map(s => s.text);
    return {pct, high: pct >= RISK.high, low: pct < RISK.low, dump: x.crowd?.strangers === true && without >= RISK.low && without < RISK.high, up: pick(v => v >= 0.4, 1), down: pick(v => v < 0, -1)};
  }
  // What the test showed for each verdict over the next 4 hours, judged at the moment of the call (quiet: when the coin first
  // went quiet): coins, percent that crashed, minutes until half of those crashes had happened, percent that doubled before
  // they halved, percent that went 10x, percent of trades that lost half or more, average trade after costs in percent.
  const TESTED = Object.freeze({
    team: {n: 1344, crash: 96, fast: 6, dbl: 25, x10: 0.89, half: 49, ev: -48},
    strangers: {n: 463, crash: 82, fast: 4, dbl: 35, x10: 3.0, half: 24.4, ev: -7},
    crash: {n: 2724, crash: 91, fast: 5, dbl: 36, x10: 3.1, half: 16.6, ev: -9},
    clear: {n: 3491, crash: 51, fast: 4, dbl: 28, x10: 4.0, half: 6.7, ev: -7},
    low: {n: 421, crash: 22, fast: 7, dbl: 26, x10: 5.2, half: 2.1, ev: -7},
    quiet: {n: 7201, crash: 12, fast: 8, dbl: 14, x10: 2.2, half: 3.1, ev: -11},
  });
  function testedLine(kind) {
    const t = TESTED[kind];
    if (!t) return '';
    return 'Test on ' + t.n.toLocaleString('en-US') + ' pump.fun coins like this, next 4 hours: ' + t.crash + '% crashed' + (t.crash >= 40 ? ' (half of them within ' + t.fast + ' min)' : '') + ', ' + t.dbl + '% doubled before they halved, 1 in '
      + Math.round(100 / t.x10) + ' went 10×, 1 trade in ' + Math.round(100 / t.half) + ' lost half or more, average trade ' + (t.ev >= 0 ? '+' : '−') + Math.abs(t.ev) + '% after costs.';
  }
  // The checks shown on the panel, the red reasons and the grade. AVOID = red. RISKY = crash odds of 75%+, hardly any trading,
  // mostly strangers buying or a costly exit.
  // PARTIAL = the dev side or a core crash sign is unknown. CLEAN = none of these, which is not a buy signal.
  function adjustScore(base, x, ctx = {}) {
    const p = pctTxt, was = key => base.checks.find(k => k.key === key) || null, st = ctx.stealth || null, stPct = st?.stealthPct || 0, tr = ctx.traps || null, checks = [];
    const put = (cat, key, label, value, status, note = '', pts = 0) => checks.push({cat, key, label, value: value ?? null, pts, status: value == null ? 'na' : status, note});
    const team = teamShare(x), sold = x.teamSoldPct ?? 0, controls = team != null && team >= RISK.left && team + sold >= RISK.team;
    const perHolder = x.mc > 0 && x.holders > 0 ? x.mc / x.holders : null, hint = team != null || x.ageMin > RISK.hintMaxAge ? null : perHolder != null ? teamHint(x.mc, x.holders, x.ageMin) : x.callHint ?? null;
    const cost = x.exitCost == null ? null : Math.max(0, x.exitCost), signs = crashSigns(x), quiet = (x.vol5mUsd != null && x.vol5mUsd < RISK.minVol5m) || (x.mc != null && x.mc < RISK.minMc);
    const odds = quiet ? null : crashOdds(x, signs), conflict = x.conf?.conflict || [], hard = [];
    if (controls) hard.push('The dev side holds ' + p(team) + ' of all tokens' + (sold >= 1 ? ' and sold ' + p(sold) + ' in the last 10 min' : ''));
    else if (hint) hard.push(usdTxt(hint) + ' of market cap per holder: almost every coin like this was held by one team');
    if (ctx.mintBad?.length) hard.push('Mint trap: ' + ctx.mintBad.join(', '));
    if (ctx.noSellRoute) hard.push('No sell route on Jupiter while buying works (possible honeypot)');
    if (cost >= RISK.costBroken) hard.push('Selling right after buying would cost ' + p(cost));
    // Trap signs
    put('trap', 'dev', 'Dev side holds', team == null ? null : p(team) + (sold >= 0.1 ? ' · sold ' + p(sold) + ' in 10 min' : ''), controls ? 'fail' : 'pass', 'dev wallet, wallets it sent tokens to, dev team. Half or more = one team controls the coin');
    put('trap', 'perholder', 'MC per holder', perHolder == null ? (hint ? usdTxt(hint) + ' at the call' : null) : usdTxt(perHolder), hint ? 'fail' : 'info', 'only used while the dev side is unknown: $1,500+ means one team holds it');
    if (ctx.mintBad?.length) put('trap', 'mint', 'Mint settings', ctx.mintBad.join(', '), 'fail', 'tokens can be frozen, minted or blocked');
    if (ctx.noSellRoute) put('trap', 'route', 'Sell route', 'none', 'fail', 'Jupiter finds a way to buy but not to sell');
    // Crash signs
    for (const s of signs) {
      const effect = !s.known ? '' : s.pts > 0 ? 'raises the crash odds' : s.pts < 0 ? 'lowers the crash odds' : 'does not move the crash odds';
      // Known buyers is shown before it can judge: while the browser learns, and once the reading is too old to count.
      if (s.key === 'crowd') {
        const c = x.crowd || x.crowdOld || null, learning = !!x.crowd && c.usual == null;
        put('crash', s.key, s.label, s.value ?? (c ? pctTxt(c.share) + ' of ' + c.n + (c.usual != null ? ' · usual ' + pctTxt(c.usual) : learning ? ' · learning, ' + Math.min(c.pages + 1, CROWD.pages) + ' of ' + CROWD.pages + ' coins' : '') : null), s.pts >= 0.4 ? 'warn' : 'info',
          'buyers of the last 5 min that this browser saw buying on 2 or more other coins. Under 60% of what is usual: mostly strangers, the sign for getting dumped on. ' + (effect || (!c ? 'Needs 10 buyers' : learning ? 'Needs ' + CROWD.pages + ' coin pages of this launchpad first'
            : c.usual == null ? 'Read while this browser was still learning; a coin keeps its first reading' : c.usual === 0 ? 'On most of your coins nobody was known yet, so there is nothing to compare with' : 'Read more than 10 min ago, so it no longer counts')), s.known ? s.pts : 0);
        continue;
      }
      put('crash', s.key, s.label, s.value, s.pts >= 0.4 ? 'warn' : s.pts < 0 ? 'pass' : 'info', effect, s.known ? s.pts : 0);
    }
    // Your cost
    const thin = cost == null && x.migrated && x.liquidity > 0 && x.liquidity < 12000;
    put('cost', 'exitcost', 'Round trip', cost != null ? '−' + p(cost) : thin ? 'thin pool ' + usdTxt(x.liquidity) : null, cost >= RISK.costBroken ? 'fail' : cost >= RISK.costHigh || thin ? 'warn' : 'pass', 'buy then sell at your size (Jupiter quote: fees and price impact)');
    // Everything else: information. Bundlers who only used a trading app are left out of the launch bundle once GMGN has sorted them.
    const sorted = x.launchBundlerPct != null && (x.migrated || (x.ageMin ?? 0) >= 5 || (x.mc ?? 0) >= 35000), effBundler = sorted ? x.launchBundlerPct : x.bundlerPct;
    // The bag is the holder list's tagged wallets, never less than GMGN's own totals; without the list only that lower bound is known.
    const floor = Math.max(effBundler ?? 0, (x.devPct ?? 0) + (x.ratPct ?? 0) + (x.entrapPct ?? 0), x.devTeamPct ?? 0), bag = x.insiderHold != null ? Math.max(x.insiderHold, floor) : null;
    const total = bag == null ? null : bag + stPct, bagFloor = bag == null && floor + stPct > 0 ? floor + stPct : null;
    const info = (key, value, note) => { const k = was(key); put('info', key, k?.label || key, value === undefined ? k?.value : value, 'info', note ?? k?.note ?? ''); };
    info('insiders', total == null ? null : p(bag) + (stPct >= 2 ? ' + ' + p(stPct) + ' untagged' : ''));
    info('launches', x.launches == null && ctx.rugRatio == null ? null : [x.launches == null ? null : String(x.launches), ctx.rugRatio > 0 ? Math.round(100 * ctx.rugRatio) + '% rugged' : null].filter(Boolean).join(' · ') || '0', 'coins this dev created before. In the test a dev with crashed coins did no worse');
    info('repeat');
    if (x.ratPct != null || x.entrapPct != null) put('info', 'rats', 'Rat / bait tags', [x.ratPct != null ? 'rat ' + p(x.ratPct) : null, x.entrapPct >= 0.5 ? 'bait ' + p(x.entrapPct) : null].filter(Boolean).join(' · ') || 'none', 'info', 'GMGN rat-trader and entrapment holder share. Not tested');
    info('bundlers', sorted && x.bundlerPct - effBundler >= 5 ? p(effBundler) + ' launch (' + p(x.bundlerPct - effBundler) + ' app buyers)' : undefined);
    for (const key of ['snipers', 'cluster', 'launch', 'app', 'fresh']) info(key);
    info('smart', st?.smart && st.smart.holding + st.smart.dumping > 0 ? st.smart.holding + ' holding · ' + st.smart.dumping + ' sold' : undefined, 'GMGN smart-money wallets. Not tested');
    for (const key of ['growth', 'bots', 'organic']) info(key);
    const tape = [tr?.clone ? tr.clone.count + ' same-size buys' : null, tr?.zeroSell ? 'almost no sells (' + tr.buys + 'B/' + tr.sells + 'S)' : null, tr?.splitSpoof ? tr.splitSpoof.buys + ' buys from ' + tr.splitSpoof.wallets + ' wallets' : null].filter(Boolean).join(' · ');
    if (tape) put('info', 'tape', 'Last minute', tape, 'info', 'patterns in the latest trades');
    if (x.feesSol != null || x.dexPaid != null || x.dexBoosts > 0) put('info', 'fees', 'Fees paid', [x.feesSol == null ? null : (x.feesSol >= 10 ? x.feesSol.toFixed(1) : x.feesSol.toFixed(2)) + ' SOL', x.dexPaid ? 'DEX paid' : null, x.dexBoosts > 0 ? 'boost ' + x.dexBoosts : null].filter(Boolean).join(' · ') || 'none', 'info', 'SOL fees (validator priority, Jito tips, protocol) and DEX Screener spend');
    info('overhang'); info('move', undefined, 'price move since the alert');
    const missing = [...(team == null && !hint ? ['dev side'] : []), ...signs.slice(0, 3).filter(s => !s.known).map(s => s.label.toLowerCase()), ...(quiet ? [] : [x.vol5mUsd == null ? '5 min volume' : null, x.mc == null ? 'market cap' : null].filter(Boolean))], costly = cost >= RISK.costHigh || thin, strangers = odds?.dump === true;
    const grade = hard.length ? 'AVOID' : odds?.high || strangers || quiet ? 'RISKY' : missing.length || conflict.length ? 'PARTIAL' : costly ? 'RISKY' : 'CLEAN';
    const c = x.conf || {}, unknown = signs.slice(3).filter(s => !s.known && s.key !== 'crowd').map(s => s.label.toLowerCase()), reasons = [...missing.map(k => 'no ' + k + ' data'), ...conflict, ...(c.stale || []), ...(c.unverified || []), ...unknown.map(k => 'no ' + k + ' data')];
    const level = missing.length || conflict.length ? 'low' : reasons.length ? 'medium' : 'high';
    return {...base, rules: RULES_NAME, baseGrade: base.grade, risk: null, demand: null, entry: null, score: null, checks, hard, missing, conflict, grade, code: {CLEAN: 0, RISKY: 1, AVOID: 2}[grade] ?? null, confidence: {level, reasons},
      because: hard.length || quiet ? null : strangers ? 'crowd' : odds?.high ? 'crash' : grade !== 'RISKY' ? null : 'exitcost', crowd: x.crowd || null, team, teamSold: sold, controls, hint, perHolder, odds, quiet, cost, effBundler, total, bagFloor, stealthPct: stPct};
  }
  // ---- Verdict bar ----
  // dump: the team that controls the coin is selling. skip: not one of the three launchpads (a rule for buying: whoever is in
  // already gets the other verdicts). avoid: a red reason.
  // wait: mostly strangers buying, high crash odds, too quiet, not enough data, or a costly exit. clear: none of these, with the crash odds.
  // v = the score's fields plus: badPad, selling (dev or insiders selling now), insiderPct (sold in 2 min), devSold (last 10 min),
  // move (% since the call), vol5mUsd, mc, rugRatio, ratPct, entrapPct, userOpen, userPnl. facts are shown beside the verdict
  // and are never a reason to skip.
  const SKIP_TITLE = 'SKIP — not Pumpfun, Bonk or Stonk.fun';
  function verdict(v) {
    const p = pctTxt, o = v.odds || null, hard = v.hard || [], facts = [], out = (mode, kind, title, why, short) => ({mode, kind, title, why: why.filter(Boolean), facts: facts.slice(0, 3), short});
    if (!v.known && !hard.length) return out('scan', null, 'Scanning…', ['Waiting for live trades and holder checks.'], 'SCANNING');
    if (v.move >= 40) facts.push((v.move >= 100 ? 'Now ' + (1 + v.move / 100).toFixed(v.move < 900 ? 1 : 0) + '× the call price' : 'Up ' + Math.round(v.move) + '% since the call') + (v.move <= 4900 ? '. About 4 in 10 coins doubled again from here, at any level up to 50×' : ''));
    if (!v.controls && !v.hint && (v.devSold || v.teamSold >= 0.1 || v.insiderPct >= 1)) facts.push([v.devSold || v.teamSold >= 0.1 ? 'Dev side sold ' + (v.teamSold >= 0.1 ? p(v.teamSold) + ' ' : '') + 'in the last 10 min' : null, v.insiderPct >= 1 ? 'insiders sold ' + p(v.insiderPct) + ' in 2 min' : null].filter(Boolean).join(', ').replace(/^i/, 'I') + (v.team != null ? '. No worse in the test while the dev side holds only ' + p(v.team) : ''));
    if (!v.controls && v.team >= 20) facts.push('Dev side holds ' + p(v.team));
    if (v.ratPct >= 20 || v.entrapPct >= 3) facts.push('GMGN tags: ' + [v.ratPct >= 20 ? 'rat traders hold ' + p(v.ratPct) : null, v.entrapPct >= 3 ? 'bait wallets hold ' + p(v.entrapPct) : null].filter(Boolean).join(', ') + ' (not tested)');
    const leave = v.userOpen ? 'GET OUT' : 'STAY AWAY';
    if (v.controls && v.selling) return out('dump', 'team', 'THE TEAM IS SELLING — get out, stay out', hard, 'TEAM SELLING');
    if (v.badPad && !v.userOpen) return out('skip', null, SKIP_TITLE, ['Launchpad is ' + v.badPad + ' (only Pumpfun, Bonk and Stonk.fun are allowed).'], 'SKIP');
    if (hard.length) return out('avoid', v.controls || v.hint ? 'team' : 'trap', leave + (v.controls ? ' — one team controls this coin' : v.hint ? ' — looks controlled by one team' : ' — trap'), hard, leave);
    const raises = o?.up.length ? 'Raises it: ' + o.up.slice(0, 3).join(', ') : null, lowers = o?.down.length ? 'Lowers it: ' + o.down.slice(0, 2).join(', ') : null, risk = o?.high ? 'crash' : o?.low ? 'low' : 'clear';
    // Who is in already sees the yellow reasons too: they come first, before the exit plan.
    const open = v.quiet ? 'Hardly any trading: selling moves the price' : o?.dump ? 'Mostly strangers are buying: the sign for getting dumped on' : v.missing?.length ? 'Not known: ' + v.missing.join(', ') : v.conflict?.length ? v.conflict[0]
      : v.grade === 'RISKY' && !o?.high ? (v.cost != null ? 'Expensive to exit: a round trip costs ' + p(v.cost) : 'Thin pool: selling moves the price') : null;
    if (v.userOpen) return out(o?.high || open ? 'wait' : 'clear', 'hold', 'YOU ARE IN' + (o ? ' — crash odds ' + o.pct + '%' : ' — follow your exit plan'), [open, v.userPnl != null ? 'Open position ' + (v.userPnl >= 0 ? '+' : '−') + Math.abs(Math.round(v.userPnl)) + '%' : null,
      'Follow your exit plan. In a crash the price drops 60%+ within a minute, so a stop can fill far lower', raises], o ? 'CRASH ODDS ' + o.pct + '%' : 'YOU ARE IN');
    if (o?.dump) return out('wait', 'strangers', 'DUMP RISK — mostly strangers are buying', [crowdLine(v.crowd), 'Crash odds ' + o.pct + '%'], 'DUMP RISK');
    if (o?.high) return out('wait', 'crash', 'HIGH CRASH RISK — ' + o.pct + '%', [raises, lowers], 'CRASH ODDS ' + o.pct + '%');
    if (v.quiet) return out('wait', 'quiet', 'TOO QUIET — hardly any trading', [v.mc != null && v.mc < RISK.minMc ? 'Market cap ' + usdTxt(v.mc) : null, v.vol5mUsd != null && v.vol5mUsd < RISK.minVol5m ? 'Only ' + (v.vol5mUsd > 0 ? usdTxt(v.vol5mUsd) : '$0') + ' traded in 5 min' : null], 'TOO QUIET');
    if (!o || v.missing?.length || v.conflict?.length) return out('wait', 'data', 'NOT ENOUGH DATA YET', [v.missing?.length ? 'Missing: ' + v.missing.join(', ') : null, ...(v.conflict || []), o ? 'Crash odds so far ' + o.pct + '%' : null], 'NO DATA YET');
    if (v.grade === 'RISKY') return out('wait', 'cost', 'EXPENSIVE TO EXIT' + (v.cost != null ? ' — −' + p(v.cost) + ' round trip' : ''), [v.cost != null ? 'The price must rise ' + p(100 * (1 / (1 - Math.min(v.cost, 90) / 100) - 1)) + ' before you break even' : 'Thin pool: your own trade moves the price', o ? 'Crash odds ' + o.pct + '%' : null], 'COSTLY EXIT');
    return out('clear', risk, o.low ? 'LOW CRASH ODDS — ' + o.pct + '%' : 'NO TRAP SIGNS — crash odds ' + o.pct + '%', [raises, lowers], 'CRASH ODDS ' + o.pct + '%');
  }
  // ---- Monitor: coins seen on GMGN and Photon list pages ----
  const B58_ADDR = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/, pick = (o, keys) => { for (const k of keys) { const v = o?.[k]; if (v != null && v !== '') return v; } return null; };
  function monNorm(raw, src) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
    const a = raw.attributes && typeof raw.attributes === 'object' ? {...raw, ...raw.attributes} : raw, gm = /^gmgn/.test(src), ph = /^photon/.test(src);
    const good = v => typeof v === 'string' && B58_ADDR.test(v) && v !== WSOL_MINT ? v : null;
    let mint = good(pick(a, ['token_address', 'tokenAddress', 'base_address', 'baseAddress', 'mint', 'base_mint', 'baseMint']));
    let pool = good(pick(a, ['pool_address', 'poolAddress', 'pair_address', 'pairAddress', 'lp_address', 'pool_id', 'poolId']));
    const addr = good(pick(a, ['address', 'id']));
    if (addr) { if (ph) pool = pool || addr; else mint = mint || addr; }
    if (!mint && !pool) return null;
    const n = keys => number(pick(a, keys)), share = keys => { const v = n(keys); return v == null ? null : gm || (v > 0 && v <= 1) ? v * 100 : v; };
    const t = {mint, pool, src, symbol: pick(a, ['symbol', 'base_symbol', 'ticker']), name: pick(a, ['name', 'base_name']),
      mc: n(['market_cap', 'usd_market_cap', 'marketCap', 'mc', 'mc_usd', 'mcap', 'cur_mc', 'fdv']), vol: n(['volume', 'volume_5m', 'volume_1h', 'volume_usd', 'vol_usd', 'vol', 'volume_24h']),
      liq: n(['liquidity', 'liquidity_usd', 'liq_usd', 'quote_reserve_usd', 'liq']), holders: n(['holder_count', 'holders', 'holders_count']),
      top10: share(['top_10_holder_rate', 'top10_rate', 'top10_pct', 'top10']), bundler: share(['bundler_rate', 'top_bundler_trader_percentage', 'bundler_trader_amount_rate', 'bundler_pct', 'bundler']),
      dev: share(['creator_hold_rate', 'dev_team_hold_rate', 'dev_holding_pct', 'dev_pct']), rug: number(a.rug_ratio ?? a.dev?.rug_ratio),
      buys: n(['buys', 'swaps_5m_buys', 'buys_5m', 'txns_buys']), sells: n(['sells', 'swaps_5m_sells', 'sells_5m', 'txns_sells']), smart: n(['smart_degen_count', 'renowned_count', 'smart_buys']),
      fees: n(['total_fee', 'total_fees', 'total_gas_fee', 'total_tx_fee', 'global_fee', 'fees_sol']),
      cto: number(a.cto_flag ?? a.dev?.cto_flag) === 1 || a.cto === true, migrated: a.complete === true || number(a.migrated_timestamp) > 0 || null, href: typeof a.href === 'string' ? a.href : null,
      progress: n(['progress', 'launchpad_progress', 'bonding_curve_progress', 'curve_progress']), created: (v => v > 0 ? (v < 1e12 ? v * 1000 : v) : null)(n(['created_timestamp', 'creation_timestamp', 'open_timestamp', 'pool_creation_timestamp']))};
    for (const k of ['symbol', 'name']) t[k] = typeof t[k] === 'string' && t[k].trim() ? t[k].trim().slice(0, 40) : null;
    t.pad = detectPad(a, mint, t.href);
    return t.mc > 0 || t.liq > 0 || t.symbol ? t : null;
  }
  const STONK_MINT = '6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx', SPYX_MINT = 'XsoCS1TfEyfFhfvj8EtZ528L3CaKBDBRqRapnBbDF2W';
  const ALLOWED_PADS = new Set(['pump', 'bonk', 'stonk']);
  const OTHER_PAD_RE = /\b(bags|memoo|liquid|bankr|zora|surge|anoncoin|moonshot(?:_app)?|boop|believe|fourmeme|flap|clanker|heaven|moonit|wavebreak|sugar|virtuals|daos\.?fun|time\.?fun)\b/i;
  function detectPad(a, mint, href) {
    const rawMeta = [a?.launchpad, a?.launchpad_platform, a?.launchpad_name, a?.platform, a?.creation_platform, a?.source_platform, a?.pool_type_str, a?.factory, a?.ex, a?.exchange, a?.dexId, a?.pool?.launchpad, a?.pool?.launchpad_platform, a?.pool?.exchange, a?.pool?.pool_type_str, href].filter(Boolean).join(' ');
    const cleanMeta = rawMeta.replace(/pumpswap|pump_amm/gi, ' ');
    const qMint = a?.quote_address || a?.quoteToken?.address || a?.pool?.quote_address || '';
    if (/\b(stonk\.?fun|stonkfun|stonk(?:_[a-z0-9]+)?)\b/i.test(cleanMeta) || /\/stonk_/i.test(href || '') || qMint === STONK_MINT || qMint === SPYX_MINT) return 'stonk';
    // Bonk: GMGN's "bonkers" label, letsbonk / bonk.fun, Raydium LaunchLab, or a mint ending in "bonk".
    if (/\b(bonkers|letsbonk|bonk\.fun|bonkfun|bonk_fun|(?:raydium_)?launchlab)(?:_[a-z0-9]+)?\b/i.test(cleanMeta) || /\/(bonkers|letsbonk|bonk|launchlab)_/i.test(href || '')) return 'bonk';
    if (OTHER_PAD_RE.test(cleanMeta) || /\/(bags|moonshot|boop|believe)_/i.test(href || '')) return 'other';
    if (typeof mint === 'string' && /^[1-9A-HJ-NP-Za-km-z]{28,40}bonk$/.test(mint)) return 'bonk';
    if (/\b(pump\.?fun|pumpfun|pump_fun|pump_mayhem(?:_agent)?|pump_agent)\b/i.test(cleanMeta) || /\/pump_/i.test(href || '') || (typeof mint === 'string' && /^[1-9A-HJ-NP-Za-km-z]{28,40}pump$/.test(mint))) return 'pump';
    return null;
  }
  const MON = Object.freeze({mcMin: 5500, mcMax: 3500000, top10: 35, bundler: 30, dev: 12, rug: 0.45, fresh: 90000, velPct: 8, gain: 20});
  // Strict launchpad filter (Pumpfun, Bonk, Stonk.fun only) and ONE set of holder limits: top 10 <= 35%, bundlers <= 30%,
  // the same numbers that keep a coin out of the paper trades. 5.2.1: the limits no longer move with fees (5.2.0 allowed up to 42% / 40%
  // on high-fee coins, and 40% / 36% when the fee was simply unknown, looser than for a coin known to have low fees).
  const monPass = w => ALLOWED_PADS.has(w.pad) && w.mc > 0 && w.mc >= MON.mcMin && w.mc <= MON.mcMax
    && !(w.top10 > MON.top10) && !(w.bundler > MON.bundler)
    && !(w.fees != null && w.fees < 0.3 && w.mc >= 45000 && w.bundler > 20)
    && !(w.dev > MON.dev) && !(w.rug >= MON.rug) && !(w.dexAt && w.liq != null && w.liq < 1500 && w.migrated);
  // Monitor score (0-10). Speed is read on two clocks (20-120s and 12-45s) plus the drop from the 10-minute high, so a
  // coin crashing off a vertical spike is never WAKING. SOL fees paid add or remove demand points only.
  function monEval(w, now) {
    const s = (w.snaps || []).filter(q => q.mc > 0), last = s[s.length - 1];
    if (!last) return {wake: false, score: 0, velPct: null, shortVelPct: null, drawdown: null, gain: null, age: null};
    const ref = s.find(q => last.t - q.t >= 20000 && now - q.t <= 120000), age = now - last.t, fresh = age <= MON.fresh;
    const refShort = [...s].reverse().find(q => last.t - q.t >= 12000 && last.t - q.t <= 45000);
    const velPct = ref ? (last.mc / ref.mc - 1) * 100 / ((last.t - ref.t) / 60000) : null;
    const shortVelPct = refShort ? (last.mc / refShort.mc - 1) * 100 / ((last.t - refShort.t) / 60000) : null;
    const s10 = s.filter(q => now - q.t <= 600000).map(q => q.mc);
    const gain = s10.length > 1 ? (last.mc / Math.min(...s10) - 1) * 100 : null;
    const high10 = s10.length ? Math.max(...s10) : last.mc;
    const drawdown = high10 > 0 ? (1 - last.mc / high10) * 100 : 0;
    const tx = (w.buys5m || 0) + (w.sells5m || 0), buyShare = tx > 0 ? 100 * w.buys5m / tx : w.buys != null && w.sells != null && w.buys + w.sells > 0 ? 100 * w.buys / (w.buys + w.sells) : null;
    const flow = tx >= 40 && buyShare >= 60 && w.vol5m > 0 && last.mc > 0 && w.vol5m / last.mc >= 0.15;
    const feeStrong = w.fees >= 6 || (w.fees >= 2.5 && last.mc < 60000), feeOk = w.fees >= 2 || (w.fees >= 0.8 && last.mc < 35000);
    const feeLow = w.fees != null && w.fees < 0.3 && last.mc >= 40000;
    const falling = (velPct != null && velPct <= -5) || (shortVelPct != null && shortVelPct <= -8) || (drawdown >= 35 && !(shortVelPct > 5));
    const sellerLed = buyShare != null && buyShare < 48;
    const wake = fresh && !falling && !sellerLed && !feeLow && (velPct >= MON.velPct || (gain >= MON.gain && drawdown < 25) || flow);
    const absorbed = w.bundler == null ? null : w.bundler <= 15 ? 'clean' : !falling && !feeLow && (flow || buyShare >= 55) && w.bundler <= 28 ? 'absorbed' : 'watch';
    let score = 0;
    if (wake) score += 2;
    if (fresh && !falling && ((velPct >= 15 && velPct <= 130) || (gain >= 28 && gain <= 180))) score += 2;
    else if (fresh && !falling && (velPct > 130 || gain > 180)) score += 1;
    if ((w.vol1h > 0 && last.mc > 0 && w.vol1h / last.mc >= 1.5 && !(buyShare < 52)) || flow || (w.vol5m > 0 && last.mc > 0 && w.vol5m / last.mc >= 0.12 && buyShare >= 55)) score += 2;
    if (buyShare >= 58) score += 2; else if (buyShare >= 54) score += 1;
    if (feeStrong) score += 2; else if (feeOk) score += 1; else if (feeLow) score -= 2;
    if (w.smart >= 1) score += Math.min(3, w.smart);
    if (absorbed === 'clean' || absorbed === 'absorbed') score += 1;
    if (w.holders >= 120 && !(w.top10 > 32)) score += 1;
    // Risk and exhaustion deductions. Fees never soften these: fees say people traded, not who holds the supply.
    if (w.top10 > 35) score -= 2; else if (w.top10 > 28) score -= 1;
    if (w.bundler > 28) score -= 2; else if (w.bundler > 18 && absorbed !== 'absorbed') score -= 1;
    if (w.dev > 8) score -= 2; else if (w.dev > 5) score -= 1;
    if (w.rug >= 0.30) score -= 2;
    if (buyShare != null && buyShare < 46) score -= 2;
    if (drawdown >= 35 && !(shortVelPct > 5)) score -= 2;
    if (gain >= 250) score -= 1;
    if (w.dexAt && w.liq > 0 && w.liq < 5000) score -= 1;
    return {wake, score: Math.max(0, Math.min(10, score)), velPct, shortVelPct, drawdown, gain, age, buyShare, flow, absorbed};
  }
  function monStats(log) {
    const out = {};
    for (const kind of ['wake', 'ctl']) { const rows = (log || []).filter(x => x.kind === kind);
      out[kind] = Object.fromEntries([10, 30].map(m => { const v = rows.map(x => x['r' + m]).filter(Number.isFinite);
        return [m, {n: v.length, median: median(v), up: v.length ? 100 * v.filter(x => x > 0).length / v.length : null, big: v.length ? 100 * v.filter(x => x >= 50).length / v.length : null}]; }));
      out[kind].seen = rows.length; }
    return out;
  }
  const AI_RULES = 'You screen Solana meme coins (Pumpfun, Bonk, Stonk.fun) for one buy decision. Goal: steady profit, strong coins, no rugs. ' +
    'Never pick a coin whose dev holds half of the supply or more: one team owns it and such coins lost about half on average. If the dev share is unknown, the same goes for a coin under 4 hours old worth $100K or more with $1,500 or more of market cap per holder. ' +
    'Crashes are more common right after graduation, in the first 8 minutes, and when the top 10 hold under 18%. In a test on 4,288 coins no single number below picked winners, and a coin that was already up a lot was as likely to double again as any other, ' +
    'so do not reject a coin for having run. Pick at most 2 coins, or none. ' +
    'Reply ONLY in this format, one line per pick: PICK <mint> | <one short reason>. If nothing is good, reply: NONE';
  function aiPrompt(rows, now) {
    const pct = v => v == null || !Number.isFinite(+v) ? '?' : Math.round(+v) + '%', usd = n => !(n > 0) ? '?' : n >= 1e6 ? '$' + (n / 1e6).toFixed(2) + 'M' : n >= 1e3 ? '$' + (n / 1e3).toFixed(1) + 'K' : '$' + Math.round(n);
    const lines = rows.map((w, i) => { const ev = w.ev || {};
      return `${i + 1}. $${w.symbol || '?'} mint=${w.mint} pad=${w.pad || '?'} mc=${usd(w.mc)} liq=${usd(w.liq)} fees_sol=${w.fees == null ? '?' : (+w.fees).toFixed(2)} vol5m=${usd(w.vol5m)} buys5m=${pct(ev.buyShare)} ` +
        `speed=${ev.velPct == null ? '?' : ev.velPct.toFixed(1) + '%/min'} off_low=${ev.gain == null ? '?' : '+' + Math.round(ev.gain) + '%'} drawdown=${ev.drawdown == null ? '?' : '-' + Math.round(ev.drawdown) + '%'} holders=${w.holders ?? '?'} ` +
        `top10=${pct(w.top10)} bundles=${pct(w.bundler)}${ev.absorbed ? ' (' + ev.absorbed + ')' : ''} dev=${w.dev == null ? '?' : (+w.dev).toFixed(1) + '%'} smart_buys=${w.smart ?? 0} waking=${ev.wake ? 'yes' : 'no'} score=${ev.score ?? '?'}/10`; });
    return `${AI_RULES}\n\nCoins at ${new Date(now).toISOString().slice(0, 16).replace('T', ' ')} UTC (${rows.length}):\n${lines.join('\n')}`;
  }
  function parsePicks(text, rows) {
    const known = new Map(rows.filter(w => w.mint).map(w => [w.mint, w])), out = [], seen = new Set();
    for (const line of String(text || '').split(/\r?\n/)) {
      const m = line.match(/(?<![1-9A-HJ-NP-Za-km-z])[1-9A-HJ-NP-Za-km-z]{32,44}(?![1-9A-HJ-NP-Za-km-z])/g) || [];
      for (const mint of m) if (known.has(mint) && !seen.has(mint) && out.length < 3) {
        seen.add(mint); const why = (line.split('|')[1] || '').trim().slice(0, 160);
        out.push({mint, symbol: known.get(mint).symbol || null, why}); }
    }
    return out;
  }
  function pickStats(log) {
    const out = {};
    for (const kind of ['pick', 'ctl']) { const rows = (log || []).filter(x => x.kind === kind);
      out[kind] = Object.fromEntries([60, 240].map(m => { const v = rows.map(x => x['r' + m]).filter(Number.isFinite);
        return [m, {n: v.length, median: median(v), up: v.length ? 100 * v.filter(x => x > 0).length / v.length : null, big: v.length ? 100 * v.filter(x => x >= 50).length / v.length : null,
          rug: v.length ? 100 * v.filter(x => x <= -80).length / v.length : null}]; }));
      out[kind].seen = rows.length; }
    return out;
  }
  // ============ Paper bot rules, exit coach, mint risk, slippage & scan signals ============
  const BOT_PARAMS = Object.freeze({minAgeMin: 2, maxAgeMin: 120, minMcapUsd: 8000, maxMcapUsd: 300000, minUniqueBuyers: 40, minVol5mSol: 5, minBuyShare5m: 0.55,
    minPriceChange5m: 0, maxDrawdownFromAth: 0.4, maxTop10: 0.35, maxDevShare: 0.08, maxDevSoldFrac: 0.25, maxBundleShare: 0.15, minOrganicShare: 0.6, maxSameSizeShare: 0.5, maxTransferFeeBps: 100});
  const BOT_FILTERS = [
    ['age', 'age 2–120 min', (f, p) => f.ageMin >= p.minAgeMin && f.ageMin <= p.maxAgeMin, ['ageMin']],
    ['mcap', 'MC $8K–$300K', (f, p) => f.mcapUsd >= p.minMcapUsd && f.mcapUsd <= p.maxMcapUsd, ['mcapUsd']],
    ['buyers', '40+ buyers', (f, p) => f.uniqueBuyers >= p.minUniqueBuyers, ['uniqueBuyers']],
    ['volume', '5+ SOL volume in 5 min', (f, p) => f.vol5m >= p.minVol5mSol, ['vol5m']],
    ['buyShare', 'buys 55%+ of 5-min volume', (f, p) => f.buyShare5m >= p.minBuyShare5m, ['buyShare5m']],
    ['momentum', 'price up over 5 min', (f, p) => f.priceChange5m >= p.minPriceChange5m, ['priceChange5m']],
    ['notDumped', 'under 40% off its high', (f, p) => f.drawdownFromAth <= p.maxDrawdownFromAth, ['drawdownFromAth']],
    ['top10', 'top 10 ≤ 35%', (f, p) => f.top10Share <= p.maxTop10, ['top10Share']],
    ['devHolding', 'dev ≤ 8%', (f, p) => f.devShare <= p.maxDevShare, ['devShare']],
    ['devSelling', 'dev sold ≤ 25%', (f, p) => f.devSoldFrac <= p.maxDevSoldFrac, ['devSoldFrac']],
    ['bundles', 'bundles ≤ 15%', (f, p) => f.bundleShare <= p.maxBundleShare, ['bundleShare']],
    ['organic', 'organic volume 60%+', (f, p) => f.organicShare == null || f.organicShare >= p.minOrganicShare, []],
    ['sameSize', 'same-size buys ≤ 50%', (f, p) => f.sameSizeShare <= p.maxSameSizeShare, ['sameSizeShare']],
  ];
  const BOT_BAD_EXT = new Set(['transferHook', 'permanentDelegate', 'nonTransferable', 'defaultAccountState', 'pausable']);
  function botSafety(coin, p = BOT_PARAMS) {
    const v = [], m = coin.mintInfo || {};
    if (!ALLOWED_PADS.has(coin.pad)) v.push('launchpad');
    if (coin.provenance === false) v.push('notFromLaunchpad');
    if (m.mintAuthority) v.push('mintAuthority');
    if (m.freezeAuthority) v.push('freezeAuthority');
    for (const e of m.extensions || []) if (BOT_BAD_EXT.has(e)) v.push('ext:' + e);
    if ((m.transferFeeBps || 0) > p.maxTransferFeeBps) v.push('transferFee');
    return v;
  }
  function botDecide(f, coin, p = BOT_PARAMS) {
    const vetoes = botSafety(coin, p), results = [];
    for (const [name, label, test, needs] of BOT_FILTERS) {
      const missing = needs.some(k => f[k] == null || !Number.isFinite(f[k]));
      results.push({name, label, status: missing ? 'unknown' : test(f, p) ? 'pass' : 'fail'});
    }
    const fails = results.filter(r => r.status === 'fail').map(r => r.name), unknown = results.filter(r => r.status === 'unknown').map(r => r.name);
    if (!coin.mintInfo) unknown.push('mint');
    return {buy: !vetoes.length && !fails.length && !unknown.length, vetoes, fails, unknown, results};
  }
  function botFeatures(o) {
    const now = o.now, tr = (o.trades || []).filter(t => t.at <= now).sort((a, b) => a.at - b.at), solUsd = o.solUsd > 0 ? o.solUsd : null;
    const solOf = t => t.sol > 0 ? t.sol : solUsd && t.usd > 0 ? t.usd / solUsd : null;
    const w5 = tr.filter(t => now - t.at <= 300000);
    let buy = 0, sell = 0, gap = false;
    for (const t of w5) { const s = solOf(t); if (s == null) { gap = true; continue; } if (t.side === 'buy') buy += s; else sell += s; }
    const realP = tr.filter(t => t.price > 0 && ((t.usd || 0) >= 1 || (t.sol || 0) >= 0.005));
    const priced = realP.length ? realP : tr.filter(t => t.price > 0), last = priced[priced.length - 1];
    const ago = [...priced].reverse().find(t => t.at <= now - 300000) || (priced[0] && now - priced[0].at >= 240000 ? priced[0] : null);
    const hi = Math.max(o.athPrice > 0 ? o.athPrice : 0, ...priced.map(t => t.price));
    // Same-size buys: the engine's definition (last 20 buys, rounded to 0.001 SOL, 3+ equal). 5.2.0 left quick-buy
    // presets out here, so this row passed coins the paper bot rejects; the Bot row must say what the bot would do.
    const buys = tr.filter(t => t.side === 'buy'), lastBuys = buys.slice(-20).map(t => solOf(t)).filter(x => x != null).map(x => Math.round(x * 1000));
    let same = 0; const counts = {}; for (const x of lastBuys) counts[x] = (counts[x] || 0) + 1; for (const k in counts) if (counts[k] >= 3) same += counts[k];
    const tapeBuyers = new Set(buys.map(t => t.wallet).filter(Boolean)).size, pct = v => v == null || !Number.isFinite(+v) ? null : +v / 100;
    return {
      ageMin: o.createdAt > 0 ? (now - o.createdAt) / 60000 : null, mcapUsd: o.mcUsd > 0 ? o.mcUsd : null,
      uniqueBuyers: o.holders != null || tapeBuyers ? Math.max(o.holders || 0, tapeBuyers) : null,
      vol5m: gap && !(buy + sell) ? null : buy + sell, buyShare5m: buy + sell > 0 ? buy / (buy + sell) : null,
      priceChange5m: last && ago ? last.price / ago.price - 1 : null, drawdownFromAth: last && hi > 0 ? 1 - last.price / hi : null,
      top10Share: pct(o.top10Pct), devShare: pct(o.devPct), devSoldFrac: o.devSoldFrac ?? null, bundleShare: pct(o.bundlerPct),
      organicShare: o.organicShare ?? null, sameSizeShare: lastBuys.length >= 10 ? same / lastBuys.length : lastBuys.length ? 0 : null,
    };
  }
  const BOT_EXITS = Object.freeze({runner: Object.freeze({stop: -0.25, tp: 0.40, tpFrac: 0.5, trail: 0.25, earlyMin: 60, earlyNeed: 0.15, maxHoldMin: 240}),
    steady: Object.freeze({stop: -0.20, tp: 0.30, tpFrac: 0.7, trail: 0.15, earlyMin: 45, earlyNeed: 0.10, maxHoldMin: 120})});
  const BOT_RUG = Object.freeze({drop: 0.6, windowMs: 60000});
  const exitNew = (entryT, entryPrice) => ({entryT, entryPrice, peakM: 1, tpDone: false, open: true, reason: null, exitT: null, win: [[entryT, entryPrice]], m: 1});
  function exitClock(s, now, pol = BOT_EXITS.runner) {
    if (!s.open) return null;
    const end = (t, reason) => { s.open = false; s.exitT = t; s.reason = reason; return {type: 'exit', t, reason}; };
    if (!s.tpDone && s.peakM < 1 + pol.earlyNeed && now > s.entryT + pol.earlyMin * 60000) return end(s.entryT + pol.earlyMin * 60000, 'noMove');
    if (now > s.entryT + pol.maxHoldMin * 60000) return end(s.entryT + pol.maxHoldMin * 60000, 'maxHold');
    return null;
  }
  function exitStep(s, t, price, pol = BOT_EXITS.runner, rug = BOT_RUG) {
    if (!s.open || !(price > 0)) return [];
    const timed = exitClock(s, t, pol); if (timed) return [timed];
    const m = price / s.entryPrice; s.m = m;
    if (m > s.peakM) s.peakM = m;
    let hi = price; for (const [, x] of s.win) if (x > hi) hi = x;
    s.win.push([t, price]); while (s.win.length > 1 && s.win[1][0] <= t - rug.windowMs) s.win.shift();
    const end = reason => { s.open = false; s.exitT = t; s.reason = reason; return {type: 'exit', t, reason}; };
    if (price <= hi * (1 - rug.drop)) return [end('rug')];
    if (m <= 1 + pol.stop) return [end('stop')];
    const out = [];
    if (!s.tpDone && m >= 1 + pol.tp) { s.tpDone = true; out.push({type: 'partial', t, frac: pol.tpFrac}); }
    if (s.tpDone && m <= s.peakM * (1 - pol.trail)) out.push(end('trail'));
    return out;
  }
  function exitLevels(s, pol = BOT_EXITS.runner) {
    return {stop: s.entryPrice * (1 + pol.stop), tp: s.tpDone ? null : s.entryPrice * (1 + pol.tp), trail: s.tpDone ? s.entryPrice * s.peakM * (1 - pol.trail) : null,
      noMoveAt: s.tpDone || s.peakM >= 1 + pol.earlyNeed ? null : s.entryT + pol.earlyMin * 60000, maxAt: s.entryT + pol.maxHoldMin * 60000};
  }
  const EXT_NAMES = {transferHook: 'transferHook', permanentDelegate: 'permanentDelegate', nonTransferable: 'nonTransferable', defaultAccountState: 'defaultAccountState', pausableConfig: 'pausable', pausable: 'pausable'};
  function mintRisk(value) {
    const info = value?.data?.parsed?.info;
    if (!info) return null;
    const ext = Array.isArray(info.extensions) ? info.extensions : [], names = ext.map(x => x?.extension).filter(Boolean);
    const fee = ext.find(x => x.extension === 'transferFeeConfig'), bps = number(fee?.state?.newerTransferFee?.transferFeeBasisPoints) || 0;
    const frozenDefault = ext.some(x => x.extension === 'defaultAccountState' && /frozen/i.test(String(x.state?.accountState || '')));
    const mi = {mintAuthority: info.mintAuthority || null, freezeAuthority: info.freezeAuthority || null, program: value.owner === 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb' ? 'token2022' : 'spl',
      extensions: names.map(n => EXT_NAMES[n]).filter(n => n && (n !== 'defaultAccountState' || frozenDefault)), transferFeeBps: bps};
    const bad = [], warn = [];
    if (mi.mintAuthority) bad.push('dev can still mint more');
    if (mi.freezeAuthority) bad.push('dev can freeze your tokens');
    for (const e of mi.extensions) bad.push({transferHook: 'transfer hook (can block sells)', permanentDelegate: 'permanent delegate (can take tokens)', nonTransferable: 'tokens can’t be moved',
      defaultAccountState: 'new accounts start frozen', pausable: 'transfers can be paused'}[e] || e);
    if (bps > 100) bad.push('transfer tax ' + (bps / 100).toFixed(1) + '%'); else if (bps > 0) warn.push('transfer tax ' + (bps / 100).toFixed(2) + '%');
    return {...mi, bad, warn};
  }
  function pumpReserves(mcSol) { const k = 30 * 1.073e9, vSol = Math.sqrt(mcSol * k / 1e9); return {vSol, vTok: k / vSol}; }
  function slipPlan({x, size, fee = 0.01, sigma = 0, tau = 0.8, q = 0, z = 1.65, eps = 0.0005, hardCap = 0.05, edge = null, kappa = 0.5}) {
    if (!(x > 0) || !(size > 0)) return null;
    const a = size * (1 - fee), impact = 1 - (1 - fee) * x / (x + a), sd = z * sigma * Math.sqrt(tau), qp = q * (1 - fee);
    const sc = 1 - x * (x + a) / ((x + qp) * (x + qp + a)), s = sd + sc + eps, cap = edge > 0 ? Math.min(hardCap, kappa * edge) : hardCap;
    return {impact, sd, sc, s, cap, skip: s > cap, bps: Math.ceil(s * 10000)};
  }
  function tapeSigma(trades, now, ms = 120000) {
    const p = (trades || []).filter(t => t.price > 0 && ((t.usd || 0) >= 1 || (t.sol || 0) >= 0.005) && now - t.at <= ms && t.at <= now).sort((a, b) => a.at - b.at);
    if (p.length < 5) return null;
    // Bucket into 5-second VWAP bars so high trade frequency or cross-pool routing (e.g. PumpSwap +1) never sums O(N) bid-ask bounce.
    const buckets = [];
    for (const t of p) {
      const k = Math.floor(t.at / 5000) * 5000, w = t.usd > 0 ? t.usd : t.sol > 0 ? t.sol : 1;
      const last = buckets[buckets.length - 1];
      if (last && last.k === k) { last.pv += t.price * w; last.w += w; last.at = t.at; }
      else buckets.push({k, pv: t.price * w, w, at: t.at});
    }
    if (buckets.length < 3) return null;
    let ss = 0;
    for (let i = 1; i < buckets.length; i++) {
      const r = Math.log((buckets[i].pv / buckets[i].w) / (buckets[i - 1].pv / buckets[i - 1].w));
      ss += r * r;
    }
    const span = Math.max(10, (buckets[buckets.length - 1].k - buckets[0].k) / 1000);
    return Math.sqrt(ss / span);
  }
  function tapeCrowd(trades, now, side = 'buy', solUsd = null, tau = 0.8, ms = 60000) {
    let sol = 0; for (const t of trades || []) { if (t.side !== side || now - t.at > ms || t.at > now) continue; sol += t.sol > 0 ? t.sol : solUsd > 0 && t.usd > 0 ? t.usd / solUsd : 0; }
    return sol / (ms / 1000) * tau * 1.5;
  }
  function organicShare(trades, funders, maxShared = 6) {
    const per = new Map(); for (const f of funders.values()) if (f) per.set(f, (per.get(f) || 0) + 1);
    const buy = new Map(), sell = new Map(), size = new Map();
    let total = 0;
    for (const t of trades || []) {
      const v = t.usd > 0 ? t.usd : 0; if (!v || !t.wallet) continue; total += v;
      const f = funders.get(t.wallet), k = f && per.get(f) < maxShared ? 'F:' + f : 'W:' + t.wallet;
      (t.side === 'buy' ? buy : sell).set(k, ((t.side === 'buy' ? buy : sell).get(k) || 0) + v);
      if (!size.has(k)) size.set(k, new Set()); size.get(k).add(t.wallet);
    }
    let wash = 0, clusters = 0;
    for (const [k, b] of buy) { const s = sell.get(k) || 0; if (k[0] === 'F' && size.get(k).size >= 2 && s > 0) { wash += 2 * Math.min(b, s); clusters++; } }
    return total > 0 ? {share: Math.max(0, 1 - wash / total), wash, total, clusters} : null;
  }
  const THEME_STOP = new Set(['the', 'and', 'for', 'coin', 'token', 'sol', 'solana', 'pump', 'pumpfun', 'fun', 'bonk', 'inu', 'official', 'new', 'meme', 'memecoin', 'cto', 'dev', 'community', 'real', 'first', 'just', 'its', 'with', 'you', 'this', 'that', 'not', 'are', 'was', 'our', 'all', 'get', 'one', 'big', 'little', 'baby', 'mini']);
  function themeWords(text) {
    const words = String(text || '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z]+/).filter(w => w.length >= 3 && w.length <= 16 && !THEME_STOP.has(w));
    return [...new Set(words)];
  }
  function hotThemes(rows, minCoins = 3) {
    const n = new Map();
    for (const r of rows || []) for (const w of themeWords(r.text)) { if (!n.has(w)) n.set(w, new Set()); n.get(w).add(r.key); }
    return [...n].map(([word, s]) => ({word, n: s.size})).filter(x => x.n >= minCoins).sort((a, b) => b.n - a.n || a.word.localeCompare(b.word)).slice(0, 8);
  }
  const themeOf = (text, hot) => { const w = new Set(themeWords(text)); return (hot || []).find(h => w.has(h.word))?.word || null; };
  function secondLeg(snaps, now, win = 900000) {
    const s = (snaps || []).filter(q => q.mc > 0 && now - q.t <= win && q.t <= now);
    if (s.length < 6) return null;
    let pi = 0; for (let i = 1; i < s.length; i++) if (s[i].mc > s[pi].mc) pi = i;
    if (pi === 0 || pi >= s.length - 2) return null;
    const base = Math.min(...s.slice(0, pi).map(q => q.mc)), peak = s[pi].mc, after = s.slice(pi + 1), low = Math.min(...after.map(q => q.mc)), last = s[s.length - 1];
    const ref = [...s].reverse().find(q => last.t - q.t >= 45000), rising = !ref || last.mc > ref.mc;
    const ok = peak / base >= 1.5 && low <= 0.75 * peak && low >= base * 1.2 && last.mc >= low * 1.15 && rising && after.findIndex(q => q.mc === low) < after.length - 1;
    return {ok, base, peak, low, now: last.mc, pullback: 1 - low / peak, bounce: last.mc / low - 1};
  }
  function holderSpeed(hs, now, win = 300000) {
    const s = (hs || []).filter(q => q.h > 0 && now - q.t <= win && q.t <= now);
    if (s.length < 2) return null;
    const a = s[0], b = s[s.length - 1], span = (b.t - a.t) / 60000;
    if (span < 1) return null;
    return {perMin: (b.h - a.h) / span, pctPerMin: 100 * (b.h / a.h - 1) / span, span};
  }
  function curveProgress(w, solUsd) {
    if (w.migrated) return 100;
    if (w.progress != null && Number.isFinite(+w.progress)) return +w.progress <= 1 ? +w.progress * 100 : +w.progress;
    return w.mc > 0 && solUsd > 0 ? 100 * w.mc / (418 * solUsd) : null;
  }
  function earlyBuyers(rows, creator = null, skipMs = 10000, max = 80) {
    const buys = (rows || []).filter(r => r.side === 'buy' && r.wallet).sort((a, b) => a.at - b.at);
    if (!buys.length) return [];
    const t0 = buys[0].at, out = new Set();
    for (const b of buys.slice(0, max)) if (b.at - t0 >= skipMs && b.wallet !== creator) out.add(b.wallet);
    return [...out];
  }
  function learnWinners(store, wallets, coinKey, t, cap = 3000) {
    const s = {...(store || {})};
    for (const w of wallets) { const r = s[w] || {n: 0, c: [], t: 0}; if (r.c.includes(coinKey)) continue; s[w] = {n: r.n + 1, c: [...r.c, coinKey].slice(-6), t}; }
    const keys = Object.keys(s);
    if (keys.length > cap) for (const k of keys.sort((a, b) => s[a].n - s[b].n || s[a].t - s[b].t).slice(0, keys.length - cap)) delete s[k];
    return s;
  }
  const winnerHits = (store, wallets, minWins = 2) => [...new Set(wallets || [])].map(w => ({wallet: w, n: store?.[w]?.n || 0})).filter(x => x.n >= minWins).sort((a, b) => b.n - a.n);
  // The signals of a listed coin, and the paper trader's gate: a coin that moves, not dumping off its peak, not led by sellers, no
  // holder flags. Until 5.4.0 this gate also rang an alert (pop-up, sound, Telegram, a tag on the card). 5.4.1 took it out: 20,754
  // such coins lost 12% per trade on average, and in the newest test they did no better than any other coin on the list
  // (docs/voltrak-roadmap.md, sections 19.8 and 22). Winner wallets only add a note since 5.4: coins with them lost 10-12% per trade.
  function monSignals(w, sig, minScore = 6) {
    const ev = w.ev || {}, r = [];
    const toxic = w.top10 > 35 || w.bundler > 30 || w.dev > 8 || w.rug >= 0.35;
    const dumping = (ev.drawdown >= 35 && !sig.leg) || (ev.buyShare != null && ev.buyShare < 50) || (ev.shortVelPct != null && ev.shortVelPct <= -8);
    if (ev.wake && ev.score >= minScore) r.push('score ' + ev.score);
    if (sig.called) r.push('VolTrak call');
    if (sig.leg) r.push('second leg');
    if (sig.grad) r.push('graduation run');
    if (sig.holders) r.push('holders fast');
    if (sig.theme && ev.wake) r.push('theme ' + sig.theme);
    const paper = !toxic && !dumping && (
      (ev.wake && ev.score >= minScore && (ev.buyShare == null || ev.buyShare >= 54))
      || (r.length >= 2 && ev.score >= Math.max(4, minScore - 1) && (ev.buyShare == null || ev.buyShare >= 53))
    );
    return {paper, reasons: sig.winners >= 2 ? [...r, sig.winners + ' winner wallets'] : r};
  }
  const dayIndex = (t, tzMin = 0) => Math.floor((t - tzMin * 60000) / 86400000);
  function dayStats(trades, now, tzMin = 0) {
    const d = dayIndex(now, tzMin), today = (trades || []).filter(x => dayIndex(x.t, tzMin) === d);
    return {pnl: today.reduce((a, x) => a + (x.pnl || 0), 0), n: today.length, wins: today.filter(x => x.pnl > 0).length};
  }
  function discipline(cfg, st) {
    const cap = cfg.bankroll > 0 ? -cfg.lossCap * cfg.bankroll : null, left = Math.max(0, cfg.maxTrades - st.n);
    const blocked = cap != null && st.pnl <= cap ? 'loss' : st.n >= cfg.maxTrades ? 'trades' : null;
    return {blocked, left, lossPct: cfg.bankroll > 0 ? st.pnl / cfg.bankroll : null, capSol: cap};
  }
  return {BOT_PARAMS,BOT_FILTERS,botSafety,botDecide,botFeatures,BOT_EXITS,BOT_RUG,exitNew,exitClock,exitStep,exitLevels,mintRisk,pumpReserves,slipPlan,tapeSigma,tapeCrowd,organicShare,
    themeWords,hotThemes,themeOf,secondLeg,holderSpeed,curveProgress,earlyBuyers,learnWinners,winnerHits,monSignals,dayIndex,dayStats,discipline,
    AI_RULES,aiPrompt,parsePicks,pickStats,detectPad,ALLOWED_PADS,gmBase,roundSol,tapeTraps,stealthScan,RULES_VER,RULES_NAME,RISK,teamShare,teamHint,CROWD,crowdBuyers,crowdRead,crowdStored,crowdLook,crowdLine,crashSigns,crashOdds,TESTED,testedLine,adjustScore,verdict,monNorm,MON,monPass,monEval,monStats,MINT,number,money,parseAlert,mintFromURL,gmgnURL,pumpURL,coinSite,coinURL,SPAWN,callPlan,DUTY_MS,callDuty,selectPair,normalize,gtPool,gtPools,tradeFlow,gmgnFrame,addrOf,gmgnTrade,gmgnStat,liveView,assess,
    candles,mergeCandles,mergeCalls,scoreCall,preAlert,SPEED_AT,pricePath,position,breakeven,wilson,summarize,zFor,tFor,backtestReport,VB,botFlow,gmgnMaker,gmgnApiTrade,tradeKey,tradePage,tradeSince,tradeFeeStats,APP_TAG,BOT_RULES,BOT_SURE,txTrades,LATE,LATE_LEGACY,lateGrade,ppEvent,marketTape,initials,handoff,
    RUG,SYSTEM_PROGRAM,BURN_ADDRESS,NOT_HOLDERS,onCurve,soldFromPeak,devSoldNet,heldAt,heldNow,SKIP_TITLE,TIP_ACCOUNTS,txMint,rugState,rugHolding,rugTx,tradeTokens,rugTrade,rugPrune,rugCatch,rugVerify,HOLDER_GAP_MAX,holderTrust,devNowVerified,creatorCheck,creatorUsable,senderTrust,rugRanked,rugTop,rugLaunch,rugSnap,rugScan,funderOf,rugGrade,rugGradeAt,rugLine,FEATURES,gmgnParse,roleOfTags,insiderGroup,EXIT,exitStats,scoreCoin,b58decode,b58encode,pumpCreator,devFlow,WSOL_MINT};
})();
/* CORE END */
// The script's own name and version, read from Tampermonkey's header when it runs there. One source, so the panel can
// never show a different version from the one installed. The fallback is for tests and plain pages: keep it equal to @version.
const VTS_NAME = 'VolTrak Steroids';
const VTS_VERSION = typeof GM_info !== 'undefined' && GM_info?.script?.version ? String(GM_info.script.version) : '5.4.1';
// The small corner button that stands in for a hidden panel: 34 px, dimmed until the pointer is on it, ringed in the
// verdict colour. It is styled through its style object only (no style sheet), so no page rule can block it.
function vtsLauncher(onOpen) {
  const b = document.createElement('button'); b.id = 'vts-launch'; b.type = 'button'; b.textContent = '⚡'; b.setAttribute('aria-label', 'Open ' + VTS_NAME);
  let shown = false, tone = '#6b7a8d', corner = 'br', what = '', hover = false;
  const paint = () => {
    b.style.cssText = 'position:fixed;z-index:2147483647;' + (corner[0] === 't' ? 'top:10px;' : 'bottom:10px;') + (corner[1] === 'l' ? 'left:10px;' : 'right:10px;')
      + 'width:34px;height:34px;margin:0;padding:0;display:' + (shown ? 'grid' : 'none') + ';place-items:center;border-radius:50%;border:2px solid ' + tone + ';background:#0d1218;color:#eef3f8;'
      + 'font:16px/1 system-ui,sans-serif;cursor:pointer;opacity:' + (hover ? 1 : .55) + ';box-shadow:0 4px 14px #000a;transition:opacity .15s';
    b.title = VTS_NAME + ' ' + VTS_VERSION + (what ? ' · ' + what : '') + ' · click to open (Alt+V)';
  };
  const attach = () => { if (!b.isConnected && document.body) document.body.appendChild(b); };
  b.onpointerenter = () => { hover = true; paint(); }; b.onpointerleave = () => { hover = false; paint(); };
  b.onclick = () => onOpen();
  paint();
  return {el: b, attach,
    show(on) { shown = !!on; if (shown) attach(); paint(); },
    tone(color, text) { if (color === tone && (text || '') === what) return; tone = color; what = text || ''; paint(); },
    corner(c) { corner = /^[tb][lr]$/.test(c) ? c : 'br'; paint(); },
    pulse() { if (shown) try { b.animate([{transform: 'scale(1)', opacity: 1}, {transform: 'scale(1.45)', opacity: 1}, {transform: 'scale(1)', opacity: 1}], {duration: 520, iterations: 3}); } catch (_) {} }};
}
const VTTap = {mon: null};
const VTLive = (() => {
  const listeners = new Set(), pending = [], seen = new WeakSet();
  let attachedAt = 0, lastFrame = 0;
  const census = {since: Date.now(), frames: 0, hidden: 0, nonText: 0, channels: {}, keys: {}, samples: {}};
  const note = (frame, hidden) => {
    census.frames++; if (hidden) census.hidden++;
    const keys = census.keys[frame.channel] || (census.keys[frame.channel] = []), samples = census.samples[frame.channel] || (census.samples[frame.channel] = []);
    for (const x of frame.items.slice(0, 5)) for (const k of Object.keys(x)) if (!keys.includes(k) && keys.length < 80) keys.push(k);
    if (samples.length < 3 && frame.items[0]) samples.push(JSON.stringify(frame.items[0]).slice(0, 1000));
  };
  const emit = frame => { if (!listeners.size) { if (pending.push(frame) > 200) pending.shift(); return; } for (const fn of listeners) try { fn(frame); } catch (_) {} };
  const watch = ws => {
    if (!ws || seen.has(ws) || !/(^|\.)gmgn\.ai(:|\/|$)/.test(String(ws.url).replace(/^wss?:\/\//, ''))) return;
    seen.add(ws); attachedAt = attachedAt || Date.now();
    ws.addEventListener('message', e => {
      lastFrame = Date.now();
      if (typeof e.data !== 'string') { census.nonText++; return; }
      const ch = e.data.slice(0, 200).match(/"channel"\s*:\s*"([^"]{1,40})"/)?.[1] || '?';
      if (ch in census.channels || Object.keys(census.channels).length < 60) census.channels[ch] = (census.channels[ch] || 0) + 1;
      if (!/"(token_activity|token_activity_info_all|token_stat)"/.test(e.data)) { if (VTTap.mon) try { VTTap.mon(e.data, 'gmgn-ws'); } catch (_) {} return; }
      const frame = VTCore.gmgnFrame(e.data);
      if (frame) { try { note(frame, document.hidden); } catch (_) {} emit(frame); }
    });
  };
  if (typeof location !== 'undefined' && location.hostname === 'gmgn.ai') {
    try { performance.setResourceTimingBufferSize(1500); } catch (_) {}
    try {
      const page = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window, WS = page.WebSocket;
      page.WebSocket = new Proxy(WS, {construct(target, args, newTarget) { const ws = Reflect.construct(target, args, newTarget); try { watch(ws); } catch (_) {} return ws; }});
      const send = WS.prototype.send;
      WS.prototype.send = function (...args) { try { watch(this); } catch (_) {} return send.apply(this, args); };
    } catch (_) {}
  }
  return {on(fn) { listeners.add(fn); pending.splice(0).forEach(emit); }, attachedAt: () => attachedAt, lastFrame: () => lastFrame, census: () => census};
})();
const PhotonProbe = (() => {
  if (typeof location === 'undefined' || location.hostname !== 'photon-sol.tinyastro.io') return null;
  const SECRET = /token|secret|passw|pwd|auth|session|^sid$|cookie|csrf|xsrf|api[-_]?key|private|seed|mnemonic|otp|^code$|signature|^pk$|^sk$|mail|phone|balance/i;
  const ACCOUNT = /wallet|balance|portfolio|position|order|user|account|profile|referr|settings|login/i;
  const INTEREST = /\b(bots?|volume[_ -]?bots?|wash\w*|maker\w*|snipers?|bundle\w*|insiders?|holders?|trades?|swaps?|tags?)\b|bot_|_bot|bot[A-Z]/;
  const ADDR = /[1-9A-HJ-NP-Za-km-z]{32,44}/g, clean = t => String(t).replace(ADDR, '<addr>').replace(/\b[0-9a-f]{24,}\b/gi, '<id>');
  const rep = {since: Date.now(), sockets: {}, http: {}, events: {}, keys: {}, samples: {}, domLines: []};
  const redact = (v, depth = 0) => {
    if (typeof v === 'string') { const t = clean(v.replace(/eyJ[\w-]+\.[\w-]+\.[\w-]*/g, '[jwt]')); return t.length > 200 ? t.slice(0, 200) + '…' : t; }
    if (!v || typeof v !== 'object') return v;
    if (depth > 6) return '[deep]';
    if (Array.isArray(v)) return v.slice(0, 4).map(x => redact(x, depth + 1));
    const o = {}; for (const [k, x] of Object.entries(v).slice(0, 60)) o[clean(k)] = SECRET.test(k) ? '[redacted]' : redact(x, depth + 1); return o;
  };
  const record = (source, raw) => {
    let msg = raw;
    if (typeof raw === 'string') { const i = raw.search(/[[{]/); if (i < 0) return; try { msg = JSON.parse(raw.slice(i)); } catch (_) { return; } }
    if (!msg || typeof msg !== 'object') return;
    const first = Array.isArray(msg) ? msg.find(x => x && typeof x === 'object') : msg;
    const name = clean(source + ':' + String(first?.type ?? first?.event ?? first?.channel ?? first?.e ?? first?.op ?? (Array.isArray(msg) && typeof msg[0] === 'string' ? msg[0] : '?')).slice(0, 40));
    if (!(name in rep.events) && Object.keys(rep.events).length >= 80) return;
    rep.events[name] = (rep.events[name] || 0) + 1;
    if (ACCOUNT.test(name) || ACCOUNT.test(Object.keys(first || {}).join(' '))) return;
    if (rep.events[name] > 200) return;
    const keys = rep.keys[name] || (rep.keys[name] = []);
    const walk = (o, pre, d) => { if (!o || typeof o !== 'object' || d > 2 || keys.length >= 120) return; for (const [k, v] of Object.entries(Array.isArray(o) ? (o[0] ?? {}) : o).slice(0, 60)) { const path = pre + clean(k); if (!keys.includes(path)) keys.push(path); walk(v, path + '.', d + 1); } };
    walk(first, '', 0);
    const samples = rep.samples[name] || (rep.samples[name] = []);
    if (samples.length < 3) { const text = JSON.stringify(msg); if (INTEREST.test(text)) samples.push(JSON.stringify(redact(msg)).slice(0, 1500)); }
  };
  try {
    const page = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window, WS = page.WebSocket;
    page.WebSocket = new Proxy(WS, {construct(target, args, newTarget) {
      const ws = Reflect.construct(target, args, newTarget);
      try { const u = clean(String(args[0]).replace(/\?.*$/, '')); rep.sockets[u] = (rep.sockets[u] || 0); ws.addEventListener('message', e => { rep.sockets[u]++; if (typeof e.data === 'string') { try { record('ws', e.data); } catch (_) {} if (VTTap.mon) try { VTTap.mon(e.data, 'photon-ws'); } catch (_) {} } }); } catch (_) {}
      return ws;
    }});
    const f = page.fetch;
    page.fetch = function (...args) {
      const p = f.apply(this, args);
      if (VTTap.mon) p.then(r => /json/.test(r.headers?.get?.('content-type') || '') ? r.clone().text() : null).then(t => { if (t && VTTap.mon) VTTap.mon(t, 'photon-http'); }).catch(() => {});
      try {
        const url = String(args[0]?.url || args[0]), path = clean(url.replace(/^https?:\/\/[^/]+/, '').replace(/\?.*$/, ''));
        if (INTEREST.test(path) && !ACCOUNT.test(path) && !((rep.samples['http ' + path.slice(0, 60) + ':?'] || []).length >= 3))
          p.then(r => { rep.http[path] = (rep.http[path] || 0) + 1; const ct = r.headers?.get?.('content-type') || ''; if (/event-stream/.test(ct) || !/json|text/.test(ct)) return null; return r.clone().text(); })
            .then(t => { if (t && t.length < 500000) record('http ' + path.slice(0, 60), t); }).catch(() => {});
      } catch (_) {}
      return p;
    };
  } catch (_) {}
  const report = () => {
    const lines = (document.body?.innerText || '').split('\n').map(x => x.trim()).filter(x => x && x.length < 120 && /volume\s*bot|bot\s*vol|wash|\bbots?\b/i.test(x)).map(clean);
    return JSON.stringify({...rep, page: clean(location.pathname), domLines: [...new Set(lines)].slice(0, 30), copiedAt: new Date().toISOString()}, null, 1);
  };
  // No floating button of its own any more: the "copy Photon report" button lives at the bottom of the monitor dock.
  return {report, count: () => Object.values(rep.events).reduce((a, x) => a + x, 0)};
})();
// ============ Monitor: coins seen on GMGN and Photon list pages ============
const VTMon = (() => {
  if (typeof location === 'undefined') return null;
  const host = location.hostname, GMGN = host === 'gmgn.ai', PHOTON = host === 'photon-sol.tinyastro.io';
  if ((!GMGN && !PHOTON) || window.top !== window.self) return null;
  const P = 'vts3.mon.', get = (k, d) => GM_getValue(P + k, d), set = (k, v) => GM_setValue(P + k, v);
  const CAP = 1500, SHOW = 40, map = new Map(), byPool = new Map(), subs = new Set(), stats = {frames: 0, parsed: 0, skipped: 0, rows: 0, dex: 0, dexErr: 0, since: Date.now()};
  const FIELDS = ['symbol', 'name', 'href', 'vol', 'liq', 'holders', 'top10', 'bundler', 'dev', 'rug', 'buys', 'sells', 'smart', 'migrated', 'vol5m', 'vol1h', 'buys5m', 'sells5m', 'dexPair', 'dexId', 'pad', 'progress', 'created', 'fees'];
  let dirty = false, parseSec = 0, parseMs = 0, shown = [], lastRefresh = 0, busy = false, solUsd = null;
  const isList = () => PHOTON ? !/\/lp\//.test(location.pathname) : !/\/sol\/token\//.test(location.pathname);
  function evict() { const listed = new Set(shown); let old = null; for (const w of map.values()) if (!listed.has(w) && (!old || (w.seen || w.first) < (old.seen || old.first))) old = w; if (old) drop(old.key, old); else map.delete(map.keys().next().value); }
  const drop = (k, w) => { map.delete(k); if (w.pool && byPool.get(w.pool) === k) byPool.delete(w.pool); };
  function ingest(t, now) {
    const key = t.mint || byPool.get(t.pool) || 'p:' + t.pool, pk = t.pool ? 'p:' + t.pool : null, dex = t.src === 'dex', dom = /-dom$/.test(t.src || '');
    let w = map.get(key);
    if (t.mint && pk && pk !== key && map.has(pk)) { const old = map.get(pk); map.delete(pk);
      if (!w) { w = old; w.key = key; map.set(key, w); }
      else { for (const k of FIELDS) if (w[k] == null && old[k] != null) w[k] = old[k]; if (!w.snaps.length) w.snaps = old.snaps; w.ticks += old.ticks; w.seen = Math.max(w.seen || 0, old.seen || 0); w.first = Math.min(w.first, old.first); } }
    if (!w) { if (map.size >= CAP) evict(); w = {key, first: now, ticks: 0, snaps: []}; map.set(key, w); }
    if (t.mint) w.mint = t.mint;
    if (t.pool && !w.pool) w.pool = t.pool;
    if (t.pool) byPool.set(t.pool, key);
    for (const k of FIELDS) { if (t[k] == null || t[k] === '' || (k === 'pad' && w.pad && (dex || dom)) || (dom && w.dexAt && (k === 'symbol' || k === 'name' || k === 'liq'))) continue; w[k] = t[k]; }
    if (t.cto) w.cto = true;
    if (t.holders > 0) { const hs = w.hs || (w.hs = []), l = hs[hs.length - 1]; if (!l || now - l.t >= 10000) { hs.push({t: now, h: t.holders}); if (hs.length > 40) hs.shift(); } else l.h = t.holders; }
    if (!dex) { w.src = t.src; w.seen = now; w.ticks++; } else w.dexAt = now;
    if (t.mc > 0) {
      const ok = dex || !(w.dexMc > 0 && now - w.dexAt < 60000) || (t.mc / w.dexMc < 1.4 && t.mc / w.dexMc > 0.6);
      if (dex) w.dexMc = t.mc;
      if (ok) { w.mc = t.mc; const last = w.snaps[w.snaps.length - 1];
        if (!last || now - last.t >= 4000 || Math.abs(t.mc / last.mc - 1) >= 0.02) { w.snaps.push({t: now, mc: t.mc}); if (w.snaps.length > 40) w.snaps.shift(); } }
    }
    dirty = true;
    return w;
  }
  function walk(o, src, depth, now) {
    if (!o || typeof o !== 'object' || depth > 4) return;
    if (Array.isArray(o)) { for (let i = 0; i < o.length && i < 400; i++) walk(o[i], src, depth + 1, now); return; }
    const t = VTCore.monNorm(o, src);
    if (t) { ingest(t, now); stats.rows++; return; }
    let n = 0; for (const k in o) { const v = o[k]; if (v && typeof v === 'object') { walk(v, src, depth + 1, now); if (++n > 60) break; } }
  }
  const HINT = /"(?:usd_)?market_cap"|"marketCap"|"mc(?:_usd)?"\s*:|"fdv"|"liquidity/;
  function feed(text, src) {
    if (typeof text !== 'string' || text.length < 60 || text.length > 1500000) return;
    stats.frames++;
    const now = Date.now(), sec = Math.floor(now / 1000);
    if (sec !== parseSec) { parseSec = sec; parseMs = 0; }
    if (parseMs > 12 || !HINT.test(text)) { stats.skipped++; return; }
    const t0 = performance.now();
    try { const i = text.search(/[[{]/); if (i >= 0) walk(JSON.parse(i ? text.slice(i) : text), src, 0, now); } catch (_) {}
    parseMs += performance.now() - t0; stats.parsed++;
    if (document.hidden && typeof tick === 'function') tick();
  }
  VTTap.mon = feed;
  if (GMGN) try {
    const page = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window, LIST = /\/(?:defi|vas|api|tapi)\/.*(?:rank|trench|pump|new_pair|new_pool|pairs|trending|new_creation|cards|completed)/i, f = page.fetch;
    if (typeof f === 'function') page.fetch = function (...args) {
      const p = f.apply(this, args);
      try { const url = String(args[0]?.url || args[0] || ''); if (LIST.test(url)) p.then(r => r.clone().text()).then(t => feed(t, 'gmgn-http')).catch(() => {}); } catch (_) {}
      return p;
    };
    const X = page.XMLHttpRequest?.prototype, open = X?.open;
    if (open) X.open = function (m, url, ...rest) { try { if (LIST.test(String(url || ''))) this.addEventListener('load', () => { try { if (typeof this.responseText === 'string') feed(this.responseText, 'gmgn-http'); } catch (_) {} }); } catch (_) {} return open.call(this, m, url, ...rest); };
  } catch (_) {}
  const money = (txt, re) => { const m = txt.match(re); return m ? parseFloat(m[1].replace(/,/g, '')) * ({K: 1e3, M: 1e6, B: 1e9}[(m[2] || '').toUpperCase()] || 1) : null; };
  const firstText = el => { const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); for (let n = tw.nextNode(), i = 0; n && i < 12; n = tw.nextNode(), i++) { const s = n.nodeValue.trim(); if (s && /[A-Za-z0-9]/.test(s)) return s; } return ''; };
  function scanDom(force, bgOk = false) {
    if ((document.hidden && !force && !bgOk) || (!isList() && !force)) return 0;
    const now = Date.now(), as = document.querySelectorAll(PHOTON ? 'a[href*="/lp/"]' : 'a[href*="/sol/token/"]'), re = PHOTON ? /\/lp\/([1-9A-HJ-NP-Za-km-z]{32,44})/ : /\/sol\/token\/(?:[A-Za-z0-9]+_)?([1-9A-HJ-NP-Za-km-z]{32,44})/, seen = new Set();
    let n = 0;
    for (const a of as) {
      if (n >= 250) break;
      const href = a.getAttribute('href') || '', m = href.match(re);
      if (!m || seen.has(m[1]) || a.closest('#vts-root,#vts-dock')) continue;
      seen.add(m[1]);
      const row = a.closest('tr,li,[class*="row"],[class*="card"],[class*="item"]') || a, txt = (row.textContent || '').replace(/\s+/g, ' ').slice(0, 500);
      const badgeStr = [href, ...[...row.querySelectorAll('img,[title],[alt],[class*="tag"],[class*="badge"],[class*="launch"]')].map(el => [el.getAttribute?.('src'), el.getAttribute?.('alt'), el.getAttribute?.('title'), el.textContent].filter(Boolean).join(' '))].join(' ');
      const t = {src: PHOTON ? 'photon-dom' : 'gmgn-dom', mc: money(txt, /(?:MC|Mkt\.?\s*Cap|Market\s*Cap)\s*:?\s*\$?\s*([\d.,]+)\s*([KMB])?/i), vol: money(txt, /(?:\bVol(?:ume)?|\bV)\s*:?\s*\$\s*([\d.,]+)\s*([KMB])?/i),
        liq: money(txt, /(?:Liq(?:uidity)?)\s*:?\s*\$?\s*([\d.,]+)\s*([KMB])?/i)};
      const bn = txt.match(/(?:Bnd|Bundl\w*)\s*:?\s*([\d.]+)\s*%/i); if (bn) t.bundler = parseFloat(bn[1]);
      const fe = txt.match(/(?:\bFees?\s*:?\s*|\bF\s+)([\d.]+)\s*(K)?(?:\s*SOL)?(?=\s|$)(?!\s*%)/i); if (fe) t.fees = parseFloat(fe[1]) * (fe[2] ? 1e3 : 1);
      const sym = firstText(a).split(/\s+/)[0].replace(/^\$/, '').slice(0, 14); if (sym && !/^\$?[\d.,]+\s*[KMBsmhd%]?$/i.test(sym)) t.symbol = sym;
      if (PHOTON) { t.pool = m[1]; try { t.href = new URL(href, location.origin).href; } catch (_) {}
        for (const el of [row, ...row.querySelectorAll('[data-address],[data-mint],[data-token],[data-token-address],[data-clipboard-text],[data-copy]')]) { const v = [...el.attributes].map(x => x.value).find(x => VTCore.MINT.test(x) && x !== m[1]); if (v) { t.mint = v; break; } }
      } else t.mint = m[1];
      t.pad = VTCore.detectPad({launchpad: badgeStr}, t.mint || m[1], href);
      const w = ingest(t, now); n++;
      // Track dataset.vtsHidden so recycled React virtual-scroll rows are always restored when a new coin reuses the DOM node.
      if (w.pad === 'other') { row.style.display = 'none'; row.dataset.vtsHidden = '1'; }
      else if (row.dataset.vtsHidden === '1') { row.style.display = ''; delete row.dataset.vtsHidden; }
    }
    return n;
  }
  const dexGet = url => new Promise(res => GM_xmlhttpRequest({method: 'GET', url, headers: {Accept: 'application/json'}, timeout: 8000,
    onload: r => { let d = null; if (r.status === 200) try { d = JSON.parse(r.responseText); } catch (_) {} res({status: r.status, data: d}); }, onerror: () => res({status: 0, data: null}), ontimeout: () => res({status: 0, data: null})}));
  async function dexPairs(mints, pools) {
    const jobs = [];
    if (mints.length) jobs.push(dexGet('https://api.dexscreener.com/tokens/v1/solana/' + mints.slice(0, 30).join(',')).then(r => { if (r.status !== 200) stats.dexErr++; return Array.isArray(r.data) ? r.data : []; }));
    if (pools.length) jobs.push(dexGet('https://api.dexscreener.com/latest/dex/pairs/solana/' + pools.slice(0, 30).join(',')).then(r => { if (r.status !== 200) stats.dexErr++; return Array.isArray(r.data?.pairs) ? r.data.pairs : Array.isArray(r.data?.pair) ? r.data.pair : r.data?.pair ? [r.data.pair] : []; }));
    stats.dex += jobs.length;
    return (await Promise.all(jobs)).flat().filter(p => p?.chainId === 'solana' && p.baseToken?.address && p.pairAddress);
  }
  function dexByMint(pairs) {
    const out = new Map(), n = v => VTCore.number(v) || 0;
    for (const p of pairs) { const m = p.baseToken.address, o = out.get(m) || {mint: m, liq: 0, vol5m: 0, vol1h: 0, buys5m: 0, sells5m: 0, best: null, pools: []};
      o.liq += n(p.liquidity?.usd); o.vol5m += n(p.volume?.m5); o.vol1h += n(p.volume?.h1); o.buys5m += n(p.txns?.m5?.buys); o.sells5m += n(p.txns?.m5?.sells); o.pools.push(p.pairAddress);
      if (!o.best || n(p.liquidity?.usd) > n(o.best.liquidity?.usd)) o.best = p; out.set(m, o); }
    return out;
  }
  async function enrich(list) {
    const mints = list.filter(w => w.mint).map(w => w.mint), pools = list.filter(w => !w.mint && w.pool).map(w => w.pool);
    if (!mints.length && !pools.length) return 0;
    if (GMGN) {
      const needPad = list.filter(w => w.mint && ((!w.pad && !w.padTried) || w.fees == null && !w.feeTried)).map(w => { w.padTried = 1; w.feeTried = 1; return w.mint; }).slice(0, 30);
      if (needPad.length) {
        try {
          const r = await fetch('/api/v1/mutil_window_token_info', {method: 'POST', credentials: 'include', headers: {'content-type': 'application/json'}, body: JSON.stringify({chain: 'sol', addresses: needPad})}).then(x => x.json()).catch(() => null);
          const rows = Array.isArray(r?.data) ? r.data : [];
          for (const info of rows) {
            const addr = info?.address;
            if (!addr || !map.has(addr)) continue;
            const det = VTCore.detectPad(info, addr, '');
            const tf = VTCore.number(info.total_fee ?? info.total_fees ?? info.total_gas_fee ?? info.fee);
            const w = map.get(addr);
            if (w) { if (!w.pad) w.pad = det || 'other'; if (tf != null && tf >= 0) w.fees = tf; }
          }
        } catch (_) {}
      }
    }
    const pairs = await dexPairs(mints, pools), now = Date.now(), by = dexByMint(pairs);
    for (const p of pairs) { const pu = VTCore.number(p.priceUsd), pn = VTCore.number(p.priceNative); if (p.quoteToken?.address === VTCore.WSOL_MINT && pu > 0 && pn > 0) { solUsd = pu / pn; break; } }
    for (const p of pairs) if (byPool.has(p.pairAddress) || map.has('p:' + p.pairAddress)) ingest({src: 'dex', mint: p.baseToken.address, pool: p.pairAddress}, now);
    for (const o of by.values()) { const p = o.best, mc = VTCore.number(p.marketCap) ?? VTCore.number(p.fdv);
      if (!map.has(o.mint)) continue;
      const qAddr = p.quoteToken?.address || '';
      const dPad = VTCore.detectPad({dexId: p.dexId, quote_address: qAddr}, o.mint, p.url || '');
      ingest({src: 'dex', mint: o.mint, symbol: p.baseToken.symbol, name: p.baseToken.name, mc, liq: o.liq, vol5m: o.vol5m, vol1h: o.vol1h, buys5m: o.buys5m, sells5m: o.sells5m, dexPair: p.pairAddress, dexId: p.dexId, pad: dPad}, now); }
    return by.size;
  }
  const hash = s => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return h; };
  function record(now) {
    if (!get('scoreOn', true)) return;
    const add = [];
    for (const w of map.values()) { const ev = w.ev;
      if (!ev || !w.pass || !(w.mc > 0) || now - (w.seen || 0) > 90000) continue;
      if (ev.wake && !(now - (w.flaggedAt || 0) < 1800000)) { w.flaggedAt = now; add.push({k: w.key, m: w.mint || null, p: w.pool || null, s: w.symbol || null, kind: 'wake', t: now, mc0: w.mc, sc: ev.score}); }
      else if (!ev.wake && !w.flaggedAt && !w.ctlAt && w.ticks >= 2 && hash(w.key) % 4 === 0) { w.ctlAt = now; add.push({k: w.key, m: w.mint || null, p: w.pool || null, s: w.symbol || null, kind: 'ctl', t: now, mc0: w.mc, sc: ev.score}); }
    }
    if (!add.length) return;
    const log = get('log', []), recent = new Set(log.filter(x => now - x.t < 1800000).map(x => x.kind + x.k));
    const fresh = add.filter(x => !recent.has(x.kind + x.k));
    if (fresh.length) set('log', [...log, ...fresh].slice(-800));
  }
  async function settle() {
    if (busy || !get('scoreOn', true)) return;
    const now = Date.now(), log = get('log', []), due = []; let changed = false;
    for (const x of log) for (const m of [10, 30]) { const k = 'r' + m; if (k in x) continue; const at = x.t + m * 60000; if (now > at + 240000) { x[k] = null; changed = true; } else if (now >= at) due.push(x); }
    if (!due.length) { if (changed) set('log', log); return; }
    busy = true;
    try {
      const rows = [...new Set(due)].slice(0, 30), ids = new Set(rows.map(x => x.kind + x.k + x.t));
      const by = dexByMint(await dexPairs(rows.filter(x => x.m).map(x => x.m), rows.filter(x => !x.m && x.p).map(x => x.p))), poolMint = new Map();
      for (const o of by.values()) for (const p of o.pools) poolMint.set(p, o.mint);
      const cur = get('log', []), now2 = Date.now();
      for (const y of cur) for (const m of [10, 30]) { const k = 'r' + m, at = y.t + m * 60000; if (k in y || now2 < at) continue;
        const o = ids.has(y.kind + y.k + y.t) ? by.get(y.m || poolMint.get(y.p)) : null, mc = o && (VTCore.number(o.best.marketCap) ?? VTCore.number(o.best.fdv));
        if (mc > 0 && y.mc0 > 0) y[k] = Math.round((mc / y.mc0 - 1) * 1000) / 10; else if (now2 > at + 240000) y[k] = null; }
      set('log', cur);
    } finally { busy = false; }
  }
  let aiSnap = null;
  function aiCopy() { const now = Date.now(), rows = shown.filter(w => w.mint).slice(0, 25); aiSnap = {t: now, rows}; return VTCore.aiPrompt(rows, now); }
  function aiLog(text) {
    const now = Date.now(), rows = aiSnap ? aiSnap.rows : shown.filter(w => w.mint), picks = VTCore.parsePicks(text, rows);
    if (!picks.length) return {picks: [], ctl: 0, none: /\bNONE\b/i.test(text || '')};
    const mcOf = m => { const w = map.get(m) || rows.find(x => x.mint === m); return w && w.mc > 0 ? w.mc : null; };
    const picked = new Set(picks.map(p => p.mint)), others = rows.filter(w => !picked.has(w.mint) && mcOf(w.mint)), add = [];
    for (const p of picks) { const mc0 = mcOf(p.mint); if (!mc0) continue;
      add.push({kind: 'pick', m: p.mint, s: p.symbol, t: now, mc0, why: p.why});
      if (others.length) { const o = others.splice((hash(p.mint) + now) % others.length, 1)[0]; add.push({kind: 'ctl', m: o.mint, s: o.symbol || null, t: now, mc0: mcOf(o.mint)}); } }
    set('picks', [...get('picks', []), ...add].slice(-600));
    return {picks: add.filter(x => x.kind === 'pick'), ctl: add.filter(x => x.kind === 'ctl').length};
  }
  let pbusy = false;
  async function settlePicks() {
    if (pbusy) return;
    const now = Date.now(), log = get('picks', []), LATE = 7200000, due = []; let changed = false;
    for (const x of log) for (const m of [60, 240]) { const k = 'r' + m; if (k in x) continue; const at = x.t + m * 60000; if (now > at + LATE) { x[k] = null; changed = true; } else if (now >= at) due.push(x); }
    if (!due.length) { if (changed) set('picks', log); return; }
    pbusy = true;
    try {
      const by = dexByMint(await dexPairs([...new Set(due.map(x => x.m))].slice(0, 30), [])), cur = get('picks', []), now2 = Date.now();
      for (const y of cur) for (const m of [60, 240]) { const k = 'r' + m, at = y.t + m * 60000; if (k in y || now2 < at) continue;
        const o = by.get(y.m), mc = o && (VTCore.number(o.best.marketCap) ?? VTCore.number(o.best.fdv));
        if (mc > 0 && y.mc0 > 0) { y[k] = Math.round((mc / y.mc0 - 1) * 1000) / 10; y['late' + m] = Math.round((now2 - at) / 60000); } else if (now2 > at + LATE) y[k] = null; }
      set('picks', cur);
    } finally { pbusy = false; }
  }
  function evaluate(now) {
    const out = [];
    for (const [k, w] of map) {
      if (now - (w.seen || w.first) > 900000) { drop(k, w); continue; }
      w.ev = VTCore.monEval(w, now); w.pass = VTCore.monPass(w);
      if (w.pass && now - (w.seen || 0) <= 300000) out.push(w);
    }
    out.sort((a, b) => (b.ev.wake - a.ev.wake) || (b.ev.score - a.ev.score) || ((b.ev.velPct || 0) - (a.ev.velPct || 0)));
    shown = out.slice(0, SHOW);
    try {
      const page = typeof unsafeWindow !== 'undefined' ? unsafeWindow : window, rows = shown.map(w => ({symbol: w.symbol || null, name: w.name || null, address: w.mint || w.pool, mint: w.mint || null, pool: w.pool || null, mc_usd: Math.round(w.mc || 0),
        liquidity_usd: Math.round(w.liq || 0), volume_5m_usd: w.vol5m == null ? null : Math.round(w.vol5m), mc_pct_per_min: w.ev.velPct == null ? null : +w.ev.velPct.toFixed(1), gain_from_low_pct: w.ev.gain == null ? null : Math.round(w.ev.gain),
        drawdown_pct: w.ev.drawdown == null ? null : Math.round(w.ev.drawdown), waking_up: w.ev.wake, alpha_score: w.ev.score, buy_ratio_pct: w.ev.buyShare == null ? null : Math.round(w.ev.buyShare), holders: w.holders ?? null, top10_pct: w.top10 ?? null, bundler_pct: w.bundler ?? null, dev_pct: w.dev ?? null, fees_sol: w.fees != null ? +(+w.fees).toFixed(2) : null,
        smart_buys: w.smart ?? null, gmgn_url: w.mint ? 'https://gmgn.ai/sol/token/' + w.mint : null, photon_url: w.href || (w.pool ? 'https://photon-sol.tinyastro.io/en/lp/' + w.pool : null), seen_at: w.seen || null, ticks: w.ticks, source: w.src || null}));
      page.__MY_TRENCH_ALPHA__ = typeof cloneInto === 'function' ? cloneInto(rows, page) : rows;
    } catch (_) {}
    return shown;
  }
  const emit = force => { for (const fn of subs) try { fn(force); } catch (_) {} };
  const pickForDex = () => { const now = Date.now(), need = [...map.values()].filter(w => (!w.mint || (!w.pad && !w.padTried) || (!(w.mc > 0) && now - (w.dexAt || 0) > 60000) || (w.pass && now - (w.dexAt || 0) > 30000)) && now - (w.seen || 0) < 300000);
    return [...need.filter(w => !w.mint).slice(0, 30), ...need.filter(w => w.mint).sort((a, b) => (b.ev?.score || 0) - (a.ev?.score || 0)).slice(0, 30)]; };
  async function refresh() {
    const now = Date.now();
    for (const [k, w] of map) if (now - (w.seen || w.first) > 300000) drop(k, w);
    scanDom(true); evaluate(Date.now());
    try { await enrich(pickForDex()); await enrich(shown.filter(w => Date.now() - (w.dexAt || 0) > 5000).slice(0, 30)); } catch (_) {}
    lastRefresh = Date.now(); evaluate(lastRefresh); dirty = false; emit(true);
    return {coins: map.size, shown: shown.length, waking: shown.filter(w => w.ev.wake).length};
  }
  let hot = [], calledAt = 0, called = new Set(), lastTick = 0;
  if (get('alertOn', true)) set('alertOn', false);   // a tab that still runs 5.4.0 reads this switch and stops ringing before it is reloaded
  const TAB = Math.random().toString(36).slice(2, 10);
  function isLeader(now) { const L = get('leader', null); if (!L || L.id === TAB || now - L.t > 30000) { if (!L || L.id !== TAB || now - L.t > 10000) set('leader', {id: TAB, t: now}); return true; } return false; }
  function signals(now) {
    if (now - calledAt > 60000) { calledAt = now; try { called = new Set((GM_getValue('vts3.calls', []) || []).filter(c => c && c.mint && now - (c.messageAt || 0) < 6 * 3600000).map(c => c.mint)); } catch (_) {} }
    const hotRows = []; for (const w of map.values()) if (w.ev && (w.ev.gain >= 100 || (w.ev.wake && w.ev.score >= 5))) hotRows.push({key: w.key, text: (w.symbol || '') + ' ' + (w.name || '')});
    hot = VTCore.hotThemes(hotRows, 3);
    const minScore = +get('alertScore', 6) || 6;
    for (const w of shown) {
      const ev = w.ev, hs = VTCore.holderSpeed(w.hs, now), leg = VTCore.secondLeg(w.snaps, now), prog = VTCore.curveProgress(w, solUsd);
      w.sig = {holders: hs && hs.perMin >= 10 && hs.pctPerMin >= 3 ? Math.round(hs.perMin) : 0, leg: !!leg?.ok,
        grad: (w.pad === 'pump' || w.pad === 'bonk') && !w.migrated && prog >= 70 && prog <= 95 && ev.buyShare >= 55 && !(ev.velPct < 0) ? Math.round(prog) : 0,
        theme: VTCore.themeOf((w.symbol || '') + ' ' + (w.name || ''), hot), winners: w.winN || 0, called: !!(w.mint && called.has(w.mint))};
      Object.assign(w.sig, VTCore.monSignals(w, w.sig, minScore));
    }
  }
  const rpcUrl = () => { const k = String(GM_getValue('vts3.rpcKey', '') || '').trim(); return !k ? null : /^https:\/\//i.test(k) ? k : 'https://mainnet.helius-rpc.com/?api-key=' + encodeURIComponent(k); };
  const rpc = (method, params) => new Promise(res => { const url = rpcUrl(); if (!url) return res(null);
    GM_xmlhttpRequest({method: 'POST', url, headers: {'Content-Type': 'application/json'}, data: JSON.stringify({jsonrpc: '2.0', id: 'vtm', method, params}), timeout: 25000,
      onload: r => { let d = null; try { d = JSON.parse(r.responseText); } catch (_) {} res(d?.result ?? null); }, onerror: () => res(null), ontimeout: () => res(null)}); });
  const txsOf = res => (Array.isArray(res) ? res : Array.isArray(res?.data) ? res.data : Array.isArray(res?.transactions) ? res.transactions : [])
    .map(x => x?.meta ? x : x?.transaction?.meta ? {...x.transaction, blockTime: x.transaction.blockTime ?? x.blockTime} : x);
  const budget = () => { const now = Date.now(); return get('rpcSpend', []).filter(t => now - t < 3600000); };
  const canSpend = () => budget().length < (+get('winCap', 200) || 200);
  async function mintTrades(mint, order, limit) {
    const b = budget(); b.push(Date.now()); set('rpcSpend', b.slice(-1000));
    const r = await rpc('getTransactionsForAddress', [mint, {transactionDetails: 'full', sortOrder: order, limit, commitment: 'confirmed', encoding: 'jsonParsed', maxSupportedTransactionVersion: GM_getValue('vts3.rpcTxVersion', 1), filters: {status: 'succeeded'}}]);
    return r ? txsOf(r).flatMap(tx => VTCore.txTrades(tx, mint, solUsd)) : null;
  }
  let wbusy = false;
  async function winnerJobs(now) {
    if (wbusy || !get('winOn', true) || !rpcUrl()) return; wbusy = true;
    try {
      const done = new Set(get('winLearned', [])), log = get('log', []), paper = get('paper', null);
      const todo = [...log.filter(x => x.m && (x.r30 >= 100 || x.r10 >= 100)).map(x => x.m), ...(paper?.closed || []).filter(x => x.peak >= 2 && x.mint).map(x => x.mint)].filter(m => !done.has(m));
      for (const m of [...new Set(todo)].slice(0, 2)) {
        if (!canSpend()) break;
        const rows = await mintTrades(m, 'asc', 100); done.add(m);
        if (rows && rows.length) set('winners', VTCore.learnWinners(get('winners', {}), VTCore.earlyBuyers(rows), m, Date.now()));
      }
      set('winLearned', [...done].slice(-2000));
      const store = get('winners', {}), minWins = +get('winMin', 2) || 2;
      if (!Object.values(store).some(r => r.n >= minWins)) return;
      for (const w of shown.filter(x => x.mint && (x.ev.wake || x.ev.score >= 4) && now - (x.winAt || 0) > 180000).slice(0, 4)) {
        if (!canSpend()) break;
        w.winAt = now;
        const rows = await mintTrades(w.mint, 'desc', 60); if (!rows) continue;
        const hits = VTCore.winnerHits(store, rows.filter(r => r.side === 'buy' && now - r.at <= 900000).map(r => r.wallet), minWins);
        w.winN = hits.length; w.winList = hits.slice(0, 5);
      }
    } finally { wbusy = false; }
  }
  const PCOST = 0.025;
  function paperState() { const s = get('paper', null), b = +get('paperBank', 10) || 10; return s && s.v === 1 ? s : {v: 1, bank: b, start: b, open: [], closed: [], entries: []}; }
  function paperTick(now) {
    if (!get('paperOn', true)) return;
    const s = paperState(), pol = VTCore.BOT_EXITS[get('paperStyle', 'runner')] || VTCore.BOT_EXITS.runner, tz = new Date().getTimezoneOffset();
    let changed = false;
    for (const p of s.open) {
      const w = map.get(p.mint), live = w && w.mc > 0 && now - Math.max(w.seen || 0, w.dexAt || 0) < 120000 ? w.mc : null;
      if (live) { p.lastMc = live; p.lastAt = now; }
      const evs = live ? VTCore.exitStep(p.s, now, live, pol) : (VTCore.exitClock(p.s, now, pol) ? [{type: 'exit', t: p.s.exitT, reason: p.s.reason}] : []);
      for (const e of evs) {
        changed = true; const cur = live || p.lastMc;
        if (e.type === 'partial') { const part = p.tok * e.frac; p.proceeds += part * cur * (1 - PCOST); p.tok -= part; }
        else {
          // Agreed rule: a rug (-60% inside a minute) counts as -100% on what is still held, the same as the paper bot's
          // engine. (5.2.0 booked the post-drop price less 10%, which makes the paper results look better than the rule.)
          p.proceeds += e.reason === 'rug' || !(cur > 0) ? 0 : p.tok * cur * (1 - PCOST);
          p.tok = 0; p.done = e;
        }
      }
    }
    for (const p of s.open.filter(x => x.done)) { const pnl = p.proceeds - p.size; s.bank += pnl; s.closed.push({t: p.done.t || now, mint: p.mint, sym: p.sym, pnl, ret: pnl / p.size, reason: p.done.reason, peak: p.s.peakM, entryT: p.s.entryT}); }
    s.open = s.open.filter(x => !x.done); if (s.closed.length > 500) s.closed = s.closed.slice(-500);
    const st = VTCore.dayStats(s.closed, now, tz), day = VTCore.dayIndex(now, tz), recent = new Set([...s.open, ...s.closed.filter(x => now - x.t < 6 * 3600000)].map(x => x.mint));
    for (const w of shown) {
      if (!w.sig?.paper || !w.mint || !(w.mc > 0) || recent.has(w.mint) || now - (w.seen || 0) > 90000) continue;
      const d = VTCore.discipline({bankroll: s.bank - st.pnl, lossCap: 0.1, maxTrades: 15}, {pnl: st.pnl, n: (s.entries || []).filter(t => VTCore.dayIndex(t, tz) === day).length});
      if (d.blocked || s.open.length >= 4) break;
      const size = (s.bank - st.pnl) * 0.03;
      s.open.push({mint: w.mint, sym: w.symbol || null, size, tok: size * (1 - PCOST) / w.mc, proceeds: 0, s: VTCore.exitNew(now, w.mc), lastMc: w.mc, lastAt: now, why: w.sig.reasons});
      s.entries = [...(s.entries || []), now].slice(-300); recent.add(w.mint); changed = true;
    }
    if (changed) set('paper', s);
  }
  async function paperPrices(now) {
    const s = paperState(), need = s.open.filter(p => { const w = map.get(p.mint); return !w || now - Math.max(w.seen || 0, w.dexAt || 0) > 60000; }).map(p => p.mint);
    if (!need.length) return;
    const by = dexByMint(await dexPairs(need.slice(0, 30), [])), s2 = paperState(), t = Date.now();
    for (const p of s2.open) { const o = by.get(p.mint), mc = o && (VTCore.number(o.best.marketCap) ?? VTCore.number(o.best.fdv)); if (mc > 0) { p.lastMc = mc; p.lastAt = t; const w = map.get(p.mint); if (w) { w.mc = mc; w.dexAt = t; } } }
    set('paper', s2);
  }
  let n = 0;
  function tick() {
    const now = Date.now(); if (now - lastTick < 2500) return; lastTick = now; n++;
    const hidden = document.hidden, bg = get('bgOn', true);
    if (n % 20 === 0) settlePicks().catch(() => {});
    if (hidden && !bg) { if (n % 10 === 0) settle().catch(() => {}); return; }
    scanDom(false, hidden);
    const lead = isLeader(now);
    if (dirty || n % 4 === 0) { dirty = false; evaluate(now); record(now); signals(now); if (lead) paperTick(now); emit(false); }
    if (n % (hidden ? 10 : 5) === 0 && (isList() || subs.size || hidden) && map.size) enrich(pickForDex()).catch(() => {});
    if (n % 10 === 0) settle().catch(() => {});
    if (lead && n % 10 === 0) { paperPrices(now).catch(() => {}); winnerJobs(now).catch(() => {}); }
  }
  setInterval(tick, 3000);

  return {list: () => shown, size: () => map.size, stats: () => { let priced = 0; for (const w of map.values()) if (w.mc > 0) priced++; return {...stats, coins: map.size, priced, lastRefresh}; }, refresh, on(fn) { subs.add(fn); return () => subs.delete(fn); },
    board: () => VTCore.monStats(get('log', [])), log: () => get('log', []), aiCopy, aiLog, hot: () => hot, paper: () => paperState(), solUsd: () => solUsd,
    winners: () => { const st = get('winners', {}), min = +get('winMin', 2) || 2; return {wallets: Object.keys(st).length, proven: Object.values(st).filter(r => r.n >= min).length, learned: get('winLearned', []).length, calls: budget().length}; }, aiBoard: () => VTCore.pickStats(get('picks', [])), picks: () => get('picks', []), feed, ingest: (t, now = Date.now()) => ingest(t, now), evaluate: () => evaluate(Date.now()), isList, site: PHOTON ? 'photon' : 'gmgn'};
})();
const MON_CSS = R => `
${R} .mon-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 8px}
${R} .mon-ai{display:grid;gap:6px;margin:0 0 8px;padding:8px;border-radius:8px;border:1px solid var(--line2);background:var(--card)}
${R} .mon-ai textarea{width:100%;min-height:70px;resize:vertical;box-sizing:border-box;padding:6px;border-radius:6px;border:1px solid var(--line2);background:var(--well);color:var(--text);font:500 11px/1.4 var(--mono)}
${R} .mon-ai div{display:flex;gap:6px;align-items:center}
${R} .mon-ai button{padding:5px 8px;font-size:11px;border-radius:6px}
${R} .mon-head .lbl{flex:1 0 auto;max-width:100%;overflow:hidden;text-overflow:ellipsis}
${R} .mon-head button{padding:5px 8px;font-size:11px;border-radius:6px}
${R} .mon-chips{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 8px}
${R} .mon-chips button{padding:4px 8px;border-radius:6px;font:750 10px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
${R} .mon-chips button.on{background:var(--buy-bg);border-color:var(--buy-line);color:var(--buy)}
${R} .mon-note{margin:0 0 6px;font-size:11px;line-height:1.4;color:var(--muted)}
${R} .mon-list{display:grid;gap:6px;max-height:46vh;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;padding-right:2px}
${R} .mon-card{display:block;padding:8px 10px;border-radius:10px;border:1px solid var(--line2);background:var(--card);cursor:pointer}
${R} .mon-card:hover{border-color:var(--accent)}
${R} .mon-card.hot{border-color:var(--buy-line);background:linear-gradient(90deg,var(--buy-bg),var(--card) 72%)}
${R} .mon-top{display:flex;align-items:baseline;gap:6px;min-width:0}
${R} .mon-top a{flex:none;max-width:45%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:850 14px/1.15 var(--sans);color:var(--text);text-decoration:none}
${R} .mon-top a:hover{text-decoration:underline}
${R} .mon-top .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:650 11px/1.15 var(--sans);color:var(--muted)}
${R} .mon-top .sc{flex:none;padding:2px 6px;border-radius:5px;border:1px solid var(--line3);font:800 10px/1 var(--mono);color:var(--text)}
${R} .mon-card.hot .sc{border-color:var(--buy-line);background:var(--buy-bg);color:var(--buy)}
${R} .mon-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px 6px;margin-top:6px}
${R} .mon-grid div{min-width:0}
${R} .mon-grid span{display:block;font:650 9.5px/1.2 var(--mono);color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
${R} .mon-grid b{display:block;font:800 11.5px/1.25 var(--mono);font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
${R} .mon-tags{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
${R} .mon-tags span,${R} .mon-tags a,${R} .mon-tags button{padding:3px 6px;border-radius:5px;border:1px solid var(--line2);background:var(--well);font:750 10px/1 var(--mono);color:var(--muted);text-decoration:none;white-space:nowrap}
${R} .mon-tags .ok{border-color:var(--buy-line);color:var(--buy);background:var(--buy-bg)}
${R} .mon-tags .warn{border-color:var(--warn-line);color:var(--warn);background:var(--warn-bg)}
${R} .mon-tags a,${R} .mon-tags button{color:var(--accent);border-color:var(--line3);cursor:pointer}
${R} .mon-board{margin-top:8px;padding:8px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);font-size:11.5px;line-height:1.45;color:var(--muted)}
${R} .mon-board b{color:var(--text)}
${R} .mon-board .lbl{display:block;margin-bottom:3px}
`;
function monUI(box, opts) {
  const M = VTMon, el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const usd = n => !(n > 0) ? '—' : n >= 1e6 ? '$' + (n / 1e6).toFixed(2) + 'M' : n >= 1e3 ? '$' + (n / 1e3).toFixed(1) + 'K' : '$' + Math.round(n), sg = v => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0) + '%';
  const head = el('div', 'mon-head'), title = el('span', 'lbl', 'Monitor'), bRef = el('button', '', '⟳ Refresh'), bCopy = el('button', '', 'Copy JSON'), chips = el('div', 'mon-chips'), note = el('p', 'mon-note'), list = el('div', 'mon-list'), board = el('div', 'mon-board');
  const bAi = el('button', '', 'Copy for AI'), bPick = el('button', '', 'Log AI picks'), aiBox = el('div', 'mon-ai'), aiTa = el('textarea'), aiRow = el('div'), aiSave = el('button', '', 'Save picks'), aiCancel = el('button', '', 'Cancel'), aiMsg = el('span', 'mon-note');
  bRef.type = bCopy.type = bAi.type = bPick.type = aiSave.type = aiCancel.type = 'button'; bRef.title = 'Read the page again, drop coins not seen for 5 min and pull fresh numbers from DEX Screener';
  bAi.title = 'Copy the list with fixed instructions for a chat agent (Grok etc.): it answers PICK <mint> | reason, at most 2'; bPick.title = 'Paste the agent\'s answer: its picks are checked 1 h and 4 h later against coins from the same list it did not pick';
  aiTa.placeholder = 'Paste the agent\'s answer here (lines like: PICK <mint> | reason)'; aiRow.append(aiSave, aiCancel, aiMsg); aiBox.append(aiTa, aiRow); aiBox.hidden = true;
  head.append(title, bRef, bCopy, bAi, bPick); box.replaceChildren(head, aiBox, chips, note, list, board);
  if (!M) { note.textContent = 'The monitor runs on GMGN and Photon pages.'; return {render() {}}; }
  const FILTERS = [['all', 'All (3 Pads)'], ['pump', 'Pumpfun'], ['bonk', 'Bonk'], ['stonk', 'Stonk.fun'], ['wake', 'Waking'], ['prime', 'Score 4+'], ['smart', 'Smart buys'], ['signals', 'Signals']];
  let filter = GM_getValue('vts3.mon.filter', 'all'), inside = false, said = '';
  for (const [k, label] of FILTERS) { const b = el('button', k === filter ? 'on' : '', label); b.type = 'button'; b.dataset.f = k;
    b.onclick = () => { filter = k; GM_setValue('vts3.mon.filter', k); for (const x of chips.children) x.classList.toggle('on', x === b); render(true); }; chips.append(b); }
  list.addEventListener('wheel', e => e.stopPropagation(), {passive: true});
  list.addEventListener('pointerenter', () => { inside = true; });
  list.addEventListener('pointerleave', () => { inside = false; render(false); });
  bRef.onclick = async () => { bRef.disabled = true; bRef.textContent = 'Refreshing…'; try { const r = await M.refresh(); said = 'Refreshed ' + new Date().toLocaleTimeString() + ' · ' + r.shown + ' coins, ' + r.waking + ' waking'; } catch (_) { said = 'Refresh failed'; } bRef.disabled = false; bRef.textContent = '⟳ Refresh'; render(true); };
  bCopy.onclick = () => { opts.copy(JSON.stringify((typeof unsafeWindow !== 'undefined' ? unsafeWindow : window).__MY_TRENCH_ALPHA__ || [], null, 2)); bCopy.textContent = 'Copied'; setTimeout(() => { bCopy.textContent = 'Copy JSON'; }, 1500); };
  if (M) {
    bAi.onclick = () => { const txt = M.aiCopy(); opts.copy(txt); bAi.textContent = 'Copied ' + (txt.split('\n').length - 3) + ' coins'; setTimeout(() => { bAi.textContent = 'Copy for AI'; }, 1800); };
    let aiHide = 0;
    bPick.onclick = () => { clearTimeout(aiHide); aiBox.hidden = !aiBox.hidden; aiMsg.textContent = ''; if (!aiBox.hidden) aiTa.focus(); };
    aiCancel.onclick = () => { aiBox.hidden = true; aiTa.value = ''; };
    aiSave.onclick = () => { const r = M.aiLog(aiTa.value);
      if (!r.picks.length) { aiMsg.textContent = r.none ? 'The agent picked nothing. Nothing saved.' : 'No coin from the copied list found in that answer (copy the list first, then paste the answer).'; return; }
      aiMsg.textContent = 'Saved ' + r.picks.map(p => '$' + (p.s || p.m.slice(0, 4))).join(', ') + ' (+' + r.ctl + ' comparison). Checked in 1 h and 4 h.'; aiTa.value = ''; render(true); clearTimeout(aiHide); aiHide = setTimeout(() => { aiBox.hidden = true; }, 2500); };
  }
  const cards = new Map(), keep = w => (filter === 'pump' || filter === 'bonk' || filter === 'stonk') ? w.pad === filter : filter === 'wake' ? w.ev.wake : filter === 'prime' ? w.ev.score >= 4 : filter === 'smart' ? w.smart >= 1 : filter === 'signals' ? !!w.sig?.reasons?.length : true;
  // GMGN list page: the coin opens right there. Photon: the site chosen in Settings (pump.fun, or GMGN for coins pump.fun does not list).
  const linkOf = w => !w.mint ? '#' : opts.site === 'photon' ? VTCore.coinURL(w.mint, GM_getValue('vts3.openOn', 'pump')) : 'https://gmgn.ai/sol/token/' + w.mint;
  let paperSet = new Set();
  function card(w) {
    let c = cards.get(w.key);
    if (!c) { c = {root: el('div', 'mon-card'), a: el('a'), nm: el('span', 'nm'), sc: el('span', 'sc'), grid: el('div', 'mon-grid'), tags: el('div', 'mon-tags'), cells: [], w};
      const top = el('div', 'mon-top'); top.append(c.a, c.nm, c.sc);
      for (let i = 0; i < 4; i++) { const d = el('div'), s = el('span'), b = el('b'); d.append(s, b); c.grid.append(d); c.cells.push([s, b]); }
      c.root.append(top, c.grid, c.tags); c.a.rel = 'noopener';
      c.root.addEventListener('click', e => { const w2 = c.w, inner = e.target.closest('a,button');
        if (inner && inner !== c.a) return;
        if (opts.site === 'photon') { e.preventDefault();
          if (!w2.mint) { said = 'Contract address not known yet for this coin: press Refresh.'; render(true); return; }
          if (GM_getValue('vts3.photonClick', 'gmgn') === 'ca') { opts.copy(w2.mint); said = '$' + (w2.symbol || w2.mint.slice(0, 4)) + ' contract address copied'; render(true); return; }
          window.open(linkOf(w2), '_blank', 'noopener'); return; }
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) { if (!inner) window.open(linkOf(w2), '_blank', 'noopener'); return; }
        if (opts.site === 'gmgn' && w2.mint) { e.preventDefault(); opts.open(w2); return; }
        if (!inner) location.assign(linkOf(w2)); });
      cards.set(w.key, c); }
    c.w = w;
    const ev = w.ev, vel = ev.velPct != null && Math.abs(ev.velPct) >= 0.5 ? sg(ev.velPct) + '/min' : ev.gain >= 1 ? sg(ev.gain) + ' off low' : 'steady';
    c.root.className = 'mon-card' + (ev.wake || ev.score >= 5 ? ' hot' : '');
    c.a.textContent = w.symbol ? '$' + w.symbol : (w.mint || w.pool).slice(0, 5) + '…'; c.a.href = linkOf(w); if (opts.site === 'photon') c.a.target = '_blank'; c.a.title = (w.name || '') + ' · ' + (w.mint ? 'mint ' + w.mint : 'pool ' + w.pool + ' (mint not known yet)');
    c.nm.textContent = (ev.wake ? 'WAKING · ' : '') + vel + (ev.drawdown >= 20 ? ' · −' + Math.round(ev.drawdown) + '% off hi' : '');
    c.sc.textContent = 'score ' + ev.score + '/10';
    const fill = (i, k, v, cls) => { c.cells[i][0].textContent = k; c.cells[i][1].textContent = v; c.cells[i][1].className = cls || ''; };
    fill(0, 'MC', usd(w.mc)); fill(1, w.vol5m != null ? 'Vol 5m' : 'Vol', usd(w.vol5m != null ? w.vol5m : w.vol)); fill(2, 'Buys 5m', ev.buyShare == null ? '—' : Math.round(ev.buyShare) + '%', ev.buyShare == null ? '' : ev.buyShare >= 58 ? 'pos' : ev.buyShare < 45 ? 'neg' : '');
    fill(3, 'Liquidity', usd(w.liq));
    const tags = [], tag = (t, cls, title) => { const e = el('span', cls || '', t); if (title) e.title = title; tags.push(e); };
    const padLabel = {pump: 'PUMPFUN', bonk: 'BONK', stonk: 'STONK.FUN'}[w.pad];
    if (padLabel) tag(padLabel, 'ok');
    const sx = w.sig || {};
    if (sx.winners) tag('Winner wallets ×' + sx.winners, '', 'Early buyers of coins that doubled bought this one too. No plus: in a test, coins with two or more of them lost 10 to 12% per trade.');
    if (sx.called) tag('VolTrak call', 'ok');
    if (sx.leg) tag('2nd leg', 'ok');
    if (sx.holders) tag('Holders +' + sx.holders + '/min', 'ok');
    if (sx.grad) tag('Curve ' + sx.grad + '%', 'warn');
    if (sx.theme) tag('Theme ' + sx.theme);
    if (paperSet.has(w.mint)) tag('PAPER');
    if (w.smart >= 1) tag('Smart ×' + w.smart, 'ok');
    if (w.fees != null && w.fees >= 0) tag('Fees ' + (+w.fees >= 10 ? (+w.fees).toFixed(1) : (+w.fees).toFixed(2)) + ' SOL', w.fees >= 2 ? 'ok' : w.fees < 0.3 && w.mc >= 40000 ? 'warn' : '');
    if (w.bundler > 0) tag('Bundles ' + (+w.bundler).toFixed(0) + '%' + (ev.absorbed === 'absorbed' ? ' absorbed' : ''), ev.absorbed === 'watch' ? 'warn' : 'ok');
    if (w.top10 > 0) tag('Top 10 ' + (+w.top10).toFixed(0) + '%', w.top10 < 25 ? 'ok' : w.top10 > 32 ? 'warn' : '');
    if (w.dev != null) tag('Dev ' + (+w.dev).toFixed(1) + '%', w.dev <= 0.1 ? 'ok' : w.dev > 5 ? 'warn' : '');
    if (w.cto) tag('CTO');
    tag(w.dexAt ? 'DEX ' + Math.max(0, Math.round((Date.now() - w.dexAt) / 1000)) + 's' : 'page only', w.dexAt ? '' : 'warn');
    tag('seen ' + Math.max(0, Math.round((Date.now() - (w.seen || w.first)) / 1000)) + 's ago');
    if (w.mint) { const b = el('button', '', 'CA'); b.type = 'button'; b.title = 'Copy the contract address ' + w.mint; b.onclick = e => { e.stopPropagation(); opts.copy(w.mint); b.textContent = 'copied'; setTimeout(() => { b.textContent = 'CA'; }, 1200); }; tags.push(b); }
    c.tags.replaceChildren(...tags);
    return c.root;
  }
  function render(force) {
    if (box.hidden || box.closest('[hidden]')) return;
    const all = M.list(), rows = all.filter(keep).slice(0, 25), s = M.stats(), waking = all.filter(w => w.ev.wake).length, pst = M.paper(), hotW = M.hot();
    paperSet = new Set(pst.open.map(p => p.mint));
    title.textContent = 'Monitor · ' + s.priced + ' watched · ' + waking + ' waking';
    if (inside && !force) { for (const w of all) if (cards.has(w.key) && cards.get(w.key).root.isConnected) card(w); }
    else { const top = list.scrollTop; list.replaceChildren(...rows.map(card)); list.scrollTop = top; for (const k of [...cards.keys()]) if (!cards.get(k).root.isConnected) cards.delete(k); }
    note.textContent = [said, hotW.length ? 'Hot themes: ' + hotW.map(h => h.word + ' (' + h.n + ')').join(', ') + '.' : '', inside && !force ? 'Order is paused while the pointer is on the list.' : '', !rows.length ? (all.length ? 'No coin matches this filter right now (' + all.length + ' pass the safety filter).' : s.coins ? s.coins + ' coins seen, none with a market cap that passes the safety filter yet.' : opts.site === 'photon' ? 'Waiting for rows: open Memescope or Discover, or press Refresh.' : 'Waiting for rows: open GMGN Trenches or New Pairs, or press Refresh.') : ''].filter(Boolean).join(' ');
    note.hidden = !note.textContent;
    const b = M.board(), line = (label, x) => { const d = el('div'), f = (m, r) => r.n ? m + ' min: median ' + sg(r.median) + ', ' + Math.round(r.up) + '% higher' + (r.big >= 1 ? ', ' + Math.round(r.big) + '% up 50%+' : '') + ' (' + r.n + ')' : m + ' min: none checked yet';
      d.append(el('b', '', label + ' '), f(10, x[10]) + ' · ' + f(30, x[30])); return d; };
    const few = b.wake[10].n < 100 || b.ctl[10].n < 100;
    board.replaceChildren(el('span', 'lbl', 'Scoreboard · what flagged coins did next'), line('Flagged waking:', b.wake), line('Seen, not flagged:', b.ctl),
      el('div', '', (few ? 'Too few to judge yet (about 100 of each needed). ' : '') + 'If the two lines look the same, the flag adds nothing. Change in market cap, from DEX Screener; coins it does not list are left out.'));
    { const tz = new Date().getTimezoneOffset(), st = VTCore.dayStats(pst.closed, Date.now(), tz), days = new Map();
      for (const x of pst.closed) { const d = VTCore.dayIndex(x.t, tz); days.set(d, (days.get(d) || 0) + x.pnl); }
      const green = [...days.values()].filter(v => v > 0).length, wv = M.winners(), sol = v => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(3) + ' SOL';
      const d1 = el('div'); d1.append(el('b', '', 'Paper (browser): '), 'today ' + sol(st.pnl) + ', ' + st.n + ' closed · ' + pst.open.length + ' open · bankroll ' + pst.bank.toFixed(2) + ' SOL (' + sg(100 * (pst.bank / pst.start - 1)) + ') · green days ' + green + '/' + days.size);
      const d2 = el('div'); d2.append(el('b', '', 'Winner wallets: '), wv.proven + ' proven (2+ wins) of ' + wv.wallets + ' learned from ' + wv.learned + ' coins · Helius calls this hour ' + wv.calls);
      board.append(el('span', 'lbl', 'Paper trades and winner wallets'), d1, d2, el('div', '', 'Paper: coins that move and are not led by sellers, the bot’s exits on market cap, flat 2.5% cost a side, runs while a GMGN or Photon tab is open. Rough, not the server bot.')); }
    const a = M.aiBoard();
    if (a.pick.seen) { const f = (m, r) => r.n ? (m === 60 ? '1 h' : '4 h') + ': median ' + sg(r.median) + ', ' + Math.round(r.up) + '% higher' + (r.rug >= 1 ? ', ' + Math.round(r.rug) + '% down 80%+' : '') + ' (' + r.n + ')' : (m === 60 ? '1 h' : '4 h') + ': none checked yet';
      const ln = (label, x) => { const d = el('div'); d.append(el('b', '', label + ' '), f(60, x[60]) + ' · ' + f(240, x[240])); return d; };
      board.append(el('span', 'lbl', 'AI picks · ' + a.pick.seen + ' logged'), ln('AI picked:', a.pick), ln('Same list, not picked:', a.ctl),
        el('div', '', (a.pick[60].n < 50 ? 'Too few to judge yet (50+ picks). ' : '') + 'Checks run while a GMGN or Photon tab is open; a check more than 2 h late is skipped.')); }
  }
  M.on(force => render(force));
  render(true);
  return {render};
}
const SAFE_HOSTS = /(^|\.)(gmgn\.ai|tinyastro\.io|x\.com|twitter\.com|t\.me|telegram\.org|telegram\.me|pump\.fun|solscan\.io|dexscreener\.com|geckoterminal\.com|jup\.ag|raydium\.io|meteora\.ag|discord\.com|discord\.gg|birdeye\.so|rugcheck\.xyz|bubblemaps\.io|github\.com|google\.com|youtube\.com|tiktok\.com|instagram\.com)$/i;
function linkGuard(on) {
  document.addEventListener('click', e => {
    if (e.defaultPrevented || !on()) return;
    const a = e.target.closest?.('a[href]');
    if (!a || a.closest('#vts-root,#vts-dock')) return;
    let u; try { u = new URL(a.getAttribute('href'), location.href); } catch (_) { return; }
    if (!/^https?:$/.test(u.protocol) || u.hostname === location.hostname || SAFE_HOSTS.test(u.hostname)) return;
    e.preventDefault(); e.stopPropagation();
    if (window.confirm('Open ' + u.hostname + '?\n\nThis is a coin’s own website. Such sites can run wallet drainers: never connect a wallet or sign anything there.\n\nOK = open it in a new tab · Cancel = stay here')) window.open(u.href, '_blank', 'noopener,noreferrer');
  }, true);
}
function startPhoton() {
  if (window.top !== window.self || !VTMon) return;
  const oldDock = document.getElementById('vts-dock');
  if (oldDock) { if (oldDock.dataset?.vtsVer === VTS_VERSION) return; oldDock.remove(); document.getElementById('vts-launch')?.remove(); }
  document.getElementById('vts-probe')?.remove();   // the floating report button of older versions
  const dock = document.createElement('section'); dock.id = 'vts-dock'; dock.dataset.vtsVer = VTS_VERSION;
  const style = document.createElement('style');
  style.textContent = `#vts-dock{--card:#10161e;--well:#0a0f15;--line:#1d2733;--line2:#2b3848;--line3:#3d4d62;--text:#eef3f8;--muted:#9eadbf;--dim:#7f8d9e;--buy:#2ee88f;--buy-bg:#0c2318;--buy-line:#1f6b47;--sell:#ff5468;--warn:#ffc43d;--warn-bg:#241c07;--warn-line:#6b5212;--accent:#36c9ff;
  --sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
  position:fixed;right:16px;bottom:16px;z-index:2147483647;width:380px;max-width:calc(100vw - 24px);max-height:76vh;display:flex;flex-direction:column;color:var(--text);font:12.5px/1.4 var(--sans);text-align:left;background:#070b10;border:1px solid var(--line2);border-radius:14px;box-shadow:0 0 0 1px #000,0 20px 55px #000e;overflow:hidden}
#vts-dock *,#vts-dock *::before,#vts-dock *::after{box-sizing:border-box}
#vts-dock[hidden],#vts-dock [hidden]{display:none!important}
#vts-dock .probe{width:100%;margin-top:10px;font-size:11px;color:var(--muted);background:transparent}
#vts-dock header{flex:none;display:flex;align-items:center;gap:8px;padding:9px 8px 9px 12px;background:#0d1218;border-bottom:1px solid var(--line);cursor:grab;user-select:none;touch-action:none}
#vts-dock header b{flex:1;font:800 12px/1 var(--mono);letter-spacing:.15em;color:var(--accent)}
#vts-dock button{appearance:none;margin:0;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:5px;font:650 12px/1.2 var(--sans);color:var(--text);background:#16202b;border:1px solid var(--line2);border-radius:7px;padding:6px 10px;white-space:nowrap}
#vts-dock button:hover{border-color:var(--line3);background:#1d2836}
#vts-dock button:disabled{opacity:.6;cursor:default}
#vts-dock .body{flex:1 1 auto;min-height:0;overflow:auto;padding:10px 12px 12px;overscroll-behavior:contain}
#vts-dock .lbl{font:700 10.5px/1.2 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
#vts-dock p{margin:6px 0}#vts-dock .pos{color:var(--buy)}#vts-dock .neg{color:var(--sell)}
#vts-dock.min .body{display:none}
#vts-dock .mon-list{max-height:52vh}` + MON_CSS('#vts-dock');
  const head = document.createElement('header'), b = document.createElement('b'), min = document.createElement('button'), tuck = document.createElement('button'), body = document.createElement('div'), pane = document.createElement('div');
  b.textContent = '⚡ VOLTRAK STEROIDS ' + VTS_VERSION; b.title = VTS_NAME + ' ' + VTS_VERSION + ' · monitor'; min.type = 'button'; min.textContent = '—'; min.title = 'Collapse to the title bar'; body.className = 'body';
  tuck.type = 'button'; tuck.textContent = '✕'; tuck.title = 'Hide to the corner (Alt+V). The small ⚡ button brings it back';
  head.append(b, min, tuck); body.append(pane); dock.append(style, head, body); document.body.appendChild(dock);
  // Hide to the corner, remembered across reloads.
  const launch = vtsLauncher(() => setTucked(false));
  const showTucked = on => { dock.hidden = on; launch.show(on); }, setTucked = on => { showTucked(on); GM_setValue('vts3.mon.tucked', on); };
  launch.corner(GM_getValue('vts3.launchCorner', 'br')); showTucked(GM_getValue('vts3.mon.tucked', false)); tuck.onclick = () => setTucked(true);
  if (PhotonProbe) { const rp = document.createElement('button'); rp.type = 'button'; rp.className = 'probe'; rp.title = 'For support: what Photon sends this page, with addresses and account data removed';
    const label = () => { rp.textContent = 'Copy Photon report (' + PhotonProbe.count() + ' messages)'; };
    rp.onclick = e => { if (!e.isTrusted) return; GM_setClipboard(PhotonProbe.report(), 'text'); rp.textContent = 'Copied: check it, then paste it to Claude'; setTimeout(label, 4000); };
    body.append(rp); label(); setInterval(() => { if (!dock.hidden && !dock.classList.contains('min') && !/^Copied/.test(rp.textContent)) label(); }, 3000); }
  const copy = text => { try { GM_setClipboard(text, 'text'); } catch (_) { navigator.clipboard?.writeText(text); } };
  monUI(pane, {site: 'photon', copy, open() {}});
  dock.classList.toggle('min', GM_getValue('vts3.mon.min', false));
  min.onclick = () => { const on = !dock.classList.contains('min'); dock.classList.toggle('min', on); GM_setValue('vts3.mon.min', on); };
  let drag = null;
  head.onpointerdown = e => { if (e.target.closest('button')) return; const r = dock.getBoundingClientRect(); drag = {x: e.clientX - r.left, y: e.clientY - r.top}; head.setPointerCapture(e.pointerId); };
  head.onpointermove = e => { if (!drag) return; dock.style.left = Math.max(0, Math.min(innerWidth - dock.offsetWidth, e.clientX - drag.x)) + 'px'; dock.style.top = Math.max(0, Math.min(innerHeight - dock.offsetHeight, e.clientY - drag.y)) + 'px'; dock.style.right = dock.style.bottom = 'auto'; };
  head.onpointerup = () => { drag = null; };
  document.addEventListener('keydown', e => { if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === 'KeyV') { setTucked(!dock.hidden); e.preventDefault(); } });
  linkGuard(() => GM_getValue('vts3.guardOn', true));
}
const PANEL_CSS = String.raw`/* =====================================================================
   VolTrak Steroids · panel CSS (5.0 production)
   ===================================================================== */
#vts-root{
  --bg:#080b0f;--bg2:#0d1218;--card:#10161e;--card2:#16202b;--well:#0a0f15;
  --line:#1d2733;--line2:#2b3848;--line3:#3d4d62;
  --text:#eef3f8;--muted:#9eadbf;--dim:#7f8d9e;
  --buy:#2ee88f;--buy-ink:#02170c;--buy-bg:#0c2318;--buy-line:#1f6b47;
  --sell:#ff5468;--sell-ink:#1f0308;--sell-bg:#2a0e14;--sell-line:#7a2632;
  --warn:#ffc43d;--warn-ink:#211600;--warn-bg:#241c07;--warn-line:#6b5212;
  --wait:#93b4ff;--wait-ink:#08142e;--wait-bg:#111b31;--wait-line:#34528c;
  --lime:#b4ec6e;
  --accent:#36c9ff;--accent-ink:#021722;
  --tone:#6b7a8d;--tone-ink:#eef3f8;--tone-bg:#121922;--tone-line:#2b3848;
  --sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,"Cascadia Mono","DejaVu Sans Mono","Liberation Mono",monospace;
  position:fixed;right:16px;bottom:16px;z-index:2147483647;
  display:flex;flex-direction:column;
  width:380px;max-width:calc(100vw - 24px);max-height:72vh;
  container:vts/inline-size;
  margin:0;padding:0;color:var(--text);font:13px/1.4 var(--sans);text-align:left;letter-spacing:normal;text-transform:none;
  background:var(--bg);border:1px solid var(--line2);border-radius:12px;
  box-shadow:0 0 0 1px #000,0 18px 50px #000c;overflow:hidden;
  -webkit-font-smoothing:antialiased;
}
#vts-root[hidden]{display:none!important}
#vts-root[data-tone=buy]{--tone:var(--buy);--tone-ink:var(--buy-ink);--tone-bg:var(--buy-bg);--tone-line:var(--buy-line)}
#vts-root[data-tone=sell]{--tone:var(--sell);--tone-ink:var(--sell-ink);--tone-bg:var(--sell-bg);--tone-line:var(--sell-line)}
#vts-root[data-tone=caution]{--tone:var(--warn);--tone-ink:var(--warn-ink);--tone-bg:var(--warn-bg);--tone-line:var(--warn-line)}
#vts-root[data-tone=wait]{--tone:var(--wait);--tone-ink:var(--wait-ink);--tone-bg:var(--wait-bg);--tone-line:var(--wait-line)}
#vts-root *,#vts-root *::before,#vts-root *::after{box-sizing:border-box}
#vts-root [hidden]{display:none!important}
#vts-root :where(div,span,b,i,u,small,strong,em,p,ul,ol,li,label,section,header,nav,footer,details,summary,h3,h4,kbd,sup){color:inherit;background:none;border:0;margin:0;padding:0;box-shadow:none;text-shadow:none;float:none;font-style:normal;text-decoration:none;letter-spacing:inherit;text-transform:inherit;min-width:0;max-width:none;width:auto;height:auto;opacity:1;transform:none;filter:none}
#vts-root p{margin:6px 0}
#vts-root .vts-sprite{position:absolute;width:0;height:0;overflow:hidden}
#vts-root .i{display:inline-block;flex:none;width:1em;height:1em;fill:currentColor;vertical-align:-.125em;overflow:visible}
#vts-root .pos{color:var(--buy)}#vts-root .neg{color:var(--sell)}#vts-root .warnc{color:var(--warn)}#vts-root .muted{color:var(--muted)}#vts-root .dim{color:var(--dim)}
#vts-root .lbl{font:700 10.5px/1.2 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
#vts-root kbd{font:700 10px/1 var(--mono);padding:2px 5px;border:1px solid var(--line2);border-bottom-width:2px;border-radius:4px;background:var(--card2);color:var(--text)}
#vts-root button,#vts-root input,#vts-root select,#vts-root textarea{
  -webkit-appearance:none;appearance:none;margin:0;font:inherit;letter-spacing:inherit;text-transform:none;color:var(--text);
  box-shadow:none;min-height:0;height:auto;max-width:100%;outline:none;text-shadow:none}
#vts-root button{cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:6px;width:auto;
  background:var(--card2);border:1px solid var(--line2);border-radius:7px;padding:7px 11px;font-weight:650;line-height:1.2;text-align:center;white-space:nowrap;text-decoration:none}
#vts-root button:hover{background:#1d2836;border-color:var(--line3)}
#vts-root button.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:800}
#vts-root button.primary:hover{background:#6bd8ff}
#vts-root button:focus-visible,#vts-root input:focus-visible,#vts-root select:focus-visible,#vts-root summary:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
#vts-root input,#vts-root select{display:block;width:100%;background:var(--well);border:1px solid var(--line2);border-radius:7px;padding:8px 10px;font-size:13px;line-height:1.25}
#vts-root input::placeholder{color:var(--dim);opacity:1}
#vts-root input[type=number]{-moz-appearance:textfield}
#vts-root input::-webkit-inner-spin-button,#vts-root input::-webkit-outer-spin-button{-webkit-appearance:none;margin:0}
#vts-root select{padding-right:30px;cursor:pointer;white-space:nowrap;text-overflow:ellipsis;
  background-image:linear-gradient(45deg,transparent 50%,var(--muted) 50%),linear-gradient(135deg,var(--muted) 50%,transparent 50%);
  background-position:calc(100% - 16px) 52%,calc(100% - 11px) 52%;background-size:5px 5px;background-repeat:no-repeat}
#vts-root select option{background:var(--card);color:var(--text)}
#vts-root input[type=checkbox]{flex:none;display:inline-block;width:30px;height:18px;padding:0;border-radius:9px;border:1px solid var(--line3);cursor:pointer;
  background:radial-gradient(circle at 8px 50%,var(--muted) 0 5px,transparent 5.5px) no-repeat,var(--well)}
#vts-root input[type=checkbox]:checked{border-color:var(--accent);background:radial-gradient(circle at calc(100% - 8px) 50%,var(--accent-ink) 0 5px,transparent 5.5px) no-repeat,var(--accent)}
#vts-root header{position:relative;flex:none;display:flex;align-items:center;gap:8px;height:40px;margin:0;padding:0 6px 0 8px;background:var(--bg2);border-bottom:1px solid var(--line);cursor:grab;user-select:none;-webkit-user-select:none;touch-action:none}
#vts-root header::before{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:var(--tone)}
#vts-root .grip{width:10px;height:16px;color:#5a6879}
#vts-root .brand{flex:none;display:flex;align-items:center;gap:6px;font:800 12px/1 var(--mono);letter-spacing:.18em;white-space:nowrap}
#vts-root .brand b{font-weight:800}
#vts-root .brand .i{color:var(--accent);width:14px;height:14px}
#vts-root[data-tone]:not([data-tab=live]) .brand b{display:none}
#vts-root .mini{flex:1;min-width:0;display:flex;align-items:center;justify-content:flex-end;gap:8px;white-space:nowrap;overflow:hidden}
#vts-root[data-tab=live]:not(.vts-collapsed) .mini{visibility:hidden}
#vts-root .m-state{flex:none;display:inline-flex;align-items:center;gap:5px;padding:5px 7px;border-radius:5px;font:850 11px/1 var(--sans);letter-spacing:.05em;text-transform:uppercase;background:var(--tone-bg);color:var(--tone);box-shadow:inset 0 0 0 1px var(--tone-line)}
#vts-root[data-tone=sell] .m-state,#vts-root[data-tone=caution] .m-state{background:var(--tone);color:var(--tone-ink);box-shadow:none}
#vts-root .m-read{display:flex;align-items:baseline;gap:6px;min-width:0}
#vts-root .m-sym{min-width:0;font:700 11px/1 var(--mono);color:var(--muted);overflow:hidden;text-overflow:ellipsis}
#vts-root .m-share{flex:none;font:850 16px/1 var(--sans);font-variant-numeric:tabular-nums}
#vts-root:not(.vts-collapsed):not([data-tab=live]) .m-share{display:none}
#vts-root .m-share small{font:700 9.5px/1 var(--mono);letter-spacing:.06em;color:var(--muted);margin-left:3px;text-transform:uppercase}
#vts-root .m-since{flex:none;display:inline-flex;align-items:center;gap:4px;font:750 13px/1 var(--mono);color:var(--accent);font-variant-numeric:tabular-nums}
#vts-root .m-since .i{width:.9em;height:.9em}
#vts-root .m-text{display:none;align-items:center;gap:6px;font:750 11px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}
#vts-root .m-text::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
#vts-root .m-bar{display:none}
#vts-root[data-site=discord] .mini>:not(.m-text){display:none}
#vts-root[data-site=discord] .m-text{display:inline-flex}
#vts-root .hbtn{flex:none;width:28px;height:28px;padding:0;background:transparent;border:1px solid var(--line2);border-radius:6px;font-size:14px}
#vts-root .hbtn .ic-max,#vts-root.vts-collapsed .hbtn .ic-min{display:none}
#vts-root.vts-collapsed .hbtn .ic-max{display:inline-block}
#vts-root .ti{display:inline-flex;flex:none}
#vts-root .ti .i{display:none}
#vts-root .ti .t-unk,#vts-root[data-tone] .ti .t-unk{display:inline-block}
#vts-root[data-tone=buy] .ti .t-unk,#vts-root[data-tone=sell] .ti .t-unk,#vts-root[data-tone=caution] .ti .t-unk,#vts-root[data-tone=wait] .ti .t-unk{display:none}
#vts-root[data-tone=buy] .ti .t-buy,#vts-root[data-tone=sell] .ti .t-sell,#vts-root[data-tone=caution] .ti .t-caution,#vts-root[data-tone=wait] .ti .t-wait{display:inline-block}
#vts-root[data-alarm="1"] .m-state .ti .i{display:none}
#vts-root[data-alarm="1"] .m-state .ti .t-caution{display:inline-block}
#vts-root.vts-collapsed header{height:52px;padding:0 8px 0 0;border-bottom:0;gap:10px}
#vts-root.vts-collapsed header::before,#vts-root.vts-collapsed .grip{display:none}
#vts-root.vts-collapsed[data-tone] .brand{display:none}
#vts-root.vts-collapsed .mini{justify-content:flex-start;align-self:stretch;gap:12px}
#vts-root.vts-collapsed .m-state{align-self:stretch;min-width:118px;padding:0 12px;border-radius:0;font-size:13.5px;gap:7px;box-shadow:inset 4px 0 0 var(--tone)}
#vts-root.vts-collapsed[data-tone=sell] .m-state{box-shadow:none}
#vts-root.vts-collapsed[data-tone=caution] .m-state{box-shadow:none;padding-left:18px;background:linear-gradient(90deg,transparent 0 8px,var(--warn) 8px),repeating-linear-gradient(135deg,var(--warn-ink) 0 5px,var(--warn) 5px 10px)}
#vts-root.vts-collapsed .m-state .i{width:16px;height:16px}
#vts-root.vts-collapsed .m-read{flex-direction:column;align-items:flex-start;gap:3px;max-width:104px}
#vts-root.vts-collapsed .m-sym{max-width:100%;font-size:10.5px;letter-spacing:.02em}
#vts-root.vts-collapsed .m-share{font-size:26px;letter-spacing:-.02em}
#vts-root.vts-collapsed .m-since{font-size:16px}
#vts-root.vts-collapsed .m-bar{display:block;position:absolute;left:0;right:0;bottom:0;height:3px;background:linear-gradient(90deg,var(--buy) 0 var(--p,50%),var(--sell) var(--p,50%) 100%)}
#vts-root.vts-collapsed .m-bar.empty{background:var(--line2)}
#vts-root.vts-collapsed .vts-body,#vts-root.vts-collapsed .tabs,#vts-root.vts-collapsed .foot{display:none}
#vts-root .tabs{flex:none;display:flex;margin:0;padding:0 4px;background:var(--bg2);border-bottom:1px solid var(--line)}
#vts-root .tabs button{flex:1;position:relative;background:none;border:0;border-bottom:2px solid transparent;border-radius:0;color:var(--muted);font:750 11px/1 var(--mono);letter-spacing:.12em;text-transform:uppercase;padding:11px 4px 10px}
#vts-root .tabs button:hover{background:none;color:var(--text)}
#vts-root .tabs button.on{color:var(--text);border-bottom-color:var(--accent)}
#vts-root .tabs .badge{display:inline-block;margin-left:5px;min-width:16px;padding:2px 4px;border-radius:8px;background:var(--buy-bg);color:var(--buy);box-shadow:inset 0 0 0 1px var(--buy-line);font:800 9.5px/1 var(--sans);letter-spacing:0}
#vts-root .vts-body{flex:1 1 auto;min-height:0;padding:10px 12px 12px;overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:var(--line2) transparent}
#vts-root .foot{flex:none;display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;min-height:36px;padding:6px 8px 6px 12px;background:var(--bg2);border-top:1px solid var(--line);font-size:11.5px;color:var(--muted)}
#vts-root .foot .st{flex:1 1 170px;min-width:170px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .foot .fg{display:flex;align-items:center;gap:8px;margin-left:auto}
#vts-root .foot button{padding:5px 8px;font-size:11.5px;border-radius:6px}
#vts-root .sw{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;color:var(--muted);cursor:pointer;white-space:nowrap}
#vts-root .sw input[type=checkbox]{width:26px;height:16px;background:radial-gradient(circle at 7px 50%,var(--muted) 0 4px,transparent 4.5px) no-repeat,var(--well)}
#vts-root .sw input[type=checkbox]:checked{background:radial-gradient(circle at calc(100% - 7px) 50%,var(--accent-ink) 0 4px,transparent 4.5px) no-repeat,var(--accent)}
#vts-root .dot{flex:none;display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--dim)}
#vts-root .dot.ok{background:var(--buy)}#vts-root .dot.warn{background:var(--warn)}#vts-root .dot.bad{background:var(--sell)}
#vts-root .ident{margin-bottom:8px}
#vts-root .nm{display:flex;align-items:baseline;gap:7px;min-width:0}
#vts-root h3{min-width:0;margin:0;font:850 17px/1.2 var(--sans);color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .sym{flex:0 3 auto;min-width:0;font:700 11.5px/1 var(--mono);color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .venue{display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin-top:6px}
#vts-root .vtags{display:contents}
#vts-root .mint{padding:3px 7px;gap:6px;font:600 11px/1.2 var(--mono);color:var(--muted);background:transparent;border-color:var(--line2);border-radius:5px}
#vts-root .mint .i{width:12px;height:12px}
#vts-root .tag{flex:none;display:inline-flex;align-items:center;gap:4px;padding:4px 6px;border-radius:4px;border:1px solid var(--line2);color:var(--muted);font:800 10px/1 var(--mono);letter-spacing:.07em;text-transform:uppercase;white-space:nowrap}
#vts-root .tag.ok{color:var(--buy);border-color:var(--buy-line)}
#vts-root .tag.warn{color:var(--warn);border-color:var(--warn-line)}
#vts-root .tag.bad{color:var(--sell-ink);background:var(--sell);border-color:var(--sell)}
#vts-root .tag.dash{border-style:dashed;border-color:var(--line3)}
#vts-root .hero{container:hero/inline-size;border:1px solid var(--line2);border-radius:10px;overflow:hidden;background:var(--card);background:linear-gradient(180deg,var(--tone-bg) 0,var(--card) 62%)}
#vts-root .band{display:flex;align-items:center;gap:9px;min-height:58px;padding:7px 8px 7px 12px;background:var(--tone-bg);color:var(--tone);border-bottom:1px solid var(--tone-line);box-shadow:inset 4px 0 0 var(--tone)}
#vts-root .band .ti .i{width:22px;height:22px}
#vts-root .band .bt{flex:1;min-width:0}
#vts-root .band [data-vts=state]{display:block;font:900 20px/1.05 var(--sans);font-size:clamp(15px,5.3cqi,21px);letter-spacing:0;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .band .sub{display:flex;align-items:center;gap:6px;min-width:0;margin-top:5px;font:700 11.5px/1.2 var(--sans);color:inherit;white-space:nowrap;overflow:hidden}
#vts-root .band .sub>span{min-width:0;overflow:hidden;text-overflow:ellipsis}
#vts-root .band .sub [data-vts=state-why]{white-space:normal;line-height:1.25;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}
#vts-root .band .sub:has([data-vts=state-why]:not([hidden])){align-items:flex-start}
#vts-root .fresh{flex:none;display:inline-flex;align-items:center;gap:4px;padding:3px 5px;border-radius:4px;background:#04070ad0;color:var(--text);font:800 9.5px/1 var(--mono);letter-spacing:.05em}
#vts-root .fresh::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--buy)}
#vts-root .fresh.stale::before{background:var(--warn)}
#vts-root .fresh.off::before{background:var(--sell)}
#vts-root .clock{flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:4px;padding:5px 8px 6px;border-radius:7px;background:#04070ad9;border:1px solid #ffffff14;color:var(--accent)}
#vts-root .clock .lbl{font-size:8.5px;letter-spacing:.1em}
#vts-root .clock b{display:inline-flex;align-items:center;gap:5px;font:750 19px/1 var(--mono);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
#vts-root .clock b .i{width:13px;height:13px}
#vts-root[data-tone=sell] .band{background:var(--sell);color:var(--sell-ink);border-bottom-color:var(--sell);box-shadow:none}
#vts-root[data-tone=caution] .band{background:linear-gradient(90deg,transparent 0 10px,var(--warn) 10px),repeating-linear-gradient(135deg,var(--warn-ink) 0 5px,var(--warn) 5px 10px);color:var(--warn-ink);border-bottom-color:var(--warn);box-shadow:none;padding-left:20px}
#vts-root[data-tone=unknown] .band,#vts-root:not([data-tone]) .band{background:transparent;color:var(--muted);box-shadow:none;border-bottom:1px dashed var(--line2)}
#vts-root[data-tone=unknown] .hero{background:var(--card)}
#vts-root .score{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:end;column-gap:14px;padding:10px 12px 6px}
#vts-root .score>*{min-width:0}
#vts-root .score .r{text-align:right;justify-self:end}
#vts-root .big{display:block;margin-top:4px;font:850 52px/.95 var(--sans);font-size:clamp(40px,15cqi,54px);font-variant-numeric:tabular-nums;letter-spacing:-.035em;white-space:nowrap;overflow:hidden;max-width:100%;color:var(--text)}
#vts-root .big small{font:800 .42em/1 var(--sans);letter-spacing:0;margin-left:2px}
#vts-root .big.long{font-size:clamp(26px,10cqi,40px)}
#vts-root .big.up::before,#vts-root .big.down::before{content:"";display:inline-block;width:.38em;height:.34em;margin-right:.07em;background:currentColor;vertical-align:.3em}
#vts-root .big.up::before{clip-path:polygon(50% 0,100% 100%,0 100%)}
#vts-root .big.down::before{clip-path:polygon(0 0,100% 0,50% 100%)}
#vts-root .big.na{color:var(--dim)}
#vts-root .hsub{display:block;margin-top:6px;font:650 11.5px/1.25 var(--sans);color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .hsub b{color:var(--text);font-weight:750}
#vts-root .side{display:inline-block;padding:3px 5px;border-radius:4px;border:1px solid currentColor;font:800 9.5px/1 var(--mono);letter-spacing:.07em;text-transform:uppercase}
#vts-root .side.pos{background:var(--buy-bg)}#vts-root .side.neg{background:var(--sell-bg)}
#vts-root .spark{position:relative;width:100%;height:26px;margin-top:17px;color:var(--muted)}
#vts-root .spark.pos{color:var(--buy)}#vts-root .spark.neg{color:var(--sell)}#vts-root .spark.mix{color:var(--wait)}
#vts-root .spark .plot{position:absolute;left:0;top:0;bottom:0;right:0}
#vts-root .spark.r .plot{right:34px}
#vts-root .spark svg{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible}
#vts-root .spark .ln{fill:none;stroke:currentColor;stroke-width:1.75;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}
#vts-root .spark .ar{fill:currentColor;opacity:.12;stroke:none}
#vts-root .spark .ref{stroke:var(--dim);stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
#vts-root .spark .end{position:absolute;left:var(--x,100%);top:var(--y,50%);width:7px;height:7px;margin:-3.5px 0 0 -3.5px;border-radius:50%;background:currentColor;box-shadow:0 0 0 2px var(--card)}
#vts-root .spark .cap{position:absolute;top:-14px;font:700 9.5px/1 var(--mono);letter-spacing:.04em;color:var(--muted);white-space:nowrap}
#vts-root .spark .cap.l{left:0}
#vts-root .spark .pk{left:var(--px,50%);transform:translateX(-50%);color:var(--text)}
#vts-root .spark .cl{right:0;top:var(--cy,50%);transform:translateY(-50%);padding:2px 3px;border:1px dashed var(--line3);border-radius:3px;background:var(--card);font-size:8.5px;letter-spacing:.06em;color:var(--muted)}
#vts-root .spark .cl:empty{display:none}
#vts-root .spark.none svg,#vts-root .spark.none .end,#vts-root .spark.none .cl{display:none}
#vts-root .score.nospark .spark{display:none}
#vts-root .meter{position:relative;display:grid;grid-template-columns:repeat(20,minmax(0,1fr));gap:3px;height:18px;margin:8px 12px 0}
#vts-root .meter i{border-radius:2px;background:var(--sell);opacity:.78}
#vts-root .meter i.on{background:var(--buy);opacity:1}
#vts-root .meter.empty i{background:var(--line2);opacity:1}
#vts-root .meter::after{content:"";position:absolute;left:50%;top:-5px;bottom:-5px;width:2px;margin-left:-1px;background:var(--text);border-radius:1px;box-shadow:0 0 0 2px var(--card)}
#vts-root .scale{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:2px 8px;padding:7px 12px 10px;font:750 11.5px/1.25 var(--sans);font-variant-numeric:tabular-nums}
#vts-root .scale .b{color:var(--buy);white-space:nowrap}
#vts-root .scale .s{color:var(--sell);white-space:nowrap;text-align:right}
#vts-root .scale [data-vts=basis]{flex:1 1 0;min-width:0;text-align:center;font:500 11px/1.25 var(--sans);color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6px;margin-top:6px}
#vts-root .cell,#vts-root .kpi{min-width:0;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 10px 8px}
#vts-root .grade .gb{display:flex;align-items:center;gap:9px;margin-top:7px;min-width:0}
#vts-root .grade .gl{flex:none;display:grid;place-items:center;width:38px;height:38px;border-radius:7px;border:2px solid var(--line2);font:900 22px/1 var(--sans);color:var(--text)}
#vts-root .grade .gt{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0}
#vts-root .grade strong{font:800 14px/1.1 var(--sans);font-variant-numeric:tabular-nums;white-space:nowrap}
#vts-root .grade .gn{font-size:11px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
#vts-root .grade.g-a .gl{background:var(--buy);border-color:var(--buy);color:var(--buy-ink)}
#vts-root .grade.g-b .gl{border-color:var(--lime);color:var(--lime)}
#vts-root .grade.g-c .gl{border-color:var(--warn);color:var(--warn)}
#vts-root .grade.g-d .gl{border-color:var(--sell);color:var(--sell)}
#vts-root .grade.g-clean .gl{border-color:var(--buy);color:var(--buy)}
#vts-root .grade.g-clean strong{color:var(--buy)}
#vts-root .grade.g-risky .gl{border-color:var(--warn);color:var(--warn);background:var(--warn-bg)}
#vts-root .grade.g-risky strong{color:var(--warn)}
#vts-root .grade.g-avoid{border-color:var(--sell);background:var(--sell-bg)}
#vts-root .grade.g-avoid .gl{background:var(--sell);border-color:var(--sell);color:var(--sell-ink)}
#vts-root .grade.g-avoid strong{color:var(--sell)}
#vts-root .grade.unproven .gl,#vts-root .grade.few .gl,#vts-root .grade.none .gl{background:transparent;border:2px dashed var(--line3);color:var(--muted)}
#vts-root .grade.few .gl,#vts-root .grade.none .gl{color:var(--dim)}
#vts-root .grade.unproven .gn,#vts-root .grade.few .gn{padding:3px 5px;border:1px dashed var(--line3);border-radius:4px;font:800 9.5px/1 var(--mono);letter-spacing:.07em;text-transform:uppercase}
#vts-root .grade.none strong{color:var(--muted);font-size:12.5px}
#vts-root .bots .bv{display:flex;align-items:baseline;gap:5px;margin-top:6px;white-space:nowrap;min-width:0}
#vts-root .bots .bv b{font:850 20px/1 var(--sans);font-variant-numeric:tabular-nums}
#vts-root .bots .bv .muted{font-size:11.5px}
#vts-root .bots .bv .tag{margin-left:auto;align-self:center}
#vts-root .bots.na .bv .muted{display:none}
#vts-root .bots .bar{display:flex;height:8px;margin-top:7px;border-radius:3px;overflow:hidden;background:#5f7694}
#vts-root .bots .bar i{display:block;width:var(--p,0%);background:repeating-linear-gradient(135deg,var(--warn) 0 4px,#5c470f 4px 7px)}
#vts-root .bots.low .bar i{background:repeating-linear-gradient(135deg,#8c99a8 0 4px,#3a4553 4px 7px)}
#vts-root .bots.high .bar i{background:repeating-linear-gradient(135deg,var(--sell) 0 4px,#5a1620 4px 7px)}
#vts-root .bots.na .bar{background:repeating-linear-gradient(90deg,var(--line2) 0 6px,transparent 6px 10px)}
#vts-root .bots small{display:block;margin-top:6px;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .bots small b{color:var(--text);font-weight:800}
#vts-root .kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:6px}
#vts-root .kpi b{display:block;margin:4px 0 2px;font:850 20px/1.1 var(--sans);font-variant-numeric:tabular-nums;letter-spacing:-.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .kpi b .i{width:.62em;height:.62em;margin-right:3px;vertical-align:.04em}
#vts-root .kpi small{display:block;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .kpi.na b{color:var(--dim)}
#vts-root .rug{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
#vts-root .rug:empty{display:none}
#vts-root .rug .kpi b{font-size:18px}
#vts-root .rug .kpi.over{border-color:var(--warn-line);background:var(--warn-bg)}
#vts-root .rug .kpi.over b{color:var(--warn)}
#vts-root .rug .kpi.bad{border-color:var(--sell);background:var(--sell-bg)}
#vts-root .rug .kpi.bad b{color:var(--sell)}
#vts-root .rugbox .note{margin:6px 0 0}
#vts-root .ins{margin:0 0 6px;padding:7px 10px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--card)}
#vts-root .ins .row1{display:flex;align-items:baseline;gap:8px;min-width:0}
#vts-root .ins .row1 .lbl{flex:none}
#vts-root .ins .row1 b{flex:none;font:850 18px/1.1 var(--sans);font-variant-numeric:tabular-nums}
#vts-root .ins .roles{min-width:0;font-size:11.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .ins.over{border-color:var(--warn-line);background:var(--warn-bg)}
#vts-root .ins.over .row1 b{color:var(--warn)}
#vts-root .ins.bad{border-color:var(--sell);background:var(--sell-bg)}
#vts-root .ins.bad .row1 b{color:var(--sell)}
#vts-root .ins .exit{margin-top:5px;font-size:11.5px;line-height:1.35;color:var(--muted)}
#vts-root .ins .exit.warn{color:var(--warn);font-weight:700}
#vts-root .ins .exit.bad{color:var(--sell);font-weight:800}
#vts-root .ins .exit.bad::before{content:"\25BC  "}
#vts-root .checks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px}
#vts-root .ck.wide{grid-column:1/-1}
#vts-root .ck.wide b{max-width:75%;flex-shrink:1;white-space:normal;text-align:right}
#vts-root .ck.wide span{flex-shrink:0}
#vts-root .ckh{grid-column:1/-1;margin:4px 0 0;font:700 10.5px/1.2 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}
#vts-root .parts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;margin:6px 0 0}
#vts-root .parts[hidden]{display:none}
#vts-root .pt{min-width:0;padding:5px 7px 6px;border:1px solid var(--line);border-radius:7px;background:var(--card)}
#vts-root .pt .lbl{display:block;font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
#vts-root .pt b{display:block;font:850 16px/1.15 var(--sans);font-variant-numeric:tabular-nums}
#vts-root .pt small{display:block;font-size:10.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .pt.ok b{color:var(--buy)}
#vts-root .pt.warn{border-color:var(--warn-line)}
#vts-root .pt.warn b{color:var(--warn)}
#vts-root .pt.bad{border-color:var(--sell-line);background:var(--sell-bg)}
#vts-root .pt.bad b{color:var(--sell)}
#vts-root .pt.conf.high b{color:var(--buy)}
#vts-root .pt.conf.medium b{color:var(--warn)}
#vts-root .pt.conf.low{border-color:var(--sell-line)}
#vts-root .pt.conf.low b{color:var(--sell)}
#vts-root .rcbox{margin:6px 0 0}
#vts-root .speed{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:2px 12px;font-size:11.5px;font-variant-numeric:tabular-nums}
#vts-root .speed .h{font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--dim)}
#vts-root .speed span:not(.l):not(.h){text-align:right}
#vts-root .rcbox summary{cursor:pointer;font-size:11.5px;color:var(--muted)}
#vts-root .rcbox li.dim{opacity:.55}
#vts-root .checks:empty{display:none}
#vts-root .ck{display:flex;align-items:center;gap:6px;min-width:0;padding:5px 7px;border:1px solid var(--line);border-radius:6px;background:var(--card);font-size:11.5px;line-height:1.2}
#vts-root .ck i{flex:none;width:12px;text-align:center;font:900 12px/1 var(--sans)}
#vts-root .ck span{flex:1 1 auto;min-width:0;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .ck b{flex:0 1 auto;min-width:0;max-width:60%;font-weight:750;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .ck.pass i{color:var(--buy)}
#vts-root .ck.warn{border-color:var(--warn-line)}
#vts-root .ck.warn i,#vts-root .ck.warn b{color:var(--warn)}
#vts-root .ck.fail{border-color:var(--sell-line);background:var(--sell-bg)}
#vts-root .ck.fail i,#vts-root .ck.fail b{color:var(--sell)}
#vts-root .ck.na{opacity:.55}
#vts-root .ck.info i{color:var(--dim)}
#vts-root .ck.na i{color:var(--dim)}
#vts-root .rugbox .buttons{margin:6px 0 0}
#vts-root .late-chips{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6px;margin-top:6px}
#vts-root .lc{position:relative;min-width:0;display:flex;flex-direction:column;gap:5px;padding:7px 10px 8px;border-radius:8px;border:1px solid var(--line2);background:var(--card);overflow:hidden;white-space:nowrap}
#vts-root .lc .v{font:850 14.5px/1.1 var(--sans);font-variant-numeric:tabular-nums;overflow:hidden;text-overflow:ellipsis}
#vts-root .lc.pend{border-style:dashed;background:transparent}
#vts-root .lc.pend .v{font:750 14.5px/1.1 var(--mono);color:var(--accent)}
#vts-root .lc.pend .v.muted{color:var(--muted)}
#vts-root .lc .prog{position:absolute;left:0;bottom:0;height:2px;width:var(--p,0%);background:var(--accent);opacity:.8}
#vts-root .lc.g-buy{background:var(--buy-bg);border-color:var(--buy-line);color:var(--buy)}
#vts-root .lc.g-fade{background:var(--sell);border-color:var(--sell);color:var(--sell-ink)}
#vts-root .lc.g-wait{border-color:var(--warn-line);color:var(--warn)}
#vts-root .lc.g-dead{border-color:var(--line2);color:var(--muted)}
#vts-root .lc.g-fade .lbl{color:inherit;opacity:.8}
#vts-root .lc.g-buy .v::before{content:"\25B2  "}
#vts-root .lc.g-wait .v::before{content:"\2016  "}
#vts-root .lc.g-fade .v::before{content:"\25BC  "}
#vts-root .lc.g-dead .v::before{content:"\2715  "}
#vts-root .flags{list-style:none;display:grid;gap:4px;margin:8px 0 0;padding:0}
#vts-root .flags li{display:flex;gap:8px;align-items:flex-start;margin:0;padding:6px 8px;border-radius:7px;background:var(--warn-bg);border:1px solid #3a3013;font-size:12.5px;line-height:1.35;color:var(--text)}
#vts-root .flags li::before{content:"FLAG";flex:none;margin-top:1px;padding:3px 5px;border-radius:3px;background:var(--warn);color:var(--warn-ink);font:850 9.5px/1 var(--mono);letter-spacing:.08em}
#vts-root .flags li.risk{background:var(--sell-bg);border-color:#4d1c24}
#vts-root .flags li.risk::before{content:"RISK";background:var(--sell);color:var(--sell-ink)}
#vts-root .flags:empty,#vts-root .strip:empty,#vts-root .feed:empty,#vts-root .late-chips:empty,#vts-root .kpis:empty,#vts-root .mtop:empty,#vts-root .mkt:empty,#vts-root .btp:empty{display:none}
#vts-root .sect{display:flex;align-items:center;gap:8px;margin:14px 0 6px}
#vts-root .sect::after{content:"";order:1;flex:1;height:1px;background:var(--line)}
#vts-root .sect .lbl+.lbl{order:2;color:var(--dim)}
#vts-root .flow{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) minmax(0,1fr);border:1px solid var(--line);border-radius:8px;background:var(--card);overflow:hidden}
#vts-root .flow>*{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right;font:750 13px/1.25 var(--sans);font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .flow .h{background:var(--bg2);font:750 10px/1.25 var(--mono);letter-spacing:.09em;color:var(--muted);text-transform:uppercase}
#vts-root .flow .l{text-align:left;font:600 12px/1.25 var(--sans);color:var(--muted)}
#vts-root .flow .ft{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:2px 12px;border-bottom:0;text-align:left;font:500 11.5px/1.4 var(--sans);color:var(--muted);white-space:normal}
#vts-root .flow .ft b{color:var(--text);font-weight:750}
#vts-root .flow sup,#vts-root .mkt sup{font:800 10px/0 var(--mono);color:var(--dim);margin-left:1px}
#vts-root .rb{display:inline-block;width:30px;height:5px;margin-right:6px;border-radius:3px;vertical-align:.12em;background:linear-gradient(90deg,var(--buy) 0 var(--p,50%),var(--sell) var(--p,50%) 100%)}
#vts-root .strip{display:flex;width:100%;justify-content:flex-start;flex-wrap:wrap;gap:4px 10px;margin-top:10px;padding:8px 10px;background:var(--card);border:1px solid var(--line);border-radius:8px;font-size:11.5px;font-weight:500;color:var(--muted);text-align:left;white-space:normal}
#vts-root .strip span{white-space:nowrap}
#vts-root .strip b{color:var(--text);font-weight:750}
#vts-root .strip::before{content:"MARKET 5M";font:700 10.5px/1.5 var(--mono);letter-spacing:.09em}
#vts-root .strip::after{content:"\203A";margin-left:auto;color:var(--accent);font-weight:800}
#vts-root .buttons{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
#vts-root .buttons.two>button{flex:1 1 0;min-width:0}
#vts-root .feed{display:flex;flex-wrap:wrap;gap:2px 10px;margin:2px 0 0;font-size:11.5px;color:var(--muted)}
#vts-root .feed span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
#vts-root .feed .dot{width:6px;height:6px}
#vts-root details{margin-top:8px;border:1px solid var(--line);border-radius:8px;background:var(--card)}
#vts-root summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px;padding:9px 10px;font:750 10.5px/1.2 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
#vts-root summary::-webkit-details-marker{display:none}
#vts-root summary::after{content:"+";margin-left:auto;font:700 15px/1 var(--mono);color:var(--muted)}
#vts-root details[open] summary::after{content:"\2212"}
#vts-root details[open] summary{border-bottom:1px solid var(--line)}
#vts-root details>:not(summary){margin-left:10px;margin-right:10px}
#vts-root details ul{margin-top:8px;margin-bottom:6px;padding-left:16px}
#vts-root details li{margin:4px 0;font-size:12.5px;line-height:1.4}
#vts-root details .buttons{margin-bottom:4px}
#vts-root .note{color:var(--muted);font-size:11.5px;line-height:1.45}
#vts-root .note b{color:var(--text)}
#vts-root .result{margin:6px 10px 10px;padding:8px 10px;border-radius:7px;background:var(--well);border:1px solid var(--line2);font-size:12.5px}
#vts-root .result:empty{display:none}
#vts-root .field{display:block;margin:10px 0 0}
#vts-root .field>.lbl,#vts-root .grid2 .lbl,#vts-root .grid3 .lbl{display:block;margin-bottom:5px}
#vts-root .inline{display:flex;gap:6px}
#vts-root .inline input{flex:1;min-width:0}
#vts-root .grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}
#vts-root .grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
#vts-root .grid2 label,#vts-root .grid3 label{display:block;min-width:0}
#vts-root .pct{position:relative;display:block}
#vts-root .pct input{padding-right:24px}
#vts-root .pct::after{content:"%";position:absolute;right:9px;top:50%;transform:translateY(-50%);color:var(--muted);font-weight:700;pointer-events:none}
#vts-root .mhead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 8px;margin-bottom:8px}
#vts-root .pill{display:inline-flex;align-items:center;gap:6px;flex:none;min-width:0;max-width:100%;padding:5px 9px;border-radius:999px;border:1px solid var(--line2);font:650 11.5px/1 var(--sans);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .pill::before{content:"";flex:none;width:7px;height:7px;border-radius:50%;background:var(--dim)}
#vts-root .pill.ok::before{background:var(--buy)}#vts-root .pill.warn::before{background:var(--warn)}#vts-root .pill.bad::before{background:var(--sell)}
#vts-root .mtop{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-bottom:8px}
#vts-root .mtop .kpi b{font-size:22px}
#vts-root .mkt{display:grid;grid-template-columns:minmax(0,1.3fr) repeat(4,minmax(0,1fr));margin:0;border:1px solid var(--line2);border-radius:10px;overflow:hidden;background:var(--card)}
#vts-root .mkt>*{padding:9px 8px;text-align:right;border-bottom:1px solid var(--line);font:800 14px/1.1 var(--sans);font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .mkt>:nth-last-child(-n+5){border-bottom:0}
#vts-root .mkt .h{background:var(--bg2);font:750 10.5px/1.1 var(--mono);letter-spacing:.09em;color:var(--muted);text-transform:uppercase}
#vts-root .mkt .l{text-align:left;font:600 12.5px/1.1 var(--sans);color:var(--muted)}
#vts-root .mkt .hl{background:#122030}
#vts-root .mkt .h.hl{color:var(--text);box-shadow:inset 0 -2px 0 var(--accent)}
#vts-root .recv{display:flex;align-items:center;gap:8px;margin:0 0 4px;padding:8px 10px;border-radius:8px;font-size:12.5px;line-height:1.35;color:var(--text);background:var(--card);border:1px solid var(--line2)}
#vts-root .recv::before{content:"!";flex:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;font:900 11px/1 var(--sans);background:var(--warn);color:var(--warn-ink)}
#vts-root .recv.ok{background:var(--buy-bg);border-color:var(--buy-line)}
#vts-root .recv.ok::before{content:"\2713";background:var(--buy);color:var(--buy-ink)}
#vts-root .mkt.late{grid-template-columns:minmax(0,1fr) 46px repeat(2,minmax(0,1.08fr))}
#vts-root .mkt.late>*{display:flex;align-items:center;justify-content:flex-end;min-height:34px;padding:7px;font:650 12.5px/1.1 var(--sans)}
#vts-root .mkt.late .h{min-height:28px;font:750 10.5px/1.1 var(--mono)}
#vts-root .mkt.late .l{justify-content:flex-start}
#vts-root .mkt.late .go{justify-content:flex-start;color:var(--text);font-weight:750;cursor:pointer}
#vts-root .mkt.late .go:hover{text-decoration:underline}
#vts-root .mkt.late .pend{color:var(--muted);font:650 11.5px/1 var(--mono)}
#vts-root .gp{display:inline-flex;align-items:center;gap:4px;padding:3px 5px;border-radius:5px;border:1px solid transparent;font:850 11.5px/1 var(--sans);font-variant-numeric:tabular-nums;white-space:nowrap}
#vts-root .gp::before{font-size:.85em}
#vts-root .gp.buy{background:var(--buy-bg);border-color:var(--buy-line);color:var(--buy)}
#vts-root .gp.buy::before{content:"\25B2"}
#vts-root .gp.fade{background:var(--sell);border-color:var(--sell);color:var(--sell-ink)}
#vts-root .gp.fade::before{content:"\25BC"}
#vts-root .gp.wait{border-color:var(--warn-line);color:var(--warn)}
#vts-root .gp.wait::before{content:"\2016"}
#vts-root .gp.dead{border-color:var(--line2);color:var(--muted)}
#vts-root .gp.dead::before{content:"\2715"}
#vts-root .legend{display:flex;flex-wrap:wrap;gap:6px 12px;margin:8px 0 2px;font-size:11px;color:var(--muted)}
#vts-root .legend span{display:inline-flex;align-items:center;gap:5px}
#vts-root .btp{margin-top:10px}
#vts-root .btp .bar{display:flex;gap:2px;height:6px;border-radius:3px;overflow:hidden;background:var(--line)}
#vts-root .btp .bar i{flex:var(--n,0) 1 0;min-width:0;background:var(--line3)}
#vts-root .btp .bar i.ok,#vts-root .btp .k.ok::before{background:var(--accent)}
#vts-root .btp .bar i.none,#vts-root .btp .k.none::before{background:#5a6879}
#vts-root .btp .bar i.left,#vts-root .btp .k.left::before{background:var(--wait)}
#vts-root .btp .bar i.young,#vts-root .btp .k.young::before{background:var(--line3)}
#vts-root .btp .keys{display:flex;flex-wrap:wrap;gap:3px 12px;margin-top:6px;font-size:11px;color:var(--muted)}
#vts-root .btp .k{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
#vts-root .btp .k::before{content:"";width:8px;height:8px;border-radius:2px}
#vts-root .btp .k b{color:var(--text)}
#vts-root .bt-status{margin-top:8px;padding:8px 10px;border-radius:8px;background:var(--card);border:1px solid var(--line);font-size:11.5px;color:var(--muted);line-height:1.45}
#vts-root .bt-status:empty{display:none}
#vts-root .set{display:grid}
#vts-root label.check{display:flex;align-items:center;gap:12px;margin:0;padding:9px 0;border-bottom:1px solid var(--line);cursor:pointer;color:var(--text)}
#vts-root label.check>span{flex:1;min-width:0}
#vts-root label.check b{display:block;font:700 13px/1.25 var(--sans)}
#vts-root label.check small{display:block;margin-top:2px;font-size:11.5px;line-height:1.35;color:var(--muted)}
@container vts (max-width:372px){
  #vts-root .vts-body{padding:10px 10px 12px}
  #vts-root .band{gap:7px;padding-right:6px}
  #vts-root .clock{padding:4px 6px 5px}
  #vts-root .clock b{font-size:16.5px;gap:4px}
  #vts-root .clock b .i{width:11px;height:11px}
  #vts-root .score{column-gap:10px;padding:10px 10px 6px}
  #vts-root .meter{margin:8px 10px 0;gap:2px}
  #vts-root .scale{padding:7px 10px 9px}
  #vts-root .scale [data-vts=basis]{order:3;flex-basis:100%}
  #vts-root .cell,#vts-root .kpi,#vts-root .lc{padding-left:8px;padding-right:8px}
  #vts-root .kpi .lbl,#vts-root .cell .lbl,#vts-root .lc .lbl{letter-spacing:.04em}
  #vts-root .grade .gb{gap:7px}
  #vts-root .grade .gl{width:34px;height:34px;font-size:20px}
  #vts-root .bots .bv b,#vts-root .kpi b{font-size:18px}
  #vts-root .flow>*{padding:6px 8px}
  #vts-root .mkt>*{padding:8px 6px;font-size:13px}
  #vts-root .mtop .kpi b{font-size:19px}
  #vts-root .mkt.late>*{padding:7px 5px;font-size:12px}
  #vts-root .gp{padding:3px 4px;font-size:11px}
  #vts-root.vts-collapsed .mini{gap:10px}
  #vts-root.vts-collapsed .m-state{min-width:0;padding:0 10px;font-size:12.5px;gap:6px}
  #vts-root.vts-collapsed[data-tone=caution] .m-state{padding-left:16px}
  #vts-root.vts-collapsed .m-read{max-width:84px}
  #vts-root.vts-collapsed .m-share{font-size:24px}
  #vts-root .m-share small{display:none}
  #vts-root.vts-collapsed .m-since{font-size:15px}
}
@media (prefers-reduced-motion:no-preference){
  #vts-root .flash{animation:vts-flash .9s ease-out 1}
  @keyframes vts-flash{0%{box-shadow:inset 0 0 0 2px var(--text),0 0 0 3px var(--tone);filter:brightness(1.55)}100%{filter:none}}
}
@media (prefers-reduced-motion:reduce){
  #vts-root .flash{outline:2px solid var(--text);outline-offset:-2px}
}
#vts-root .mkt.late .gp{min-width:0;max-width:100%;overflow:hidden;text-overflow:ellipsis}
#vts-root .grade .gn{white-space:normal;line-height:1.3}
#vts-root .grade strong{max-width:100%;overflow:hidden;text-overflow:ellipsis}
#vts-root .mkt.late>:nth-last-child(5){border-bottom:1px solid var(--line)}
#vts-root{
  --bg:#05070b;--bg2:#090d13;--card:#0c1219;--card2:#131c27;--well:#070b10;
  --glow:color-mix(in srgb,var(--tone) 34%,transparent);--glow2:color-mix(in srgb,var(--tone) 13%,transparent);
  border-radius:16px;border-color:color-mix(in srgb,var(--tone) 40%,var(--line2));
  background:radial-gradient(120% 50% at 50% -8%,var(--glow2),transparent 62%),linear-gradient(180deg,#0a0f16,var(--bg) 42%);
  box-shadow:0 0 0 1px #000,0 0 0 4px #05070bcc,0 0 36px -6px var(--glow),0 24px 60px #000d;
}
#vts-root::after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;box-shadow:inset 0 1px 0 #ffffff17,inset 0 0 0 1px #ffffff05}
#vts-root header{height:44px;padding:0 8px 0 10px;background:linear-gradient(180deg,#111924,#0a0f16);border-bottom:1px solid #000;box-shadow:inset 0 -1px 0 #ffffff0a}
#vts-root header::before{height:3px;background:linear-gradient(90deg,transparent,var(--tone) 16%,var(--tone) 84%,transparent);box-shadow:0 0 14px 1px var(--glow)}
#vts-root .brand{font-size:12.5px;letter-spacing:.22em}
#vts-root .brand b{background:linear-gradient(90deg,#fff,#9fdcff);-webkit-background-clip:text;background-clip:text;color:transparent}
#vts-root .brand .i{filter:drop-shadow(0 0 5px var(--accent))}
#vts-root .hbtn{border-radius:8px;background:#ffffff08;border-color:#ffffff14}
#vts-root .tabs{gap:4px;padding:6px 8px;background:#070b10;border-bottom:1px solid #000}
#vts-root .tabs button{border:1px solid transparent;border-radius:8px;padding:8px 4px;font-size:10.5px;letter-spacing:.14em}
#vts-root .tabs button:hover{background:#ffffff08}
#vts-root .tabs button.on{background:linear-gradient(180deg,#1b2633,#111922);border-color:#2b3848;color:#fff;box-shadow:inset 0 1px 0 #ffffff17,0 0 0 1px #000}
#vts-root .tabs button.on::after{content:"";position:absolute;left:24%;right:24%;bottom:-1px;height:2px;border-radius:2px;background:var(--accent);box-shadow:0 0 8px var(--accent)}
#vts-root .vts-body{scrollbar-color:color-mix(in srgb,var(--tone) 45%,var(--line2)) transparent}
#vts-root .hero{border-radius:14px;border-color:color-mix(in srgb,var(--tone) 46%,var(--line2));background:linear-gradient(180deg,var(--tone-bg),#0b1118 58%);box-shadow:inset 0 1px 0 #ffffff12,0 12px 26px -16px var(--glow)}
#vts-root .band{min-height:64px;background:repeating-linear-gradient(0deg,#ffffff06 0 1px,transparent 1px 3px),linear-gradient(90deg,color-mix(in srgb,var(--tone) 24%,transparent),transparent 72%),var(--tone-bg);box-shadow:inset 5px 0 0 var(--tone),inset 9px 0 16px -6px var(--glow)}
#vts-root .band [data-vts=state]{letter-spacing:.02em;text-shadow:0 0 18px var(--glow)}
#vts-root[data-tone=sell] .band [data-vts=state],#vts-root[data-tone=caution] .band [data-vts=state]{text-shadow:none}
#vts-root .clock{border-radius:9px;background:linear-gradient(180deg,#020406,#080c11);border-color:#ffffff1c;box-shadow:inset 0 2px 6px #000,0 0 0 1px #0009}
#vts-root .clock b{text-shadow:0 0 10px color-mix(in srgb,var(--accent) 60%,transparent)}
#vts-root .big{letter-spacing:-.04em}
#vts-root .big.pos{text-shadow:0 0 28px color-mix(in srgb,var(--buy) 40%,transparent)}
#vts-root .big.neg{text-shadow:0 0 28px color-mix(in srgb,var(--sell) 40%,transparent)}
#vts-root .spark .ln{filter:drop-shadow(0 0 3px currentColor)}
#vts-root .meter{height:24px;gap:3px;padding:4px 5px;margin:10px 12px 0;border-radius:8px;background:#03060a;box-shadow:inset 0 1px 5px #000,0 0 0 1px #ffffff0f}
#vts-root .meter i{border-radius:2px;transform:skewX(-14deg);opacity:1;background:color-mix(in srgb,var(--sell) 72%,#000);box-shadow:inset 0 1px 0 #ffffff2b}
#vts-root .meter i.on{background:linear-gradient(180deg,#8dffc8,var(--buy));box-shadow:0 0 8px color-mix(in srgb,var(--buy) 55%,transparent),inset 0 1px 0 #ffffff73}
#vts-root .meter.empty i{background:#17202b;box-shadow:none}
#vts-root .meter::after{top:-4px;bottom:-4px;background:#fff;box-shadow:0 0 0 2px #03060a,0 0 8px #ffffff99}
#vts-root .cell,#vts-root .kpi,#vts-root .pt,#vts-root .ck,#vts-root .ins,#vts-root .lc,#vts-root .flow,#vts-root .mkt,#vts-root details,#vts-root .strip,#vts-root .bt-status{box-shadow:inset 0 1px 0 #ffffff0e}
#vts-root .cell,#vts-root .kpi{border-radius:11px;border-color:#1b2633;background-image:linear-gradient(180deg,#ffffff08,transparent 48%)}
#vts-root .grade .gl{width:42px;height:42px;border-radius:10px;font-size:24px;box-shadow:inset 0 1px 0 #ffffff1f}
#vts-root .grade strong{font-size:15px;letter-spacing:.04em}
#vts-root .grade.g-clean .gl{background:var(--buy-bg);box-shadow:0 0 16px -2px color-mix(in srgb,var(--buy) 55%,transparent),inset 0 1px 0 #ffffff1f}
#vts-root .grade.g-risky .gl{box-shadow:0 0 16px -2px color-mix(in srgb,var(--warn) 50%,transparent)}
#vts-root .grade.g-avoid .gl{background:repeating-linear-gradient(135deg,var(--sell) 0 6px,#c9384b 6px 12px);box-shadow:0 0 18px -1px color-mix(in srgb,var(--sell) 70%,transparent)}
#vts-root .bots .bv .muted{flex:1 1 0;min-width:0;overflow:hidden;text-overflow:ellipsis}
#vts-root .bots .bv .tag{margin-left:0}
#vts-root .bots .bar{height:9px;border-radius:5px;box-shadow:inset 0 1px 3px #000}
#vts-root .bots small{white-space:normal;line-height:1.35}
#vts-root .pt{position:relative;overflow:hidden;border-radius:9px;padding:6px 8px 7px 11px}
#vts-root .pt::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--line3)}
#vts-root .pt.ok::before,#vts-root .pt.conf.high::before{background:var(--buy)}
#vts-root .pt.warn::before,#vts-root .pt.conf.medium::before{background:var(--warn)}
#vts-root .pt.bad::before,#vts-root .pt.conf.low::before{background:var(--sell)}
#vts-root .pt b{font-size:18px}
#vts-root .ck{border-radius:8px;padding:6px 8px}
#vts-root .ck b{flex-shrink:0}
#vts-root .ck i{display:grid;place-items:center;width:16px;height:16px;border-radius:5px;background:#ffffff0a;font-size:10.5px}
#vts-root .ck.pass i{background:var(--buy-bg);box-shadow:inset 0 0 0 1px var(--buy-line)}
#vts-root .ck.warn i{background:var(--warn);color:var(--warn-ink)}
#vts-root .ck.fail i{background:var(--sell);color:var(--sell-ink)}
#vts-root .ckh{display:flex;align-items:center;gap:7px;margin-top:8px;color:var(--muted)}
#vts-root .ckh::before,#vts-root .sect::before{content:"";flex:none;width:5px;height:5px;background:var(--accent);transform:rotate(45deg);box-shadow:0 0 6px var(--accent)}
#vts-root .sect{margin:16px 0 7px}
#vts-root .sect::after{background:linear-gradient(90deg,var(--line2),transparent)}
#vts-root .flags li{border-radius:9px}
#vts-root .flags li.risk{box-shadow:inset 3px 0 0 var(--sell)}
#vts-root .lc{border-radius:10px}
#vts-root .mypos{position:relative;margin-top:8px;padding:9px 12px 10px 16px;border:1px solid var(--line2);border-radius:12px;background:var(--card);overflow:hidden;box-shadow:inset 0 1px 0 #ffffff0e}
#vts-root .mypos::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--dim)}
#vts-root .mypos.up{border-color:var(--buy-line);background:linear-gradient(90deg,var(--buy-bg),var(--card) 72%)}
#vts-root .mypos.up::before{background:var(--buy);box-shadow:0 0 12px var(--buy)}
#vts-root .mypos.down{border-color:var(--sell-line);background:linear-gradient(90deg,var(--sell-bg),var(--card) 72%)}
#vts-root .mypos.down::before{background:var(--sell);box-shadow:0 0 12px var(--sell)}
#vts-root .mypos .row1{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;min-width:0}
#vts-root .mypos .row1 .lbl,#vts-root .mypos .row1 b{flex:none}
#vts-root .mypos .row1 b{font:850 26px/1 var(--sans);font-variant-numeric:tabular-nums;letter-spacing:-.02em;white-space:nowrap}
#vts-root .mypos .row1 b.pos::before{content:"\25B2";margin-right:4px;font-size:.5em;vertical-align:.3em}
#vts-root .mypos .row1 b.neg::before{content:"\25BC";margin-right:4px;font-size:.5em;vertical-align:.3em}
#vts-root .mypos .io{margin-left:auto;min-width:0;font:650 11.5px/1.2 var(--mono);color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#vts-root .mypos .meta{margin-top:5px;font-size:11.5px;line-height:1.35;color:var(--muted)}
#vts-root .mypos .rule{margin-top:7px;padding:5px 8px;border-radius:7px;border:1px dashed var(--line3);background:#04070ab0;font:650 11.5px/1.35 var(--sans);color:var(--text)}
#vts-root .mypos .rule.ok{border-style:solid;border-color:var(--buy-line);color:var(--buy)}
#vts-root .mypos .rule.ok::before{content:"\2713  "}
#vts-root .mypos .rule.bad{border-style:solid;border-color:var(--sell);background:var(--sell);color:var(--sell-ink);font-weight:800}
#vts-root .mypos .rule.bad::before{content:"\25BC  "}
#vts-root .edge{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:flex-start;gap:3px 8px;width:100%;margin-top:6px;padding:7px 10px;border-radius:9px;border:1px solid var(--line);background:var(--card);font:500 11.5px/1.35 var(--sans);color:var(--muted);text-align:left;white-space:normal}
#vts-root .edge:hover{background:var(--card2)}
#vts-root .edge b{font:850 14px/1 var(--sans);font-variant-numeric:tabular-nums;color:var(--text)}
#vts-root .edge>span:last-child{flex:1 1 170px;min-width:0}
#vts-root .edge.bad{border-color:var(--sell-line)}
#vts-root .edge.bad b{color:var(--sell)}
#vts-root .edge.ok{border-color:var(--buy-line)}
#vts-root .edge.ok b{color:var(--buy)}
#vts-root .foot{background:linear-gradient(180deg,#0a0f16,#070a0f);border-top:1px solid #000;box-shadow:inset 0 1px 0 #ffffff0a}
#vts-root button.primary{background:linear-gradient(180deg,#74dcff,var(--accent));box-shadow:0 0 14px -3px var(--accent),inset 0 1px 0 #ffffff8c}
#vts-root .dot.ok{box-shadow:0 0 0 3px color-mix(in srgb,var(--buy) 22%,transparent),0 0 8px var(--buy)}
#vts-root .fresh::before{box-shadow:0 0 6px currentColor}
#vts-root.vts-collapsed .m-share{text-shadow:0 0 16px var(--glow)}
@media (prefers-reduced-motion:no-preference){
  #vts-root .fresh.dim::before{opacity:.35}
  @keyframes vts-pulse{50%{opacity:.35}}
}
#vts-root{--accent2:#a78bfa;
  background:radial-gradient(120% 50% at 50% -8%,var(--glow2),transparent 62%),repeating-linear-gradient(0deg,#ffffff05 0 1px,transparent 1px 26px),repeating-linear-gradient(90deg,#ffffff05 0 1px,transparent 1px 26px),linear-gradient(180deg,#0a0f16,var(--bg) 42%)}
#vts-root::after{padding:1.5px;box-shadow:none;background:linear-gradient(140deg,var(--accent),transparent 30%,transparent 64%,var(--accent2));-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0)}
#vts-root .brand b{background:linear-gradient(90deg,#fff 10%,var(--accent) 60%,var(--accent2));-webkit-background-clip:text;background-clip:text;color:transparent}
#vts-root .brand::after{content:"STEROIDS " attr(data-ver);flex:none;padding:3px 5px;border-radius:4px;background:linear-gradient(90deg,var(--accent),var(--accent2));color:#04070b;font:900 8.5px/1 var(--mono);letter-spacing:.12em}
#vts-root[data-tone]:not([data-tab=live]) .brand::after,#vts-root.vts-collapsed .brand::after{display:none}
#vts-root[data-site=discord]:not(.vts-collapsed) .brand::after{display:block}
#vts-root .hbtn+.hbtn{margin-left:-2px}
#vts-root .tabs button.on::after{background:linear-gradient(90deg,var(--accent),var(--accent2))}
#vts-root .ckh::before,#vts-root .sect::before{background:linear-gradient(135deg,var(--accent),var(--accent2))}
#vts-root .hero{position:relative}
#vts-root .hero::after{content:"";position:absolute;inset:5px;pointer-events:none;background-repeat:no-repeat;
  background-image:linear-gradient(var(--tone) 0 0),linear-gradient(var(--tone) 0 0),linear-gradient(var(--tone) 0 0),linear-gradient(var(--tone) 0 0),linear-gradient(var(--tone) 0 0),linear-gradient(var(--tone) 0 0);
  background-position:right top,right top,left bottom,left bottom,right bottom,right bottom;background-size:14px 2px,2px 14px,14px 2px,2px 14px,14px 2px,2px 14px}
#vts-root[data-tone=sell] .hero::after,#vts-root[data-tone=caution] .hero::after{background-size:0 0,0 0,14px 2px,2px 14px,14px 2px,2px 14px}
#vts-root .band{min-height:62px;overflow:hidden;position:relative}
#vts-root .band [data-vts=state]{font-size:clamp(15px,5.3cqi,21px);letter-spacing:0;white-space:normal}
#vts-root .cockpit{grid-template-columns:150px minmax(0,1fr);align-items:center;column-gap:14px;padding:12px 14px 4px 10px}
#vts-root .dial{position:relative;width:150px;height:136px;--p:0}
#vts-root .dial svg{position:absolute;left:0;top:0;width:150px;height:150px;overflow:visible}
#vts-root .dial circle{fill:none;transform:rotate(135deg);transform-origin:60px 60px}
#vts-root .dial .tk{stroke:#ffffff40;stroke-width:3.5;stroke-dasharray:.5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 3.25 .5 24.5}
#vts-root .dial .tr{stroke:#03060a;stroke-width:12;stroke-dasharray:75 100;filter:drop-shadow(0 1px 0 #ffffff14)}
#vts-root .dial .sl{stroke:var(--sell);stroke-width:8;stroke-dasharray:calc((100 - var(--p))*.75px) 100;stroke-dashoffset:calc(var(--p)*-.75px);opacity:.9}
#vts-root .dial .by{stroke:var(--buy);stroke-width:8;stroke-dasharray:calc(var(--p)*.75px) 100;filter:drop-shadow(0 0 5px var(--buy))}
#vts-root .dial.empty .sl{stroke:#1a2430}
#vts-root .dial.empty .by{stroke:transparent;filter:none}
#vts-root .dial .mid{stroke:#fff;stroke-width:2.5;stroke-linecap:round;filter:drop-shadow(0 0 3px #fff)}
#vts-root .dial .dc{position:absolute;left:0;right:0;top:34px;display:flex;flex-direction:column;align-items:center;gap:3px}
#vts-root .dial .dc .lbl{font-size:8.5px;letter-spacing:.14em}
#vts-root .dial .big{margin:0;font:850 46px/.95 var(--sans);letter-spacing:-.04em;overflow:visible}
#vts-root .dial .big small{font-size:.4em}
#vts-root .dial .side{margin-top:2px;font-size:8.5px;padding:3px 5px}
#vts-root .mcbox{min-width:0;display:flex;flex-direction:column;align-items:flex-end;text-align:right}
#vts-root .mcbox .big{font-size:clamp(34px,12.5cqi,46px);margin-top:3px}
#vts-root .mcbox .big.long{font-size:clamp(24px,9cqi,34px)}
#vts-root .mcbox .hsub{margin-top:4px}
#vts-root .mcbox .spark{margin-top:16px;height:22px}
#vts-root .mcbox .spark+.spark{margin-top:18px}
#vts-root .meter{height:14px;gap:2px;padding:3px 4px;margin:6px 12px 0;border-radius:6px}
#vts-root .meter::after{top:-3px;bottom:-3px}
#vts-root .scale{padding:8px 22px 13px}
#vts-root .grade .gb{gap:12px;margin-top:9px;filter:drop-shadow(0 0 8px var(--gc,transparent))}
#vts-root .grade .gl,#vts-root .grade.few .gl,#vts-root .grade.none .gl,#vts-root .grade.unproven .gl{width:46px;height:52px;border:0;border-radius:0;clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%);background:#1a2430;color:var(--muted);box-shadow:none;font-size:24px}
#vts-root .grade.g-clean{--gc:color-mix(in srgb,var(--buy) 55%,transparent)}
#vts-root .grade.g-clean .gl{background:linear-gradient(160deg,#9dffd0,var(--buy));color:var(--buy-ink)}
#vts-root .grade.g-risky{--gc:color-mix(in srgb,var(--warn) 50%,transparent)}
#vts-root .grade.g-risky .gl{background:linear-gradient(160deg,#ffe596,var(--warn));color:var(--warn-ink)}
#vts-root .grade.g-avoid{--gc:color-mix(in srgb,var(--sell) 65%,transparent)}
#vts-root .grade.g-avoid .gl{background:repeating-linear-gradient(135deg,var(--sell) 0 6px,#b72c40 6px 12px);color:#fff}
#vts-root .grade strong{font:900 18px/1 var(--sans);letter-spacing:.09em;text-transform:uppercase}
#vts-root .grade.few strong{font-size:13px;letter-spacing:.04em}
#vts-root .pt::after{content:"";display:block;height:4px;margin-top:6px;border-radius:2px;background:linear-gradient(90deg,var(--pc,var(--line3)) var(--w,0%),#ffffff14 var(--w,0%))}
#vts-root .pt.ok,#vts-root .pt.conf.high{--pc:var(--buy)}
#vts-root .pt.warn,#vts-root .pt.conf.medium{--pc:var(--warn)}
#vts-root .pt.bad,#vts-root .pt.conf.low{--pc:var(--sell)}
#vts-root .pt b{font:850 19px/1.1 var(--mono)}
#vts-root .pt.conf b{font:850 15px/1.3 var(--sans);text-transform:uppercase;letter-spacing:.04em}
#vts-root .kpi b,#vts-root .bots .bv b,#vts-root .ins .row1 b{font-family:var(--mono);letter-spacing:-.03em}
@media (prefers-reduced-motion:no-preference){
  #vts-root .band.flash::after{content:"";position:absolute;top:0;bottom:0;left:0;width:34%;pointer-events:none;background:linear-gradient(100deg,transparent,#ffffff14,transparent);animation:vts-sheen .9s linear 1}
  @keyframes vts-sheen{0%{transform:translateX(-120%)}100%{transform:translateX(360%)}}
}
@container vts (max-width:372px){
  #vts-root .cockpit{grid-template-columns:132px minmax(0,1fr);column-gap:10px;padding:10px 10px 4px 8px}
  #vts-root .dial{width:132px;height:120px}
  #vts-root .dial svg{width:132px;height:132px}
  #vts-root .dial .dc{top:29px}
  #vts-root .dial .big{font-size:40px}
  #vts-root .dial .side{font-size:7.5px;letter-spacing:0;padding:2px 4px}
}
#vts-root .tabs button{letter-spacing:.09em;padding-left:2px;padding-right:2px}
#vts-root .regime{flex:none;padding:2px 6px;border-radius:5px;border:1px solid var(--line2);font:800 9px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
#vts-root .regime.hot{border-color:var(--buy-line);background:var(--buy-bg);color:var(--buy)}
#vts-root .regime.cold{border-color:var(--sell-line);background:var(--sell-bg);color:var(--sell)}
#vts-root.vts-collapsed .regime,#vts-root[data-tone]:not([data-tab=live]) .regime{display:none}
#vts-root .vx{margin:0 0 8px;padding:9px 11px;border-radius:11px;border:1.5px solid var(--line2);background:var(--card);box-shadow:inset 0 1px 0 #ffffff14,0 8px 20px #0008}
#vts-root .vx.clear{border-color:var(--accent);background:linear-gradient(90deg,#08263a,#0d161e 80%)}
#vts-root .vx.wait{border-color:var(--warn);background:linear-gradient(90deg,#2b2007,#0d161e 80%)}
#vts-root .vx.avoid{border-color:var(--sell);background:linear-gradient(90deg,#310c13,#0d161e 80%)}
#vts-root .vx.dump{border-color:var(--sell);background:repeating-linear-gradient(135deg,#3b0a12 0 8px,#21060b 8px 16px);box-shadow:0 0 26px #ff546877}
#vts-root .vx-top{display:flex;align-items:center;justify-content:space-between;gap:6px;font:900 13px/1.2 var(--sans);letter-spacing:.03em;text-transform:uppercase;color:var(--muted)}
#vts-root .vx-top>span:first-child{min-width:0}
#vts-root .vx.clear .vx-top{color:var(--accent)}
#vts-root .vx.wait .vx-top{color:var(--warn)}
#vts-root .vx.avoid .vx-top,#vts-root .vx.dump .vx-top{color:#ff6b7d}
#vts-root .vx-badge{flex:none;font:800 9.5px/1 var(--mono);letter-spacing:.06em;color:var(--muted);white-space:nowrap}
#vts-root .vx-badge:empty,#vts-root .vx-why:empty,#vts-root .vx-facts:empty,#vts-root .vx-rec:empty{display:none}
#vts-root .vx-why{margin-top:4px;font:650 11.5px/1.35 var(--sans);color:var(--text)}
#vts-root .vx-facts{display:grid;gap:3px;margin-top:5px;font:500 11.5px/1.35 var(--sans);color:var(--muted)}
#vts-root .vx-facts>*{padding-left:9px;border-left:2px solid var(--line3)}
#vts-root .vx-tele{display:flex;flex-wrap:wrap;gap:3px 9px;margin-top:6px;padding-top:5px;border-top:1px solid #ffffff14;font:700 10.5px/1.25 var(--mono);color:var(--muted)}
#vts-root .vx-tele b{color:var(--text)}
#vts-root .vx-rec{margin-top:5px;font:500 11px/1.35 var(--sans);color:var(--muted)}
#vts-root .tag.click{cursor:pointer;border-color:var(--accent);color:var(--accent)}
#vts-root .tag.click:hover{background:#0d2233;color:#fff}
#vts-root .grade.g-clear{--gc:color-mix(in srgb,var(--accent) 45%,transparent)}
#vts-root .grade.g-clear .gl{background:linear-gradient(160deg,#a9e8ff,var(--accent));color:var(--accent-ink)}
#vts-root .grade.g-clear strong{color:var(--accent)}
#vts-root .grade.wide strong{font-size:13.5px;line-height:1.15;letter-spacing:.03em;white-space:normal;overflow:visible}
#vts-root .grade.wide.few .gn{padding:0;border:0;font:500 11px/1.3 var(--sans);letter-spacing:0;text-transform:none}
#vts-root .pt.neutral::before{background:var(--line3)}
#vts-root .pt.neutral{--pc:var(--line3)}
#vts-root .pt.neutral b{color:var(--muted)}
#vts-root .pt.calm::before{background:var(--accent)}
#vts-root .pt.calm{--pc:var(--accent)}
#vts-root .pt.calm b{color:var(--accent)}
#vts-root[data-alarm="1"] .m-state,#vts-root.vts-collapsed[data-alarm="1"] .m-state{background:var(--sell);color:var(--sell-ink);box-shadow:none}
#vts-root.vts-collapsed .m-state{min-width:102px}
#vts-root.vts-collapsed[data-alarm="1"] .m-share small{display:none}
#vts-root.vts-collapsed[data-verdict=clear] .m-sym{color:var(--accent)}
#vts-root.vts-collapsed[data-verdict=wait] .m-sym{color:var(--warn)}
#vts-root details.vxd{margin-top:6px;border:0;border-radius:0;background:none;box-shadow:none}
#vts-root details.vxd>summary{padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card)}
#vts-root details.vxd[open]>summary{border-bottom:1px solid var(--line);margin-bottom:6px}
#vts-root details.vxd>:not(summary){margin-left:0;margin-right:0}
#vts-root details.vxd .sect{margin-top:8px}
#vts-root .mypos .snow{margin-top:6px;padding:6px 8px;border-radius:7px;background:var(--buy-bg);border:1px solid var(--buy-line);color:var(--buy);font:700 11px/1.35 var(--sans)}
#vts-root label.check small.warnc{color:var(--warn)}
`;
const PANEL_HTML = String.raw`<svg class="vts-sprite" aria-hidden="true" focusable="false">
<symbol id="vts-i-up" viewBox="0 0 16 16"><path d="M8 2.2 15.2 13.8H.8z"/></symbol>
<symbol id="vts-i-down" viewBox="0 0 16 16"><path d="M8 13.8.8 2.2h14.4z"/></symbol>
<symbol id="vts-i-warn" viewBox="0 0 16 16"><path fill-rule="evenodd" d="M8 .9 15.7 14.8H.3zM7.1 5.4h1.8v4.9H7.1zm0 6.1h1.8v1.8H7.1z"/></symbol>
<symbol id="vts-i-pause" viewBox="0 0 16 16"><path d="M3 2.4h3.6v11.2H3zm6.4 0H13v11.2H9.4z"/></symbol>
<symbol id="vts-i-unk" viewBox="0 0 16 16"><path fill-rule="evenodd" d="M8 .8a7.2 7.2 0 1 1 0 14.4A7.2 7.2 0 0 1 8 .8zm0 1.7a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z"/><path d="M7.1 10.4h1.8v1.8H7.1zM5.3 6.4a2.7 2.7 0 1 1 4.1 2.3c-.5.3-.6.5-.6 1v.2H7.2v-.4c0-1 .4-1.5 1.1-1.9.4-.3.6-.5.6-.9a.9.9 0 0 0-1.8 0z"/></symbol>
<symbol id="vts-i-clock" viewBox="0 0 16 16"><path fill-rule="evenodd" d="M8 .8a7.2 7.2 0 1 1 0 14.4A7.2 7.2 0 0 1 8 .8zm0 1.8a5.4 5.4 0 1 0 0 10.8A5.4 5.4 0 0 0 8 2.6z"/><path d="M7.1 4h1.8v3.5l2.7 1.6-.9 1.5-3.6-2.1z"/></symbol>
<symbol id="vts-i-copy" viewBox="0 0 16 16"><path fill="none" stroke="currentColor" stroke-width="1.6" d="M5.6 5.6h7.8v7.8H5.6zM10.4 5.6V2.6H2.6v7.8h3"/></symbol>
<symbol id="vts-i-refresh" viewBox="0 0 16 16"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" d="M13.1 8.6A5.2 5.2 0 1 1 11.4 4"/><path d="M14.2 1.4v5H9.2z"/></symbol>
<symbol id="vts-i-bolt" viewBox="0 0 16 16"><path d="M9.8.6 2.6 9.3h4.6L6.2 15.4l7.2-8.7H8.8z"/></symbol>
<symbol id="vts-i-grip" viewBox="0 0 10 16"><path d="M2 2h2.2v2.2H2zm4 0h2.2v2.2H6zM2 6.9h2.2v2.2H2zm4 0h2.2v2.2H6zM2 11.8h2.2V14H2zm4 0h2.2V14H6z"/></symbol>
<symbol id="vts-i-min" viewBox="0 0 16 16"><path d="M3 7.1h10v1.8H3z"/></symbol>
<symbol id="vts-i-plus" viewBox="0 0 16 16"><path d="M7.1 3h1.8v4.1H13v1.8H8.9V13H7.1V8.9H3V7.1h4.1z"/></symbol>
<symbol id="vts-i-x" viewBox="0 0 16 16"><path d="M3.3 4.6 4.6 3.3 8 6.7l3.4-3.4 1.3 1.3L9.3 8l3.4 3.4-1.3 1.3L8 9.3l-3.4 3.4-1.3-1.3L6.7 8z"/></symbol>
</svg>
<header>
  <svg class="i grip" aria-hidden="true"><use href="#vts-i-grip"/></svg>
  <span class="brand" data-vts="brand"><svg class="i" aria-hidden="true"><use href="#vts-i-bolt"/></svg><b>VOLTRAK</b></span><span class="regime" data-vts="regime"></span>
  <span class="mini" data-vts="mini">
    <b class="m-state"><span class="ti" aria-hidden="true"><svg class="i t-buy" aria-hidden="true"><use href="#vts-i-up"/></svg><svg class="i t-sell" aria-hidden="true"><use href="#vts-i-down"/></svg><svg class="i t-caution" aria-hidden="true"><use href="#vts-i-warn"/></svg><svg class="i t-wait" aria-hidden="true"><use href="#vts-i-pause"/></svg><svg class="i t-unk" aria-hidden="true"><use href="#vts-i-unk"/></svg></span><span data-vts="mini-state">No data</span></b>
    <span class="m-read"><span class="m-sym" data-vts="mini-sym"></span><b class="m-share" data-vts="mini-share">—<small>no data</small></b></span>
    <span class="m-since"><svg class="i" aria-hidden="true"><use href="#vts-i-clock"/></svg><span data-vts="mini-since">—</span></span>
    <span class="m-text" data-vts="mini-text"></span>
    <i class="m-bar empty" data-vts="mini-bar"></i>
  </span>
  <button class="hbtn" data-vts="collapse" title="Collapse to the scoreboard, or open it again"><svg class="i ic-min" aria-hidden="true"><use href="#vts-i-min"/></svg><svg class="i ic-max" aria-hidden="true"><use href="#vts-i-plus"/></svg></button>
  <button class="hbtn" data-vts="tuck" title="Hide to the corner (Alt+V). The small ⚡ button brings it back"><svg class="i" aria-hidden="true"><use href="#vts-i-x"/></svg></button>
</header>
<nav class="tabs" data-vts="tabs"><button data-tab="live" class="on">Live</button><button data-tab="scanner">Scan<span class="badge" data-vts="scan-badge" hidden></span></button><button data-tab="market">Market</button><button data-tab="calls">Calls<span class="badge" data-vts="calls-badge" hidden></span></button><button data-tab="settings">Settings</button></nav>
<div class="vts-body">
<section data-pane="live"><div data-vts="gmgn">
  <div class="ident">
    <div class="nm"><h3 data-vts="token">Open a Solana token</h3><span class="sym" data-vts="symbol"></span></div>
    <div class="venue"><button class="mint" data-vts="mint-copy" title="Copy contract address" hidden><span data-vts="mint"></span><svg class="i" aria-hidden="true"><use href="#vts-i-copy"/></svg></button><span class="vtags" data-vts="venue"></span></div>
  </div>
  <div class="vx scan" data-vts="vx" hidden><div class="vx-top"><span data-vts="vx-title">Scanning…</span><span class="vx-badge" data-vts="vx-badge"></span></div><div class="vx-why" data-vts="vx-why"></div><div class="vx-facts" data-vts="vx-facts"></div><div class="vx-tele" data-vts="vx-tele"></div><div class="vx-rec" data-vts="vx-rec"></div></div>
  <div class="tools" data-vts="tools" hidden></div>
  <div class="hero">
    <div class="band"><span class="ti" aria-hidden="true"><svg class="i t-buy" aria-hidden="true"><use href="#vts-i-up"/></svg><svg class="i t-sell" aria-hidden="true"><use href="#vts-i-down"/></svg><svg class="i t-caution" aria-hidden="true"><use href="#vts-i-warn"/></svg><svg class="i t-wait" aria-hidden="true"><use href="#vts-i-pause"/></svg><svg class="i t-unk" aria-hidden="true"><use href="#vts-i-unk"/></svg></span><span class="bt"><span data-vts="state">Unknown</span><span class="sub"><b class="fresh" data-vts="fresh" hidden></b><span data-vts="momentum"></span><span data-vts="state-why" hidden></span></span></span><span class="clock" data-vts="clock" title="time since the alert"><span class="lbl">Since alert</span><b><svg class="i" aria-hidden="true"><use href="#vts-i-clock"/></svg><span data-vts="since">—</span></b></span></div>
    <div class="score cockpit">
      <div class="dial empty" data-vts="dial" title="Buy share of dollar volume: green = buys, red = sells, white tick = 50%">
        <svg viewBox="0 0 120 120" aria-hidden="true"><circle class="tk" cx="60" cy="60" r="56" pathLength="100"/><circle class="tr" cx="60" cy="60" r="46" pathLength="100"/><circle class="sl" cx="60" cy="60" r="46" pathLength="100"/><circle class="by" cx="60" cy="60" r="46" pathLength="100"/><path class="mid" d="M60 7v13"/></svg>
        <div class="dc"><span class="lbl">Buy share</span><b class="big na" data-vts="share">—</b><span class="side" data-vts="side" hidden></span></div>
      </div>
      <div class="mcbox"><span class="lbl">vs call MC</span><b class="big r na" data-vts="move">—</b><span class="hsub" data-vts="mc-line">no call MC</span>
        <div class="spark r none" data-vts="mc-spark" title="Market cap since the alert; dashed line = call MC"><div class="plot"><svg viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true"><polygon class="ar" points=""/><line class="ref" x1="0" y1="12" x2="100" y2="12"/><polyline class="ln" points=""/></svg><i class="end"></i><span class="cap pk"></span></div><span class="cap cl"></span></div>
        <div class="spark none" data-vts="share-spark" title="Buy share over the last 60s; dotted line = 50%"><div class="plot"><svg viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true"><polygon class="ar" points=""/><line class="ref" x1="0" y1="12" x2="100" y2="12"/><polyline class="ln" points=""/></svg><i class="end"></i></div><span class="cap l"></span></div></div>
    </div>
    <div class="meter empty" data-vts="meter" role="meter" aria-label="Buy share" aria-valuemin="0" aria-valuemax="100"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
    <div class="scale"><span class="b" data-vts="split-buy"></span><span data-vts="basis" title="">no data yet</span><span class="s" data-vts="split-sell"></span></div>
  </div>
  <div class="mypos" data-vts="pos" hidden></div>
  <div class="pair">
    <div class="cell grade none" data-vts="grade" title="Coin grade from the live checks"><span class="lbl">Coin grade</span><div class="gb"><b class="gl" data-vts="grade-letter">—</b><span class="gt"><strong data-vts="grade-text">No grade</strong><span class="gn" data-vts="grade-note">no rug check yet</span></span></div></div>
    <div class="cell bots na" data-vts="vol-bots" title="Share of the last 5 min of trades (and of dollar volume) from bot wallets"><span class="lbl">Volume bots</span><div class="bv"><b data-vts="bots-pct">—</b><span class="muted">of 5m trades</span><span class="tag" data-vts="bots-level">No data</span></div><div class="bar"><i data-vts="bots-bar"></i></div><small data-vts="bots-org">needs GMGN live trades</small></div>
  </div>
  <div class="parts" data-vts="parts" hidden></div>
  <button class="edge" data-vts="edge" title="What your backtest says about following these calls. Click for the Calls tab."></button>
  <div class="rugbox" data-vts="rug" hidden><div class="sect"><span class="lbl">Checks</span><span class="lbl" data-vts="rug-src">live</span></div><div class="ins" data-vts="ins" hidden></div><details class="vxd" data-vts="vxd-checks"><summary>All checks</summary><div class="checks" data-vts="rug-cells"></div></details><p class="note" data-vts="rug-note"></p><details class="rcbox" data-vts="rc" hidden><summary>RugCheck</summary><ul class="flags"></ul></details><div class="buttons" data-vts="rug-row" hidden><button data-vts="rug-check">Check this coin</button></div></div>
  <div class="kpis" data-vts="kpis"></div>
  <div class="late-chips" data-vts="late-chips"></div>
  <ul class="flags" data-vts="risks"></ul>
  <details class="vxd" data-vts="vxd-flow"><summary>Flow table</summary><div class="sect"><span class="lbl">Flow</span><span class="lbl" data-vts="flow-src">GMGN live</span></div>
  <div class="flow" data-vts="metrics"></div></details>
  <button class="strip" data-vts="market-strip" title="Open the Market tab"></button>
  <div class="buttons two"><button data-vts="refresh"><svg class="i" aria-hidden="true"><use href="#vts-i-refresh"/></svg>Refresh</button><button data-vts="copy"><svg class="i" aria-hidden="true"><use href="#vts-i-copy"/></svg>Copy CA</button></div>
  <p class="feed" data-vts="feed"></p>
  <details><summary>Why this reading</summary><ul data-vts="reasons"></ul><p class="note" data-vts="missing"></p><p class="note">The state, gauge and grade are context, not buy or sell orders and not win probabilities. The backtest in the Calls tab shows what has actually worked.</p></details>
  <details><summary>Recover initials <kbd>Alt+I</kbd></summary><p class="note">GMGN has <b>Sell inits</b> in its Instant Trade tools; place the sale there. Enter all amounts in one currency.</p>
    <div class="grid2"><label><span class="lbl">Total buy cost</span><input data-vts="cost" type="number" min="0" step="any"></label><label><span class="lbl">Proceeds received</span><input data-vts="proceeds" type="number" min="0" step="any" value="0"></label><label><span class="lbl">Remaining bag value</span><input data-vts="bag" type="number" min="0" step="any"></label><label><span class="lbl">Fee / slippage %</span><input data-vts="fee" type="number" min="0" max="99" step="any" value="0"></label><label><span class="lbl">Fixed sale cost</span><input data-vts="fixed" type="number" min="0" step="any" value="0"></label></div>
    <div class="buttons"><button data-vts="initials">Calculate</button></div><p class="result" data-vts="initials-result"></p><p class="note">Nothing is submitted by this script.</p></details>
</div></section>
<section data-pane="scanner" hidden><div data-vts="mon"></div></section>
<section data-pane="market" hidden>
  <div class="mhead"><span class="lbl">pump.fun · market-wide</span><span class="pill" data-vts="market-status"></span></div>
  <div class="mtop" data-vts="market-top"></div>
  <div class="mkt" data-vts="market"></div>
  <p class="note" data-vts="market-note"></p>
</section>
<section data-pane="calls" hidden>
  <p class="recv" data-vts="discord" hidden><span data-vts="receiver"></span></p>
  <div data-vts="test-row" hidden><div class="buttons two"><button class="primary" data-vts="test-calls">Test my calls</button></div><p class="note" data-vts="test-note"></p></div>
  <div class="sect"><span class="lbl">Late checks</span><span class="lbl">+10 / +30 min</span></div>
  <div data-vts="late"></div>
  <div class="legend"><span><b class="gp buy">ABOVE</b> at or above the call price</span><span><b class="gp wait">BELOW</b> down 0–30%</span><span><b class="gp fade">DOWN</b> down 30%+</span><span><b class="gp dead">NO TRADES</b> none for 5 min</span></div>
  <p class="note">What the price did, not a signal. The backtest report shows what buying at each check did on your past calls.</p>
  <div class="sect"><span class="lbl">Speed</span><span class="lbl">alert → each stage · last 20 calls</span></div>
  <div class="speed" data-vts="speed"></div>
  <div class="sect"><span class="lbl">Saved calls</span></div>
  <select data-vts="call-list"></select>
  <div class="buttons two"><button data-vts="open">Open the coin</button><button data-vts="export">Export data</button></div>
  <label class="field"><span class="lbl">Add a call · paste an alert or contract</span><span class="inline"><input data-vts="paste" placeholder="Contract or alert text"><button data-vts="import">Add</button></span></label>
  <div class="sect"><span class="lbl">Backtest</span><span class="lbl">GeckoTerminal 1m</span></div>
  <p class="note" data-vts="bt-help"></p>
  <div class="buttons" data-vts="history-row" hidden><button data-vts="bt-history">Load channel history</button></div>
  <div class="grid2 field"><label><span class="lbl">Early exit</span><select data-vts="bt-exit"><option value="0">Target / stop only</option><option value="5">Sell at 5 min if not up</option></select></label><label><span class="lbl">Fills</span><select data-vts="bt-fill"><option value="touch">At target / stop</option><option value="cautious">Cautious</option></select></label></div>
  <label class="field"><span class="lbl">Buy at</span><select data-vts="bt-delay"><option value="0">The alert</option><option value="1">1 min after the alert</option><option value="10">10 min after the alert</option><option value="30">30 min after the alert</option></select></label>
  <div class="grid3 field"><label><span class="lbl">Target</span><span class="pct"><input data-vts="bt-tp" type="number" min="1" step="any"></span></label><label><span class="lbl">Stop loss</span><span class="pct"><input data-vts="bt-sl" type="number" min="1" max="99" step="any"></span></label><label><span class="lbl">Costs</span><span class="pct"><input data-vts="bt-cost" type="number" min="0" step="any"></span></label></div>
  <div class="buttons two"><button class="primary" data-vts="bt-run">Score calls</button><button data-vts="bt-report">Open report</button></div>
  <div class="buttons"><button data-vts="hb-run">Add trades to past calls: bots + speed (Helius)</button></div>
  <div class="buttons"><button data-vts="rc-run">Add rug checks to past calls (Helius)</button></div>
  <div class="btp" data-vts="bt-progress"></div>
  <p class="bt-status" data-vts="bt-status"></p>
</section>
<section data-pane="settings" hidden>
  <div class="set">
    <label class="check"><span><b>Market feed</b><small>PumpPortal public socket: pump.fun launches and graduations (its trade stream now needs a paid key)</small></span><input type="checkbox" data-vts="market-on"></label>
    <label class="check"><span><b>GMGN token data</b><small>Holders, bundlers, snipers, rat/bait tags, dev team, smart money: read from GMGN for the coin on screen</small></span><input type="checkbox" data-vts="gm-on"></label>
    <label class="check"><span><b>Exit cost quotes (Jupiter)</b><small>Every 15s: buy at your size, sell it back; detects thin liquidity and no-sell-route honeypots</small></span><input type="checkbox" data-vts="jup-on"></label>
    <label class="check"><span><b>RugCheck findings</b><small>Shown under the checks, never mixed into the score</small></span><input type="checkbox" data-vts="rc-on"></label>
    <label class="check"><span><b>GeckoTerminal fallback trades</b><small>Used when GMGN’s live feed is quiet</small></span><input type="checkbox" data-vts="trades"></label>
    <label class="check"><span><b>Voice alert on Discord</b><small>Speaks the token name when a call arrives</small></span><input type="checkbox" data-vts="sound"></label>
    <label class="check"><span><b>Alert when a call is still above its call price</b><small>Notification at +10 / +30 min. Not a buy signal; off by default</small></span><input type="checkbox" data-vts="late-alerts"></label>
    <label class="check"><span><b>Verdict bar and 5.4 rules</b><small>Red: one team holds half of the coin, a trap, or selling costs almost half. Yellow: high crash odds, hardly any trading, too little data, mostly strangers buying or a costly exit. Blue: none of these, which is not a buy signal. Built on tests with 8,553 pump.fun coins. Off = plain 4.3 baseline grade</small></span><input type="checkbox" data-vts="vx-on"></label>
    <label class="check"><span><b>Impulse shield</b><small>A banner while the verdict is red</small></span><input type="checkbox" data-vts="shield-on"></label>
    <label class="check"><span><b>Voice briefing</b><small>Speaks the verdict once per coin when the checks are in</small></span><input type="checkbox" data-vts="briefing-on"></label>
    <label class="check"><span><b>Link guard</b><small>Asks before a coin’s own website opens (wallet drainers)</small></span><input type="checkbox" data-vts="guard-on"></label>
    <label class="check"><span><b>Monitor scoreboard</b><small>Records what flagged coins did 10 and 30 min later (DEX Screener lookups)</small></span><input type="checkbox" data-vts="score-on"></label>
    <label class="check"><span><b>Switch tabs with the page</b><small>Scan on GMGN list pages, Live on a coin page</small></span><input type="checkbox" data-vts="autotab-on"></label>
    <label class="check"><span><b>Quick-trade hotkeys (experimental)</b><small class="warnc">Alt+1/2/3 press GMGN’s buy buttons, Alt+Q/W/E its sell buttons. The buttons are found by their text and a wrong match is a real trade. Off by default</small></span><input type="checkbox" data-vts="hotkeys-on"></label>
  </div>
  <div class="sect"><span class="lbl">Tools, monitor, paper</span></div>
  <div class="set">
    <label class="check"><span><b>Coin tools</b><small>Under the verdict bar: bot rules, mint check, can-I-sell, slippage + priority fee, organic volume, exit coach, daily limits</small></span><input type="checkbox" data-vts="tools-on"></label>
    <label class="check"><span><b>Exit coach on Telegram</b><small>“Sell half / sell all” from your exit rules, also on Telegram</small></span><input type="checkbox" data-vts="coach-tg"></label>
    <label class="check"><span><b>Keep scanning when the tab is hidden</b><small>The monitor keeps reading GMGN / Photon lists in a background tab, for its scoreboard and the paper trades</small></span><input type="checkbox" data-vts="bg-on"></label>
    <label class="check"><span><b>Winner wallets</b><small>Learns early buyers of coins that doubled, then looks for them on new coins. In a test this did not find better coins. Uses Helius credits (capped per hour below): switch it off to save them</small></span><input type="checkbox" data-vts="win-on"></label>
    <label class="check"><span><b>Browser paper trader</b><small>Paper trades the coins on the Scan list that move and are not led by sellers, with the bot’s exits, while a GMGN or Photon tab is open. It makes no noise. No real money</small></span><input type="checkbox" data-vts="paper-on"></label>
  </div>
  <div class="grid2 field"><label><span class="lbl">Paper trader: min score</span><input data-vts="paper-score" type="number" min="1" max="10" step="1"></label><label><span class="lbl">Helius calls/hour</span><input data-vts="win-cap" type="number" min="0" step="10"></label></div>
  <div class="grid2 field"><label><span class="lbl">Your bankroll (SOL)</span><input data-vts="disc-bank" type="number" min="0" step="any"></label><label><span class="lbl">Daily loss limit %</span><input data-vts="disc-loss" type="number" min="1" max="100" step="any"></label></div>
  <div class="grid2 field"><label><span class="lbl">Max trades per day</span><input data-vts="disc-max" type="number" min="1" step="1"></label><label><span class="lbl">Exit style</span><select data-vts="exit-style"><option value="runner">Runner: −25% stop, half at +40%, 25% trail, 4 h</option><option value="steady">Steady: −20% stop, 70% at +30%, 15% trail, 2 h</option></select></label></div>
  <label class="field"><span class="lbl">Open coins on</span><select data-vts="open-on"><option value="pump">pump.fun (GMGN for Bonk and Stonk.fun coins)</option><option value="gmgn">GMGN</option></select></label>
  <p class="note">New calls open on this site, in the coin tab you already have there (the first call opens one). Alerts, Telegram links and Photon clicks use it too. The panel shows the same GMGN and chain data on both sites. pump.fun only has pages for its own coins, so Bonk and Stonk.fun calls open on GMGN in a new tab.</p>
  <label class="field"><span class="lbl">Photon card click</span><select data-vts="photon-click"><option value="gmgn">Open the coin (new tab, on the site above)</option><option value="ca">Copy the contract address</option></select></label>
  <label class="field"><span class="lbl">Your trade size (SOL) · for the exit-cost quote</span><input data-vts="trade-sol" type="number" min="0.001" step="any"></label>
  <div class="grid2 field"><label><span class="lbl">Platform fee per side</span><span class="pct"><input data-vts="fee-pct" type="number" min="0" step="any"></span></label><label><span class="lbl">Priority fee + tip (SOL)</span><input data-vts="fee-sol" type="number" min="0" step="any"></label></div>
  <p class="note">For the all-in round trip. The Jupiter quote covers pool fees and price impact only. GMGN takes about 1% per side; the priority fee and tip are in your GMGN trade preset and are charged per trade, so on a small buy they can cost more than everything else.</p>
  <div class="sect"><span class="lbl">Your trades · optional</span></div>
  <label class="field"><span class="lbl">Your wallet address (public)</span><span class="inline"><input data-vts="my-wallet" placeholder="the wallet you trade from on GMGN" spellcheck="false" autocomplete="off" data-1p-ignore data-lpignore="true" data-bwignore><button data-vts="my-save">Save</button></span></label>
  <div class="set"><label class="check"><span><b>5-minute reminder</b><small>Notify once if your position is not above your entry 5 min after you bought</small></span><input type="checkbox" data-vts="pos-rule"></label></div>
  <p class="note" data-vts="my-status">Shows your own fills on the coin on screen (entry, profit, time held) and adds your real results to the backtest report. Read from GMGN’s public trade feed while the coin is open here; the address stays in this browser.</p>
  <div class="sect"><span class="lbl">Helius · optional</span></div>
  <label class="field"><span class="lbl">Helius API key (or a full RPC URL)</span><span class="inline"><input data-vts="rpc-key" type="password" placeholder="free key from helius.dev" autocomplete="new-password" spellcheck="false" data-1p-ignore data-lpignore="true" data-bwignore><button data-vts="rpc-save">Save</button></span></label>
  <div class="buttons two"><button data-vts="rpc-test">Test key</button><button data-vts="rpc-remove">Remove key</button></div>
  <div class="buttons"><button data-vts="rpc-sample" hidden>Copy sample transaction</button></div>
  <p class="note" data-vts="rpc-status">Powers live chain rug checks (dev wallet, mint/freeze traps, top 10, launch block, dev funder, organic cluster volume) and lets the backtest add volume bots and rug checks to past calls. The key stays in this browser.</p>
  <div class="sect"><span class="lbl">Telegram · optional</span></div>
  <div class="set">
    <label class="check"><span><b>Ping my phone on new calls</b><small>One message per call; it updates with the live score and rug checks when they finish</small></span><input type="checkbox" data-vts="tg-on"></label>
    <label class="check"><span><b>Ping when the team sells</b><small>For a call open in your coin tab, only while the dev side holds half of the coin or more. Smaller dev and insider sales changed nothing in the test</small></span><input type="checkbox" data-vts="tg-dev"></label>
  </div>
  <label class="field"><span class="lbl">Bot token (from @BotFather)</span><span class="inline"><input data-vts="tg-token" type="password" placeholder="123456:ABC…" autocomplete="new-password" spellcheck="false" data-1p-ignore data-lpignore="true" data-bwignore><button data-vts="tg-save">Save</button></span></label>
  <div class="buttons two"><button data-vts="tg-find">Find my chat ID</button><button data-vts="tg-test">Send test</button></div>
  <div class="buttons"><button data-vts="tg-remove">Remove Telegram</button></div>
  <p class="note" data-vts="tg-status">1) In Telegram, message @BotFather, send /newbot and paste the token it gives you here. 2) Send your new bot any message. 3) Press Find my chat ID, then Send test. The token stays in this browser.</p>
  <div class="sect"><span class="lbl">Data check & Discord channel</span></div>
  <p class="note" data-vts="census">GMGN feed: not seen yet in this tab.</p>
  <div class="buttons"><button data-vts="census-copy">Copy GMGN data report</button></div>
  <div class="buttons two" data-vts="author-row"><button data-vts="author-reset">Re-learn VolTrak sender</button><button data-vts="chan-use">Use current Discord channel</button></div>
  <p class="note" data-vts="author-note"></p>
  <div class="sect"><span class="lbl">Keys</span></div>
  <label class="field"><span class="lbl">Corner for the ⚡ button when the panel is hidden</span><select data-vts="launch-corner"><option value="br">Bottom right</option><option value="bl">Bottom left</option><option value="tr">Top right</option><option value="tl">Top left</option></select></label>
  <p class="note"><kbd>Alt+V</kbd> or the ✕ in the header hides the panel to that corner; the small ⚡ button brings it back · <kbd>Alt+I</kbd> opens Recover initials · drag the header to move it. No private keys or trading endpoints.</p>
  <p class="note" data-vts="about"></p>
</section>
</div>
<footer class="foot"><span class="dot" data-vts="dot"></span><span class="st" data-vts="status"></span><span class="fg" data-vts="foot-gmgn"><label class="sw" title="Open new calls in this tab automatically"><input type="checkbox" data-vts="autoload" checked><span>Auto-open</span></label><button class="primary" data-vts="claim" title="Make this tab the one that receives calls. New calls then open on this site.">Use this tab for calls</button></span></footer>`;
function start() {
  'use strict';
  if (window.top !== window.self) return;
  const VERSION=VTS_VERSION;
  const oldRoot = document.getElementById('vts-root');
  let replacedOld = null;
  if (oldRoot) {
    const oldVer = oldRoot.dataset?.vtsVer || '';
    if (oldVer === VERSION) return;
    replacedOld = oldVer || '4.9/5.0/5.1';
    oldRoot.remove();
    document.getElementById('vts-shield')?.remove();document.getElementById('vts-launch')?.remove();
    console.warn('[VolTrak Steroids] Replaced older active script (' + replacedOld + ') with ' + VERSION + '. Disable the older VolTrak Steroids script in Tampermonkey.');
    try { GM_notification({title: 'VolTrak: 2 copies enabled in Tampermonkey', text: VERSION + ' took over, but an older VolTrak Steroids (' + replacedOld + ') is still ON. Open Tampermonkey and turn off or delete the old copy.', timeout: 15000}); } catch (_) {}
  }
  if (document.getElementById('voltrak-ui')) {
    console.warn('[VolTrak Steroids] Old VolTrak script is still running. Disable v2 and reload before using v5.');
    GM_notification({title:'VolTrak: two versions enabled',text:'Disable the old VolTrak Call Alert script, then reload. Steroids has stopped.',timeout:15000});
    return;
  }
  // Two coin sites: gmgn.ai and pump.fun. COIN = this tab is a coin tab on either one. GMGN = this tab is on gmgn.ai
  // itself, for the things that only exist there (its live socket, its page text, its list pages and buttons).
  const HOST=location.hostname, DISCORD=HOST==='discord.com', GMGN=HOST==='gmgn.ai', PUMP=/^(www\.)?pump\.fun$/.test(HOST), COIN=GMGN||PUMP;
  const SITE=GMGN?'gmgn':PUMP?'pump':'discord', SITE_NAME={gmgn:'GMGN',pump:'pump.fun'};
  if (!DISCORD && !COIN) return;
  const DEFAULT_CHANNEL='1531866550968254514', AUTHOR='voltrak', AUTHOR_ID='', PREFIX='vts3.';
  const DEX='https://api.dexscreener.com/tokens/v1/solana/', GT='https://api.geckoterminal.com/api/v2/networks/solana/';
  const CURRENT_MS=3000, TRACK_MS=10000, FLOW_MS=6000, RECEIVER_TTL=90000, LEAVE_GRACE=20000, TP_MS=4000, KEEP_MS=360000;
  const get=(k,d)=>GM_getValue(PREFIX+k,d), set=(k,v)=>GM_setValue(PREFIX+k,v);
  // Settings → "Open coins on": the site new calls open on. pump.fun by default; GMGN for the coins pump.fun has no page for.
  const wantSite=()=>get('openOn','pump')==='gmgn'?'gmgn':'pump', coinLink=mint=>VTCore.coinURL(mint,wantSite());
  const activeChannel=()=>get('channelId',DEFAULT_CHANNEL)||DEFAULT_CHANNEL;
  const hasLocks=!!navigator.locks;
  const locked=(name,fn)=>hasLocks ? navigator.locks.request(PREFIX+name,fn) : Promise.resolve().then(fn);
  const newId=()=>crypto.randomUUID();
  let TAB=(()=>{try{return sessionStorage.getItem(PREFIX+'tab')||newId();}catch(_){return newId();}})();
  const saveTab=()=>{try{sessionStorage.setItem(PREFIX+'tab',TAB);}catch(_){}};saveTab();
  if(COIN&&'BroadcastChannel' in window){
    const bc=new BroadcastChannel(PREFIX+'tabs'), nonce=newId();
    bc.onmessage=e=>{const d=e.data||{};if(d.hello===TAB&&d.nonce!==nonce)bc.postMessage({taken:TAB,to:d.nonce});else if(d.taken===TAB&&d.to===nonce){TAB=newId();saveTab();}};
    bc.postMessage({hello:TAB,nonce});
  }
  let callsCache=null;
  const calls=()=>callsCache||(callsCache=[...get('calls',[]),...get('manual',[])]), receiver=()=>get('receiver',null);
  const receiverAlive=r=>!!r&&(r.leaving?Date.now()-r.leaving<LEAVE_GRACE:Date.now()-r.at<RECEIVER_TTL);
  // A receiver saved by an older version has no site: it can only be a GMGN tab.
  const receiverSite=r=>r?.site||'gmgn', wantAlive=()=>{const r=receiver();return receiverAlive(r)&&receiverSite(r)===wantSite();};
  let note=replacedOld?'⚠ 2 VolTrak scripts enabled in Tampermonkey — disable old ('+replacedOld+')':'', noteUntil=replacedOld?Date.now()+45000:0;
  const notice=t=>{note=t;noteUntil=Date.now()+8000;};
  let status='Starting', current=VTCore.mintFromURL(location.href), fetchError='', polling=false;
  let snapshot=null, lastMint=current, lastResponse=0, lastTracked=0, dexPause=0, isReceiver=false, onCall=false;
  // A tab in the background works only while it has a job. Either it receives the calls, or it shows a call's coin
  // that the receiving site has no page for (a Bonk or Stonk.fun coin while calls open on pump.fun): no tab receives
  // for that site, so for the first 3 minutes of the call this tab keeps the call's records itself (bot stats at
  // 60 s and 120 s, the saved verdict, the Telegram update), in front or not. onCall is set once a second in tick().
  const idle=()=>document.hidden&&!isReceiver&&!onCall;
  // Who is buying (5.4): one reading per coin, once the page has its trade history (GMGN's list). The wallets it learns stay
  // in this browser: 8 letters of each address, no amounts, no names. A coin opened again keeps its first reading.
  let crowdS={mint:null,read:null};
  function crowdNow(now){
    if(!current)return null;
    if(crowdS.mint!==current)crowdS={mint:current,read:VTCore.crowdStored(get('crowd',null),current)};
    if(crowdS.read||!live||live.mint!==current||!live.first||idle())return crowdS.read;
    // History first: GMGN's list (both sites), else pump.fun's own rounds of up to 200 trades, else 5.5 minutes of listening.
    // A pump.fun tab asks for no trades in the background: once you look at it, the new ones have to be in first.
    if(live.fill?.busy||PUMP&&now-live.at>15000||!(live.fill?.pages||PUMP||live.first<=now-VTCore.CROWD.windowMs))return null;
    const buyers=VTCore.crowdBuyers(live.trades,now);if(buyers.length<VTCore.CROWD.buyers)return null;
    const r=VTCore.crowdLook(get('crowd',null),current,buyers,now);if(r.learned)set('crowd',r.mem);
    crowdS.read=r.read;return r.read;
  }
  let flow=null, flowError='', flowing=false, lastFlow=0, flowPause=0, gtPools={};
  let live=null;
  let myWallet=String(get('myWallet','')||'').trim();
  const resetLive=mint=>{live={mint,since:Date.now(),first:0,at:0,stat:null,trades:[],keys:new Set(),log:[],logKeys:new Set(),prunedAt:Date.now(),prof:new Map(),profVer:0,fill:null,gapAt:0,mine:mint&&myWallet?get('mine.'+mint,[]):[],posNoted:null};};resetLive(current);
  function mineAdd(t,mint){
    if(!myWallet||t.wallet!==myWallet||live.mint!==mint)return;
    const id=t.hash?t.hash+'|'+t.side:t.at+'|'+t.side+'|'+t.usd;
    if(live.mine.some(x=>x.id===id))return;
    live.mine.push({id,at:t.at,side:t.side,usd:t.usd,amount:t.amount,price:t.price});live.mine=live.mine.slice(-200);
    set('mine.'+mint,live.mine);
    const ids=get('mineIds',[]);if(!ids.includes(mint)){ids.unshift(mint);for(const old of ids.splice(500))GM_deleteValue(PREFIX+'mine.'+old);set('mineIds',ids);}
  }
  // Who bought or sold in the last 10 min. live.trades keeps 6, and whose trade it was is often known only later: when GMGN's
  // holder list or the chain check comes in. The same trade from two sources counts once.
  function logTrade(t){
    const tok=VTCore.tradeTokens(t);if(!t.wallet||!(tok>0)||t.side!=='buy'&&t.side!=='sell')return;
    const k=[t.hash?t.hash+'|'+t.side+'|'+t.wallet:null,Math.floor(t.at/1000)+'|'+t.side+'|'+t.wallet+'|'+Math.round(tok)].filter(Boolean);
    if(k.some(x=>live.logKeys.has(x)))return;
    for(const x of k)live.logKeys.add(x);
    live.log.push({at:t.at,w:t.wallet,side:t.side,tok,k});
  }
  function pruneLive(now){
    if(now-live.prunedAt<=10000)return;
    live.prunedAt=now;live.trades=live.trades.filter(t=>now-t.at<=KEEP_MS).slice(-3000);live.keys=new Set(live.trades.map(tradeKey).filter(Boolean));
    live.log=live.log.filter(x=>now-x.at<=RUG_SALE_MS);live.logKeys=new Set(live.log.flatMap(x=>x.k));
  }
  const putProf=p=>{if(!p)return;const o=live.prof.get(p.wallet);if(o&&o.at>p.at&&(o.tt??0)>=(p.tt??0))return;live.prof.set(p.wallet,p);live.profVer++;};
  const packBots=(r,complete)=>({n:r.n,usd:Math.round(r.usd),share:r.botShare==null?null:+r.botShare.toFixed(1),tradeShare:r.botTradeShare==null?null:+r.botTradeShare.toFixed(1),
    wallets:r.wallets,bots:r.botWallets,buyers:r.buyers,buyersNet:Math.round(r.buyersNet),arb:r.arb,suspect:r.suspectShare==null?null:+r.suspectShare.toFixed(1),
    org:r.orgShare==null?null:+r.orgShare.toFixed(1),orgN:r.orgN,rules:[r.byRule.txWash,r.byRule.fastTrip,r.byRule.churn,r.byRule.bump],
    tagRules:[r.byRule.washTag,r.byRule.mev,r.byRule.heavy,r.byRule.lifeChurn,r.byRule.mirror],possible:r.possibleShare==null?null:+r.possibleShare.toFixed(1),app:r.appShare==null?null:+r.appShare.toFixed(1),dust:r.dustShare==null?null:+r.dustShare.toFixed(1),labeled:r.profiled==null?null:Math.round(r.profiled),complete});
  function recordBots(leaving=false){
    if(!COIN||!(isReceiver||onCall)||!live?.mint)return;
    const now=Date.now();
    for(const c of calls()){
      if(c.historical||c.manual||c.mint!==live.mint||now<c.messageAt||now-c.messageAt>15*60000)continue;
      const key='feat.'+c.id, f=get(key,null)||{t:c.messageAt};let changed=false;
      for(const sec of [60,120]){
        const end=c.messageAt+sec*1000;if(f['vb'+sec]||(now<end&&!leaving))continue;
        if(!live.first){if(leaving||now-end>30000){f['vb'+sec]={missed:true,complete:false};changed=true;}continue;}
        if(live.first>end){f['vb'+sec]={missed:true,complete:false};changed=true;continue;}
        const r=VTCore.botFlow(live.trades,c.messageAt,Math.min(end,now),VTCore.VB,live.prof);
        f['vb'+sec]=packBots(r,live.first<=c.messageAt+15000&&now>=end);changed=true;
      }
      if(!changed)continue;
      set(key,f);
      const ids=get('featIds',[]);if(!ids.includes(c.id)){ids.unshift(c.id);for(const old of ids.splice(1000))GM_deleteValue(PREFIX+'feat.'+old);set('featIds',ids);}
    }
  }
  const switchLive=mint=>{try{recordBots(true);}catch(_){}resetLive(mint);};
  async function backfillTrades(mint){
    if(!COIN||!mint||live.mint!==mint||live.fill||!get('gmOn',true)||Date.now()<gmS.pauseTill)return;
    live.fill={busy:true,pages:0,from:null};
    const goal=Date.now()-300000;let cursor=null,oldest=null,ok=false;
    try{
      for(let page=0;page<12;page++){
        const r=await gmGet('/vas/api/mul-region/token_trades_v2/sol/'+mint+'?limit=50'+(cursor?'&cursor='+encodeURIComponent(cursor):''));
        if(live.mint!==mint)return;
        if(r.limited){gmS.pauseTill=Date.now()+60000;break;}
        const list=r.data?.data?.history;if(!Array.isArray(list))break;
        live.fill.pages++;
        for(const x of list){
          putProf(VTCore.gmgnMaker(x));
          const t=VTCore.gmgnApiTrade(x);if(!t||t.mint&&t.mint!==mint)continue;
          oldest=Math.min(oldest??t.at,t.at);
          const key=tradeKey(t);if(key&&live.keys.has(key))continue;
          if(key)live.keys.add(key);live.trades.push(t);logTrade(t);mineAdd(t,mint);
        }
        cursor=r.data?.data?.next||null;
        if(!list.length||!cursor||oldest!=null&&oldest<=goal){ok=true;break;}
        await new Promise(res=>setTimeout(res,150));
      }
      if(oldest!=null){live.fill.from=oldest;live.fill.complete=ok;live.first=Math.min(live.first||Infinity,ok?Math.min(oldest,goal):oldest);live.at=live.at||Date.now();}
    }catch(_){}
    finally{if(live.mint===mint){live.fill.busy=false;soon();}}
    // What the team sold is judged on 10 min: read on, slowly and for the log only, up to the same 12 pages in all.
    const far=Date.now()-RUG_SALE_MS;
    try{
      for(let page=live.fill.pages;ok&&cursor&&oldest>far&&page<12;page++){
        await new Promise(res=>setTimeout(res,1000));
        if(live.mint!==mint||Date.now()<gmS.pauseTill)return;
        const r=await gmGet('/vas/api/mul-region/token_trades_v2/sol/'+mint+'?limit=50&cursor='+encodeURIComponent(cursor));
        if(live.mint!==mint)return;
        if(r.limited){gmS.pauseTill=Date.now()+60000;return;}
        const list=r.data?.data?.history;if(!Array.isArray(list)||!list.length)return;
        for(const x of list){
          putProf(VTCore.gmgnMaker(x));
          const t=VTCore.gmgnApiTrade(x);if(!t||t.mint&&t.mint!==mint)continue;
          oldest=Math.min(oldest,t.at);if(t.at>far)logTrade(t);
        }
        cursor=r.data?.data?.next||null;soon();
      }
    }catch(_){}
  }
  const tradeKey=VTCore.tradeKey;
  const liveFresh=()=>!!live&&live.mint===current&&Date.now()-live.at<20000;
  const knownSupply=()=>current?((gmS.mint===current&&gmS.G?.supply)||rugLive.get(current)?.ver?.supply||rugLive.get(current)?.S?.supply||null):null;
  const liveNow=bots=>{
    if(!live||live.mint!==current)return null;
    const lv=VTCore.liveView(live.trades,live.stat,live.at,Date.now(),live.first||Infinity,bots,knownSupply());
    if(lv&&gmS.mint===current&&gmS.G){lv.m1PriceAgo=lv.m1PriceAgo??gmS.G.price1m??null;lv.m5PriceAgo=lv.m5PriceAgo??gmS.G.price5m??null;}
    return lv;
  };
  let renderQueued=false;
  const soon=()=>{if(renderQueued||document.hidden)return;renderQueued=true;setTimeout(()=>{renderQueued=false;render();},400);};
  try{if(typeof GM_listValues==='function'&&!get('cleaned',false)){for(const k of GM_listValues())if(k.startsWith(PREFIX+'mint-alert.'))GM_deleteValue(k);set('cleaned',true);}}catch(_){}
  const root=document.createElement('section'); root.id='vts-root'; root.dataset.vtsVer=VERSION;
  const launch=vtsLauncher(()=>setTucked(false));
  // Two fallbacks for strict pages: a Trusted Types policy when plain HTML is refused, and Tampermonkey's own style
  // injection when the page's rules drop an inline <style>. Either way the panel still appears.
  const PAGE_CSS=PANEL_CSS+MON_CSS('#vts-root'), PANEL_SRC='<style>'+PAGE_CSS+'</style>'+PANEL_HTML;
  try{root.innerHTML=PANEL_SRC;}
  catch(_){
    try{const page=typeof unsafeWindow!=='undefined'?unsafeWindow:window, tt=window.trustedTypes||page.trustedTypes;root.innerHTML=tt.createPolicy('vts-panel',{createHTML:x=>x}).createHTML(PANEL_SRC);}
    catch(e){console.warn('[VolTrak Steroids] This page refused the panel ('+String(e?.message||e).slice(0,120)+').');return;}
  }
  document.body.appendChild(root);
  const addCSS=(css,el)=>{if(el&&el.sheet)return;try{if(typeof GM_addStyle==='function')GM_addStyle(css);}catch(_){}};
  addCSS(PAGE_CSS,root.querySelector('style'));
  // A page that rebuilds its <body> after loading (pump.fun and GMGN are both single-page apps) can drop the panel: put it back.
  // Every <style> of the panel sits inside it, so the styles come back with it.
  setInterval(()=>{if(!root.isConnected&&document.body&&!document.getElementById('vts-root'))document.body.appendChild(root);if(root.hidden&&root.isConnected)launch.attach();},1500);
  const TEXT=Object.getOwnPropertyDescriptor(Node.prototype,'textContent'), REPLACE=Element.prototype.replaceChildren, els=new Map();
  function lean(e){
    Object.defineProperty(e,'textContent',{configurable:true,get(){return TEXT.get.call(this);},set(v){v=v==null?'':String(v);if(this.firstElementChild||TEXT.get.call(this)!==v){this.__sig=null;TEXT.set.call(this,v);}}});
    e.replaceChildren=function(...nodes){
      let sig='';for(const n of nodes)sig+=typeof n==='string'?'\u0001'+n:n.nodeType===1?'\u0002'+n.outerHTML:'\u0001'+n.textContent;
      if(this.__sig===sig&&this.childNodes.length===nodes.length)return;
      this.__sig=sig;REPLACE.apply(this,nodes);
    };
    return e;
  }
  const $=key=>{let e=els.get(key);if(!e||!e.isConnected){e=root.querySelector('[data-vts="'+key+'"]');if(e)els.set(key,lean(e));}return e;};
  $('discord').hidden=!DISCORD; $('gmgn').hidden=!COIN; $('claim').hidden=!COIN; $('history-row').hidden=$('test-row').hidden=!DISCORD; $('census-copy').parentElement.hidden=!GMGN;
  root.dataset.site=SITE;
  const tabKey='tab.'+(PUMP?'pump':COIN?'gmgn':'discord');
  root.querySelector('[data-tab="live"]').hidden=!COIN;
  function showTab(name){
    if((name==='live'||name==='scanner')&&!COIN||name==='scanner'&&!VTMon||!root.querySelector('[data-pane="'+name+'"]'))name=COIN?'live':'calls';
    root.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('on',b.dataset.tab===name));
    root.querySelectorAll('[data-pane]').forEach(p=>p.hidden=p.dataset.pane!==name);set(tabKey,name);root.dataset.tab=name;
  }
  root.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{showTab(b.dataset.tab);render();});
  showTab(get(tabKey,COIN?'live':'calls'));
  $('market-strip').onclick=()=>showTab('market');
  $('autoload').checked=get('autoload',true); $('sound').checked=get('sound',true); $('trades').checked=get('trades',true);
  $('autoload').onchange=()=>set('autoload',$('autoload').checked);
  if(!COIN)$('autoload').parentElement.title='Open new calls by themselves: in the coin tab that receives calls, or in a new tab when none is open';
  GM_addValueChangeListener(PREFIX+'autoload',(k,o,v,remote)=>{if(remote)$('autoload').checked=get('autoload',true);render();});
  $('sound').onchange=()=>set('sound',$('sound').checked);
  $('late-alerts').checked=get('lateAlerts',false);$('late-alerts').onchange=()=>set('lateAlerts',$('late-alerts').checked);
  $('trades').onchange=()=>{set('trades',$('trades').checked);flow=null;flowError='';render();};
  $('jup-on').checked=get('jupOn',true);$('jup-on').onchange=()=>{set('jupOn',$('jup-on').checked);render();};
  $('rc-on').checked=get('rcOn',true);$('rc-on').onchange=()=>{set('rcOn',$('rc-on').checked);render();};
  $('trade-sol').value=get('tradeSol',0.1);$('trade-sol').onchange=()=>{const v=+$('trade-sol').value;if(v>0){set('tradeSol',v);jupS.tried=0;}else $('trade-sol').value=get('tradeSol',0.1);};
  $('fee-pct').value=get('feePct',1);$('fee-pct').onchange=()=>{const v=+$('fee-pct').value;if(v>=0)set('feePct',v);else $('fee-pct').value=get('feePct',1);render();};
  $('fee-sol').value=get('feeSol',0);$('fee-sol').onchange=()=>{const v=+$('fee-sol').value;if(v>=0)set('feeSol',v);else $('fee-sol').value=get('feeSol',0);render();};
  $('gm-on').checked=get('gmOn',true);$('gm-on').onchange=()=>{set('gmOn',$('gm-on').checked);render();};
  $('market-on').checked=get('marketOn',true);
  $('market-on').onchange=()=>{set('marketOn',$('market-on').checked);marketDisconnect();render();};
  $('author-row').hidden=!DISCORD;$('author-note').hidden=!DISCORD;
  const authorNote=()=>{
    const ch=activeChannel(), chTxt=' · channel '+ch+(ch===DEFAULT_CHANNEL?' (default)':' (custom)');
    const a=AUTHOR_ID||get('authorId','');
    if(!a&&get('authorMode','')==='name-only'){$('author-note').textContent='VolTrak sender: its messages carry no account ID, so it is matched by name only'+chTxt+'.';return;}
    $('author-note').textContent=(a?'VolTrak sender: account …'+a.slice(-6)+(AUTHOR_ID?' (set in the script)':' (learned from the channel)')+'. Alerts named VolTrak from any other account are flagged unverified':'VolTrak sender: not learned yet (needs 3 VolTrak alerts on screen)')+chTxt+'.';
  };authorNote();
  $('author-reset').onclick=()=>{set('authorId','');set('authorMode','');authorNote();notice('VolTrak sender will be re-learned from the channel');render();};
  $('chan-use').onclick=()=>{
    const ch=location.pathname.split('/')[3];
    if(!ch||!/^\d+$/.test(ch)){notice('Open a Discord channel first');render();return;}
    set('channelId',ch);set('authorId','');set('authorMode','');authorNote();notice('Watching Discord channel '+ch);render();
  };
  $('census-copy').onclick=()=>{GM_setClipboard(JSON.stringify({version:VERSION,site:location.hostname,...VTLive.census(),api:{fields:apiFields,pagePaths:apiPaths()}},null,1),'text');notice('GMGN data report copied: paste it to Claude');render();};
  $('rpc-key').value=get('rpcKey','')?'••••'+String(get('rpcKey','')).slice(-4):'';
  const maskKey=()=>{const k=String(get('rpcKey','')||'');$('rpc-key').value=k?'••••'+k.slice(-4):'';};
  $('rpc-key').onfocus=()=>{if(/^••••/.test($('rpc-key').value))$('rpc-key').value='';};
  $('rpc-key').onblur=()=>{if(!$('rpc-key').value.trim())maskKey();};
  $('rpc-save').onclick=()=>{const v=$('rpc-key').value.trim();if(!v||/^••••/.test(v)){maskKey();$('rpc-status').textContent='Type or paste a key first.';return;}set('rpcKey',v);maskKey();$('rpc-status').textContent='Key saved. Press Test key.';};
  $('rpc-remove').onclick=()=>{set('rpcKey','');maskKey();$('rpc-status').textContent='Key removed from this browser.';};
  $('rpc-test').onclick=()=>testKey();
  $('rpc-sample').onclick=()=>{if(rpcSample){GM_setClipboard(JSON.stringify(rpcSample,null,1).slice(0,40000),'text');$('rpc-status').textContent='Sample transaction copied: paste it to Claude.';}};
  $('hb-run').onclick=()=>runBackfill();
  $('rc-run').onclick=()=>runRugBackfill();
  $('rug-check').onclick=()=>{if(current)rugBuild(current,callFor(current),(rugLive.get(current)?.tries||0)+1);};
  $('tg-on').checked=get('tgOn',true);$('tg-on').onchange=()=>set('tgOn',$('tg-on').checked);
  $('tg-dev').checked=get('tgDev',true);$('tg-dev').onchange=()=>set('tgDev',$('tg-dev').checked);
  const maskTg=()=>{const k=String(get('tgToken','')||'');$('tg-token').value=k?'••••'+k.slice(-4):'';};maskTg();
  const tgStatus=t=>{$('tg-status').textContent=t;};
  $('tg-token').onfocus=()=>{if(/^••••/.test($('tg-token').value))$('tg-token').value='';};
  $('tg-token').onblur=()=>{if(!$('tg-token').value.trim())maskTg();};
  $('tg-save').onclick=async()=>{
    const v=$('tg-token').value.trim();if(!v||/^••••/.test(v)){maskTg();tgStatus('Paste the bot token first.');return;}
    set('tgToken',v);maskTg();tgStatus('Saved. Checking it…');
    const r=await tg('getMe');tgStatus(r.ok?'Saved: your bot is @'+r.result.username+'. Send it any message in Telegram, then press Find my chat ID.':'Saved, but Telegram said: '+r.error);
  };
  $('tg-find').onclick=async()=>{
    if(!get('tgToken','')){tgStatus('Save the bot token first.');return;}
    tgStatus('Looking for your message…');
    const r=await tg('getUpdates',{limit:50,timeout:0});if(!r.ok){tgStatus('Telegram said: '+r.error);return;}
    const msg=[...(r.result||[])].reverse().map(u=>u.message||u.edited_message||u.channel_post).find(m=>m?.chat?.id!=null);
    if(!msg){tgStatus('No messages yet: send your bot any message in Telegram, then press this again.');return;}
    set('tgChat',String(msg.chat.id));tgStatus('Found your chat'+(msg.chat.username?' (@'+msg.chat.username+')':msg.chat.first_name?' ('+msg.chat.first_name+')':'')+'. Press Send test.');
  };
  $('tg-test').onclick=async()=>{
    if(!tgReady()){tgStatus('Save the token and find your chat ID first.');return;}
    const r=await tgSend('VolTrak Steroids '+VERSION+' is connected. New calls ping here, and so does a sale by a team that controls a coin you have open.');tgStatus(r.ok?'Test sent: check Telegram.':'Telegram said: '+r.error);
  };
  $('tg-remove').onclick=()=>{set('tgToken','');set('tgChat','');maskTg();tgStatus('Telegram removed from this browser.');};
  if(tgReady())tgStatus('Connected: pings go to your Telegram bot.');
  $('my-wallet').value=myWallet;$('pos-rule').checked=get('posRule',true);$('pos-rule').onchange=()=>set('posRule',$('pos-rule').checked);
  $('my-save').onclick=()=>{const v=$('my-wallet').value.trim();if(v&&!VTCore.MINT.test(v)){$('my-status').textContent='That is not a Solana address.';return;}
    const owner=get('mineWallet','')||myWallet, swap=!!(v&&owner&&v!==owner);if(owner&&!v)set('mineWallet',owner);
    if(swap){for(const m of get('mineIds',[]))GM_deleteValue(PREFIX+'mine.'+m);if(live.mint)GM_deleteValue(PREFIX+'mine.'+live.mint);set('mineIds',[]);set('posNoted',{});live.posNoted=null;}
    if(v)set('mineWallet',v);
    myWallet=v;set('myWallet',v);live.mine=v&&live.mint?get('mine.'+live.mint,[]):[];
    $('my-status').textContent=v?'Saved. Your fills on the coin on screen show under the gauge from your next trade there.'+(swap?' Fills saved for the previous wallet were cleared.':''):'Removed.';render();};
  $('edge').onclick=()=>showTab('calls');
  $('mint-copy').onclick=()=>{if(current){GM_setClipboard(current,'text');notice('Contract copied');render();}};
  {const o=get('bt.opt',{tp:100,sl:-50,cost:5});$('bt-tp').value=o.tp;$('bt-sl').value=Math.abs(o.sl);$('bt-cost').value=o.cost;$('bt-delay').value=String(o.delay||0);$('bt-exit').value=String(o.exit||0);$('bt-fill').value=o.fill||'touch';}
  const setCollapsed=on=>{root.classList.toggle('vts-collapsed',on);set('collapsed',on);};
  setCollapsed(get('collapsed',false));
  $('collapse').onclick=()=>{setCollapsed(!root.classList.contains('vts-collapsed'));render();};
  // Hide to the corner: the panel goes away and a small ⚡ button stays in a corner to bring it back. Remembered per site,
  // so it can stay hidden on Discord and open on the coin page. Alt+V and the ✕ in the header do the same thing.
  const TONE_HEX={buy:'#2ee88f',sell:'#ff5468',caution:'#ffc43d',wait:'#93b4ff'};
  const showTucked=on=>{root.hidden=on;launch.show(on);}, setTucked=on=>{showTucked(on);set('tucked.'+SITE,on);render();};
  launch.corner(get('launchCorner','br'));showTucked(get('tucked.'+SITE,false));
  $('tuck').onclick=()=>setTucked(true);
  {const e=$('launch-corner');e.value=get('launchCorner','br');e.onchange=()=>{set('launchCorner',e.value);launch.corner(e.value);};}
  $('brand').dataset.ver=VERSION;$('brand').title=VTS_NAME+' '+VERSION;
  $('about').textContent=VTS_NAME+' '+VERSION+' · scoring rules '+VTCore.RULES_NAME+' · analysis only: it never trades.';
  let drag=null;
  root.querySelector('header').onpointerdown=e=>{if(e.target.closest('button'))return;const b=root.getBoundingClientRect();drag={x:e.clientX-b.left,y:e.clientY-b.top};e.currentTarget.setPointerCapture(e.pointerId);};
  root.querySelector('header').onpointermove=e=>{if(!drag)return;root.style.left=Math.max(0,Math.min(innerWidth-root.offsetWidth,e.clientX-drag.x))+'px';root.style.top=Math.max(0,Math.min(innerHeight-root.offsetHeight,e.clientY-drag.y))+'px';root.style.right='auto';root.style.bottom='auto';};
  root.querySelector('header').onpointerup=()=>{drag=null;};
  document.addEventListener('keydown',e=>{if(!e.altKey||e.ctrlKey||e.metaKey)return;if(e.code==='KeyV'){setTucked(!root.hidden);e.preventDefault();}if(COIN&&e.code==='KeyI'){setTucked(false);setCollapsed(false);showTab('live');$('initials').closest('details').open=true;e.preventDefault();}});
  function listText(el,rows){el.replaceChildren(...rows.map(t=>{const li=document.createElement('li');li.textContent=t;return li;}));}
  const fmt=n=>n==null?'—':new Intl.NumberFormat('en-US',{maximumFractionDigits:1,notation:'compact'}).format(n);
  const usd=n=>n==null?'—':'$'+(Math.abs(n)<1000?Math.round(n):fmt(n));
  const freshFlow=()=>flow&&flow.mint===current&&Date.now()-flow.at<=30000?flow:null;
  let listSignature='';
  const STATE_UI={'WATCH BUY SETUP':['buy','Buyers leading','Buyers'],'FADE / REVIEW EXIT':['sell','Sellers leading','Sellers'],'WAIT':['wait','No clear side','Even'],'CAUTION':['caution','Check data','Check'],'UNKNOWN':['unknown','No data','No data']};
  const sinceText=ms=>{if(!(ms>=0))return '—';const t=Math.floor(ms/1000),h=Math.floor(t/3600),m=Math.floor(t%3600/60),x=String(t%60).padStart(2,'0');return h>=48?'+'+Math.floor(h/24)+'d':h?'+'+h+':'+String(m).padStart(2,'0')+':'+x:'+'+m+':'+x;};
  const mmss=ms=>{const t=Math.max(0,Math.ceil(ms/1000));return Math.floor(t/60)+':'+String(t%60).padStart(2,'0');};
  const node=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;};
  const signed=(v,d=0)=>(v>=0?'+':'−')+Math.abs(v).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d});
  let sparkMint=null, shareHist=[], shareSrc='', mcHist=[], mcSrc='', lastTone='', lastShown=null;
  function drawSpark(el,pts,o){
    const svg=el.querySelector('svg'), cap=el.querySelector('.cap.l'), pk=el.querySelector('.cap.pk'), cl=el.querySelector('.cap.cl');
    if(cap)cap.textContent=o.cap||'';
    el.classList.remove('pos','neg','mix');
    if(pts.length<3){el.classList.add('none');if(pk)pk.textContent='';if(cl)cl.textContent='';return;}
    el.classList.remove('none');if(o.cls)el.classList.add(o.cls);
    const vs=pts.map(q=>q.v).concat(o.ref!=null?[o.ref]:[]), lo=o.lo??Math.min(...vs), hi=o.hi??Math.max(...vs), span=hi-lo||1, t0=pts[0].t, t1=Math.max(t0+1,pts[pts.length-1].t);
    const X=t=>100*(t-t0)/(t1-t0), Y=v=>22-20*(v-lo)/span, line=pts.map(q=>X(q.t).toFixed(1)+','+Y(q.v).toFixed(1)).join(' ');
    svg.querySelector('.ln').setAttribute('points',line);svg.querySelector('.ar').setAttribute('points',line+' 100,24 0,24');
    const ry=o.ref!=null?Y(o.ref):12, ref=svg.querySelector('.ref');ref.setAttribute('y1',ry.toFixed(1));ref.setAttribute('y2',ry.toFixed(1));
    const last=pts[pts.length-1];el.style.setProperty('--x',X(last.t).toFixed(1)+'%');el.style.setProperty('--y',(Y(last.v)/24*100).toFixed(1)+'%');
    if(cl){cl.textContent=o.ref!=null?'CALL':'';el.style.setProperty('--cy',(ry/24*100).toFixed(1)+'%');}
    if(pk){const top=pts.reduce((m,q)=>q.v>m.v?q:m,pts[0]);pk.textContent=o.peak?o.peak(top.v):'';el.style.setProperty('--px',Math.min(88,Math.max(12,X(top.t))).toFixed(1)+'%');}
  }
  function flash(){for(const e of [root.querySelector('.band'),root.querySelector('.m-state')]){if(!e)continue;e.classList.remove('flash');void e.offsetWidth;e.classList.add('flash');setTimeout(()=>e.classList.remove('flash'),1200);}}
  const LATE_UI={ABOVE:['buy','ABOVE'],BELOW:['wait','BELOW'],DOWN30:['fade','DOWN'],NOTRADES:['dead','NO TRADES'],NOPRICE:['dead','NO PRICE']};
  const lateCode=L=>L.rule===2?L.grade:('change' in L||'traded' in L)?VTCore.lateGrade(L.change??null,L.traded!==false):VTCore.LATE_LEGACY[L.grade]||L.grade;
  const lateView=L=>LATE_UI[lateCode(L)]||['dead',String(L.grade)], lateQuiet=L=>['NOTRADES','NOPRICE'].includes(lateCode(L));
  let lastGrade={mint:null,grade:null};
  function renderGrade(s,rv,v){
    const b=get('bt.summary',null), cell=$('grade');
    const bt=b?.n?' Your backtest ('+b.n+' calls, +'+b.tp+'%/'+b.sl+'%, '+b.cost+'% costs): '+Math.round(b.winRate)+'% won, average '+(b.ev>=0?'+':'')+b.ev.toFixed(1)+'% per trade; break-even '+b.be.toFixed(0)+'%.':'';
    const show=(cls,glyph,text,note,title)=>{cell.className='cell grade '+cls;$('grade-letter').textContent=glyph;$('grade-text').textContent=text;$('grade-note').textContent=note;cell.title=title+bt;};
    const blink=k=>{if(lastGrade.mint===current&&lastGrade.grade&&lastGrade.grade!==k){cell.classList.remove('flash');void cell.offsetWidth;cell.classList.add('flash');setTimeout(()=>cell.classList.remove('flash'),1200);}lastGrade={mint:current,grade:k};};
    if(!s||(s.rules?v.mode==='scan':!s.known)){lastGrade={mint:current,grade:null};const busy=rv?.busy||gmS.busy;show(busy?'few':'none',busy?'…':'—',busy?'Checking':'No grade',busy?'loading data':rv?.wait||'no data yet','The grade comes from the checks below.');return null;}
    if(s.rules){
      const [cls,glyph]=v.mode==='clear'?['g-clear','✓']:v.kind==='data'?['few','?']:v.mode==='wait'?['g-risky','!']:['g-avoid','✕'];
      const [head,tail]=v.title.split(' — ');show(cls+' wide',glyph,head,[tail,v.why[0]].filter(Boolean).join('. ').replace(/^./,ch=>ch.toUpperCase()),v.title+'\n'+v.why.join('\n')+'\n\n'+s.checks.filter(k=>k.cat!=='info'&&k.status!=='na').map(k=>k.label+': '+(k.key==='dev'?k.value:rv?.detail?.[k.key]??k.value)).join('\n')+'\n\n'+s.rules+' rules. The 4.3 baseline alone says '+s.baseGrade+'.');
      blink(v.mode+'|'+v.kind);
      return v.kind==='data'?null:v.short;
    }
    const [cls,glyph]={AVOID:['g-avoid','✕'],RISKY:['g-risky','!'],CLEAN:['g-clean','✓'],PARTIAL:['few','?']}[s.grade];
    const by=s.checks.find(k=>k.key===s.because), why=s.hard[0]||(by?by.label+' '+(rv?.detail?.[by.key]??by.value):'');
    const sg=v=>(v>0?'+':v<0?'−':'')+Math.abs(v);
    show(cls,glyph,s.grade==='PARTIAL'?'Partial':s.grade,(s.grade==='PARTIAL'?s.known+' checks so far':'risk '+sg(s.risk)+' · demand '+sg(s.demand)+' · entry '+sg(s.entry))+(why?' · '+why:s.grade==='CLEAN'?' · no red flags':'')+(s.confidence.level!=='high'?' · data '+s.confidence.level:''),
      [...s.hard,...s.checks.filter(k=>k.status!=='na').map(k=>(k.pts>0?'+':'')+k.pts+'  '+k.label+' '+(rv?.detail?.[k.key]??k.value))].join('\n')+'\n\n4.3 baseline. AVOID: a hard stop, risk -4 or less, or entry -3 or less. RISKY: risk -1, demand -2 or entry -1 or less.');
    blink(s.grade);
    return s.grade==='PARTIAL'?null:s.grade;
  }
  function renderPos(c,now,price){
    const box=$('pos'), p=myWallet&&live.mint===current?VTCore.position(live.mine,price,true):null;
    if(!p){box.hidden=true;return;}
    const v=p.pnl, top=node('div','row1'), parts=[];
    top.append(node('span','lbl',p.open?'Your position':'Your trade · closed'),node('b',v==null?'':v>=0?'pos':'neg',v==null?'—':signed(v,1)+'%'),
      node('span','io',usd(p.usdIn)+' in'+(p.usdOut?' · '+usd(p.usdOut)+' out':'')+(p.open&&p.heldFrac<0.99?' · '+Math.round(100*p.heldFrac)+'% left':'')));
    if(c&&!c.manual&&p.entryAt>=c.messageAt-60000){
      parts.push('in '+sinceText(Math.max(0,p.entryAt-c.messageAt)).slice(1)+' after the alert');
      const sup=gmS.mint===current&&gmS.G?.supply||1e9;if(c.callMc>0)parts.push(signed((p.avg*sup/c.callMc-1)*100)+'% vs the call price');
    }
    parts.push('held '+sinceText(Math.max(0,(p.open?now:p.last)-p.entryAt)).slice(1));
    if(p.partial)parts.push('you sold more than this tab saw you buy: only the part it saw is counted');
    const due=p.entryAt+300000, rule=node('div','rule');
    if(!p.open)rule.textContent='Before fees: your platform fee, priority fees and tips come off this.';
    else if(now<due)rule.textContent='5-min check in '+mmss(due-now)+(p.mark!=null?' · now '+signed(p.mark,1)+'% vs your entry':'');
    else if(p.mark!=null&&p.mark<=0){rule.className='rule bad';rule.textContent='5-min rule: not above your entry ('+signed(p.mark,1)+'%). Your backtest’s early-exit rule sells here.';}
    else if(p.mark==null)rule.textContent='5-min check: no price right now';
    else{rule.className='rule ok';rule.textContent='5-min check passed: '+signed(p.mark,1)+'% vs your entry';}
    box.className='mypos'+(v==null?'':v>=0?' up':' down');box.hidden=false;
    box.replaceChildren(top,node('div','meta',parts.join(' · ')),rule,...(!(vxOn()&&p.open&&v!=null&&v>=25)?[]:[node('div','snow',v>=200?'+'+Math.round(v)+'% (3×+) · your plan: clip 50% now to lock initials and profit, or sell 10% slices and keep a 20% moonbag.'
      :v>=80?'+'+Math.round(v)+'% · your plan: clip 25% first, then 10% · 10% · 10% into green volume. Never 100% at once.':'+'+Math.round(v)+'% · your plan: get the first 20–25% clip ready as volume expands.')]));
    if(p.open&&live.posNoted!==p.entryAt&&now>=due&&now-due<60000&&p.mark!=null&&p.mark<=0&&get('posRule',true)){live.posNoted=p.entryAt;
      const noted=get('posNoted',{});
      if(noted[live.mint]!==p.entryAt){set('posNoted',{...Object.fromEntries(Object.entries(noted).slice(-19)),[live.mint]:p.entryAt});flash();
        GM_notification({title:'5-min rule · '+(c?.name||'your position'),text:'Not above your entry after 5 min ('+signed(p.mark,1)+'%). Your backtest’s early-exit rule sells here.',timeout:15000});}}
  }
  function renderEdge(){
    const b=get('bt.summary',null), e=$('edge');
    if(!b?.n){e.className='edge';e.textContent='Backtest: no report yet · Calls tab → Score calls → Open report';return;}
    const so=b.rulesVer===VTCore.RULES_VER?b.standouts:null;   // found with older rules: no longer what the panel shows
    e.className='edge '+(b.evHi!=null&&b.evHi<0?'bad':b.evLo!=null&&b.evLo>0?'ok':'');
    e.replaceChildren(node('span','lbl','Backtest'),node('b','',signed(b.ev,1)+'%'),node('span','',' per trade'+(b.evLo!=null?' ('+signed(b.evLo)+' to '+signed(b.evHi)+')':'')+' · '+b.n+' call'+(b.n===1?'':'s')+' · '
      +(so?.length?'held up: '+so.slice(0,2).map(x=>x.name+' '+x.label+' '+signed(x.diff)+' pts').join('; '):so?'no rule has held up yet':'open the report again to list the rules that held up')));
  }
  let botCache={key:'',vb:null,at:0};
  function renderBots(now){
    const cell=$('vol-bots'), on=live&&live.mint===current&&live.trades.length>0&&(now-live.at<60000||!!live.fill?.pages&&!live.fill.busy);
    const key=on?live.mint+'|'+live.trades.length+'|'+live.profVer+'|'+Math.floor(now/3000):'';
    // Counted while the panel is hidden to the corner too, and in a background tab that has a job (idle): the corner
    // button, the saved verdict and the Telegram update all use these numbers. A reading older than 20 s is no reading.
    if(on&&key!==botCache.key&&!idle())botCache={key,at:now,vb:VTCore.botFlow(live.trades,now-300000,now,VTCore.VB,live.prof)};
    const vb=on&&botCache.key.startsWith(live.mint+'|')&&now-botCache.at<=20000?botCache.vb:null;
    if(!vb||!vb.n||vb.botShare==null){
      cell.className='cell bots na';$('bots-pct').textContent='—';$('bots-level').textContent='No data';$('bots-level').className='tag';$('bots-bar').style.setProperty('--p','0%');
      $('bots-org').textContent=live?.fill?.busy?'loading the last 5 min…':on?'no trades in the last 5m':'needs GMGN live trades';cell.title='Volume bots need GMGN’s live trade feed for the coin on screen.';return null;
    }
    const sh=vb.botTradeShare??0, vs=vb.botShare??0, lvT=sh<25?0:sh<50?1:2, lvV=vs<15?0:vs<40?1:2, lvl=Math.max(lvT,lvV), lv=[['low','Low',''],['med','Med','warn'],['high','High','bad']][lvl], partial=live.first>now-300000;
    cell.className='cell bots '+lv[0];$('bots-pct').textContent='≥'+Math.round(sh)+'%';$('bots-level').textContent=lv[1];$('bots-level').className='tag'+(lv[2]?' '+lv[2]:'');
    cell.querySelector('.bv .muted').textContent=partial?'of trades · '+mmss(now-live.first):'of 5m trades';
    $('bots-bar').style.setProperty('--p',Math.min(100,sh).toFixed(0)+'%');
    const org=$('bots-org'), poss=Math.round(vb.possibleTradeShare||0);org.replaceChildren(node('b','',Math.round(vs)+'%'),' of $',...(poss>=3?[' · ',node('b','warnc','+'+poss+'%'),' possible']:[]),...(vb.appShare!=null?[' · ',node('b','',Math.round(vb.appShare)+'%'),' app']:[]),' · ',node('b','',String(vb.buyers)),' buyers');
    const R=vb.byRule, U=vb.usdByRule, pc=x=>vb.usd>0?Math.round(100*x/vb.usd)+'%':'0%', line=(lbl,r)=>R[r]?'\n  '+lbl+': '+R[r]+' trades, '+pc(U[r])+' of $':'';
    cell.title='Bots, at least: '+Math.round(sh)+'% of '+vb.n+' trades and '+Math.round(vs)+'% of $'+Math.round(vb.usd).toLocaleString()+' volume over '+(partial?mmss(now-live.first):'the last 5 min')+', from '+vb.botWallets+' of '+vb.wallets+' wallets.'
      +line('bump bots (repeated micro-trades)','bump')+line('GMGN wash-trader tag','washTag')+line('GMGN sandwich/MEV tag','mev')+line('buy+sell in one transaction','txWash')+line('2-wallet wash ring (3+ exact mirrors)','washRing')+line('flat buy-then-sell within 10s','fastTrip')
      +(vb.possibleTradeShare?'\nPossible bots, not counted above: '+Math.round(vb.possibleTradeShare)+'% of trades, '+Math.round(vb.possibleShare||0)+'% of $'
        +line('100+ trades on this coin, flat position','heavy')+line('25+ trades, flat, no trading app','lifeChurn')+line('mirrored buy/sell across two wallets','mirror')+line('churn, flat in tokens and dollars','churn')+line('flat buy-then-sell taking 10-60s','slowTrip'):'')
      +(vb.arb?'\n  '+vb.arb+' arbitrage txs not counted':'')
      +'\n\nTrading-app volume: '+(vb.appShare==null?'n/a':Math.round(vb.appShare)+'%')+'. '+vb.buyers+' wallets bought $15+ and are net buyers.'
      +'\nGMGN wallet labels on '+Math.round(vb.profiled||0)+'% of trades.'+(live.fill?.pages?' Last 5 min loaded from GMGN ('+live.fill.pages+' page'+(live.fill.pages===1?'':'s')+').':'');
    return vb;
  }
  let cornerSay='';   // what the corner button says while the panel is hidden
  function render(){
    if(root.hidden)launch.tone(root.dataset.alarm?TONE_HEX.sell:TONE_HEX[root.dataset.tone]||'#6b7a8d',(COIN?cornerSay:$('mini-text').textContent).trim());
    const all=calls().slice().sort((a,b)=>b.messageAt-a.messageAt), signature=all.map(c=>c.id).join('|');
    if(signature!==listSignature){const v=$('call-list').value;$('call-list').replaceChildren(...all.slice(0,100).map(c=>{const o=document.createElement('option');o.value=c.id;o.textContent=c.name+' · '+new Date(c.messageAt).toLocaleTimeString()+(c.historical?' · history':'')+(c.unverified?' · unverified sender':'');return o;}));if(all.some(c=>c.id===v))$('call-list').value=v;listSignature=signature;}
    {const tab=root.dataset.tab, open=!root.hidden&&!root.classList.contains('vts-collapsed');
      if(open&&tab==='calls'){renderBt();renderLate();renderSpeed();}
      if(open&&(tab==='market'||tab==='live'))renderMarket();}
    renderRegime(Date.now());
    const nowAll=Date.now(), active=all.filter(c=>!c.historical&&!c.manual&&nowAll-c.messageAt<30*60000).length;
    $('calls-badge').hidden=!active;$('calls-badge').textContent=active||'';
    $('status').textContent=(Date.now()<noteUntil?note+' · ':'')+status+(hasLocks?'':' · Web Locks unavailable: tab coordination is best effort');
    const C=VTLive.census();$('census').textContent=GMGN?(C.frames?'GMGN feed: '+C.frames+' frames since '+new Date(C.since).toLocaleTimeString()+' · channels: '+Object.keys(C.channels).slice(0,8).join(', ')+' · trade fields: '+(C.keys.token_activity||[]).join(', '):'GMGN feed: no frames seen yet in this tab.'):'Open a GMGN token tab to run the data check there.';
    if(DISCORD){
      const want=wantSite(), wn=SITE_NAME[want], alive=wantAlive(), auto=get('autoload',true), stuck=!alive&&auto&&get('spawnMiss',0)>=VTCore.SPAWN.maxMiss;
      root.dataset.tone='unknown';
      $('dot').className='dot '+(alive?'ok':'warn');
      $('receiver').textContent=alive?(auto?'A '+wn+' tab is connected: new calls open there automatically.':'A '+wn+' tab is connected, but Auto-open is off: calls are saved and announced, not opened.')
        :!auto?'No '+wn+' tab is open and Auto-open is off: calls are saved and announced, not opened.'
        :stuck?'The last '+VTCore.SPAWN.maxMiss+' tabs opened on '+wn+' never started this script, so calls are not opened by themselves for now (one more try every 30 min). Open a coin on '+wn+' yourself: if no VolTrak panel shows up there, set Settings → “Open coins on” to '+SITE_NAME[want==='pump'?'gmgn':'pump']+'.'
        :'No '+wn+' tab is open: the next call opens one by itself.';
      $('discord').className='recv'+(alive?' ok':'');
      $('mini-text').textContent=alive?wn+' ready':'no '+wn+' tab';$('mini-text').className='m-text '+(alive?'pos':'warnc');
      return;
    }
    const now=Date.now(), c=all.find(x=>x.mint===current)||null, f=freshFlow(), vb=renderBots(now), L=liveNow(vb), a=VTCore.assess(c,snapshot,now,fetchError,f,L);
    const Lf=L&&now-L.at<=15000?L:null, st=Lf?.stat&&now-Lf.stat.at<=15000?Lf.stat:null, lf=Lf?.flow||null, lo=Lf?.organic||null;
    const [tone,label,short]=STATE_UI[a.state]||STATE_UI.UNKNOWN;
    if(lastShown!==null&&(tone!==lastTone||current!==lastShown))flash();
    lastTone=tone;lastShown=current;root.dataset.tone=tone;
    $('dot').className='dot '+(Lf?'ok':snapshot||f?'warn':'bad');
    $('claim').hidden=isReceiver;
    $('token').textContent=c?.name||(current?'Token':'Open a Solana token');$('token').title=c?.name||'';
    $('symbol').textContent=c?.symbol?'$'+c.symbol:'';
    $('mint').textContent=current?current.slice(0,4)+'…'+current.slice(-4):'';$('mint-copy').hidden=!current;$('mint-copy').title=current?current+' · click to copy':'';
    const pool=snapshot?.dex?({pumpfun:'pump.fun',pumpswap:'PumpSwap',raydium:'Raydium',meteora:'Meteora',launchlab:'LaunchLab'}[snapshot.dex]||snapshot.dex):null;
    const venueTags=[pool&&[pool+(snapshot.pools>1?' +'+(snapshot.pools-1):''),''],c?.migrated!=null&&[c.migrated?'Migrated':'Bonding curve',''],c&&!c.historical&&!c.manual&&['Call '+new Date(c.messageAt).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}),'dash']].filter(Boolean).map(([t,cls])=>node('span','tag'+(cls?' '+cls:''),t));
    if(!vxOn()||!current)$('venue').replaceChildren(...venueTags);
    $('state').textContent=label;
    const fr=$('fresh'), fs=Lf?['LIVE '+Math.max(0,Math.round((now-Lf.at)/1000))+'s','']:snapshot?['DEX '+Math.max(0,Math.round((now-snapshot.at)/1000))+'s','stale']:f?['GECKO '+Math.max(0,Math.round((now-f.at)/1000))+'s','stale']:current?['NO FEED','off']:null;
    fr.hidden=!fs;if(fs){fr.textContent=fs[0];fr.className='fresh'+(fs[1]?' '+fs[1]:Math.floor(now/1000)%2?' dim':'');}
    const why=a.state==='CAUTION'&&a.risks.length?a.risks[0]+(a.risks.length>1?' · +'+(a.risks.length-1)+' more':''):'';
    $('state-why').hidden=!why;$('state-why').textContent=why;$('state-why').title=a.risks.join(' · ');
    $('momentum').hidden=!!why;$('momentum').textContent=a.momentum!=null?'price '+a.momentumWindow+' '+(a.momentum>=0?'▲ +':'▼ ')+Math.abs(a.momentum).toFixed(1)+'%':'';
    $('since').textContent=c?sinceText(now-c.messageAt):'—';$('clock').title=c?'Alert at '+new Date(c.messageAt).toLocaleTimeString()+' · time since the alert':'Time since the alert';
    if(sparkMint!==current){sparkMint=current;shareHist=[];mcHist=[];mcSrc='';}
    const share=a.share, Gnow=gmFresh(now), mc=Lf?.marketCap??Gnow?.mc??snapshot?.marketCap, move=mc>0&&c?.callMc>0?(mc/c.callMc-1)*100:null;
    const mcFrom=Lf?.marketCap?'live':Gnow?.mc?'gmgn':'dex';if(mc>0&&mcFrom!==mcSrc){mcSrc=mcFrom;mcHist=[];}
    const shareFrom=(a.basis||'').split(' ')[0];if(share!=null&&shareFrom!==shareSrc){shareSrc=shareFrom;shareHist=[];}
    if(share!=null&&(!shareHist.length||now-shareHist[shareHist.length-1].t>=2000))shareHist.push({t:now,v:share});
    shareHist=shareHist.filter(q=>now-q.t<=60000);
    if(mc>0&&(!mcHist.length||now-mcHist[mcHist.length-1].t>=5000)){mcHist.push({t:now,v:mc});if(mcHist.length>360)mcHist=mcHist.filter((_,i)=>i%2===0||i===mcHist.length-1);}
    {const dial=$('dial');dial.classList.toggle('empty',share==null);dial.style.setProperty('--p',share==null?'0':share.toFixed(1));}
    const sh=$('share');sh.className='big'+(share==null?' na':share>=60?' pos':share<=40?' neg':'');sh.replaceChildren(...(share==null?['—']:[String(Math.round(share)),node('small','','%')]));
    const side=$('side');side.hidden=share==null;side.textContent=share>=60?'▲ Buy side':share<=40?'▼ Sell side':'≈ Mixed';side.className='side'+(share>=60?' pos':share<=40?' neg':'');
    const mv=$('move');mv.className='big r'+(move==null?' na':move>=0?' pos up':' neg down')+(move!=null&&Math.abs(move)>=1000?' long':'');mv.replaceChildren(...(move==null?['—']:[signed(move),node('small','','%')]));
    $('mc-line').replaceChildren(...(mc>0&&c?.callMc>0?[node('b','',usd(mc)),' from '+usd(c.callMc)]:mc>0?['MC ',node('b','',usd(mc))]:['no call MC']));
    drawSpark($('share-spark'),shareHist,{lo:0,hi:100,ref:50,cls:share==null?'mix':share>=60?'pos':share<=40?'neg':'mix',cap:shareHist.length>=3?'60s':'60s · filling'});
    drawSpark($('mc-spark'),mcHist,{ref:c?.callMc>0?c.callMc:null,cls:move==null?'mix':move>=0?'pos':'neg',peak:v=>c?.callMc>0?'peak '+signed((v/c.callMc-1)*100)+'%':''});
    const meter=$('meter');meter.classList.toggle('empty',share==null);[...meter.children].forEach((e,i)=>e.classList.toggle('on',share!=null&&i<Math.round(share/5)));
    if(share==null)meter.removeAttribute('aria-valuenow');else meter.setAttribute('aria-valuenow',String(Math.round(share)));
    const has=w=>w&&(w.buys!=null||w.sells!=null), w1=[st?.m1,lf?.m1,f?.m1].find(has)||null, dexOnly=a.basis?.startsWith('DEX'), sw=a.window&&!dexOnly?a.window:w1;
    $('split-buy').textContent=dexOnly&&snapshot?'▲ '+snapshot.buys5m+' buys':sw?'▲ '+(sw.buys??'—')+' buys · '+usd(sw.buyUsd):'';
    $('split-sell').textContent=dexOnly&&snapshot?snapshot.sells5m+' sells ▼':sw?usd(sw.sellUsd)+' · '+(sw.sells??'—')+' sells ▼':'';
    $('basis').textContent=!a.basis?'no data yet':(/^(DEX|Gecko)/.exec(a.basis)?.[0].concat(' ')||'')+(/since open/.test(a.basis)?'since open':/\b5m\b/.test(a.basis)?'last 5 min':'last 1 min');$('basis').title=a.basis?'Buy share basis: '+a.basis:'';
    renderPos(c,now,Lf?.price??Gnow?.price??snapshot?.price??null);renderEdge();
    const rv=rugView(c,now), ls=liveScore(rv,vb,now,move,c,a,mc);ls.vx=vxVerdict(ls,c,move,now,L);if(ls.vx.mode==='dump')teamRed(c,ls,now);renderChecks(c,now,rv,ls);renderVx(ls,c,now,mc,share,venueTags);renderTools(ls,c,now,mc);gmSnapshot(c,ls,now);
    if(current)vxDex(current,c?.symbol||ls.scan?.symbol);
    const grade=renderGrade(ls.score,rv,ls.vx);
    if(c&&grade)latMark(c.mint,'grade');
    const wl=lf||f, part=w=>w.complete?'':'+', last=Lf?.last, lastAt=last?.at??f?.lastTradeAt, cl=c?.clusters?.length?Math.max(...c.clusters):null;
    const kpi=(lbl,val,sub,cls,icon)=>{const d=node('div','kpi'+(cls==='na'?' na':'')),b=node('b',cls&&cls!=='na'?cls:'');if(icon){b.append(node('span','',icon))}b.append(val);d.append(node('span','lbl',lbl),b,typeof sub==='string'?node('small','',sub):sub);return d;};
    const lastSub=node('small');if(last){lastSub.append(node('span',last.side==='buy'?'pos':'neg',last.side==='buy'?'▲':'▼'),' '+last.side+' '+usd(last.usd));}else lastSub.textContent=lastAt?'GeckoTerminal':'no trades seen';
    $('kpis').replaceChildren(
      wl?kpi('Wallets 1m',wl.m1.wallets+part(wl.m1),wl.m5.wallets+part(wl.m5)+' in 5m'):kpi('Wallets 1m','—','no live feed','na'),
      cl==null?kpi('Top cluster','—','not in alert','na'):kpi('Top cluster',(cl>=10?Math.round(cl):cl.toFixed(1))+'%','largest at call'),
      lastAt?kpi('Last trade',Math.max(0,Math.round((now-lastAt)/1000))+'s',lastSub,now-lastAt>30000?'warnc':''):kpi('Last trade','—','no trades seen','na'));
    const lateAll=get('late',{}), chips=[];
    if(c&&!c.historical&&!c.manual)for(const d of LATE_AT){
      const Lc=lateAll[c.id]?.[d], due=c.messageAt+d*60000, ch=node('div','lc');ch.append(node('span','lbl','+'+d+' min'));
      if(Lc?.grade){const [k,t]=lateView(Lc);ch.className='lc g-'+k;ch.append(node('b','v',t+(Lc.change==null||lateQuiet(Lc)?'':' '+signed(Lc.change)+'%')));}
      else if(Lc?.missed||now>due+5*60000)ch.className='lc pend',ch.append(node('b','v muted','missed'));
      else{ch.className='lc pend';ch.append(node('b','v',now<due?'in '+mmss(due-now):'checking…'));const pr=node('i','prog');pr.style.setProperty('--p',Math.min(100,100*(now-c.messageAt)/(d*60000)).toFixed(0)+'%');ch.append(pr);}
      chips.push(ch);
    }
    $('late-chips').replaceChildren(...chips);
    $('risks').replaceChildren(...a.risks.map(t=>node('li','risk',t)),...rugRisks(now).map(t=>node('li',ls.adj.controls?'risk':'',t)),...(ls.ex.coordinated?[node('li',ls.adj.controls?'risk':'','Insiders leaving together: '+ls.ex.wallets+' wallet'+(ls.ex.wallets===1?'':'s')+' sold '+pctS(ls.ex.pct)+' of supply in 2 min ('+ls.ex.roles.join(', ')+')')]:[]),...a.flags.map(t=>node('li','',t)));
    const m5=[st?.m5,lf?.m5].find(has)||null, cells=[];
    const add=(cls,t,plus)=>{const e=node('span',cls,t);if(plus)e.append(node('sup','','+'));cells.push(e);};
    const shr=w=>w&&(w.buyUsd||0)+(w.sellUsd||0)>0?100*(w.buyUsd||0)/((w.buyUsd||0)+(w.sellUsd||0)):null;
    const bar=(v,plus)=>{const e=node('span');if(v==null){e.textContent='—';}else{const i=node('i','rb');i.style.setProperty('--p',v.toFixed(0)+'%');e.append(i,Math.round(v)+'%');if(plus)e.append(node('sup','','+'));}cells.push(e);};
    add('h l','Window');add('h','1m');add('h','5m');
    add('l','▲ Buys');add('',w1?.buys??'—',w1&&w1.complete===false);add('',m5?.buys??snapshot?.buys5m??'—',m5&&m5.complete===false);
    add('l','▼ Sells');add('',w1?.sells??'—',w1&&w1.complete===false);add('',m5?.sells??snapshot?.sells5m??'—',m5&&m5.complete===false);
    add('l','Buy share $');bar(shr(w1),w1&&w1.complete===false);bar(shr(m5),m5&&m5.complete===false);
    add('l','Organic share $');bar(shr(lo?.m1),lo&&!lo.m1.complete);bar(shr(lo?.m5),lo&&!lo.m5.complete);
    add('l','Wallets');add('',wl?wl.m1.wallets:'—',wl&&!wl.m1.complete);add('',wl?wl.m5.wallets:'—',wl&&!wl.m5.complete);
    add('l','Volume');add('',usd(st?.m1.volume??(w1?(w1.buyUsd||0)+(w1.buyUsd!=null?w1.sellUsd||0:0):null)));add('',usd(st?.m5.volume??(m5?(m5.buyUsd||0)+(m5.sellUsd||0):snapshot?.volume5m)));
    const ft=node('span','ft');for(const [k,v] of [['Liquidity',usd(snapshot?.liquidity??Gnow?.liquidity)],['1h vol',usd(st?.h1?.volume??Gnow?.vol1h??snapshot?.volume1h)],['Pool',pool||'—']]){const x=node('span','',k+' ');x.append(node('b','',v));ft.append(x);}
    cells.push(ft);$('metrics').replaceChildren(...cells);
    $('flow-src').textContent=st||lf?'GMGN live':f?'GeckoTerminal + DEX':snapshot?'DEX Screener':'no data';
    const src=(ok,t)=>{const e=node('span');e.append(node('i','dot '+ok),t);return e;};
    $('feed').replaceChildren(PUMP?src(Lf?'ok':gmS.err?'bad':'warn',Lf?'GMGN trades '+Math.max(0,Math.round((now-Lf.at)/1000))+'s ago (read every '+TP_MS/1000+'s)':gmS.err?'GMGN trades: no answer':'GMGN trades: waiting')
      :src(Lf?'ok':VTLive.attachedAt()?'warn':'bad',Lf?'GMGN live '+Math.max(0,Math.round((now-Lf.at)/1000))+'s ago':VTLive.attachedAt()?'GMGN live waiting':'GMGN live not connected'),
      src(snapshot?'ok':'warn',snapshot?'DEX Screener '+Math.max(0,Math.round((now-snapshot.at)/1000))+'s ago':'DEX Screener: no pool yet'),
      ...(get('trades',true)&&!Lf?[src(f?'ok':flowError?'bad':'warn',flowError||(f?'GeckoTerminal '+Math.max(0,Math.round((now-f.at)/1000))+'s ago':'GeckoTerminal starting'))]:[]));
    listText($('reasons'),[...a.reasons,...(vb?['Volume bots: '+Math.round(vb.botShare)+'% of '+(live.first>now-300000?'recent':'5m')+' $ volume from '+vb.botWallets+' flagged wallets']:[])]);
    $('missing').textContent=a.missing.length?'Missing: '+a.missing.join(' · '):'';
    const alarm=vxOn()&&(ls.vx.mode==='dump'||ls.vx.mode==='avoid'), ticker=c?.symbol?'$'+c.symbol:current?current.slice(0,4)+'…':'';
    const said=!vxOn()?grade:ls.vx.mode==='scan'?null:ls.vx.short;
    root.dataset.alarm=alarm?'1':'';root.dataset.verdict=vxOn()?ls.vx.mode:'';
    $('mini-state').textContent=alarm?ls.vx.short:short;$('mini-sym').textContent=alarm||!said?ticker:vxOn()?said:said+' · '+ticker;
    cornerSay=[said,ticker,alarm?null:short].filter(Boolean).join(' · ');
    $('mini-share').replaceChildren(...(share==null?['—',node('small','','no data')]:[Math.round(share)+'%',node('small','','buys')]));
    $('mini-since').textContent=c?sinceText(now-c.messageAt):'—';
    const mb=$('mini-bar');mb.classList.toggle('empty',share==null);if(share!=null)mb.style.setProperty('--p',share.toFixed(0)+'%');
  }
  async function addCalls(list){
    const key=list[0].manual?'manual':'calls', cap=key==='manual'?100:2000;
    return locked('write.'+key,()=>{const r=VTCore.mergeCalls(get(key,[]),list,cap);if(r.added){set(key,r.list);callsCache=null;}return r.added;});
  }
  async function addCall(call){return await addCalls([call])>0;}
  function say(text){if(!DISCORD||!get('sound',true))return;try{const u=new SpeechSynthesisUtterance(text);u.rate=1.05;speechSynthesis.speak(u);}catch(_){}}
  const announce=call=>say('VolTrak. '+call.name+'. Check Steroids.');
  function http(url){return new Promise(resolve=>GM_xmlhttpRequest({method:'GET',url,headers:{Accept:'application/json'},timeout:8000,onload:r=>{let data=null;if(r.status===200)try{data=JSON.parse(r.responseText);}catch(_){}resolve({status:r.status,data});},onerror:()=>resolve({status:0,data:null}),ontimeout:()=>resolve({status:0,data:null})}));}
  let kick=()=>{};
  // Move THIS tab to a coin, on the site this tab is already on.
  function openToken(mint){
    const url=PUMP?VTCore.pumpURL(mint):VTCore.gmgnURL(mint), from=location.href;
    let router=null;try{router=(typeof unsafeWindow!=='undefined'?unsafeWindow:window).next?.router;}catch(_){}
    if(typeof router?.push!=='function'){location.assign(url);return;}
    try{Promise.resolve(router.push(new URL(url).pathname)).then(()=>kick(),()=>location.assign(url));}catch(_){location.assign(url);return;}
    setTimeout(()=>{if(location.href===from)location.assign(url);},4000);
  }
  // Open a coin from a click or a new call. A coin tab shows it in place when its own site has a page for the coin.
  // Otherwise (Discord, or a Bonk/Stonk coin while on pump.fun) it opens in a new tab, so the tab that receives calls stays put.
  function goCoin(mint){
    const site=VTCore.coinSite(mint,COIN?SITE:wantSite());
    if(COIN&&site===SITE){if(VTCore.mintFromURL(location.href)!==mint)openToken(mint);return;}
    GM_openInTab(site==='pump'?VTCore.pumpURL(mint):VTCore.gmgnURL(mint),{active:true,insert:true});
  }
  // From a notification click: a tab in the background would move where its owner is not looking, so it opens a tab in front instead.
  const showCoin=mint=>{if(COIN&&document.hidden)GM_openInTab(coinLink(mint),{active:true,insert:true});else goCoin(mint);};
  const PP='wss://pumpportal.fun/api/data', SOL='So11111111111111111111111111111111111111112', tape=VTCore.marketTape();
  let pp=null, ppStatus='off', ppSince=0, ppTries=0, ppNext=0, ppTrades=0, ppMsgs=0, ppErr='', ppLast='', ppClose=null, solUsd=null, solAt=0, solTry=0, lastSnap=0;
  function marketConnect(){
    if(pp||Date.now()<ppNext)return;
    let ws;try{ws=new WebSocket(PP);}catch(e){ppStatus='blocked by this page';ppErr=String(e?.message||e).slice(0,80);ppNext=Date.now()+60000;return;}
    pp=ws;ppStatus='connecting';let opened=false;
    ws.addEventListener('open',()=>{if(pp!==ws)return;opened=true;ppStatus='connected';ppSince=Date.now();ppTries=0;
      ws.send(JSON.stringify({method:'subscribeNewToken'}));ws.send(JSON.stringify({method:'subscribeMigration'}));});
    ws.addEventListener('message',e=>{if(pp!==ws)return;ppMsgs++;const ev=VTCore.ppEvent(e.data);if(ev.kind==='trade')ppTrades++;else if(ev.kind==='other'&&typeof e.data==='string')ppLast=e.data.slice(0,80);tape.add(ev,Date.now());});
    ws.addEventListener('error',()=>{if(pp===ws)ppStatus=opened?'connection error':'blocked by this page or offline';});
    ws.addEventListener('close',e=>{if(pp!==ws)return;pp=null;ppSince=0;ppClose=e.code;ppTries=Math.min(ppTries+1,5);ppNext=Date.now()+2000*2**ppTries;ppStatus=opened?'reconnecting':'blocked by this page or offline';});
  }
  function marketDisconnect(){const ws=pp;pp=null;ppStatus='off';ppSince=0;ppNext=0;if(ws)try{ws.close();}catch(_){}}
  async function refreshSol(){
    if(Date.now()-solAt<300000||Date.now()-solTry<60000)return;
    solTry=Date.now();const r=await http(DEX+SOL), pair=VTCore.selectPair(Array.isArray(r.data)?r.data:null,SOL,null);
    if(pair){solUsd=VTCore.number(pair.priceUsd);solAt=Date.now();}
  }
  const marketView=()=>({at:Date.now(),status:ppStatus,since:ppSince,trades:ppTrades>0,msgs:ppMsgs,windows:tape.windows(Date.now(),ppSince||Date.now(),solUsd)});
  function renderMarket(){
    const on=get('marketOn',true), own=COIN&&isReceiver&&on, m=own?marketView():get('marketSnap',null), fresh=on&&!!m&&Date.now()-m.at<30000&&!!m.since;
    const pill=$('market-status'), mins=m?.since?Math.floor((Date.now()-m.since)/60000):0;
    pill.className='pill '+(!on?'':fresh?'ok':/blocked|error|offline/.test(own?ppStatus:'')?'bad':'warn');
    pill.textContent=!on?'off':own?ppStatus+(ppSince?' · '+mins+'m · '+ppMsgs+' msgs':'')+(ppClose&&!ppSince?' · code '+ppClose:''):fresh?'via receiver · '+mins+'m':'no receiver';
    if(!fresh){
      $('market').replaceChildren();$('market-top').replaceChildren();$('market-strip').replaceChildren();
      $('market-note').textContent=!on?'The market feed is off (Settings).':own?(/blocked/.test(ppStatus)?'This page blocked the PumpPortal connection'+(ppErr?' ('+ppErr+')':'')+'. Launches and graduations are unavailable here.':'Connecting to PumpPortal…'+(ppLast?' Last message: '+ppLast:'')):'Market numbers come from the coin tab that receives calls: open a coin on '+SITE_NAME[wantSite()]+' and press “Use this tab for calls”.';
      return;
    }
    const W=m.windows, cols=[1,5,10,30], plus=k=>W[k].complete?'':'+', span=(cls,t,sup)=>{const e=document.createElement('span');if(cls)e.className=cls;e.textContent=t;if(sup){const x=document.createElement('sup');x.textContent='+';e.append(x);}return e;};
    const pace=k=>{if(mins<10)return ['pace after 10m','muted'];const a=W[5][k]/5, base=W[30][k]/Math.min(30,mins);if(!(base>0))return ['—','muted'];const r=a/base;return [(r>1.15?'▲ ':r<0.87?'▼ ':'≈ ')+r.toFixed(1)+'× pace',r>1.15?'pos':r<0.87?'neg':'muted'];};
    const kpi=(label,val,[sub,cls])=>{const d=document.createElement('div'),l=document.createElement('span'),b=document.createElement('b'),sm=document.createElement('small');d.className='kpi';l.className='lbl';l.textContent=label;b.textContent=val;sm.textContent=sub;sm.className=cls;d.append(l,b,sm);return d;};
    $('market-top').replaceChildren(kpi('Grads 5m',W[5].migrations+plus(5),pace('migrations')),kpi('Launches 5m',W[5].creates+plus(5),pace('creates')),kpi('Grad rate 30m',W[30].creates?(100*W[30].migrations/W[30].creates).toFixed(1)+'%':'—',['grads per launch','muted']));
    const cells=[span('h l','Last'),...cols.map(k=>span('h'+(k===5?' hl':''),k+'m'))];
    const line=(label,val)=>{cells.push(span('l',label));cols.forEach(k=>cells.push(span(k===5?'hl':'',String(val(W[k])),!W[k].complete)));};
    line('Graduated',w=>w.migrations);line('Launches',w=>w.creates);
    const short=n=>new Intl.NumberFormat('en-US',{maximumFractionDigits:0,notation:'compact'}).format(n);
    if(m.trades){line('Volume',w=>w.usd!=null?'$'+short(w.usd):short(w.sol)+' SOL');line('Traders',w=>short(w.traders));}
    $('market').replaceChildren(...cells);
    $('market-note').textContent='Pace = 5m per-minute rate vs the 30m average: ▲ above 1.15×, ▼ below 0.87×. "+" = still filling (listening for less than that window). Free feed: launches and graduations only.';
    const strip=[['Grad',W[5].migrations+plus(5)],['Launch',W[5].creates+plus(5)],['Grad 30m',W[30].migrations+plus(30)]];
    $('market-strip').replaceChildren(...strip.map(([k,v])=>{const e=document.createElement('span'),b=document.createElement('b');e.append(k+' ');b.textContent=v;e.append(b);return e;}));
  }
  const BT_H=120, BT_PRE=15, LATE_AT=[10,30], BT_DELAYS=[0,1,...LATE_AT], FORWARD_FROM=Date.parse('2026-10-11T03:30:00Z'), sleep=ms=>new Promise(r=>setTimeout(r,ms));
  let btRunning=false, btStop=false, btNote='', gtLast=0, gtGap=3000;
  async function gtGet(url){
    for(;;){
      const wait=gtLast+gtGap-Date.now();if(wait>0)await sleep(wait);
      gtLast=Date.now();set('bt.busy',gtLast);const r=await http(url);
      if(r.status!==429){gtGap=Math.max(3000,gtGap*0.9);return r;}
      if(btStop)return r;
      gtGap=Math.min(15000,gtGap*2);btNote='GeckoTerminal rate limit: pausing 60s, then continuing slower (automatic)';renderBt();await sleep(60000);
    }
  }
  async function fetchCandles(c){
    const p=await gtGet(GT+'tokens/'+c.mint+'/pools');
    if(p.status===404)return 'no-data';
    if(p.status!==200)return null;
    const pools=VTCore.gtPools(p.data,c.mint).slice(0,2);
    if(!pools.length)return 'no-data';
    const before=Math.floor((c.messageAt+(BT_H+1)*60000)/1000), lists=[];
    for(const pool of pools){
      const r=await gtGet(GT+'pools/'+pool+'/ohlcv/minute?aggregate=1&limit=300&before_timestamp='+before);
      if(r.status===200)lists.push(VTCore.candles(r.data?.data?.attributes?.ohlcv_list));
    }
    if(!lists.length)return null;
    const cs=VTCore.mergeCandles(lists).filter(k=>k.t>=c.messageAt-BT_PRE*60000&&k.t<=c.messageAt+BT_H*60000);
    if(!cs.length)return 'no-trades';
    const sig=x=>+x.toPrecision(6);
    set('bt.c.'+c.id,cs.map(k=>[k.t/1000,sig(k.o),sig(k.h),sig(k.l),sig(k.c),sig(k.v)]));set('bt.f.'+c.id,Date.now());
    const pre=get('bt.pre',{});pre[c.id]=1;set('bt.pre',pre);
    return 'ok';
  }
  const btCandidates=()=>calls().filter(c=>!c.manual&&!c.unverified&&VTCore.MINT.test(c.mint)&&Number.isFinite(c.messageAt));
  const upgradeable=()=>{const done=get('bt.done',{}), pre=get('bt.pre',{});return btCandidates().filter(c=>done[c.id]==='ok'&&!(c.id in pre));};
  function renderBt(){
    const done=get('bt.done',{}), all=btCandidates(), ok=all.filter(c=>done[c.id]==='ok').length, none=all.filter(c=>done[c.id]&&done[c.id]!=='ok').length;
    const young=all.filter(c=>!done[c.id]&&Date.now()-c.messageAt<=(BT_H+5)*60000).length, left=all.length-ok-none-young;
    const oldest=all.reduce((m,c)=>Math.min(m,c.messageAt),Infinity), when=t=>new Date(t).toLocaleString([], {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
    $('bt-run').textContent=btRunning?'Stop':'Score calls';$('hb-run').textContent=hbRunning?'Stop reading trades':'Add trades to past calls: bots + speed (Helius)';$('bt-history').textContent=histRunning?'Stop loading':'Load channel history';
    $('test-calls').textContent=!testRunning?'Test my calls':histStop||btStop?'Stopping…':testStep===1?'Skip the rest, get the prices':'Stop and show the result';
    $('test-note').textContent=testRunning?(testStep===1?'Step 1 of 2 · '+(histNote||'Reading the old alerts')+'. Keep this tab in front. New calls are not opened until this step is done.':'Step 2 of 2 · '+(btNote||'Getting prices')+'. You can use other tabs now; leave this one open.')
      :testNote||'One click: reads the channel’s old alerts, gets the prices for the newest '+TEST_N+' calls (about '+Math.round(TEST_N*2.3*3/60)+' min), then shows the result and saves it as a file.';
    $('rc-run').textContent=rcRunning?'Stop adding rug checks':'Add rug checks to past calls (Helius)';
    $('history-row').hidden=$('test-row').hidden=!DISCORD;
    const parts=[['ok',ok,'scored'],['none',none,'no price data'],['left',left,'waiting'],['young',young,'too recent']].filter(x=>x[1]>0);
    if(parts.length){
      const bar=document.createElement('div'),keys=document.createElement('div');bar.className='bar';keys.className='keys';
      for(const [k,n,t] of parts){const i=document.createElement('i');i.className=k;i.style.setProperty('--n',String(n));bar.append(i);const sp=document.createElement('span'),b=document.createElement('b');sp.className='k '+k;b.textContent=n;sp.append(b,' '+t);keys.append(sp);}
      $('bt-progress').replaceChildren(bar,keys);
    }else $('bt-progress').replaceChildren();
    $('bt-help').textContent=DISCORD?'“Test my calls” (top of this tab) does all of this for you. By hand: 1) Load channel history: scrolls the VolTrak channel back for you and saves every alert. 2) Score calls: fetches 2h of 1m prices per call from GeckoTerminal (about 7–10s per call; slows down automatically if GeckoTerminal rate-limits; you can stop and resume). 3) Open report.'
      :'Open the VolTrak channel in Discord and press "Load channel history" there first. Then score calls (about 7–10s per call; stop and resume any time).';
    const up=btRunning?0:upgradeable().length;
    $('bt-status').textContent=[histNote,btNote,hbNote,rcNote].filter(Boolean).join(' · ')+(histNote||btNote||hbNote||rcNote?' · ':'')+all.length+' saved calls'+(all.length?' (oldest '+when(oldest)+')':'')+'. Calls under '+(BT_H+5)+' min old wait until their 2h window is complete.'
      +(up?' '+up+' older scored call'+(up===1?'':'s')+' will be refetched once on the next "Score calls" to add '+BT_PRE+' min of pre-alert prices (run-up split).':'');
  }
  let histRunning=false, histStop=false, histNote='', histDone=false, readPage=async()=>{};
  const passed=new Map();   // every old alert this tab has read, with its full text; also the ones beyond the newest 2,000 that are saved
  const messageList=()=>{const li=document.querySelector('li[id^="chat-messages-"]');for(let n=li?.parentElement;n&&n!==document.body;n=n.parentElement){const o=getComputedStyle(n).overflowY;if((o==='auto'||o==='scroll')&&n.scrollHeight>n.clientHeight)return n;}return null;};
  // While a channel is scrolled far up Discord adds no new messages to it, so new calls would be missed: go back to the newest message.
  async function backToNewest(id){
    for(let i=0;i<25;i++){
      const jump=document.querySelector('[class*="jumpToPresentBar"] button'), sc=messageList();
      if(jump)jump.click();else{if(sc)sc.scrollTop=sc.scrollHeight;if(!id||document.getElementById(id))return true;}
      await sleep(800);
    }
    return false;
  }
  async function loadHistory(){
    if(histRunning){histStop=true;histNote='Stopping…';renderBt();return false;}
    const away=()=>location.pathname.split('/')[3]!==activeChannel();
    if(away()){histNote='Open the VolTrak channel first';renderBt();return false;}
    histRunning=true;histStop=false;histDone=false;const t0=Date.now();
    await backToNewest();   // opened on an old message: the alerts after it belong to the test too
    const newest=[...document.querySelectorAll('li[id^="chat-messages-"]')].pop()?.id;
    const found=()=>{const ids=new Set();let from=Infinity;for(const c of [...passed.values(),...calls()])if(!c.manual){ids.add(c.id);from=Math.min(from,c.messageAt);}
      return ids.size.toLocaleString('en-US')+' alerts'+(ids.size?', back to '+new Date(from).toLocaleDateString('en-US',{month:'short',day:'numeric'}):'');};
    try{
      let still=0, lastTop='', lost=false;
      while(!histStop&&still<10){
        if(away()){histNote='Stopped: you left the VolTrak channel. Open it and press again';return false;}
        if(document.hidden){histNote='Paused at '+found()+'. Discord only loads old messages while you look at this tab';renderBt();await sleep(1000);continue;}
        const sc=messageList();if(!sc){lost=true;break;}
        if(!sc.scrollTop)sc.scrollTop=60;   // already at the top: move, or Discord does not notice
        sc.scrollTop=0;await sleep(1500);await readPage();
        const top=document.querySelector('li[id^="chat-messages-"]')?.id||'';
        still=top===lastTop?still+1:0;lastTop=top;
        histNote='Loading: '+found();renderBt();
      }
      histDone=!lost&&!histStop;
      histNote=lost?'Could not find the message list':(histStop?'Stopped at ':'Reached the start of the channel: ')+found();renderBt();
      if(!lost&&!await backToNewest(newest))histNote+='. Scroll this channel down to the newest message, or new calls are missed';
      // Discord shows no new message while the channel is scrolled up, so calls of the last minutes were saved, but not opened or announced.
      await readPage();const came=[...passed.values()].filter(c=>c.messageAt>t0&&c.historical&&!c.unverified);
      if(came.length){const names=came.map(c=>c.name).join(', ');histNote+='. New meanwhile, not opened: '+names;
        GM_notification({title:'VolTrak · '+came.length+(came.length===1?' call':' calls')+' came in while old alerts were loading',text:names+'. Not opened. You find '+(came.length===1?'it':'them')+' in the Calls tab.',timeout:15000});}
      return !lost;
    }finally{histRunning=false;histStop=false;renderBt();}
  }
  // One click for the whole test: old alerts, prices for the newest calls, then the result and a file with everything.
  const TEST_N=300;
  let testRunning=false, testNote='', testStep=1, testAt=0;
  async function testCalls(){
    if(testRunning){if(Date.now()-testAt<2000)return;if(histRunning)histStop=true;else btStop=true;renderBt();return;}   // a double click is one click
    if(histRunning||btRunning){testNote='Loading or scoring is already running: stop it first, or let it finish.';renderBt();return;}
    testRunning=true;testAt=Date.now();testStep=histDone?2:1;testNote='';histNote='';btNote='';renderBt();
    try{
      if(!histDone&&!await loadHistory()){testNote=histNote+'.';return;}
      testStep=2;renderBt();
      const all=btCandidates();
      if(!all.length){testNote=calls().some(c=>c.unverified)?'These alerts come from another account than the one saved as VolTrak. Press “Re-learn VolTrak sender” in Settings, wait 10 seconds, then press this again.':'No VolTrak alerts found in this channel.';return;}
      const res=await runBacktest(TEST_N), done=get('bt.done',{}), n=btCandidates().filter(c=>done[c.id]==='ok').length, silent=res==='silent';
      if(!n){
        // The alerts alone are worth keeping, but never call this done: nothing was tested.
        const why=silent?'GeckoTerminal does not answer right now':res==='stopped'?'you stopped before the first one':res==='nothing'&&!Object.keys(done).length?'all alerts are newer than 2 hours':'GeckoTerminal has none for these coins';
        testNote='No prices: '+why+'. Saved '+all.length+' alerts without prices as '+exportData(true)+'. Press again later to get the prices.';
        GM_notification({title:'VolTrak · no prices, nothing was tested',text:testNote,timeout:15000});return;
      }
      // What a person can really get: in a minute after the alert, careful fills, all costs.
      $('bt-delay').value='1';$('bt-fill').value='cautious';$('bt-exit').value='0';$('bt-cost').value='7';
      const file=exportData(true);openReport();
      testNote=(silent?'Stopped early: GeckoTerminal does not answer right now. ':'Done. ')+'Saved as '+file+' in your downloads, '+n+(n===1?' call':' calls')+' with prices (not there? press “Export data” below). Press again '+(silent?'later to go on.':'to add '+TEST_N+' older calls.');
      GM_notification({title:'VolTrak · your calls are tested',text:'The result is open in your Discord tab.',timeout:15000});
    }finally{testRunning=false;renderBt();}
  }
  // Returns 'silent' when the price site gave no usable answer for 5 calls in a row: waiting 35 minutes for nothing helps nobody.
  async function runBacktest(limit){
    if(btRunning){btStop=true;btNote='Stopping…';renderBt();return;}
    btRunning=true;btStop=false;
    try{
      const done=get('bt.done',{}), now=Date.now(), byAge=(a,b)=>b.messageAt-a.messageAt;
      const fresh=btCandidates().filter(c=>!done[c.id]&&now-c.messageAt>(BT_H+5)*60000).sort(byAge).slice(0,limit||Infinity), old=limit?[]:upgradeable().sort(byAge), todo=[...fresh,...old];
      if(!todo.length){btNote='Nothing new to score';return 'nothing';}
      let silent=0;
      for(let i=0;i<todo.length&&!btStop;i++){
        const upgrade=i>=fresh.length;
        btNote=(upgrade?'Adding pre-alert prices to older call '+(i-fresh.length+1)+' of '+old.length:'Scoring '+(i+1)+' of '+fresh.length)+' (about '+Math.ceil((todo.length-i)*2.3*gtGap/60000)+' min left in total)';renderBt();
        const status=await fetchCandles(todo[i]);
        silent=status?0:silent+1;if(silent>=5&&!btStop){btNote='GeckoTerminal does not answer right now; run again later to continue';return 'silent';}
        if(upgrade){if(status&&status!=='ok'){const p=get('bt.pre',{});p[todo[i].id]=0;set('bt.pre',p);}continue;}
        if(status){const d=get('bt.done',{});d[todo[i].id]=status;set('bt.done',d);}
      }
      const stopped=btStop;btNote=stopped?'Stopped; run again to continue':'Done: open the report';return stopped?'stopped':'done';
    }finally{btRunning=false;btStop=false;renderBt();}
  }
  let lateBusy=false;
  async function lateChecks(){
    if(lateBusy||COIN&&!isReceiver||DISCORD&&receiverAlive(receiver()))return;
    const last=LATE_AT[LATE_AT.length-1], recent=()=>calls().filter(c=>!c.historical&&!c.manual&&!c.unverified&&Date.now()-c.messageAt<(last+6)*60000);
    if(!recent().length)return;
    lateBusy=true;
    try{await locked('late',async()=>{
      const late=get('late',{}), now=Date.now(), list=recent(), due=new Set(), checks=[];
      for(const c of list){
        const L=late[c.id]||(late[c.id]={t:c.messageAt}), retry=now-(L.tried||0)>=15000;
        if(!L.base&&now-c.messageAt<3*60000&&retry){L.tried=now;due.add(c.mint);}
        for(const d of LATE_AT){
          const t=c.messageAt+d*60000;if(L[d]||now<t)continue;
          if(now>t+5*60000)L[d]={missed:true};else if(retry||L.tried===now){L.tried=now;due.add(c.mint);checks.push([c,d]);}
        }
      }
      for(const [id,L] of Object.entries(late))if(now-L.t>48*3600000)delete late[id];
      const fresh=[];
      if(due.size){
        const res=await http(DEX+[...due].slice(0,30).join(',')), at=Date.now(), rows=Array.isArray(res.data)?res.data:null;
        if(rows)for(const c of list){
          if(!due.has(c.mint))continue;
          const s=VTCore.normalize(VTCore.selectPair(rows,c.mint),at,rows), L=late[c.id];
          if(!s?.marketCap)continue;
          if(!L.base&&at-c.messageAt<3*60000)L.base={mc:s.marketCap,at};
          for(const [cc,d] of checks){
            if(cc!==c)continue;
            const base=L.base?.mc||c.callMc, change=base>0?(s.marketCap/base-1)*100:null;
            const traded=s.buys5m==null&&s.sells5m==null?true:(s.buys5m||0)+(s.sells5m||0)>0;
            const grade=VTCore.lateGrade(change,traded);
            L[d]={at,mc:s.marketCap,change,traded,grade,rule:2};if(grade==='ABOVE')fresh.push([c,d,change]);
          }
        }
      }
      {const cur=get('late',{});for(const c of list)if(late[c.id])cur[c.id]=late[c.id];for(const [id,L] of Object.entries(cur))if(now-L.t>48*3600000)delete cur[id];set('late',cur);}
      if(!get('lateAlerts',false))return;
      for(const [c,d,change] of fresh){
        GM_notification({title:'VolTrak +'+d+' min · '+c.name,text:'Still above the call price ('+(change>=0?'+':'')+change.toFixed(0)+'%) and trading. Not a buy signal: see the backtest report. Click to open the coin.',timeout:15000,
          onclick:()=>showCoin(c.mint)});
        say('VolTrak. '+c.name+'. '+d+' minute check: above call price.');
      }
    });}finally{lateBusy=false;}
  }
  let lateSignature='';
  function renderLate(){
    const late=get('late',{}), now=Date.now(), list=calls().filter(c=>!c.historical&&!c.manual).sort((a,b)=>b.messageAt-a.messageAt).slice(0,20);
    const cell=(c,d)=>{
      const L=late[c.id]?.[d], due=c.messageAt+d*60000;
      if(L?.grade){const [k,t]=lateView(L);return [lateQuiet(L)||L.change==null?t.toLowerCase():(L.change>=0?'+':'−')+Math.abs(L.change).toFixed(0)+'%',k,t];}
      return [L?.missed||now>due+5*60000?'missed':now<due?'in '+Math.ceil((due-now)/60000)+'m':'checking…',null];
    };
    const age=t=>{const m=Math.floor((now-t)/60000);return m<60?m+'m':m<2880?Math.floor(m/60)+'h':Math.floor(m/1440)+'d';};
    const data=list.map(c=>[c,age(c.messageAt),...LATE_AT.map(d=>cell(c,d))]);
    const signature=JSON.stringify(data.map(([c,...r])=>[c.id,r]));if(signature===lateSignature)return;lateSignature=signature;
    if(!list.length){const p=document.createElement('p');p.className='note';p.textContent='Calls that arrive while this script runs show here. History calls are graded in the backtest report instead.';$('late').replaceChildren(p);return;}
    const box=document.createElement('div');box.className='mkt late';
    const add=(text,cls,go)=>{const d=document.createElement('span');d.textContent=text;if(cls)d.className=cls;if(go){d.title='Open the coin';d.onclick=go;}box.append(d);};
    ['Call','Age',...LATE_AT.map(d=>'+'+d+' min')].forEach((h,i)=>add(h,'h'+(i<2?' l':'')));
    for(const [c,time,...cells] of data){
      add(c.name,'go',()=>goCoin(c.mint));add(time,'l muted');
      for(const [t,k,full] of cells){if(!k){add(t,'pend');continue;}const d=document.createElement('span'),b=document.createElement('b');b.className='gp '+k;b.textContent=t;b.title=full+' '+t;d.append(b);box.append(d);}
    }
    $('late').replaceChildren(box);
  }
  const rpcUrl=()=>{const k=String(get('rpcKey','')||'').trim();return !k?null:/^https:\/\//i.test(k)?k:'https://mainnet.helius-rpc.com/?api-key='+encodeURIComponent(k);};
  function rpcCall(method,params){
    const url=rpcUrl();if(!url)return Promise.resolve({status:0,error:'no key'});
    return new Promise(resolve=>GM_xmlhttpRequest({method:'POST',url,headers:{'Content-Type':'application/json',Accept:'application/json'},data:JSON.stringify({jsonrpc:'2.0',id:'vt',method,params}),timeout:25000,
      onload:r=>{let d=null;try{d=JSON.parse(r.responseText);}catch(_){}resolve({status:r.status,data:d,error:d?.error?.message||(r.status!==200?'HTTP '+r.status:null)});},
      onerror:()=>resolve({status:0,error:'network error'}),ontimeout:()=>resolve({status:0,error:'timeout'})}));
  }
  let rpcSample=null;
  const txList=res=>(Array.isArray(res)?res:Array.isArray(res?.data)?res.data:Array.isArray(res?.transactions)?res.transactions:[])
    .map(x=>x?.meta?x:x?.transaction?.meta?{...x.transaction,blockTime:x.transaction.blockTime??x.blockTime,slot:x.transaction.slot??x.slot}:x);
  async function txWindow(mint,from,to,maxPages=40){
    const txs=[];let token=null,pages=0;
    do{
      const opt={transactionDetails:'full',sortOrder:'asc',limit:100,commitment:'confirmed',encoding:'jsonParsed',maxSupportedTransactionVersion:get('rpcTxVersion',1),filters:{blockTime:from==null?{lte:to}:{gte:from,lte:to},status:'succeeded'}};
      if(token)opt.paginationToken=token;
      let r=await rpcCall('getTransactionsForAddress',[mint,opt]);
      const want=+(String(r.error||'').match(/maxSupportedTransactionVersion\W+(\d+)/)?.[1]);
      if(Number.isFinite(want)&&want>opt.maxSupportedTransactionVersion&&want<10){set('rpcTxVersion',want);opt.maxSupportedTransactionVersion=want;r=await rpcCall('getTransactionsForAddress',[mint,opt]);}
      if(r.status===429){await sleep(2500);r=await rpcCall('getTransactionsForAddress',[mint,opt]);}
      if(r.error)return {txs,pages,error:r.error,truncated:true};
      const res=r.data?.result;
      txs.push(...txList(res));
      if(!rpcSample&&txs.length)rpcSample=txs.find(t=>t?.meta&&!t.meta.err)||txs[0];
      token=res?.paginationToken||null;pages++;await sleep(120);
    }while(token&&pages<maxPages);
    return {txs,pages,truncated:!!token};
  }
  async function backfillOne(c){
    const t=Math.floor(c.messageAt/1000), w=await txWindow(c.mint,t-300,t+180);
    if(w.error&&!w.txs.length)return {err:w.error};
    const rows=w.txs.flatMap(tx=>VTCore.txTrades(tx,c.mint,solUsd));
    const endOf=x=>x.txs.length?Number(x.txs[x.txs.length-1]?.blockTime)||0:0;
    let pxRows=rows, pxPages=0;
    if(w.truncated&&endOf(w)<t+125){
      const w2=await txWindow(c.mint,t-15,t+125);
      if(w2.error)return {err:w2.error};
      pxPages=w2.pages;pxRows=!w2.truncated||endOf(w2)>=t+125?w2.txs.flatMap(tx=>VTCore.txTrades(tx,c.mint,solUsd)):null;
    }
    const pp=pxRows&&VTCore.pricePath(pxRows,c.messageAt), rnd=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,v==null?null:+v.toPrecision(4)]));
    const per=rows.filter(r=>r.usd>0&&r.amount>0).map(r=>r.usd/r.amount).sort((a,b)=>a-b), med=per.length?per[per.length>>1]:null;
    for(const r of rows)if(r.usd==null){r.usd=med!=null?r.amount*med:0;r.sol=solUsd>0?r.usd/solUsd:null;}
    const pre=VTCore.botFlow(rows,c.messageAt-300000,c.messageAt), post=VTCore.botFlow(rows,c.messageAt,c.messageAt+120000);
    if(w.txs.length&&!rows.length)rpcSample=w.txs.find(t=>t?.meta&&!t.meta.err)||w.txs[0];
    return {v:3,px:pp?{pct:rnd(pp.pct),entry:rnd(pp.entry),n:pp.n}:null,pre:packBots(pre,!w.truncated),post:packBots(post,!w.truncated),txs:w.txs.length,trades:rows.length,pages:w.pages+pxPages,truncated:!!w.truncated,err:w.error||null};
  }
  async function testKey(){
    const st=$('rpc-status');if(!rpcUrl()){st.textContent='Add a key first.';return;}
    st.textContent='Testing…';await refreshSol();
    const c=btCandidates().filter(x=>Date.now()-x.messageAt>10*60000).sort((a,b)=>b.messageAt-a.messageAt)[0];
    if(!c){const r=await rpcCall('getSlot',[]);st.textContent=r.error?'Key error: '+r.error:'Key works (no past call to test the trade history on yet).';return;}
    const r=await backfillOne(c);
    const planHint=/method not found|not available|upgrade|your plan|paid plan/i.test(r.err||'')?' · this plan may not include getTransactionsForAddress':'';
    st.textContent=r.err?'Key error on '+c.name+': '+r.err+planHint
      :r.txs&&!r.trades?'Key works, but '+r.txs+' transactions on '+c.name+' gave 0 trades: press "Copy sample" and paste it to Claude.'
      :'Works: '+c.name+' · '+r.txs+' transactions → '+r.trades+' trades'+(r.truncated?' (window cut short)':'')+' · bots before the alert '+(r.pre.share??'—')+'%, first 2 min '+(r.post.share??'—')+'%';
    $('rpc-sample').hidden=!rpcSample;
  }
  let hbRunning=false,hbStop=false,hbNote='';
  async function runBackfill(){
    if(hbRunning){hbStop=true;hbNote='Stopping…';renderBt();return;}
    if(!rpcUrl()){hbNote='Add a Helius key in Settings first';renderBt();return;}
    hbRunning=true;hbStop=false;
    try{
      await refreshSol();
      const done=get('bt.done',{}), todo=btCandidates().filter(c=>done[c.id]==='ok'&&!(get('hb.'+c.id,null)?.v>=3)).sort((a,b)=>b.messageAt-a.messageAt);
      if(!todo.length){hbNote=btCandidates().some(c=>done[c.id]==='ok')?'Trades: every scored call already has them':'Score calls first: trades are added to scored calls';return;}
      for(let i=0;i<todo.length&&!hbStop;i++){
        hbNote='Reading trades: '+(i+1)+' of '+todo.length;renderBt();
        const r=await backfillOne(todo[i]);
        if(r.err){hbNote='Helius error on '+todo[i].name+': '+r.err+' (stopped; run again to retry)';return;}
        set('hb.'+todo[i].id,{...r,at:Date.now()});
      }
      hbNote=hbStop?'Trades: stopped; run again to continue':'Trades added (volume bots and the speed table): open the report';
    }finally{hbRunning=false;hbStop=false;renderBt();}
  }
  // Reduced RUG_LAG from 3000ms to 1200ms (Discord delivery already adds 2-5s; pendingSave catches any unindexed tx).
  const RUG_LAG=1200, RUG_SAVE_AFTER=20000, RUG_PAGES=25, RUG_LIVE_MS=2*3600000, RUG_SALE_MS=10*60000;
  const rugLive=new Map();
  let rugIdx=null, rugBusy=false, rcRunning=false, rcStop=false, rcNote='', rugRankCache={mint:null,ver:-1,rk:null,launch:null};
  const pctS=v=>v==null?'—':(v<1?v.toFixed(2):v<10?v.toFixed(1):v.toFixed(0))+'%', r2=v=>v==null?null:Math.round(v*100)/100;
  function callFor(mint){let best=null;for(const c of calls())if(c.mint===mint&&(!best||c.messageAt>best.messageAt))best=c;return best;}
  async function funderLookup(wallet,sec){
    if(!wallet)return null;
    const opt={transactionDetails:'full',sortOrder:'asc',limit:25,commitment:'confirmed',encoding:'jsonParsed',maxSupportedTransactionVersion:get('rpcTxVersion',1),filters:{status:'succeeded'}};
    if(sec!=null)opt.filters.blockTime={lte:sec};
    const r=await rpcCall('getTransactionsForAddress',[wallet,opt]);
    return r.error?{error:r.error}:VTCore.funderOf(txList(r.data?.result),wallet)||{funder:null};
  }
  async function rugPrograms(L,more=[]){
    const want=[...new Set([...L.S.atCall.holders,...VTCore.rugRanked(L.S,30)].map(h=>h[0]).concat(more))].filter(o=>o&&!L.checked.has(o)).slice(0,100);
    // An address without a private key is a curve, a pool, a vault or a lock: no need to ask, and asking would miss a pool's empty owner account.
    for(let i=want.length;i--;)if(!VTCore.onCurve(want[i])){L.checked.add(want[i]);L.prog.add(want[i]);want.splice(i,1);}
    if(!want.length){L.progErr=null;return;}
    const r=await rpcCall('getMultipleAccounts',[want,{encoding:'base64',dataSlice:{offset:0,length:0},commitment:'confirmed'}]), v=r.data?.result?.value;
    if(r.error||!Array.isArray(v)){L.progErr=r.error||'no result';return;}
    want.forEach((o,i)=>{L.checked.add(o);if(v[i]&&v[i].owner!==VTCore.SYSTEM_PROGRAM)L.prog.add(o);});
    L.progErr=null;
  }
  async function rugVerifyNow(L,quick=false){
    const S=L.S, startedAt=Date.now();
    L.verTried=startedAt;
    try{
      const [sup,big,dv]=await Promise.all([rpcCall('getTokenSupply',[L.mint,{commitment:'confirmed'}]),rpcCall('getTokenLargestAccounts',[L.mint,{commitment:'confirmed'}]),
        S.creator&&!quick?rpcCall('getTokenAccountsByOwner',[S.creator,{mint:L.mint},{encoding:'jsonParsed',commitment:'confirmed'}]):Promise.resolve({})]);
      const supply=+sup.data?.result?.value?.uiAmountString, accts=big.data?.result?.value;
      if(sup.error||big.error||!(supply>0)||!Array.isArray(accts)){L.verifyErr=sup.error||big.error||'no result';return;}
      const own=accts.length?await rpcCall('getMultipleAccounts',[accts.map(a=>a.address),{encoding:'jsonParsed',commitment:'confirmed'}]):{data:{result:{value:[]}}}, vals=own.data?.result?.value;
      if(own.error||!Array.isArray(vals)){L.verifyErr=own.error||'no owners';return;}
      const list=accts.map((a,i)=>({acct:a.address,owner:vals[i]?.data?.parsed?.info?.owner,amt:+a.uiAmountString})).filter(x=>x.owner&&x.amt>=0);
      const v=VTCore.rugVerify(S,list,supply);if(!v){L.verifyErr='no holders';return;}
      await rugPrograms(L,v.ranked.map(x=>x[0]));
      const dl=dv?.data?.result?.value, devAmt=Array.isArray(dl)?dl.reduce((t,x)=>t+(+x.account?.data?.parsed?.info?.tokenAmount?.uiAmountString||0),0):null;
      const slot=dv?.data?.result?.context?.slot??big.data?.result?.context?.slot??null;
      L.ver={...v,diff:quick?null:v.diff,at:Date.now(),startedAt,slot,devPct:devAmt==null||quick?null:100*devAmt/supply};L.verifyErr=null;
      if(!quick&&L.firstGap==null)L.firstGap=v.diff;
    }catch(e){L.verifyErr=String(e?.message||e).slice(0,100);}
  }
  // What a wallet holds now. When the history was too long to read, or did not match the chain, the rebuilt figure is worthless:
  // then the chain's list of largest accounts plus the trades seen since.
  const holdOf=(L,w)=>L.complete&&VTCore.holderTrust(true,L.ver?.diff??null)!=='mismatch'?Math.max(0,VTCore.rugHolding(L.S,w)):VTCore.heldAt(L.S,L.ver,w);
  const creatorOf=L=>VTCore.creatorCheck(L?.S,gmS.mint===L?.mint?gmS.G?.creator:null);
  const creatorOk=L=>VTCore.creatorUsable(creatorOf(L));
  function devKind(L,ev){
    if(ev.kind==='sale'||ev.to?.some(o=>L.prog.has(o)))return 'sale';
    return ev.to?.length&&ev.to.every(o=>L.checked.has(o)&&!L.prog.has(o))?'transfer':'out';
  }
  const DEV_VERB={sale:'sold',transfer:'moved',out:'sold or moved'};
  function noteDevWallets(L,evs){for(const ev of evs)if(devKind(L,ev)==='transfer'){L.devWallets=L.devWallets||new Set();for(const w of ev.to)L.devWallets.add(w);}}
  function rugRecord(call,L){
    const S=L.S, a=S.atCall, ok=!!L.atCallOk, f=L.funder, gap=L.firstGap??null, holders=VTCore.holderTrust(ok&&L.complete!==false,gap), cc=creatorOf(L), cOk=VTCore.creatorUsable(cc);
    const keep=ok&&holders!=='mismatch';
    return {v:3,done:true,t:call.messageAt,at:Date.now(),creator:S.creator,creatorCheck:cc,creatorVerified:cOk,createdAt:S.createSec!=null?S.createSec*1000:null,funder:cOk?f?.funder||null:null,funderSol:cOk?r2(f?.sol??null):null,
      top10:keep&&!L.progErr?r2(VTCore.rugTop(a.holders,S.supply,L.prog)):null,devPct:keep&&cOk?r2(a.devPct):null,devSold:keep&&cOk?a.devSold:null,devBuyPct:cOk?r2(S.devBuy):null,
      launchBuyers:cOk?S.launch.size:null,launchPct:cOk?r2(a.launch.bought):null,complete:ok,holders,holderGap:gap==null?null:r2(gap),txs:S.txs,pages:L.pages};
  }
  function saveRug(call,rec){
    set('rug.'+call.id,rec);
    if(!rec.done)return;
    const ids=get('rugIds',[]);
    if(!ids.includes(call.id)){ids.unshift(call.id);for(const old of ids.splice(2000))GM_deleteValue(PREFIX+'rug.'+old);set('rugIds',ids);}
    rugIdx=null;tgUpdate(call);
  }
  function rugIndex(){
    if(rugIdx)return rugIdx;
    const ids=typeof GM_listValues==='function'?GM_listValues().filter(k=>k.startsWith(PREFIX+'rug.')).map(k=>k.slice(PREFIX.length+4)):get('rugIds',[]);
    rugIdx=[];for(const id of ids){const r=get('rug.'+id,null);if(r?.done&&!r.empty&&r.creatorVerified!==false&&r.creatorCheck!=='conflict')rugIdx.push({id,t:r.t,creator:r.creator,funder:r.funder});}
    return rugIdx;
  }
  function rugSeen(id,t,creator,funder){
    let dev=0,fund=0;
    for(const x of rugIndex()){if(x.id===id||!(x.t<t))continue;if(creator&&x.creator===creator)dev++;if(funder&&x.funder===funder)fund++;}
    return {dev,fund};
  }
  async function rugCheck(c){
    const w=await txWindow(c.mint,null,Math.floor(Date.now()/1000),RUG_PAGES);
    if(w.error)return {err:w.error};
    const S=VTCore.rugScan(w.txs,c.mint,c.messageAt);
    if(!S.creator)return {v:3,done:true,empty:true,t:c.messageAt,at:Date.now(),complete:false,holders:'unchecked',pages:w.pages};
    const L={mint:c.mint,S,prog:new Set(),checked:new Set(),complete:!w.truncated,atCallOk:!w.truncated||S.crossed,pages:w.pages};
    await rugPrograms(L);
    if(L.complete)await rugVerifyNow(L);
    L.funder=S.verified?await funderLookup(S.creator,S.createSec):null;
    return rugRecord(c,L);
  }
  async function rugBuild(mint,call,tries=0){
    if(!rpcUrl()||rugLive.get(mint)?.building)return;
    const Q=rugQuickMap.get(mint), L={mint,call:call||null,S:null,prog:new Set(Q?.prog||[]),checked:new Set(Q?.checked||[]),status:'checking',at:Date.now(),startedAt:Date.now(),building:true,lastCatch:0,tries,alerted:{},noted:{}};
    rugLive.set(mint,L);soon();
    try{
      const w=await txWindow(mint,null,Math.floor(Date.now()/1000),RUG_PAGES);
      if(w.error){L.status='error';L.err=w.error;return;}
      const S=VTCore.rugScan(w.txs,mint,call?call.messageAt:Date.now());
      if(!S.creator){L.status='error';L.err='no transactions found for this coin yet';return;}
      L.S=S;L.complete=!w.truncated;L.atCallOk=!w.truncated||S.crossed;L.pages=w.pages;
      await rugPrograms(L,S.devSales.flatMap(e=>e.to||[]));
      await rugVerifyNow(L);
      L.funder=S.verified?await funderLookup(S.creator,S.createSec):null;
      noteDevWallets(L,S.devSales);
      if(live?.mint===mint)for(const t of live.trades)if(t.at>=(S.lastSec??0)*1000)rugFeed(L,t);
      L.status='ok';L.at=Date.now();L.lastCatch=Date.now();
      for(const ev of S.devSales)devAlert(L,ev);
      latMark(mint,'chain');
      if(call&&!call.manual&&!call.unverified&&!get('rug.'+call.id,null)?.done){if(S.crossed||Date.now()-call.messageAt>RUG_SAVE_AFTER)saveRug(call,rugRecord(call,L));else L.pendingSave=true;}
    }catch(e){L.status='error';L.err=String(e?.message||e).slice(0,120);}
    finally{L.building=false;soon();}
  }
  const rugQuickMap=new Map();
  async function rugQuick(mint){
    if(rugQuickMap.has(mint))return;
    const Q={mint,S:VTCore.rugState(mint),prog:new Set(),checked:new Set(),startedAt:Date.now()};Q.S.atCall={holders:[]};rugQuickMap.set(mint,Q);
    await rugVerifyNow(Q,true);
    if(Q.ver)latMark(mint,'chainQuick');
    soon();
  }
  function rugAuto(){
    if(!COIN||!current||!rpcUrl())return;
    const L=rugLive.get(current), c=callFor(current);
    if(!L&&c&&!c.historical&&!c.manual&&!c.unverified)rugQuick(current);
    if(L){if(L.status==='error'&&!L.building&&L.tries<2&&Date.now()-L.at>20000)rugBuild(current,L.call,L.tries+1);return;}
    if(!c||!c.historical&&!c.manual&&Date.now()-c.messageAt<RUG_LAG)return;
    rugBuild(current,c);
  }
  async function rugCatchUp(L){
    L.catching=true;
    try{
      const w=await txWindow(L.mint,L.S.lastSec,Math.floor(Date.now()/1000),5);
      if(w.error&&!w.txs.length){L.catchErr=w.error;return;}
      L.lastCatch=w.truncated?0:Date.now();L.catchOk=Date.now();
      L.catchErr=null;
      const evs=VTCore.rugCatch(L.S,w.txs);
      await rugPrograms(L,evs.flatMap(e=>e.to||[]));noteDevWallets(L,evs);
      for(const ev of evs)devAlert(L,ev);
      await rugVerifyNow(L);
      if(L.pendingSave&&L.call&&(L.S.crossed||Date.now()-L.call.messageAt>RUG_SAVE_AFTER)){L.pendingSave=false;L.atCallOk=L.complete||L.S.crossed;if(!get('rug.'+L.call.id,null)?.done)saveRug(L.call,rugRecord(L.call,L));}
    }finally{L.catching=false;soon();}
  }
  function rugCatchTick(){
    const L=current&&rugLive.get(current);
    if(!L?.S||L.status!=='ok'||L.catching||!rpcUrl()||document.hidden||Date.now()-L.startedAt>RUG_LIVE_MS)return;
    if(!L.complete){if(!L.verifying&&Date.now()-(L.verTried||0)>60000){L.verifying=true;rugVerifyNow(L).finally(()=>{L.verifying=false;soon();});}return;}
    const due=L.pendingSave&&L.call&&Date.now()-L.call.messageAt>RUG_SAVE_AFTER&&Date.now()-L.lastCatch>5000;
    // Trades arriving live already feed dev sales, so the chain is re-read every 2 min; without a live feed, every 20 s.
    // Live = GMGN's socket, or on pump.fun the trade list read every few seconds with no hole in the last 2 min.
    const feedAt=Math.max(VTLive.lastFrame(),live.mint===L.mint&&Date.now()-(live.gapAt||0)>120000?live.at:0);
    if(!due&&Date.now()-L.lastCatch<(Date.now()-feedAt<15000?120000:20000))return;
    rugCatchUp(L);
  }
  function rugFeed(L,t){
    if(!L?.S||!t)return null;
    return VTCore.rugTrade(L.S,{wallet:t.wallet,side:t.side,tokens:VTCore.tradeTokens(t),hash:t.hash,at:t.at});
  }
  function devAlert(L,ev){
    const S=L.S, key=ev.sig||String(ev.at);
    if(!ev||L.alerted[key]||!creatorOk(L))return;
    L.alerted[key]=1;
    const since=L.call&&!L.call.historical&&!L.call.manual?L.call.messageAt:L.startedAt;
    if(!(ev.at>=since-1000)||Date.now()-ev.at>RUG_SALE_MS)return;
    const left=L.complete?100*Math.max(0,VTCore.rugHolding(S,S.creator))/S.supply:null, out=left!=null&&left<VTCore.RUG.outFrac*100, kind=devKind(L,ev);
    if(kind==='transfer')return;   // moved, not sold: that wallet now counts as the dev's
    const name=L.call?.name||L.mint.slice(0,4)+'…'+L.mint.slice(-4);
    const text='Dev '+DEV_VERB[kind]+' '+pctS(100*ev.amt/S.supply)+' of supply'+(left==null?'':out?'. The dev wallet is empty.':', '+pctS(left)+' left');
    const outNow=out&&!L.noted.out;if(out)L.noted.out=1;
    teamPing(L.mint,name,text,outNow);
  }
  // Dev and insider sales only sound an alarm while one team holds half of the coin or more (or did until 3 min ago):
  // smaller sales changed nothing in the 5.3 test. Once per 2 min and coin, plus once when the dev wallet is empty.
  function teamPing(mint,name,text,force){
    const now=Date.now(), T=vx.team;
    if(T?.mint!==mint||!(now-T.redAt<180000))return;
    if(mint===current)flash();
    T.toldAt=now;
    if(!force&&T.pingAt&&now-T.pingAt<120000)return;
    T.pingAt=now;
    GM_notification({title:'The team is selling · '+name,text,timeout:10000});
    if(callFor(mint)&&get('tgDev',true)&&tgReady())tgSend('The team is selling: '+name+'\n'+text+'\n'+coinLink(mint));
  }
  // The bar turned to "the team is selling" by data that came after the sale (who the wallet is, what the team holds): the sale
  // itself could not ping. Sales from before the call, or before this page was opened, are on the bar and need no ping.
  function teamRed(c,ls,now){
    const T=vx.team, since=c&&!c.historical&&!c.manual?c.messageAt:live.since;
    if(T?.mint===current&&ls.soldAt>Math.max(since-1000,T.toldAt||0))teamPing(current,c?.name||current.slice(0,4)+'…'+current.slice(-4),ls.adj.hard[0]);
  }
  const rugDue=(r,now)=>!r||(!r.done&&(r.pending?now-r.pending>90000:(r.tries||0)<3&&now-(r.failedAt||0)>30000));
  async function rugTick(){
    if(rugBusy||!rpcUrl()||rcRunning)return;
    if(COIN?!isReceiver:receiverAlive(receiver()))return;
    const now=Date.now(), due=calls().filter(c=>!c.historical&&!c.manual&&!c.unverified&&now-c.messageAt>=RUG_LAG&&now-c.messageAt<15*60000&&!(COIN&&c.mint===current)&&rugDue(get('rug.'+c.id,null),now));
    if(!due.length)return;
    const c=due.sort((a,b)=>b.messageAt-a.messageAt)[0], prev=get('rug.'+c.id,null);
    rugBusy=true;
    try{
      set('rug.'+c.id,{pending:now,tries:prev?.tries||0});
      const r=await rugCheck(c);
      if(r.err)set('rug.'+c.id,{failedAt:Date.now(),tries:(prev?.tries||0)+1,err:r.err});else saveRug(c,r);
    }catch(e){set('rug.'+c.id,{failedAt:Date.now(),tries:(prev?.tries||0)+1,err:String(e?.message||e).slice(0,120)});}
    finally{rugBusy=false;}
  }
  async function runRugBackfill(){
    if(rcRunning){rcStop=true;rcNote='Stopping…';renderBt();return;}
    if(!rpcUrl()){rcNote='Add a Helius key in Settings first';renderBt();return;}
    rcRunning=true;rcStop=false;
    try{
      const done=get('bt.done',{}), todo=btCandidates().filter(c=>done[c.id]==='ok'&&!(get('rug.'+c.id,null)?.v>=3)).sort((a,b)=>b.messageAt-a.messageAt);
      if(!todo.length){rcNote=btCandidates().some(c=>done[c.id]==='ok')?'Rug checks: every scored call already has one':'Score calls first: rug checks are added to scored calls';return;}
      for(let i=0;i<todo.length&&!rcStop;i++){
        rcNote='Rug checks: '+(i+1)+' of '+todo.length;renderBt();
        const r=await rugCheck(todo[i]);
        if(r.err){rcNote='Helius error on '+todo[i].name+': '+r.err+' (stopped; run again to retry)';return;}
        saveRug(todo[i],r);
      }
      rcNote=rcStop?'Rug checks: stopped; run again to continue':'Rug checks added: open the report';
    }finally{rcRunning=false;rcStop=false;renderBt();}
  }
  function rugRisks(now){
    const L=current&&rugLive.get(current), S=L?.S;
    if(!S||!creatorOk(L)||!S.devSales.length)return [];
    const last=S.devSales[S.devSales.length-1];
    if(!(now-(last.at||0)<RUG_SALE_MS))return [];
    const total=100*S.devSales.reduce((t,x)=>t+x.amt,0)/S.supply, left=L.complete?100*Math.max(0,VTCore.rugHolding(S,S.creator))/S.supply:null;
    const kinds=new Set(S.devSales.map(e=>devKind(L,e))), verb=kinds.size===1?DEV_VERB[[...kinds][0]]:'sold or moved';
    return ['Dev '+verb+' '+pctS(total)+' of supply'+(S.devSales.length>1?' in '+S.devSales.length+' transactions':'')+' · last '+sinceText(now-last.at).slice(1)+' ago'+(left==null?'':left<VTCore.RUG.outFrac*100?' · dev wallet empty':' · '+pctS(left)+' left')];
  }
  function rugView(c,now){
    const L=rugLive.get(current), isCall=!!c&&!c.manual;
    if(!rpcUrl())return {wait:'add a Helius key for chain checks',noKey:true};
    const Q=rugQuickMap.get(current), qTop=Q?.ver&&now-Q.ver.at<=300000&&!Q.progErr?VTCore.rugTop(Q.ver.ranked,Q.ver.supply,Q.prog):null;
    if(!L?.S&&qTop!=null){
      const base={detail:{top10:'≈'+pctS(qTop)+' (chain, provisional)'},titles:{top10:'Read from the chain’s 20 largest accounts at once; the full check (dev, launch block, funder) follows.'},src:'chain provisional',
        gradeIn:{top10:qTop,top10Approx:true},quick:true};
      if(L?.status==='checking')return {...base,busy:true,wait:'reading the history '+Math.round((now-L.startedAt)/1000)+'s'};
      if(!L)return {...base,busy:true,wait:'history in '+Math.max(0,Math.ceil((RUG_LAG-(now-(callFor(current)?.messageAt||now)))/1000))+'s'};
    }
    if(!L?.S){
      if(L?.status==='checking')return {busy:true,wait:'reading the chain '+Math.round((now-L.startedAt)/1000)+'s'};
      if(L?.status==='error')return {wait:'chain check failed: '+L.err+(L.tries<2?' · retrying':''),retry:L.tries>=2};
      if(c&&!c.historical&&!c.manual&&now-c.messageAt<RUG_LAG)return {busy:true,wait:'chain check in '+Math.ceil((RUG_LAG-(now-c.messageAt))/1000)+'s'};
      if(c)return {busy:true,wait:'starting the chain check'};
      return {wait:'not a VolTrak call',manual:true};
    }
    const S=L.S, sup=L.ver?.supply||S.supply, a=S.atCall, cc=creatorOf(L), cOk=VTCore.creatorUsable(cc);
    if(rugRankCache.mint!==current||rugRankCache.ver!==S.ver)rugRankCache={mint:current,ver:S.ver,rk:VTCore.rugRanked(S,40),launch:VTCore.rugLaunch(S)};
    const verified=!!L.ver&&now-L.ver.at<=300000, trustNow=VTCore.holderTrust(!!L.complete,L.ver?.diff??null);
    const chainAt=L.catchOk||L.at||0, rebuildNow=trustNow==='verified'&&now-chainAt<=300000;
    const topNow=L.progErr?null:verified?VTCore.rugTop(L.ver.ranked,sup,L.prog):rebuildNow?VTCore.rugTop(rugRankCache.rk,S.supply,L.prog):null;
    const callTrust=VTCore.holderTrust(!!L.atCallOk&&!!L.complete,L.firstGap??null);
    const topCall=isCall&&L.atCallOk&&!L.progErr&&callTrust!=='mismatch'?VTCore.rugTop(a.holders,S.supply,L.prog):null;
    const sales=S.devSales, lastSale=sales[sales.length-1], recent=!!lastSale&&now-(lastSale.at||0)<RUG_SALE_MS;
    const devNow=!cOk?null:verified?VTCore.devNowVerified(L.ver,S.devFlows,sup):rebuildNow?100*Math.max(0,VTCore.rugHolding(S,S.creator))/S.supply:null;
    // Holdings of wallets to which the dev transferred tokens (blocks fake "0% DS" spoofing!).
    const devSidePct=cOk&&L.devWallets?.size&&sup>0?[...L.devWallets].reduce((t,w)=>t+100*holdOf(L,w)/sup,0):0;
    const devCall=cOk&&isCall&&L.atCallOk&&callTrust!=='mismatch'?a.devPct:null;
    const soldPct=100*sales.reduce((t,x)=>t+x.amt,0)/sup, out=devNow!=null&&devNow<VTCore.RUG.outFrac*100&&sales.length>0;
    const ln=rugRankCache.launch, n=cOk?ln.wallets:null;
    const f=L.funder, seen=f?.funder?rugSeen(isCall?c.id:null,isCall?c.messageAt:Infinity,S.creator,f.funder):{dev:0,fund:0};
    const kinds=new Set(sales.map(e=>devKind(L,e))), verb=kinds.size===1?DEV_VERB[[...kinds][0]]:'sold or moved';
    const callNote=v=>v==null?null:'call '+pctS(v)+', not scored';
    const detail={
      top10:topNow!=null?pctS(topNow)+(topCall!=null&&Math.abs(topNow-topCall)>=1?' (call '+pctS(topCall)+')':''):callNote(topCall),
      dev:devNow!=null?(out&&devSidePct<=0.5?'empty · '+verb+' '+pctS(soldPct):pctS(devNow)+(devSidePct>0.5?' + '+pctS(devSidePct)+' side':'')+(sales.length?' · '+verb+' '+pctS(soldPct)+(lastSale.at?' '+sinceText(now-lastSale.at).slice(1)+' ago':''):'')):callNote(devCall),
      launch:n==null?null:n+' wallet'+(n===1?'':'s')+(n?' · hold '+pctS(ln.held):''),
      repeat:!cOk?null:f?.error?null:!f?.funder?'no funder found':seen.dev?'same dev':seen.fund?'funder seen '+seen.fund+'×':'new'};
    const creatorTxt={confirmed:'Dev wallet (confirmed on-chain + GMGN) ',pump:'Dev wallet (declared in pump.fun’s creation instruction) ',payer:'Fee payer of creation (awaiting GMGN confirmation) ',conflict:'Creator CONFLICT: GMGN names a different creator than pump.fun’s instruction ',none:'Creator NOT verified (no initializeMint in the first transaction) '}[cc];
    const titles={dev:creatorTxt+S.creator+(S.devBuy!=null&&cOk?' · bought '+pctS(S.devBuy)+' at launch':'')+(L.devWallets?.size?' · moved tokens to '+L.devWallets.size+' wallet(s), counted as dev wallets':'')
        +(verified?' · balance from the chain, read '+sinceText(now-L.ver.at).slice(1)+' ago':''),
      launch:'Wallets besides the dev that bought in the launch block: bought '+pctS(ln.bought)+', hold '+pctS(ln.held)+(ln.sold?', '+ln.sold+' dumped':''),
      repeat:f?.funder?'First wallet to send the dev SOL: '+f.funder+(f.sol!=null?' ('+f.sol.toFixed(2)+' SOL)':''):'',
      top10:'Ten largest holders that are not the bonding curve, a pool or another program account. '+(verified?'From the chain’s own largest accounts, read '+sinceText(now-L.ver.at).slice(1)+' ago.':rebuildNow?'Rebuilt from the coin’s transactions (matched the chain when last compared).':'No current figure.')
        +(L.ver?.diff!=null?' Latest rebuild gap: '+pctS(L.ver.diff)+' of supply.':'')};
    const src=verified?'chain verified':rebuildNow?'chain rebuilt':!L.complete?'chain: at the call':'chain not current';
    const note=[L.catchErr?'Chain catch-up failed: '+L.catchErr+'.':'',L.verifyErr?'Holder check failed: '+L.verifyErr+'.':'',
      !cOk?(cc==='conflict'?'GMGN names a different creator than the chain':cc==='payer'?'Creator is fee payer (awaiting GMGN match)':'Creator not verified')+': chain dev, launch block and funder checks are off for this coin.':'',
      trustNow==='mismatch'?'Rebuilt holders were off by '+pctS(L.ver.diff)+' of supply; only the chain’s own figures are used.':'',
      !L.building&&!verified&&!rebuildNow?'No current chain figures (last read over 5 min ago or not matched): top 10 and dev % are not scored.':''].filter(Boolean).join(' ');
    return {S,L,src,note,detail,titles,unverified:[...(cOk?[]:[cc==='payer'?'dev from the fee payer only':'creator not verified']),...(trustNow==='unchecked'&&!verified&&!L.building?['holders not checked against the chain']:[])],conflict:cc==='conflict'?['GMGN names a different creator']:[],
      busy:!!L.building,stale:!L.building&&!verified&&!rebuildNow?['chain figures over 5 min old']:[],gradeIn:{top10:topNow,top10Approx:verified&&topNow!=null,devPct:devNow,devSidePct,devSoldRecent:cOk&&recent&&[...sales].reverse().some(e=>now-(e.at||0)<RUG_SALE_MS&&devKind(L,e)!=='transfer'),devSoldRecentPct:cOk?VTCore.devSoldNet(S,now,RUG_SALE_MS,e=>devKind(L,e)==='transfer'):null,devSaleAt:cOk&&[...sales].reverse().find(e=>devKind(L,e)!=='transfer')?.at||null,devSoldBefore:cOk&&sales.length>0,devSoldAt:cOk&&lastSale?.at||null,
      sameDev:cOk&&f?.funder?seen.dev>0:null,funderSeen:cOk&&f?.funder?seen.fund:null,launchBuyers:n,chainFeeSol:S.feeSol>0?S.feeSol:(L.complete?0:null),chainFeeComplete:!!L.complete}};
  }
  const GMX={fast:5000,slow:15000,fastFor:180000};
  const GM_MAX=60000;
  const GM_PARTS={stat:'token stats',holderStat:'holder tags',topBuyers:'first buyers',info:'token info',holders:'holder list'};
  const apiFields={}, noAddr=v=>String(v).replace(/0x[0-9a-fA-F]{40,64}|[1-9A-HJ-NP-Za-km-z]{32,44}/g,'<addr>');
  function apiNote(k,data){
    if(apiFields[k])return;
    const keys=apiFields[k]=[];
    const walk=(o,pre,d)=>{const x=Array.isArray(o)?o[0]:o;if(!x||typeof x!=='object'||d>3)return;
      for(const [key,v] of Object.entries(x).slice(0,150)){if(keys.length>=400)return;const path=pre+noAddr(key);keys.push(v!==null&&typeof v==='object'?path+(Array.isArray(v)?'[]':'{}'):path+'='+noAddr(v).slice(0,24));walk(v,path+'.',d+1);}};
    walk(data?.data,'',0);
  }
  const apiPaths=()=>{const m={};try{for(const e of performance.getEntriesByType('resource')){const u=new URL(e.name);if(!/(^|\.)gmgn\.ai$/.test(u.hostname)||!/^\/(api|vas|defi|tapi)\//.test(u.pathname))continue;const p=noAddr(u.pathname);m[p]=(m[p]||0)+1;}}catch(_){}return m;};
  let gmS={mint:null,G:null,at:0,tried:0,opened:0,busy:false,err:null,pauseTill:0,hist:[],held:[],roles:new Map(),group:null,parts:{},view:null};
  function gmReset(mint){gmS={mint,G:null,at:0,tried:0,opened:Date.now(),busy:false,err:null,pauseTill:gmS.pauseTill||0,hist:[],held:[],roles:new Map(),group:null,parts:{},view:null};}
  const CURVE_DEX=/^(pump\.?fun|(raydium[-_ ]?)?launchlab)$/i;   // DEX Screener's names for a coin still on its launch curve
  const gmFb=()=>({price:curPrice(),supply:rugLive.get(current)?.ver?.supply||rugLive.get(current)?.S?.supply||null,
    migrated:snapshot?.dex?!CURVE_DEX.test(snapshot.dex):null,createdAt:rugLive.get(current)?.S?.createSec?rugLive.get(current).S.createSec*1000:null});
  function gmFresh(now=Date.now()){
    if(gmS.mint!==current)return null;
    const fresh=Object.entries(gmS.parts).filter(([,v])=>now-v.at<=GM_MAX);
    if(!fresh.length)return null;
    const fb=!gmS.parts.info||now-gmS.parts.info.at>GM_MAX?gmFb():null;
    const key=fresh.map(([k,v])=>k+v.at).join('|')+(fb?'|'+(fb.price||0)+':'+(fb.migrated??'')+':'+(fb.createdAt||0):'');
    if(gmS.view?.key!==key)gmS.view={key,G:VTCore.gmgnParse(Object.fromEntries(fresh.map(([k,v])=>[k,v.data])),fb)};
    return gmS.view.G;
  }
  const gmStale=(now=Date.now())=>gmS.mint!==current?[]:Object.entries(gmS.parts).filter(([,v])=>now-v.at>GM_MAX).map(([k,v])=>'GMGN '+GM_PARTS[k]+' '+Math.round((now-v.at)/1000)+'s old');
  // On gmgn.ai the page's own session asks (a plain same-site request). On pump.fun the same address would hit pump.fun,
  // so the request goes out through Tampermonkey to gmgn.ai instead. Nothing is disguised: if GMGN refuses a request
  // that does not come from its own page, gmS.err says so and the panel carries on with chain and DEX data.
  function gmGet(path,opt={}){
    const done=(resolve,status,text)=>{let j=null;try{j=JSON.parse(text);}catch(_){}
      resolve(status===429||status===403?{limited:true,status}:j&&j.code===0?{data:j}:{status,error:j?.message||'HTTP '+status});};
    const viaTM=resolve=>GM_xmlhttpRequest({method:opt.method||'GET',url:'https://gmgn.ai'+path,headers:{Accept:'application/json',...(opt.headers||{})},data:opt.body,timeout:8000,
      onload:r=>done(resolve,r.status,r.responseText),onerror:()=>resolve({error:'network error'}),ontimeout:()=>resolve({error:'timeout'})});
    return new Promise(resolve=>{
      if(!GMGN){viaTM(resolve);return;}
      const ctl=typeof AbortController!=='undefined'?new AbortController():null, t=setTimeout(()=>ctl?.abort(),8000);
      fetch(path,{credentials:'include',...opt,signal:ctl?.signal}).then(r=>r.text().then(x=>done(resolve,r.status,x)))
        .catch(()=>viaTM(resolve))
        .finally(()=>clearTimeout(t));
    });
  }
  async function gmPull(mint){
    gmS.busy=true;gmS.tried=Date.now();
    const b='/sol/'+mint, reqs={stat:gmGet('/api/v1/token_stat'+b),holderStat:gmGet('/vas/api/v1/token_holder_stat'+b),topBuyers:gmGet('/api/v1/tokens/top_buyers'+b),
      info:gmGet('/api/v1/mutil_window_token_info',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({chain:'sol',addresses:[mint]})}),
      holders:gmGet('/vas/api/v1/token_holders'+b+'?limit=100&orderby=amount_percentage&direction=desc')};
    let ok=0, limited=false, refused=false, firstErr=null;
    await Promise.all(Object.entries(reqs).map(([k,pr])=>pr.then(r=>{
      if(gmS.mint!==mint)return;
      if(r.limited){limited=true;if(r.status===403)refused=true;return;}
      if(!r.data){firstErr=firstErr||r.error;return;}
      ok++;const at=Date.now();gmS.parts[k]={data:r.data,at};gmS.at=at;try{apiNote(k,r.data);}catch(_){}
      gmS.G=VTCore.gmgnParse(Object.fromEntries(Object.entries(gmS.parts).map(([q,v])=>[q,v.data])),gmFb());
      if(k==='stat')gmS.held=[...gmS.held.filter(x=>at-x.at<=RUG_SALE_MS),{at,devPct:gmS.G.devPct,devTeamPct:gmS.G.devTeamPct}];
      if(k==='stat'&&gmS.G.holders!=null){gmS.hist.push({t:at,h:gmS.G.holders});gmS.hist=gmS.hist.filter(x=>at-x.t<=15*60000);}
      latMark(mint,'gmgn');soon();
    }).catch(e=>{firstErr=firstErr||String(e?.message||e).slice(0,80);})));
    if(gmS.mint===mint){
      if(limited)gmS.pauseTill=Date.now()+60000;
      gmS.err=!ok?(limited?(refused&&!GMGN?'GMGN refused this page’s request (403), paused 60s. Open gmgn.ai once in this browser, then reload; if it keeps refusing, set Settings → “Open coins on” to GMGN':'GMGN rate limit: paused 60s'):'GMGN data unavailable ('+(firstErr||'no data')+')'):ok<5?(5-ok)+' of 5 GMGN reads failed this round'+(!reqs.holders||!gmS.parts.holders||Date.now()-gmS.parts.holders.at>GM_MAX?' (holder list missing: insider bag unknown)':''):null;
    }
    gmS.busy=false;soon();
  }
  function gmTick(){
    if(!COIN||!current||!get('gmOn',true))return;
    if(gmS.mint!==current)gmReset(current);
    if(gmS.busy||Date.now()<gmS.pauseTill||idle())return;
    const c=callFor(current), since=Math.min(Date.now()-gmS.opened,c&&!c.historical?Date.now()-c.messageAt:Infinity);
    if(gmS.tried&&Date.now()-gmS.tried<(since<GMX.fastFor?GMX.fast:GMX.slow))return;
    gmPull(current);
  }
  function gmGroup(){
    const L=rugLive.get(current), S=L?.S, extra=[], pct=w=>S?.supply?100*holdOf(L,w)/S.supply:0;
    if(S&&creatorOk(L)){
      const verDev=L.ver&&Date.now()-L.ver.at<=300000?VTCore.devNowVerified(L.ver,S.devFlows,L.ver.supply):null;
      extra.push({w:S.creator,role:'dev',pct:verDev??pct(S.creator)});
      for(const [w] of S.launch)extra.push({w,role:'launch block',pct:pct(w)});
      for(const w of L.devWallets||[])extra.push({w,role:'dev wallet',pct:pct(w)});
    }
    const G=gmFresh();
    gmS.group=G||extra.length?VTCore.insiderGroup(G,extra):null;
    if(gmS.mint===current)for(const [w,v] of gmS.group?.wallets||[])gmS.roles.set(w,v.role);
    return gmS.group;
  }
  // The insider role of a wallet, as far as known by now. Roles are remembered: whoever sells out leaves GMGN's holder list.
  function roleOf(w,L){
    const r=gmS.roles.get(w)||(w===L?.S?.creator||w===gmS.G?.creator?'dev':L?.S?.launch.has(w)?'launch block':null);
    if(r)return r;
    const tag=VTCore.roleOfTags(live.prof.get(w)?.tokenTags);
    return tag&&(!gmS.G?.listed||/^(dev team|insider|entrapment)$/i.test(tag))?tag:null;
  }
  // Every trade of an insider in the last 10 min, also the ones made before this page was opened.
  function insiderTrades(mint,now=Date.now()){
    if(!mint||live.mint!==mint||gmS.mint!==mint)return [];
    const L=rugLive.get(mint), sup=gmS.G?.supply||L?.ver?.supply||L?.S?.supply, roles=new Map(), out=[];
    if(sup>0)for(const t of live.log){
      if(now-t.at>RUG_SALE_MS)continue;
      let role=roles.get(t.w);if(role===undefined)roles.set(t.w,role=roleOf(t.w,L));
      if(role)out.push({at:t.at,w:t.w,role,side:t.side,pct:100*t.tok/sup});
    }
    return out;
  }
  const latSeen=new Set();
  function latMark(mint,field){
    if(!COIN||!mint)return;
    const c=callFor(mint);if(!c||c.historical||c.manual||c.unverified||Date.now()-c.messageAt>15*60000)return;
    const seen=c.id+'|'+field;if(latSeen.has(seen))return;latSeen.add(seen);
    const k='lat.'+c.id, had=get(k,null), r=had||{t:c.messageAt};if(r[field])return;r[field]=Date.now();set(k,r);
    if(!had)try{for(const key of GM_listValues())if(key.startsWith(PREFIX+'lat.')&&Date.now()-(GM_getValue(key,null)?.t||0)>48*3600000)GM_deleteValue(key);}catch(_){}
  }
  const LAT_STAGES=[['detected','Seen on Discord'],['handoff','Coin tab got it'],['open','Coin page open'],['feed','First live trade'],['gmgn','First GMGN data'],['chainQuick','Chain top 10'],['grade','First grade'],['chain','Full chain check'],['quote','Exit quote'],['tg','Telegram ping']];
  let speedCache={at:0,rows:null};
  function speedRows(){
    if(Date.now()-speedCache.at<3000&&speedCache.rows)return speedCache.rows;
    const list=calls().filter(c=>!c.historical&&!c.manual&&!c.unverified).sort((a,b)=>b.messageAt-a.messageAt).slice(0,20), vals=Object.fromEntries(LAT_STAGES.map(([k])=>[k,[]]));
    for(const c of list){
      const r=get('lat.'+c.id,null)||{}, tgr=get('tg.'+c.id,null);
      const at={...r,detected:c.receivedAt,tg:tgr?.at};
      for(const [k] of LAT_STAGES)if(at[k]>0&&at[k]>=c.messageAt-5000)vals[k].push((at[k]-c.messageAt)/1000);
    }
    const med=a=>{const s=[...a].sort((x,y)=>x-y);return s.length?s.length%2?s[s.length>>1]:(s[s.length/2-1]+s[s.length/2])/2:null;};
    speedCache={at:Date.now(),rows:LAT_STAGES.map(([k,l])=>({k,l,n:vals[k].length,med:med(vals[k]),max:vals[k].length?Math.max(...vals[k]):null})),n:list.length};
    return speedCache.rows;
  }
  function renderSpeed(){
    const box=$('speed');if(!box)return;
    const rows=speedRows(), f=v=>v==null?'n/a':v<10?v.toFixed(1)+'s':Math.round(v)+'s', cells=[];
    for(const r of rows){if(!r.n)continue;cells.push(node('span','l',r.l),node('span','',f(r.med)),node('span','',f(r.max)));}
    box.replaceChildren(...(cells.length?[node('span','h','Stage'),node('span','h','Median'),node('span','h','Slowest'),...cells]:[node('span','l','No live calls timed yet')]));
  }
  const JUP='https://lite-api.jup.ag/swap/v1/quote', WSOL=VTCore.WSOL_MINT;
  let jupS={mint:null,at:0,tried:0,busy:false,res:null};
  const allInOf=jr=>jr?.roundTrip==null?null:Math.max(0,jr.roundTrip)+2*Math.max(0,+get('feePct',1)||0)+200*Math.max(0,+get('feeSol',0)||0)/jr.size;
  async function jupTick(){
    if(!COIN||!current||!get('jupOn',true)||jupS.busy||idle())return;
    if(jupS.mint!==current)jupS={mint:current,at:0,tried:0,busy:false,res:null};
    if(Date.now()-jupS.tried<15000)return;
    const mint=current, size=Math.max(0.001,+get('tradeSol',0.1)||0.1), lam=Math.round(size*1e9);
    jupS.busy=true;jupS.tried=Date.now();
    try{
      const buy=await http(JUP+'?inputMint='+WSOL+'&outputMint='+mint+'&amount='+lam+'&slippageBps=2500');
      let res;
      if(!(buy.data?.outAmount>0))res={noRoute:'buy',status:buy.status};
      else{
        const sell=await http(JUP+'?inputMint='+mint+'&outputMint='+WSOL+'&amount='+buy.data.outAmount+'&slippageBps=2500');
        res=sell.data?.outAmount>0?{roundTrip:100*(1-sell.data.outAmount/lam),size,route:[...new Set([...(buy.data.routePlan||[]),...(sell.data.routePlan||[])].map(r=>r.swapInfo?.label).filter(Boolean))].join(', ')}:{noRoute:sell.status===400?'sell':'error',status:sell.status};
      }
      if(jupS.mint===mint){
        // A request that failed says nothing about the coin, so it changes nothing. "No sell route" goes away only when selling works again.
        const was=jupS.res, failed=res.noRoute==='error'||res.noRoute==='buy'&&res.status!==400;
        if(was?.noRoute==='sell'?res.roundTrip!=null||res.noRoute==='sell':!(failed&&was))jupS.res={...res,at:Date.now()};
        jupS.at=Date.now();if(res.roundTrip!=null)latMark(mint,'quote');
      }
    }finally{jupS.busy=false;soon();}
  }
  let rcS={mint:null,at:0,busy:false,res:null};
  async function rcTick(){
    if(!COIN||!current||!get('rcOn',true)||rcS.busy)return;
    if(rcS.mint===current&&Date.now()-rcS.at<300000)return;
    rcS={mint:current,at:Date.now(),busy:true,res:rcS.mint===current?rcS.res:null};const mint=current;
    try{const r=await http('https://api.rugcheck.xyz/v1/tokens/'+mint+'/report/summary');if(rcS.mint===mint)rcS.res=r.data&&Array.isArray(r.data.risks)?{risks:r.data.risks,score:r.data.score_normalised??null}:{err:r.status||'no answer'};}
    finally{rcS.busy=false;soon();}
  }
  function gmOnTrade(t,mint){
    logTrade(t);
    if(t.side!=='sell'||gmS.mint!==mint||!roleOf(t.wallet,rugLive.get(mint)))return;
    const ex=VTCore.exitStats(insiderTrades(mint),Date.now());
    if(ex.coordinated)teamPing(mint,callFor(mint)?.name||mint.slice(0,4)+'…'+mint.slice(-4),ex.wallets+' insider wallet'+(ex.wallets===1?'':'s')+' sold '+pctS(ex.pct)+' of supply in 2 min ('+ex.roles.join(', ')+')');
  }
  // ============ Verdict bar, SOL fees and the live score ============
  const vxOn=()=>get('vxOn',true);
  let vx={mint:null,key:'',scan:null,traps:null,trapsAt:0,dexAt:0,dex:null,said:null,saidRed:null,shieldOff:null,team:null}, boosts={at:0,rows:null}, regime={at:0}, domFee={mint:null,at:0,val:null};
  function readDomFeeSol(now){
    if(!GMGN||!current||typeof document==='undefined')return null;
    if(domFee.mint===current&&now-domFee.at<3000)return domFee.val;
    let val=null;
    try{
      const numOf=s=>{const m=String(s||'').replace(/,/g,'').match(/(?:Fees?\s*(?:Paid)?|Global\s*Fees?|Total\s*Fees?|\bF)\s*:?\s*([\d.]+)\s*(K)?(?:\s*SOL)?(?=\s|$)(?!\s*%)/i);return m?+m[1]*(m[2]?1e3:1):null;};
      for(const el of document.querySelectorAll('[title*="Fee" i],[aria-label*="Fee" i]')){
        if(el.closest('#vts-root,#vts-dock,button,input,label'))continue;
        const t=(el.getAttribute('title')||el.getAttribute('aria-label')||'')+' '+(el.textContent||'');
        if(!/(?:total|global)\s*fees?|fees?\s*paid/i.test(t)||/\$|%/.test(el.textContent||''))continue;
        const v=numOf(t)??VTCore.number((el.textContent||'').replace(/[^0-9.]/g,''));
        if(v!=null&&v>=0&&v<1e5){val=v;break;}
      }
      if(val==null){
        for(const el of document.querySelectorAll('header span,header div,[class*="header" i] span,[class*="stat" i] span')){
          if(el.children.length>2||el.closest('#vts-root,#vts-dock,button,input,label,table'))continue;
          const s=(el.textContent||'').replace(/\s+/g,' ').trim();
          if(s.length>22||/\$|%/.test(s))continue;
          const m=s.match(/^(?:Fees?\s*:?\s*|F\s+)([\d.]+)\s*(K)?(?:\s*SOL)?$/i);
          if(m&&(!el.getBoundingClientRect||el.getBoundingClientRect().top<220)){const v=+m[1]*(m[2]?1e3:1);if(v>=0&&v<1e5){val=v;break;}}
        }
      }
    }catch(_){}
    domFee={mint:current,at:now,val:val??(domFee.mint===current?domFee.val:null)};
    return domFee.val;
  }
  function vxScan(now){
    if(vx.mint!==current)vx={mint:current,key:'',scan:null,traps:null,trapsAt:0,dexAt:0,dex:null,said:vx.said,saidRed:vx.saidRed,shieldOff:vx.shieldOff,team:vx.team};
    if(gmS.mint!==current)return null;
    const hp=gmS.parts.holders, ip=gmS.parts.info, sp=gmS.parts.stat, key=(hp?.at||0)+'|'+(ip?.at||0)+'|'+(sp?.at||0);
    if(vx.key!==key){
      vx.key=key;
      const G=gmS.G, list=hp&&now-hp.at<=GM_MAX?hp.data?.data?.list:null, info=(Array.isArray(ip?.data?.data)?ip.data.data:[])[0]||{}, dev=info.dev||{}, st=sp?.data?.data||{}, links=info.social_links||info.links||info.link||{};
      const padOnly=[info.launchpad,info.launchpad_platform,info.creation_platform,st.launchpad].filter(Boolean).join(' ').trim();
      const padStr=[padOnly,info.pool_type_str,info.pool?.exchange].filter(Boolean).join(' ');
      const createdAt=G?.createdAt||rugLive.get(current)?.S?.createSec*1000||null;
      vx.scan={st:Array.isArray(list)?VTCore.stealthScan(list,G?.price??curPrice(),G?.supply??knownSupply(),createdAt):null,rugRatio:VTCore.number(dev.rug_ratio??st.rug_ratio),cto:VTCore.number(dev.cto_flag)===1,symbol:typeof info.symbol==='string'?info.symbol:null,padStr,padOnly,quoteMint:info.pool?.quote_address||null,
        socials:ip?[links.twitter_username||links.twitter||info.twitter,links.telegram||info.telegram,links.website||info.website].filter(Boolean).length:null};
    }
    return vx.scan;
  }
  async function vxDex(mint,symbol){
    if(!vxOn()||vx.mint!==mint||vx.dexAt&&Date.now()-vx.dexAt<600000||idle())return;
    vx.dexAt=Date.now();const d={paid:null,boosts:null,twin:null}, liq=p=>VTCore.number(p.liquidity?.usd)||0;
    const o=await http('https://api.dexscreener.com/orders/v1/solana/'+mint);if(vx.mint!==mint)return;
    if(Array.isArray(o.data))d.paid=o.data.some(x=>x?.status==='approved');
    if(Date.now()-boosts.at>60000){const b=await http('https://api.dexscreener.com/token-boosts/latest/v1');boosts={at:Date.now(),rows:Array.isArray(b.data)?b.data:boosts.rows};if(vx.mint!==mint)return;}
    if(boosts.rows){const hit=boosts.rows.find(x=>x?.tokenAddress===mint);d.boosts=hit?VTCore.number(hit.totalAmount)??VTCore.number(hit.amount)??1:0;}
    if(symbol&&symbol.length>=2){
      const s=await http('https://api.dexscreener.com/latest/dex/search?q='+encodeURIComponent(symbol));if(vx.mint!==mint)return;
      const pairs=(Array.isArray(s.data?.pairs)?s.data.pairs:[]).filter(p=>p?.chainId==='solana'&&p.baseToken?.address&&String(p.baseToken.symbol||'').toUpperCase()===symbol.toUpperCase());
      const mine=pairs.filter(p=>p.baseToken.address===mint).reduce((m,p)=>Math.max(m,liq(p)),0), big=pairs.filter(p=>p.baseToken.address!==mint).sort((a,b)=>liq(b)-liq(a))[0];
      if(s.data)d.twin=big&&liq(big)>Math.max(15000,mine*2.5)?liq(big):0;
    }
    vx.dex=d;soon();
  }
  // Stage of the coin: GMGN's current answer, then the alert (graduated stays graduated), then DEX Screener's pool name.
  function stageNow(c,G,mc){
    const migrated=G?.migrated??(c?.migrated?true:snapshot?.dex?!CURVE_DEX.test(snapshot.dex):c?.migrated??null);
    return {migrated,curvePct:migrated?100:mc>0?Math.min(99,Math.max(1,Math.round(100*mc/(418*(solUsd>0?solUsd:165))))):c?.curvePct??null};
  }
  function vxVerdict(ls,c,move,now,L){
    const s=ls.adj, x=ls.x, {migrated,curvePct}=x;
    const chainPump=rugLive.get(current)?.S?.creatorSrc==='pump'?'pump':null;
    const det=VTCore.detectPad({launchpad:ls.scan?.padStr,dexId:snapshot?.dex,quote_address:ls.scan?.quoteMint},current,GMGN?location.href:'')||chainPump;
    const pad=VTCore.ALLOWED_PADS.has(det)?det:null;
    const explicitBad=ls.scan?.padOnly&&!/^(raydium(?:_cpmm|_clmm)?|pumpswap|pump_amm|meteora(?:_damm_v2|_dlmm)?|orca)$/i.test(ls.scan.padOnly)?ls.scan.padOnly:null;
    const badPad=det==='other'||(!pad&&explicitBad)?(explicitBad||ls.scan?.padStr||'other launchpad'):null;
    const posP=myWallet&&live?.mint===current?VTCore.position(live.mine,L?.price??gmFresh(now)?.price??snapshot?.price??null,true):null;
    const userOpen=!!(posP?.open||coachGet().open.some(p=>p.mint===current)), userPnl=posP?.open?posP.pnl:null;
    const devSold=x.teamSoldPct>=0.1;
    const vin={...s,badPad,selling:devSold||!!ls.ex.coordinated,devSold,insiderPct:ls.ex.pct,move:Number.isFinite(move)?move:null,vol5mUsd:x.vol5mUsd,mc:x.mc,ratPct:x.ratPct,entrapPct:x.entrapPct,userOpen,userPnl};
    const raw=VTCore.verdict(vin), rule=badPad||userOpen?VTCore.verdict({...vin,badPad:null,userOpen:false,userPnl:null}):raw;
    let v=raw;const urgent=raw.mode==='dump'||raw.mode==='avoid'||raw.mode==='skip';
    if(vx.shown&&vx.shown.mint===current&&vx.shown.v.mode!==raw.mode&&!urgent&&vx.shown.v.mode!=='scan'){if(vx.pending?.mode!==raw.mode)vx.pending={mode:raw.mode,since:now};if(now-vx.pending.since<1500)v=vx.shown.v;}
    if(v===raw){vx.shown={mint:current,v:raw};vx.pending=null;}
    return {...v,ruleMode:rule.mode,ruleKind:rule.kind||null,ruleTitle:rule.title,pad,badPad,curvePct,migrated:!!migrated,badge:(pad==='pump'?'PUMPFUN · ':pad==='bonk'?'BONK · ':pad==='stonk'?'STONK.FUN · ':'')+(curvePct==null?'':migrated?'MIGRATED':'CURVE ≈'+curvePct+'%')};
  }
  function renderVx(ls,c,now,mc,share,venueTags){
    const box=$('vx'), on=vxOn()&&!!current;
    box.hidden=!on;
    if(!on){for(const d of root.querySelectorAll('details.vxd'))d.open=true;document.getElementById('vts-shield')?.remove();return;}
    const v=ls.vx, st=ls.scan?.st, tr=ls.traps, liq=snapshot?.liquidity??gmFresh(now)?.liquidity??null, safe=liq>0&&solUsd>0?Math.max(0.05,Math.min(2.5,+(liq*0.018/solUsd).toFixed(2))):null;
    box.className='vx '+(v.mode==='skip'?'avoid':v.mode);
    $('vx-title').textContent=({clear:'🔵 ',wait:'🟡 ',avoid:'🔴 ',dump:'🚨 ',skip:'⛔ '}[v.mode]||'')+v.title;$('vx-badge').textContent=v.badge;
    $('vx-why').textContent=v.why.join(' · ');$('vx-facts').replaceChildren(...v.facts.map(t=>node('div','',t)));
    const tele=(k,val)=>{const e=node('span','',k+' ');e.append(node('b','',val));return e;};
    const feeStr=ls.x?.feesSol!=null?(ls.x.feesSol>=10?ls.x.feesSol.toFixed(1):ls.x.feesSol.toFixed(2))+(ls.x.feesComplete?'':'+')+' SOL':'—';
    $('vx-tele').replaceChildren(tele('Fees',feeStr),tele('Floor',st?.floor?.mc?usd(st.floor.mc)+(st.floor.mult?' ('+st.floor.mult.toFixed(1)+'×)':''):'—'),tele('Top 1m buyer',tr?.top1?Math.round(tr.top1.share)+'%':'—'),
      tele('Smart',st&&st.smart.holding+st.smart.dumping?st.smart.holding+'H · '+st.smart.dumping+'D':'—'),tele('Socials',ls.scan?.socials==null?'—':ls.scan.socials+'/3'),tele('Size cap',safe?safe+' SOL':'—'));
    // Your own scored calls once there are some, else what the test showed for this verdict.
    const rec=v.mode==='skip'||get('bt.summary',null)?.rulesVer!==VTCore.RULES_VER?null:get('bt.vx',null)?.[v.ruleKind];
    $('vx-rec').textContent=v.mode==='scan'||v.mode==='skip'?'':[v.mode==='clear'&&v.kind!=='hold'?'Not a buy signal: nothing tested picks winners in advance.':'',rec?.n?'Your calls with this verdict: '+rec.n+', '+Math.round(rec.winRate)+'% won, '+signed(rec.ev,1)+'% average per trade'+(rec.n<30?' (too few to trust).':'.'):VTCore.testedLine(v.ruleKind)].filter(Boolean).join(' ');
    const tags=[...venueTags], d=vx.dex, tag=(t,cls,title,fn)=>{const e=node('span','tag'+(cls?' '+cls:''),t);if(title)e.title=title;if(fn){e.classList.add('click');e.onclick=fn;}tags.push(e);};
    if(v.pad==='pump')tag('PUMP.FUN ✓','ok','Verified Pumpfun launch');
    else if(v.pad==='bonk')tag('BONK ✓','ok','Bonk / LaunchLab launch');
    else if(v.pad==='stonk')tag('STONK.FUN ✓','ok','Verified Stonk.fun launch');
    else if(v.badPad)tag('BLOCKED PAD ✕','bad','Not a Pumpfun, Bonk or Stonk.fun launch');
    if(ls.x?.feesSol>=2.5)tag('FEES '+(ls.x.feesSol>=10?ls.x.feesSol.toFixed(1):ls.x.feesSol.toFixed(2))+' SOL','','SOL validator priority + Jito tips + protocol fees paid on this coin');
    if(d?.paid)tag('DEX PAID','','Approved DEX Screener token profile');
    if(d?.boosts>0)tag('BOOST '+d.boosts,'','Active DEX Screener boosts');
    if(d?.twin>0)tag('BIGGER TWIN '+usd(d.twin),'warn','Another Solana coin with the same ticker has far more liquidity. Check you are on the one you mean.');
    if(ls.scan?.cto)tag('CTO','','GMGN marks a community takeover');
    if(ls.scan?.socials===0&&mc>35000)tag('NO SOCIALS','','No X, Telegram or website on GMGN');
    if(ls.scan?.rugRatio>=0.4)tag('DEV RUGS '+Math.round(ls.scan.rugRatio*100)+'%','','Share of this dev’s earlier coins that GMGN counts as rugs. In the test, coins of devs with crashed coins did no worse');
    if(safe)tag('SIZE ≤ '+safe+' SOL','','1.8% of the pool’s liquidity. Click to copy the amount.',()=>{GM_setClipboard(String(safe),'text');notice(safe+' SOL copied');render();});
    $('venue').replaceChildren(...tags);
    const sh=document.getElementById('vts-shield'), want=get('shieldOn',true)&&(v.mode==='avoid'||v.mode==='dump'||v.mode==='skip')&&vx.shieldOff!==current&&!root.hidden;
    if(!want)sh?.remove();
    else{
      const b=sh||document.createElement('div');
      if(!sh){b.id='vts-shield';b.style.cssText='position:fixed;right:16px;top:72px;z-index:2147483646;width:320px;max-width:calc(100vw - 32px);padding:12px 14px;border-radius:12px;background:repeating-linear-gradient(135deg,#2a0810 0 10px,#190509 10px 20px);border:2px solid #ff5468;color:#eef3f8;font:650 12.5px/1.4 system-ui,sans-serif;box-shadow:0 16px 40px #000d';
        const t=document.createElement('b'), w=document.createElement('div'), x=document.createElement('button');
        t.style.cssText='display:block;font-size:14px;letter-spacing:.05em;text-transform:uppercase;color:#ff5468;margin-bottom:4px';x.type='button';x.textContent='Dismiss for this coin';
        x.style.cssText='margin-top:8px;padding:5px 10px;border-radius:6px;border:1px solid #ff5468;background:#0f151c;color:#eef3f8;font:700 11px/1 system-ui,sans-serif;cursor:pointer';
        x.onclick=()=>{vx.shieldOff=current;b.remove();};b.append(t,w,x);document.body.appendChild(b);}
      b.children[0].textContent='⚠ '+(v.mode==='dump'?'The team is selling':v.mode==='skip'?'Not your launchpad':v.short);b.children[1].textContent=v.why.join(' · ');
    }
    // Spoken once the checks and the trade history (who is buying) are in, 30 s at most; at once when it is red, and once more if
    // it turns red later.
    const red=v.mode==='avoid'||v.mode==='dump', ready=red||v.mode==='skip'||v.mode!=='scan'&&v.kind!=='data'&&(!ls.busy&&!live.fill?.busy&&!vx.pending&&!ls.adj.missing.length||now-live.since>=30000);
    if(get('briefingOn',true)&&!document.hidden&&(vx.said!==current?ready:red&&vx.saidRed!==current)){vx.said=current;if(red)vx.saidRed=current;
      try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance((c?.name||'Token')+'. '+v.title.replace(/\s*—\s*/g,', ')+'. '+(v.why[0]||''));u.rate=1.12;speechSynthesis.speak(u);}catch(_){}}
    // For tools on the GMGN page, as before. Nothing is handed to pump.fun's page.
    if(GMGN)try{const pw=typeof unsafeWindow!=='undefined'?unsafeWindow:window, o={mint:current,name:c?.name||null,symbol:c?.symbol||ls.scan?.symbol||null,verdict_mode:v.mode,verdict_kind:v.kind,verdict_title:v.title,crash_odds_pct:ls.score.odds?.pct??null,known_buyers_pct:ls.x?.crowd?+ls.x.crowd.share.toFixed(1):null,known_buyers_usual_pct:ls.x?.crowd?.usual??null,dev_side_pct:ls.score.team==null?null:+ls.score.team.toFixed(1),verdict_badge:v.badge,verdict_why:v.why.join(' · '),
      grade:ls.score.known?ls.score.grade:null,base_grade:ls.base.known?ls.base.grade:null,buy_share:share==null?null:Math.round(share),mc_usd:mc>0?Math.round(mc):null,stealth_pct:st?+st.stealthPct.toFixed(1):null,total_cabal_pct:ls.score.total==null?null:+ls.score.total.toFixed(1),
      fees_sol:ls.x?.feesSol!=null?+ls.x.feesSol.toFixed(3):null,smart_holding:st?.smart.holding??null,smart_dumping:st?.smart.dumping??null,floor_mc_usd:st?.floor?.mc?Math.round(st.floor.mc):null,top_1m_buyer_pct:tr?.top1?Math.round(tr.top1.share):null,same_size_buys:tr?.clone?.count||0,
      size_cap_sol:safe,updated_at:new Date(now).toISOString()};
      pw.__VTS48_CURRENT__=typeof cloneInto==='function'?cloneInto(o,pw):o;}catch(_){}
  }
  // ============ Coin-page tools ============
  const toolsOn=()=>get('toolsOn',true), PUMP_PROG='6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P';
  let tl={mintBusy:false,feeAt:0,feeBusy:false,fee:null,orgBusy:false,orgAt:0,org:null,key:'',inp:null,px:{at:0,map:{}},coachAt:0};
  (()=>{const st=document.createElement('style');st.textContent=`
#vts-root .tools{margin:8px 0;padding:8px 10px;border:1px solid var(--line2,#2b3848);border-radius:10px;background:var(--card,#10161e);display:grid;gap:5px;font-size:12px;line-height:1.35}
#vts-root .tools .tr{display:flex;gap:6px;align-items:baseline;flex-wrap:wrap}
#vts-root .tools .tk{flex:none;min-width:58px;font:700 10px/1.2 var(--mono,monospace);letter-spacing:.08em;text-transform:uppercase;color:var(--muted,#9eadbf)}
#vts-root .tools .tv{flex:1;min-width:0}
#vts-root .tools .ok{color:var(--buy,#2ee88f)}#vts-root .tools .bad{color:var(--sell,#ff5468);font-weight:700}#vts-root .tools .warn{color:var(--warn,#ffc43d)}#vts-root .tools .dim{color:var(--muted,#9eadbf)}
#vts-root .tools button{padding:3px 8px;font-size:11px;border-radius:6px;margin-left:4px}
#vts-root .tools input{width:72px;padding:3px 5px;font-size:11px}
#vts-root .tools .coach{display:grid;gap:3px;padding:6px 8px;border-radius:8px;border:1px solid var(--line2,#2b3848)}
#vts-root .tools .coach.sell{border-color:var(--sell,#ff5468);background:rgba(255,84,104,.08)}
#vts-root .tools.stop{border-color:var(--sell,#ff5468);background:rgba(255,84,104,.06)}`;root.appendChild(st);addCSS(st.textContent,st);})();
  const mintCache=()=>get('mintInfo',{});
  function mintInfoOf(mint){const m=mintCache()[mint];return m&&Date.now()-m.at<86400000?m.r:undefined;}
  async function mintTick(){
    if(!current||tl.mintBusy||!rpcUrl()||mintInfoOf(current)!==undefined)return;
    const mint=current;tl.mintBusy=true;
    try{const r=await rpcCall('getAccountInfo',[mint,{encoding:'jsonParsed',commitment:'confirmed'}]);
      if(!r.error){const c=mintCache();c[mint]={at:Date.now(),r:VTCore.mintRisk(r.data?.result?.value)||{bad:[],warn:['mint account could not be read']}};
        const ks=Object.keys(c);if(ks.length>400)for(const k of ks.sort((a,b)=>c[a].at-c[b].at).slice(0,ks.length-400))delete c[k];set('mintInfo',c);}}
    finally{tl.mintBusy=false;soon();}
  }
  async function feeTick(){
    if(!toolsOn()||!current||tl.feeBusy||!rpcUrl()||(tl.fee?.mint===current&&Date.now()-tl.feeAt<60000))return;
    tl.feeBusy=true;tl.feeAt=Date.now();const mint=current;
    try{const r=await rpcCall('getPriorityFeeEstimate',[{accountKeys:[mint,PUMP_PROG],options:{includeAllPriorityFeeLevels:true}}]);
      const L=r.data?.result?.priorityFeeLevels;tl.fee=L?{mint,levels:L}:{mint,err:r.error||'no estimate'};}
    finally{tl.feeBusy=false;soon();}
  }
  async function orgTick(){
    if(!toolsOn()||!current||tl.orgBusy||!rpcUrl()||!live||live.mint!==current||Date.now()-tl.orgAt<8000)return;
    tl.orgAt=Date.now();const now=Date.now(), mint=current, tr=live.trades.filter(t=>now-t.at<=300000&&t.wallet), vol=new Map();
    for(const t of tr)vol.set(t.wallet,(vol.get(t.wallet)||0)+(t.usd||0));
    const top=[...vol].sort((a,b)=>b[1]-a[1]).slice(0,20).map(x=>x[0]), cache=get('funders',{}), todo=top.filter(w=>!(w in cache)).slice(0,3);
    if(todo.length){tl.orgBusy=true;try{for(const w of todo){const f=await funderLookup(w,null);if(f&&!f.error)cache[w]=f.funder||null;}
      const ks=Object.keys(cache);if(ks.length>4000)for(const k of ks.slice(0,ks.length-4000))delete cache[k];set('funders',cache);}finally{tl.orgBusy=false;}}
    const known=top.filter(w=>w in cache), fm=new Map(known.map(w=>[w,cache[w]]));
    tl.org={mint,res:top.length>=5&&known.length>=Math.min(8,top.length)?VTCore.organicShare(tr.filter(t=>fm.has(t.wallet)),fm):null,checked:known.length,of:top.length};soon();
  }
  const coachGet=()=>get('coach',{open:[],closed:[]}), coachPol=()=>VTCore.BOT_EXITS[get('exitStyle','runner')]||VTCore.BOT_EXITS.runner;
  const REASON={stop:'stop loss hit',trail:'trailing stop hit (off the high)',noMove:'no real move in time',maxHold:'time limit reached',rug:'price crashed 60%+ in a minute (rug)'};
  const discGet=()=>get('disc',{trades:[],entries:[]});
  function discLog(x,entry){const d=discGet();if(x)d.trades=[...(d.trades||[]),x].slice(-500);if(entry)d.entries=[...(d.entries||[]),entry].slice(-500);set('disc',d);}
  function discNow(now=Date.now()){
    const tz=new Date().getTimezoneOffset(), cfg={bankroll:Math.max(0,+get('discBank',0)||0),lossCap:Math.max(0,+get('discLoss',10)||10)/100,maxTrades:Math.max(1,+get('discMax',15)||15)};
    const d=discGet(), st=VTCore.dayStats(d.trades,now,tz);st.n=(d.entries||[]).filter(t=>VTCore.dayIndex(t,tz)===VTCore.dayIndex(now,tz)).length;
    return {cfg,st,d:VTCore.discipline(cfg,st)};
  }
  function coachDismissed(c,mint,t){
    return (c.dismissed||[]).some(d=>typeof d==='string'?d===mint:d?.m===mint&&Math.abs((d.t||0)-t)<60000);
  }
  function coachAdd(mint,sym,price,t,size,auto){
    const c=coachGet();if(!(price>0)||c.open.some(p=>p.mint===mint)||(auto&&coachDismissed(c,mint,t)))return false;
    c.open.push({mint,sym:sym||null,entryPrice:price,entryT:t,size:size>0?size:+get('tradeSol',0.1)||0.1,auto:!!auto,s:VTCore.exitNew(t,price),lastPrice:price,lastAt:t,said:[],partSold:null});
    set('coach',c);discLog(null,t);return true;
  }
  function coachClose(mint,price,log=true){
    const c=coachGet(),i=c.open.findIndex(p=>p.mint===mint);if(i<0)return;const p=c.open.splice(i,1)[0];
    c.dismissed=[...(c.dismissed||[]).filter(d=>(typeof d==='string'?d:d?.m)!==mint),{m:mint,t:p.entryT}].slice(-50);
    if(log){const fee=Math.max(0,+get('feePct',1)||0)/100, fs=Math.max(0,+get('feeSol',0)||0), f=p.partSold?.frac||0, px=price>0?price:p.lastPrice;
      const back=p.size*(1-fee)*(1-fee)*((f?f*p.partSold.price:0)+(1-f)*px)/p.entryPrice, pnl=back-p.size-fs*(f?3:2);
      c.closed=[...(c.closed||[]),{mint,sym:p.sym,t:Date.now(),pnl,ret:pnl/p.size,entryT:p.entryT}].slice(-300);discLog({t:Date.now(),pnl,sym:p.sym,mint});}
    set('coach',c);
  }
  // Dust-filtered current price (>= $1 or >= 0.005 SOL) so a $0.01 dust swap never triggers a false -60% rug exit.
  function curPrice(){
    if(live&&live.mint===current&&live.trades.length){
      const real=live.trades.filter(t=>t.price>0&&((t.usd||0)>=1||(t.sol||0)>=0.005));
      const pool=real.length?real:live.trades.filter(t=>t.price>0);
      const t=pool.reduce((a,b)=>!a||b.at>=a.at?b:a,null);
      if(t?.price>0&&Date.now()-t.at<60000)return t.price;
    }
    return snapshot?.price>0?snapshot.price:null;
  }
  async function coachPrices(){
    const c=coachGet();if(!c.open.length||Date.now()-tl.px.at<20000)return;tl.px.at=Date.now();
    const mints=c.open.map(p=>p.mint).filter(m=>m!==current).slice(0,30);if(!mints.length)return;
    const r=await http('https://api.dexscreener.com/tokens/v1/solana/'+mints.join(',')), map={};
    if(Array.isArray(r.data))for(const p of r.data){const m=p?.baseToken?.address,px=VTCore.number(p?.priceUsd),liq=VTCore.number(p?.liquidity?.usd)||0;if(m&&px>0&&(!map[m]||liq>=map[m].liq))map[m]={px,liq,at:Date.now()};}
    tl.px.map={...tl.px.map,...map};
  }
  function coachStep(now){
    const c=coachGet();if(!c.open.length)return;
    const pol=coachPol(), cur=curPrice();let changed=false;
    for(const p of c.open){
      if(!p.s.open&&p.said.includes('exit'))continue;
      const q=tl.px.map[p.mint], px=p.mint===current?cur:q&&now-q.at<60000?q.px:null;
      if(px>0){p.lastPrice=px;p.lastAt=now;changed=true;}
      const evs=px>0?VTCore.exitStep(p.s,now,px,pol):(VTCore.exitClock(p.s,now,pol)?[{type:'exit',t:p.s.exitT,reason:p.s.reason}]:[]);
      for(const e of evs){
        const key=e.type==='partial'?'partial':'exit';if(p.said.includes(key))continue;p.said.push(key);changed=true;
        const name='$'+(p.sym||p.mint.slice(0,4)), m=(p.lastPrice/p.entryPrice-1)*100, title=(e.type==='partial'?'SELL '+Math.round(pol.tpFrac*100)+'% · ':'SELL ALL · ')+name;
        const text=(e.type==='partial'?'+'+Math.round(pol.tp*100)+'% reached: your rule takes profit here':REASON[e.reason]||e.reason)+' · now '+signed(m,1)+'% vs your entry';
        try{GM_notification({title:'Exit coach · '+title,text,timeout:20000,onclick:()=>showCoin(p.mint)});}catch(_){}
        if(get('coachTg',true)&&tgReady())tgSend('Exit coach · '+title+'\n'+text+'\n'+coinLink(p.mint));
        if(p.mint===current)flash();
      }
    }
    if(changed)set('coach',c);
  }
  function toolsTick(){if(!COIN)return;mintTick();feeTick();orgTick();coachPrices().catch(()=>{});const now=Date.now();if(now-tl.coachAt>=5000){tl.coachAt=now;coachStep(now);}}
  function createdOf(mint){const L=rugLive.get(mint);if(L?.S?.createSec!=null)return L.S.createSec*1000;
    const ip=gmS.mint===mint?gmS.parts.info:null,info=(Array.isArray(ip?.data?.data)?ip.data.data:[])[0]||{},v=VTCore.number(info.creation_timestamp??info.open_timestamp??info.created_timestamp);return v>0?(v<1e12?v*1000:v):null;}
  function renderTools(ls,c,now,mc){
    const box=$('tools');if(!box)return;
    if(!toolsOn()||!current){box.hidden=true;return;}
    box.hidden=false;
    const rows=[],keyParts=[], row=(k,parts,cls)=>{const r=node('div','tr'+(cls?' '+cls:''));const v=node('span','tv');v.append(...parts.map(x=>typeof x==='string'?document.createTextNode(x):x));r.append(node('span','tk',k),v);rows.push(r);keyParts.push(k+':'+r.textContent);return r;}, sp=(t,cls)=>node('span',cls||'',t);
    const G=gmFresh(now), price=curPrice(), D=discNow(now), hasKey=!!rpcUrl();
    const sol=v=>(v>=0?'+':'−')+Math.abs(v).toFixed(3)+' SOL';
    if(D.d.blocked)row('Today',[sp('STOP FOR TODAY: '+(D.d.blocked==='loss'?'daily loss limit hit ('+sol(D.st.pnl)+')':'trade limit reached ('+D.st.n+')'),'bad')]);
    else row('Today',[sp(sol(D.st.pnl),D.st.pnl>0?'ok':D.st.pnl<0?'warn':''),' · '+D.st.n+'/'+D.cfg.maxTrades+' trades'+(D.d.capSol!=null?' · stops at '+sol(D.d.capSol):' · set your bankroll in Settings for the loss limit')]);
    const mi=mintInfoOf(current), devRecent=ls.exits.some(e=>/^dev/.test(e.role)&&e.side!=='buy')||!!ls.x?.devSellingNow;
    const dev=devRecent||G?.devStatus==='creator_close'?1:G?.devPct!=null?0:null;
    const f=VTCore.botFeatures({trades:live&&live.mint===current?live.trades:[],now,createdAt:createdOf(current),mcUsd:mc,holders:G?.holders,top10Pct:G?.top10,devPct:G?.devPct,bundlerPct:ls.score?.effBundler??G?.launchBundlerPct??G?.bundlerPct,devSoldFrac:dev,organicShare:tl.org?.mint===current?tl.org.res?.share??null:null,solUsd});
    const bd=VTCore.botDecide(f,{pad:ls.vx?.pad||null,mintInfo:mi&&'mintAuthority' in mi?mi:null}), lab=n=>(VTCore.BOT_FILTERS.find(x=>x[0]===n)||[n,n])[1];
    const br=row('Bot',bd.buy?['would buy · its 677 picks in the test lost 6.3% each on average']:['would skip · '+(bd.vetoes.length+bd.fails.length?'fails: ':'')+[...bd.vetoes.map(v=>v.replace('ext:','')),...bd.fails.map(lab)].slice(0,3).join(', ')+(bd.unknown.length?(bd.vetoes.length+bd.fails.length?' · ':'')+'no data: '+bd.unknown.map(n=>n==='mint'?'mint check':lab(n)).slice(0,3).join(', '):'')]);
    br.title=[...bd.results.map(r=>(r.status==='pass'?'✓ ':r.status==='fail'?'✕ ':'? ')+r.label),(mi?'✓ ':'? ')+'mint settings',...bd.vetoes.map(v=>'✕ '+v)].join('\n')+'\n\nThe paper bot’s own rules. In the test on real pump.fun coins its picks lost 6.3% per trade after costs, about the same as any coin that is not held by one team. Not a buy or sell signal.';
    if(!hasKey)row('Mint',[sp('add a Helius key in Settings to check mint / freeze authority and token traps','dim')]);
    else if(mi===undefined)row('Mint',[sp('checking…','dim')]);
    else if(mi.bad?.length)row('Mint',[sp('⚠ '+mi.bad.join(' · '),'bad')]);
    else row('Mint',[sp('✓ mint and freeze revoked, no token traps','ok'),...(mi.warn?.length?[' · '+mi.warn.join(' · ')]:[])]);
    const jr=jupS.mint===current?jupS.res:null;
    if(!get('jupOn',true))row('Sell',[sp('exit-cost quotes are off in Settings','dim')]);
    else if(!jr)row('Sell',[sp('checking the sell route…','dim')]);
    else if(jr.noRoute==='sell')row('Sell',[sp('⚠ NO SELL ROUTE on Jupiter while a buy route exists: possible honeypot. Test with a tiny sell first.','bad')]);
    else if(jr.noRoute==='error')row('Sell',[sp('Jupiter did not answer the sell quote (rate limit or network): unknown, retrying','warn')]);
    else if(jr.noRoute)row('Sell',[sp('no Jupiter route yet (new coin): unknown, not unsellable','warn')]);
    else row('Sell',[sp(jr.roundTrip>=15?'⚠ bad exit: ':'✓ can sell · ',jr.roundTrip>=15?'bad':'ok'),'round trip −'+Math.max(0,jr.roundTrip).toFixed(1)+'% at '+jr.size+' SOL']);
    const size=Math.max(0.001,+get('tradeSol',0.1)||0.1), liq=snapshot?.liquidity??G?.liquidity??null, migrated=ls.vx?.migrated;
    const jupX=jr?.roundTrip!=null&&jr.size>0&&now-jr.at<=60000?Math.max(25,jr.size/Math.max(0.002,Math.max(0,jr.roundTrip)/200+0.002)):null;
    const x=solUsd>0?(migrated?(liq>0?Math.max(liq/2/solUsd,jupX||0):jupX):(mc>0?VTCore.pumpReserves(mc/solUsd).vSol:jupX)):jupX;
    const tr=live&&live.mint===current?live.trades:[], plan=x?VTCore.slipPlan({x,size,sigma:VTCore.tapeSigma(tr,now)||0,q:VTCore.tapeCrowd(tr,now,'buy',solUsd)}):null;
    const lv=tl.fee?.mint===current?tl.fee.levels:null, feeTxt=lv?' · priority: medium '+(lv.medium*1.2e-10).toFixed(5)+' SOL, high '+(lv.high*1.2e-10).toFixed(5)+' SOL':'';
    if(!plan)row('Slippage',[sp('waiting for price and pool data','dim'),feeTxt]);
    else if(plan.skip)row('Slippage',[sp('SKIP: too crowded right now (would need ~'+(plan.s*100).toFixed(1)+'%, cap '+(plan.cap*100).toFixed(0)+'%)','bad'),feeTxt]);
    else row('Slippage',[sp('~'+(plan.s*100).toFixed(1)+'%','ok'),' at '+size+' SOL (your own impact '+(plan.impact*100).toFixed(1)+'% incl. fee)'+feeTxt]);
    const o=tl.org?.mint===current?tl.org:null;
    if(!hasKey)row('Organic',[sp('needs a Helius key','dim')]);
    else if(!o||!o.res)row('Organic',[sp('checking who funded the biggest wallets ('+(o?o.checked+'/'+o.of:'0')+')','dim')]);
    else row('Organic',[sp(Math.round(o.res.share*100)+'%',o.res.share>=0.6?'ok':'bad'),' of 5-min volume after removing funding-cluster round trips · '+o.checked+' of the top '+o.of+' wallets checked']);
    const C=coachGet(), mine=C.open.find(p=>p.mint===current), pol=coachPol();
    if(myWallet&&live&&live.mint===current&&!mine){const pp=VTCore.position(live.mine,price,true);if(pp?.open&&pp.avg>0&&solUsd>0)coachAdd(current,c?.symbol||ls.scan?.symbol||snapshot?.symbol,pp.avg,pp.entryAt||now,pp.usdIn/solUsd,true);}
    const coachEls=[];
    for(const p of [...C.open].sort((a,b)=>(b.mint===current)-(a.mint===current))){
      const m=(p.lastPrice/p.entryPrice-1)*100, lev=VTCore.exitLevels(p.s,pol), said=p.said.includes('exit'), part=p.said.includes('partial')&&!p.partSold;
      const box2=node('div','coach'+(said||part?' sell':'')), top=node('div','tr');
      top.append(sp('$'+(p.sym||p.mint.slice(0,4)),''),sp(' '+signed(m,1)+'%',m>=0?'ok':'bad'),sp(' · peak '+signed((p.s.peakM-1)*100,0)+'% · '+Math.round((now-p.entryT)/60000)+' min'+(p.auto?' · from your wallet':''),'dim'));
      const nx=said?sp('RULES SAY SELL ALL: '+(REASON[p.s.reason]||p.s.reason),'bad'):part?sp('RULES SAY SELL '+Math.round(pol.tpFrac*100)+'% NOW (+'+Math.round(pol.tp*100)+'%)','bad')
        :sp('stop '+signed(pol.stop*100)+'%'+(lev.tp?' · take '+Math.round(pol.tpFrac*100)+'% at +'+Math.round(pol.tp*100)+'%':'')+(lev.trail?' · trail stop '+signed((lev.trail/p.entryPrice-1)*100,0)+'%':'')+(lev.noMoveAt?' · needs +'+Math.round(pol.earlyNeed*100)+'% by '+mmss(lev.noMoveAt-now):'')+' · out by '+mmss(lev.maxAt-now),'dim');
      const btns=node('div','tr'), b=(t,fn)=>{const e=node('button','',t);e.type='button';e.onclick=fn;btns.append(e);};
      if(!p.partSold)b('Sold '+Math.round(pol.tpFrac*100)+'%',()=>{const c2=coachGet(),q=c2.open.find(x=>x.mint===p.mint);if(q){q.partSold={price:q.lastPrice,frac:pol.tpFrac,t:Date.now()};set('coach',c2);}render();});
      b('Sold all',()=>{coachClose(p.mint,p.mint===current?curPrice():p.lastPrice);render();});
      b('✕',()=>{coachClose(p.mint,null,false);render();});
      if(p.mint!==current){const a=node('button','','Open');a.type='button';a.onclick=()=>openToken(p.mint);btns.append(a);}
      box2.append(top,nx,btns);coachEls.push(box2);keyParts.push(box2.textContent);
    }
    if(!mine){const r=row('Coach',[sp(price>0?'Bought this coin? ':'No price yet','dim')]);if(price>0){const b=node('button','','I’m in at '+usd(price*(G?.supply||1e9))+' MC');b.type='button';b.title='Starts the exit coach at the current price ('+(+get('tradeSol',0.1)||0.1)+' SOL, your trade size)';b.onclick=()=>{coachAdd(current,c?.symbol||ls.scan?.symbol||snapshot?.symbol,curPrice(),Date.now(),+get('tradeSol',0.1)||0.1,false);render();};r.lastChild.append(b);}}
    if(!tl.inp){const r=node('div','tr'),i=node('input'),b=node('button','','Log trade');i.type='number';i.step='any';i.placeholder='P&L SOL';b.type='button';
      b.onclick=()=>{const v=+i.value;if(!Number.isFinite(v)||i.value==='')return;const t=Date.now();discLog({t,pnl:v,sym:null,mint:null},t);i.value='';render();};
      r.append(node('span','tk','Log'),i,b);tl.inp=r;}
    box.classList.toggle('stop',!!D.d.blocked);
    if(D.d.blocked&&vxOn()){const t=$('vx-title');if(t&&!/^⛔ DAILY LIMIT/.test(t.textContent))t.textContent='⛔ DAILY LIMIT HIT · '+t.textContent;}
    const key=current+'|'+keyParts.join('|')+'|'+C.open.length;
    if(key!==tl.key){tl.key=key;box.replaceChildren(...rows,...coachEls,tl.inp);}
  }
  function renderRegime(now){
    if(now-regime.at<10000)return;regime.at=now;
    const rows=Object.values(get('late',{})).filter(x=>x&&x[10]?.grade).sort((a,b)=>(b.t||0)-(a.t||0)).slice(0,10), e=$('regime');
    if(rows.length<3){e.textContent='10M —';e.className='regime';e.title='How recent calls stood 10 min after the alert. Needs 3 calls.';return;}
    const up=rows.filter(x=>lateCode(x[10])==='ABOVE').length, rate=Math.round(100*up/rows.length);
    e.textContent='10M '+up+'/'+rows.length;e.className='regime '+(rate>=45?'hot':rate<=20?'cold':'');
    e.title='Of the last '+rows.length+' calls, '+up+' were at or above the call price 10 min later ('+rate+'%). A description of recent calls, not a forecast.';
  }
  for(const [k,key,def] of [['tools-on','toolsOn',true],['coach-tg','coachTg',true],['bg-on','mon.bgOn',true],['win-on','mon.winOn',true],['paper-on','mon.paperOn',true]]){
    const e=$(k);if(!e)continue;e.checked=get(key,def);e.onchange=()=>{set(key,e.checked);render();};}
  for(const [k,key,def,min] of [['paper-score','mon.alertScore',6,1],['win-cap','mon.winCap',200,0],['disc-bank','discBank',0,0],['disc-loss','discLoss',10,1],['disc-max','discMax',15,1]]){
    const e=$(k);if(!e)continue;e.value=get(key,def);e.onchange=()=>{const v=+e.value;if(Number.isFinite(v)&&v>=min)set(key,v);else e.value=get(key,def);render();};}
  for(const [k,key,def] of [['exit-style','exitStyle','runner'],['photon-click','photonClick','gmgn'],['open-on','openOn','pump']]){const e=$(k);if(!e)continue;e.value=get(key,def);e.onchange=()=>{set(key,e.value);render();};}
  for(const [k,key,def] of [['vx-on','vxOn',true],['shield-on','shieldOn',true],['briefing-on','briefingOn',true],['guard-on','guardOn',true],['hotkeys-on','hotkeysOn',false],['score-on','mon.scoreOn',true],['autotab-on','autoTab',true]]){
    $(k).checked=get(key,def);$(k).onchange=()=>{set(key,$(k).checked);render();};}
  for(const d of root.querySelectorAll('details.vxd')){d.open=!vxOn()||get('open.'+d.dataset.vts,false);d.addEventListener('toggle',()=>{if(vxOn())set('open.'+d.dataset.vts,d.open);});}
  let monView=null;
  root.querySelector('[data-tab="scanner"]').hidden=!GMGN||!VTMon;
  if(GMGN&&VTMon){
    monView=monUI($('mon'),{site:'gmgn',copy:t=>GM_setClipboard(t,'text'),open:w=>{showTab('live');if(VTCore.mintFromURL(location.href)!==w.mint)openToken(w.mint);}});
    VTMon.on(()=>{const n=VTMon.list().filter(w=>w.ev.wake).length;$('scan-badge').hidden=!n;$('scan-badge').textContent=n||'';});
    root.querySelector('[data-tab="scanner"]').addEventListener('click',()=>monView.render(true));
    if(!current&&get('autoTab',true)&&root.dataset.tab==='live'){showTab('scanner');monView.render(true);}
    document.addEventListener('keydown',e=>{
      if(!e.altKey||e.ctrlKey||e.metaKey||!get('hotkeysOn',false))return;
      const buy={Digit1:0,Digit2:1,Digit3:2}[e.code], sell={KeyQ:0,KeyW:1,KeyE:2}[e.code];if(buy==null&&sell==null)return;
      const txt=b=>(b.textContent||'').replace(/\s+/g,' ').trim(), btns=[...document.querySelectorAll('button')].filter(b=>!root.contains(b)&&b.offsetParent!==null&&txt(b).length<=18);
      const hit=(buy!=null?btns.filter(b=>/^(buy\b|[\d.]+\s*sol$)/i.test(txt(b))):btns.filter(b=>/^(sell\b|\d+\s*%$)/i.test(txt(b))))[buy??sell];
      if(hit){hit.click();e.preventDefault();}
    });
  }
  if(COIN)linkGuard(()=>get('guardOn',true));   // both coin sites link to coins' own websites
  function liveScore(rv,vb,now,move,c=null,a=null,mc=null){
    const G=gmFresh(now), gi=rv?.gradeIn||{}, grp=gmGroup(), exits=insiderTrades(current,now), ex=VTCore.exitStats(exits,now);
    const soldSince=exits.filter(e=>e.side!=='buy'&&e.at>gmS.at&&grp?.wallets.get(e.w)?.src==='gmgn').reduce((t,e)=>t+Math.min(e.pct,grp.wallets.get(e.w).pct),0);
    // Holder growth: 5m GMGN history when available, else change vs call.holders (20s-10m after live call), else >=25s GMGN delta.
    const old5m=G?gmS.hist.find(x=>gmS.at-x.t>=240000&&gmS.at-x.t<=420000):null;
    const oldFast=!old5m&&G&&gmS.hist.length>=2&&gmS.at-gmS.hist[0].t>=25000?gmS.hist[0]:null;
    const callSpan=G?.holders>0&&c&&!c.manual&&c.holders>=20&&now-c.messageAt>=20000&&now-c.messageAt<=600000?(now-c.messageAt)/1000:null;
    const holderGrowth=old5m&&old5m.h>0?100*(G.holders/old5m.h-1)
      :callSpan!=null?100*(G.holders/c.holders-1)
      :oldFast&&oldFast.h>0?100*(G.holders/oldFast.h-1):null;
    const holderSpanSec=old5m?(gmS.at-old5m.t)/1000:callSpan!=null?callSpan:oldFast?(gmS.at-oldFast.t)/1000:null;
    const createdMs=createdOf(current);
    const ageMin=createdMs>0?(now-createdMs)/60000:c?.ageSeconds!=null?(c.ageSeconds+(now-c.messageAt)/1000)/60:null;
    const tf=live?.mint===current&&live.trades.length?VTCore.tradeFeeStats(live.trades,solUsd):null;
    const domF=GMGN?readDomFeeSol(now):null, stFee=live?.mint===current?live.stat?.totalFeeSol:null;
    const directFees=[G?.totalFeeSol,stFee,domF,gi.chainFeeComplete?gi.chainFeeSol:null].filter(v=>v!=null&&v>=0);
    const allFees=[...directFees,gi.chainFeeSol,tf?.gasSol].filter(v=>v!=null&&v>0);
    const feesSol=allFees.length?Math.max(...allFees):(directFees.length?0:null), feesComplete=directFees.length>0;
    // Volume of the last 5 min: the largest answer. A tab that has listened for less than 5 min only knows a lower bound.
    const vols=[vb?.usd,G?.vol5m,snapshot&&now-snapshot.at<=60000?snapshot.volume5m:null].filter(v=>v!=null), volMax=vols.length?Math.max(...vols):null;
    const vol5m=volMax<VTCore.RISK.minVol5m&&vols.length===1&&vb?.usd!=null&&!(live.first<=now-300000)?null:volMax;
    // Sold by the dev side in the last 10 min and not bought back, from the chain or from the trades, whichever saw more.
    const devTrades=exits.filter(e=>/^dev/.test(e.role)), teamSales=VTCore.soldFromPeak(devTrades);
    const heldNow=(key,role)=>G?.[key]==null?null:VTCore.heldNow(gmS.held.map(r=>({at:r.at,v:r[key]})),devTrades.filter(e=>role.test(e.role)));
    const x={exit:ex,devSellingNow:!!gi.devSoldRecent,teamSoldPct:Math.max(gi.devSoldRecentPct??0,teamSales),callHint:c&&!c.manual?VTCore.teamHint(c.callMc,c.holders,c.ageSeconds!=null?c.ageSeconds/60:null):null,insiderHold:grp?.complete?Math.max(0,grp.total-soldSince):null,
      devPct:gi.devPct??heldNow('devPct',/^dev$/),devTeamPct:heldNow('devTeamPct',/^dev( team)?$/),devSidePct:gi.devSidePct??0,
      ratPct:G?.ratPct??null,entrapPct:G?.entrapPct??null,
      devSold:gi.devSoldBefore||G?.devStatus==='creator_close',
      launches:G?.launches,sameDev:gi.sameDev,funderSeen:gi.funderSeen,top10:gi.top10??G?.top10,
      bundlerPct:G?.bundlerPct,launchBundlerPct:G?.launchBundlerPct??null,sniperPct:G?.sniperPct,
      cluster:G?.listed?(G.cluster||{n:0}):null,launchBuyers:gi.launchBuyers,platformRate:G?.platformRate,freshRate:G?.freshRate,smart:G?.smart,
      holderGrowth,holderSpanSec,ageMin,mc:mc??G?.mc??null,...stageNow(c,G,mc??G?.mc),holders:G?.holders??null,liquidity:snapshot?.liquidity??G?.liquidity??null,
      volMc:G?.vol1h!=null&&(mc||G?.mc)>0?G.vol1h/(mc||G.mc):null,vol5mUsd:vol5m,
      feesSol,feesComplete,avgTxFeeSol:tf?.avgFeeSol??null,dexPaid:vx.mint===current?vx.dex?.paid??null:null,dexBoosts:vx.mint===current?vx.dex?.boosts??null:null,
      botShare:vb?.botShare,botTrades:vb?.botTradeShare,orgShare:vb?.orgShare,
      realBuyers:vb?.buyers??null,trades5m:vb?.n??null,m1Change:a?.m1Change??null,m5Change:a?.m5Change??null,
      top10Approx:gi.top10!=null?!!gi.top10Approx:false,retention:G?.first70Hold??null,profitShare:G?.profitShare??null,moveSinceCall:Number.isFinite(move)?move:null};
    const jr=jupS.mint===current&&jupS.res&&(now-jupS.res.at<=60000||jupS.res.noRoute==='sell')?jupS.res:null;
    x.exitCost=jr?.roundTrip??null;x.allIn=allInOf(jr);
    x.conf={stale:[...gmStale(now),...(rv?.stale||[]),...(jupS.mint===current&&jupS.res&&!jr?['exit quote over 60s old']:[])],unverified:[...(rv?.unverified||[]),...(rv?.busy?['chain check still running']:[])],conflict:rv?.conflict||[]};
    {const cr=crowdNow(now), fresh=!!cr&&now-cr.at<=VTCore.CROWD.validMs;x.crowd=fresh?cr:null;x.crowdOld=fresh?null:cr;}
    x.orgN=vb?.orgN??null;x.devSoldAgoMin=gi.devSoldAt?(now-gi.devSoldAt)/60000:null;
    // A dev side that was last seen holding half of the coin stays on record for 10 min when its data stops coming.
    const seen=VTCore.teamShare(x), T=vx.team?.mint===current?vx.team:null;
    if(seen==null&&T?.pct>=VTCore.RISK.team&&now-T.at<600000){x.devPct=T.pct;x.conf.stale.push('dev side read '+Math.max(1,Math.round((now-T.at)/60000))+' min ago');}
    const base=VTCore.scoreCoin(x), scan=vxOn()?vxScan(now):null;
    if(now-vx.trapsAt>=2000){vx.trapsAt=now;vx.traps=vxOn()&&live.mint===current&&live.trades.length?VTCore.tapeTraps(live.trades.slice(-300),now,65,live.prof):null;}
    const mi=mintInfoOf(current);
    const adj=VTCore.adjustScore(base,x,{stealth:scan?.st,traps:vx.traps,rugRatio:scan?.rugRatio??G?.rugRatio??null,mintBad:mi?.bad?.length?mi.bad:null,noSellRoute:jr?.noRoute==='sell'});
    vx.team={mint:current,pct:seen??T?.pct??null,at:seen!=null?now:T?.at??0,redAt:adj.controls||adj.hint?now:T?.redAt??0,pingAt:T?.pingAt??0,toldAt:T?.toldAt??0};
    const soldAt=Math.max(gi.devSaleAt||0,ex.coordinated&&ex.last||0,...devTrades.filter(e=>e.side!=='buy').map(e=>e.at));
    return {score:vxOn()?adj:base,adj,base,x,grp,exits,ex,jr,scan,traps:vx.traps,soldAt,busy:!!rv?.busy};
  }
  function renderChecks(c,now,rv,ls){
    const box=$('rug');box.hidden=!current;
    if(!current)return;
    const row=$('rug-row'),btn=$('rug-check'), say=t=>{$('rug-note').textContent=t;$('rug-note').hidden=!t;}, ins=$('ins');
    row.hidden=!(rv.manual||rv.retry)||!rpcUrl();btn.textContent=rv.retry?'Retry chain check':'Check this coin';
    const G=gmFresh(now), {score,grp,ex,x}=ls, age=gmS.mint===current&&gmS.at?Math.max(0,Math.round((now-gmS.at)/1000)):null;
    $('rug-src').textContent=[age!=null?'GMGN '+age+'s'+(age>30?(G?' old':' · expired'):''):gmS.busy?'GMGN loading':null,rv.src||null].filter(Boolean).join(' · ')||'waiting';
    if(grp){
      const roles=Object.entries(grp.byRole).filter(r=>r[1]>=0.05).sort((a,b)=>b[1]-a[1]).map(([r,v])=>r+' '+pctS(v)).join(' · ');
      const jitoNote=G?.jitoPct>=5?' (excl. '+pctS(G.jitoPct)+' app buyers GMGN tagged as bundlers)':'';
      const h=score.total??x.insiderHold, floor=h==null?score.bagFloor??null:null, red=ex.coordinated&&(!score.rules||score.controls);
      ins.className='ins'+(red?' bad':!score.rules&&(h??floor)>=25?' over':'');
      const top=node('div','row1');top.append(node('span','lbl','Insider bag'),node('b','',h!=null?pctS(h):floor!=null?'≥'+pctS(floor):'?'),node('span','roles',x.insiderHold==null&&h==null?(floor!=null?'no GMGN holder list: at least this much from GMGN’s totals, not a full count':'no GMGN holder list: dev and launch block only ('+pctS(grp.total)+')'):(roles||'no launch insiders')+jitoNote));
      const recent=ls.exits.some(e=>e.side!=='buy'&&now-e.at<=VTCore.EXIT.pctMs)&&ex.pct>0.01;
      const line=node('div','exit'+(red?' bad':recent&&!score.rules?' warn':''));
      line.textContent=ex.coordinated?'Leaving together: '+ex.wallets+' wallet'+(ex.wallets===1?'':'s')+' sold '+pctS(ex.pct)+' in 2 min ('+ex.roles.join(', ')+')'
        :recent?'Insider selling: '+pctS(ex.pct)+' in 2 min ('+ex.roles.join(', ')+')':'No insider selling in the last 2 min';
      const st49=ls.scan?.st;
      if(st49?.stealthPct>=2)top.lastChild.textContent+=' · stealth +'+pctS(st49.stealthPct)+' ('+st49.kind+')';
      ins.replaceChildren(top,line);ins.hidden=false;
      ins.title='Verified launch insiders: '+[...grp.wallets.values()].length+' wallets (dev, dev team, launch bundlers, launch snipers, rat/bait insiders, launch-block wallets, funder cluster'+(G?.jitoWallets?'; '+G.jitoWallets+' trading-app buyers with a bundler tag left out':'')+').';
    }else ins.hidden=true;
    const glyph={pass:'✓',warn:'!',fail:'✕',na:'·',info:'·'}, detail={...(rv.detail||{})}, titles={...(rv.titles||{})}, jr=ls.jr;
    if(jr?.roundTrip!=null){const all=allInOf(jr), fp=+get('feePct',1)||0, fs=+get('feeSol',0)||0;detail.exitcost='−'+pctS(Math.max(0,jr.roundTrip))+' pool · −'+pctS(all)+' all-in';
      titles.exitcost='Buy '+jr.size+' SOL then sell it back.\nPool fees and price impact (Jupiter, '+(jr.route||'route')+'): '+pctS(Math.max(0,jr.roundTrip))+'\nPlatform fee, '+fp+'% × 2: '+pctS(2*fp)+'\nPriority fee + tip, '+fs+' SOL × 2: '+pctS(200*fs/jr.size)+(fs?'':' (not set: add yours in Settings)')+'\nAll-in: '+pctS(all)+'.';}
    else if(jupS.mint===current&&jupS.res?.noRoute==='sell')detail.exitcost='⚠ NO SELL ROUTE (possible honeypot)';
    else if(jupS.mint===current&&jupS.res?.noRoute==='error')detail.exitcost='Jupiter sell quote failed (unknown)';
    else if(jupS.mint===current&&jupS.res?.noRoute)detail.exitcost='no Jupiter route (unknown, not unsellable)';
    // The dev row shows the figure the verdict uses; what the chain alone says is in the tooltip.
    if(score.rules&&detail.dev){titles.dev='Chain: '+detail.dev+(titles.dev?'\n'+titles.dev:'');delete detail.dev;}
    const parts=$('parts'), sgn=v=>(v>0?'+':v<0?'−':'')+Math.abs(v), PART=score.rules?{trap:'Trap signs',crash:'Crash signs',cost:'Your cost',info:'Other numbers · no effect in the test'}:{risk:'Risk',demand:'Demand',entry:'Entry'};
    const pt=(cls,lbl,val,note,w,title)=>{const d=node('div','pt '+cls);d.style.setProperty('--w',w);d.append(node('span','lbl',lbl),node('b','',val),node('small','',note));d.title=title;return d;};
    const known=score.known||score.rules&&score.hard.length>0;
    if(known){
      const O=score.odds, cells=score.rules?[
        pt(score.controls||score.hint?'bad':'neutral','Dev side',score.team==null?'?':pctS(score.team),score.controls?'controls it':score.hint?usd(score.hint)+'/holder':score.team==null?'not known':'no control',(score.team??0)+'%','Dev wallet, wallets it sent tokens to, dev team. Half of the coin or more is red: one team controls it.'),
        pt(O?.high?'warn':O?.low?'calm':'neutral','Crash odds',O?O.pct+'%':score.quiet?'—':'?',O?'in 4 hours':score.quiet?'too quiet':'no data yet',(O?.pct??0)+'%','Chance that the price falls 60% or more within a minute in the next 4 hours.'+(O?'\nRaises it: '+(O.up.join(', ')||'nothing')+'\nLowers it: '+(O.down.join(', ')||'nothing'):'')),
        pt(score.cost>=VTCore.RISK.costBroken?'bad':score.cost>=VTCore.RISK.costHigh?'warn':'neutral','Round trip',score.cost==null?'?':'−'+pctS(score.cost),'buy + sell',Math.min(100,(score.cost??0)*2)+'%','What you lose if you buy and sell right away at your size (Jupiter quote).')]
        :Object.entries(PART).map(([cat,lbl])=>{const v=score[cat], worst=score.checks.filter(k=>k.cat===cat&&k.pts<0).sort((a,b)=>a.pts-b.pts)[0];
          return pt(v<=-2?'bad':v<0?'warn':v>0?'ok':'neutral',lbl,sgn(v),worst?worst.label:score.checks.some(k=>k.cat===cat&&k.status!=='na')?'no flags':'no data',Math.min(100,25*Math.abs(v))+'%',lbl+': '+score.checks.filter(k=>k.cat===cat&&k.status!=='na').map(k=>(k.pts>0?'+':'')+k.pts+' '+k.label).join(', '));});
      const cf=score.confidence;
      parts.replaceChildren(...cells,pt('conf '+cf.level,'Data',cf.level,cf.reasons[0]||'complete',{high:'100%',medium:'60%',low:'25%'}[cf.level],'Confidence: '+cf.level+(cf.reasons.length?'\n'+cf.reasons.join('\n'):'')));parts.hidden=false;
    }else parts.hidden=true;
    const out=[];
    for(const cat of Object.keys(PART)){
      const list=score.checks.filter(k=>k.cat===cat);if(!known||!list.length)continue;
      out.push(node('div','ckh',PART[cat]));
      const cellsOf=list.map(k=>{const d=node('div','ck '+k.status),v=detail[k.key]??k.value, wide=String(v??'').length>12||(k.label+String(v??'no data')).length>24;if(wide)d.classList.add('wide');
        d.append(node('i','',glyph[k.status]),node('span','',k.label),node('b','',v??'no data'));
        d.title=k.label+': '+(v??'no data')+(k.note?' ('+k.note+')':'')+(score.rules?'':' · '+(k.pts>0?'+':'')+k.pts+' pts')+(titles[k.key]?'\n'+titles[k.key]:'');return [wide,d];});
      out.push(...cellsOf.filter(x=>!x[0]).map(x=>x[1]),...cellsOf.filter(x=>x[0]).map(x=>x[1]));
    }
    $('rug-cells').replaceChildren(...out);
    const rc=$('rc'), rr=rcS.mint===current?rcS.res:null;
    if(rr?.risks){
      const onCurve=gmS.mint===current&&gmS.G?.migrated!=null?gmS.G.migrated===false:callFor(current)?.migrated===false, curveish=r=>onCurve&&/single holder|holder concentration|top 10 holders|top holders/i.test(r.name||'');
      const real=rr.risks.filter(r=>!curveish(r)), dz=real.filter(r=>r.level==='danger').length, wn=real.filter(r=>r.level==='warn').length;
      rc.querySelector('summary').textContent='RugCheck: '+(dz?dz+' danger':'')+(dz&&wn?', ':'')+(wn?wn+' warning'+(wn===1?'':'s'):'')+(!dz&&!wn?'no findings':'')+' (not in the score)';
      rc.querySelector('ul').replaceChildren(...rr.risks.map(r=>node('li',(r.level==='danger'?'risk':'')+(curveish(r)?' dim':''),(r.name||'?')+(r.value?' · '+r.value:'')+(curveish(r)?' (the bonding curve, normal before migration)':''))));
      rc.hidden=false;
    }else{rc.hidden=!(rcS.mint===current&&rr?.err);if(!rc.hidden){rc.querySelector('summary').textContent='RugCheck: no report ('+rr.err+')';rc.querySelector('ul').replaceChildren();}}
    say([rv.wait&&!rv.S?'Chain: '+rv.wait+'.':'',rv.note,gmS.err?'GMGN: '+gmS.err+'.':'',!get('gmOn',true)?'GMGN token data is off (Settings).':''].filter(Boolean).join(' '));
  }
  // Wait up to 8s while gmPull is still in flight so we never freeze a 1-of-5 PARTIAL snapshot, and up to 25s for the trade
  // history: a busy coin has many pages of it, and who is buying is read from them.
  // A background tab with no job (idle) counts no bot stats and reads no trades: it never saves the record.
  function gmSnapshot(c,ls,now){
    if(!c||c.historical||c.manual||c.unverified||gmS.mint!==c.mint||!gmFresh(now)||now-c.messageAt>180000||idle()||get('gm.'+c.id,null))return;
    if(gmS.busy&&now-gmS.opened<8000||live.fill?.busy&&now-gmS.opened<25000)return;
    const L=rugLive.get(c.mint);
    if(rpcUrl()&&L?.status!=='ok'&&L?.status!=='error'&&now-c.messageAt<30000)return;
    if(get('jupOn',true)&&!(jupS.mint===c.mint&&jupS.res)&&now-c.messageAt<30000)return;
    if(ls.adj.missing.length&&now-c.messageAt<55000)return;
    const {base:s,x}=ls, skip=!!ls.vx?.badPad&&ls.vx.ruleMode!=='dump', r=v=>v==null?null:Math.round(v*100)/100, a9=ls.score, st9=ls.scan?.st;
    const x49=vxOn()&&ls.vx&&a9.rules?{rulesVer:VTCore.RULES_VER,grade:a9.grade,code:a9.code,verdict:skip?'skip':ls.vx.ruleMode==='scan'?null:ls.vx.ruleMode,kind:skip?'skip':ls.vx.ruleKind||null,say:skip?VTCore.SKIP_TITLE:ls.vx.ruleKind?ls.vx.ruleTitle:null,team:r(a9.team),odds:a9.odds?.pct??null,perHolder:r(a9.perHolder),pad:ls.vx.pad||(ls.vx.badPad?'other':null),feesSol:r(x.feesSol),stealth:st9?r(st9.stealthPct):null,total:r(a9.total),
      smartNet:st9&&st9.smart.holding+st9.smart.dumping?st9.smart.holding-st9.smart.dumping:null,clone:!!ls.traps?.clone,zeroSell:!!ls.traps?.zeroSell,top1:r(ls.traps?.top1?.share),rugRatio:r(ls.scan?.rugRatio),ratPct:r(x.ratPct),crowd:r(x.crowd?.share),crowdUsual:r(x.crowd?.usual),crowdN:x.crowd?.n??null}:null;
    set('gm.'+c.id,{x49,t:c.messageAt,at:now,delay:Math.round((now-c.messageAt)/1000),grade:s.grade,code:s.code,score:s.score,known:s.known,hard:s.hard,
      insiderHold:r(x.insiderHold),bundlerPct:r(x.bundlerPct),sniperPct:r(x.sniperPct),platformRate:r(x.platformRate),freshRate:r(x.freshRate),launches:x.launches??null,
      volMc:r(x.volMc),smart:x.smart??null,top10:r(x.top10),devPct:r(x.devPct),clusterN:x.cluster?.n??null,clusterPct:r(x.cluster?.pct),holders:gmS.G.holders,
      first70Hold:r(gmS.G.first70Hold),devStatus:gmS.G.devStatus,checks:Object.fromEntries(s.checks.map(k=>[k.key,k.status==='na'?null:k.pts])),
      v:2,risk:s.risk,demand:s.demand,entry:s.entry,conf:s.confidence.level,confWhy:s.confidence.reasons.slice(0,4),exitCost:r(x.exitCost),allIn:r(x.allIn),tradeSol:ls.jr?.size??null,retention:r(x.retention),profitShare:r(x.profitShare),move:r(x.moveSinceCall)});
    locked('gmIds',()=>{const ids=get('gmIds',[]);if(!ids.includes(c.id)){ids.unshift(c.id);for(const old of ids.splice(2000))GM_deleteValue(PREFIX+'gm.'+old);set('gmIds',ids);}});
    tgUpdate(c);
  }
  function tg(method,body){
    const t=String(get('tgToken','')||'').trim();
    if(!t)return Promise.resolve({ok:false,error:'no bot token'});
    return new Promise(resolve=>GM_xmlhttpRequest({method:'POST',url:'https://api.telegram.org/bot'+t+'/'+method,headers:{'Content-Type':'application/json'},data:JSON.stringify(body||{}),timeout:12000,
      onload:r=>{let d=null;try{d=JSON.parse(r.responseText);}catch(_){}resolve(d?.ok?{ok:true,result:d.result}:{ok:false,error:d?.description||'HTTP '+r.status});},
      onerror:()=>resolve({ok:false,error:'network error'}),ontimeout:()=>resolve({ok:false,error:'timeout'})}));
  }
  function tgReady(){return !!(get('tgToken','')&&get('tgChat',''));}
  function tgSend(text){return tg('sendMessage',{chat_id:get('tgChat',''),text,link_preview_options:{is_disabled:true}});}
  // The alert alone already shows most one-team coins: a lot of market cap for very few holders.
  function hintLine(c){
    const h=VTCore.teamHint(c.callMc,c.holders,c.ageSeconds!=null?c.ageSeconds/60:null);
    return h?'⚠ '+usd(h)+' of market cap per holder: almost every coin like this was held by one team':'';
  }
  function tgCallText(c){
    const r=get('rug.'+c.id,null), age=c.ageSeconds==null?'':' · age '+(c.ageSeconds<3600?Math.round(c.ageSeconds/60)+'m':(c.ageSeconds/3600).toFixed(1)+'h');
    const lines=['VolTrak call: '+c.name+(c.symbol?' ($'+c.symbol+')':''),'MC '+(c.callMc?usd(c.callMc):'?')+age,coinLink(c.mint)];
    const g=get('gm.'+c.id,null), z=g?.x49;
    if(z?.say)lines.push(z.say,[z.team!=null?'Dev side '+pctS(z.team):null,z.kind!=='skip'&&z.odds!=null&&!z.say.includes(z.odds+'%')?'crash odds '+z.odds+'%':null,z.feesSol!=null?'fees '+z.feesSol.toFixed(1)+' SOL':null].filter(Boolean).join(' · ').replace(/^./,ch=>ch.toUpperCase()));
    else{
      lines.push(hintLine(c));
      if(g){const worst=Object.entries(g.checks||{}).filter(e=>e[1]<0).sort((a,b)=>a[1]-b[1]).slice(0,3).map(e=>TG_NAMES[e[0]]||e[0]), sg=v=>(v>0?'+':v<0?'−':'')+Math.abs(v);
        lines.push('Live: '+g.grade+(g.v>=2?' (risk '+sg(g.risk)+', demand '+sg(g.demand)+', entry '+sg(g.entry)+(g.conf&&g.conf!=='high'?', data '+g.conf:'')+')':' (score '+(g.score>0?'+':'')+g.score+', '+g.known+' checks)')+(g.hard?.length?' · '+g.hard[0]:worst.length?' · weak: '+worst.join(', '):''));}
    }
    if(g?.exitCost!=null)lines.push('Round trip at '+g.tradeSol+' SOL: −'+Math.max(0,g.exitCost).toFixed(1)+'% pool'+(g.allIn!=null?' / −'+Math.max(0,g.allIn).toFixed(1)+'% all-in':''));
    if(r?.done&&!r.empty)lines.push('Chain: '+VTCore.rugLine(r,rugSeen(c.id,c.messageAt,r.creator,r.funder)));else if(r?.empty)lines.push('Chain checks: no chain data yet');else if(rpcUrl())lines.push('Chain checks: running…');
    return lines.filter(Boolean).join('\n');
  }
  const TG_NAMES={insiders:'insider bag',dev:'dev holds',rats:'rat/bait tags',launches:'dev launches',repeat:'dev/funder seen before',top10:'top 10',bundlers:'bundlers',snipers:'snipers',cluster:'funder cluster',
    launch:'launch block',real:'few real traders',buyers:'few net buyers',app:'app traders',fresh:'fresh wallets',growth:'holders falling',volmc:'volume vs MC',fees:'low SOL fees',bots:'volume bots',organic:'organic buys',smart:'smart money',
    retention:'first buyers sold',exitcost:'exit cost',overhang:'holders in profit',move:'up since the call'};
  async function tgCall(c){
    if(c.unverified)return;
    if(!get('tgOn',true)||!tgReady())return;
    const r=await tgSend(tgCallText(c));
    if(!r.ok){notice('Telegram: '+r.error);render();return;}
    const now=Date.now();
    set('tg.'+c.id,{chat:get('tgChat',''),id:r.result.message_id,at:now,last:tgCallText(c)});
    try{for(const k of GM_listValues())if(k.startsWith(PREFIX+'tg.')&&now-(GM_getValue(k,null)?.at||0)>48*3600000)GM_deleteValue(k);}catch(_){}
    tgUpdate(c);
  }
  const tgRec=id=>get('tg.'+id,null)||get('tgMsgs',{})[id]||null;
  const tgQueues=new Map();
  // Serialized per-call Telegram edits so concurrent Helius + GMGN completions never overwrite each other out of order.
  function tgUpdate(c){
    const prev=tgQueues.get(c.id)||Promise.resolve();
    const next=prev.then(async()=>{
      const m=tgRec(c.id), text=tgCallText(c);
      if(!m||m.last===text||!get('tgToken',''))return;
      const r=await tg('editMessageText',{chat_id:m.chat,message_id:m.id,text,link_preview_options:{is_disabled:true}});
      if(r.ok)set('tg.'+c.id,{...m,last:text});
    }).catch(()=>{});
    tgQueues.set(c.id,next);
    return next;
  }
  function openReport(){
    const tp=Math.max(1,+$('bt-tp').value||100),sl=-Math.min(99,Math.abs(+$('bt-sl').value||50)), cost=Math.max(0,+$('bt-cost').value||0);
    const delay=BT_DELAYS.includes(+$('bt-delay').value)?+$('bt-delay').value:0, exit=+$('bt-exit').value===5?5:0,fill=$('bt-fill').value==='cautious'?'cautious':'touch';
    set('bt.opt',{tp,sl,cost,delay,exit,fill});
    const base={tp,sl,horizon:BT_H,fill,earlyExit:exit||null};
    const done=get('bt.done',{}), covered=get('bt.pre',{}), rows=[];let noData=0, noExit=0, incomplete=0;
    const trail={arm:tp/2,drop:30};
    for(const c of btCandidates()){
      if(done[c.id]!=='ok'){if(done[c.id])noData++;continue;}
      const cs=VTCore.candles(get('bt.c.'+c.id,[])), by={}, fetched=get('bt.f.'+c.id,null), cb={...base,dataEnd:fetched?Math.min(fetched-5*60000,c.messageAt+(BT_H+1)*60000):undefined};
      for(const d of BT_DELAYS)by[d]=VTCore.scoreCall(cs,c.messageAt,{...cb,delay:d});
      const ex={plain:VTCore.scoreCall(cs,c.messageAt,{...cb,earlyExit:null,delay}),early5:VTCore.scoreCall(cs,c.messageAt,{...cb,earlyExit:5,delay}),tp50:VTCore.scoreCall(cs,c.messageAt,{...cb,earlyExit:null,tp:50,delay}),
        trail:VTCore.scoreCall(cs,c.messageAt,{...cb,earlyExit:null,delay,trail})};
      if(by[0].status!=='scored'){if(by[0].status==='no-exit')noExit++;else if(by[0].status==='incomplete')incomplete++;else noData++;continue;}
      const late={};
      for(const d of LATE_AT){const at=c.messageAt+d*60000;late[d]=VTCore.lateGrade(by[0]['r'+d],cs.some(k=>k.t>=at-300000&&k.t+60000<=at));}
      const hb0=get('hb.'+c.id,null), hb=hb0?.px&&!(hb0.v>=3)?{...hb0,px:null}:hb0, sp={};
      if(hb?.px)for(const s of VTCore.SPEED_AT){const k=cs.find(q=>q.t===Math.floor((c.messageAt+s*1000)/60000)*60000), ratio=hb.px.entry?.[s];if(k&&ratio>0)sp[s]=VTCore.scoreCall(cs,c.messageAt,{...cb,delay:s/60,entryPrice:k.c*ratio});}
      const pre=VTCore.preAlert(cs,c.messageAt,covered[c.id]===1), mp=myWallet?VTCore.position(get('mine.'+c.mint,[]).filter(t=>t.at>=c.messageAt-60000&&t.at<=c.messageAt+BT_H*60000),cs.length?cs[cs.length-1].c:null):null;
      const mine=mp&&mp.pnl!=null?{delay:(mp.entryAt-c.messageAt)/1000,prem:pre.close>0?(mp.avg/pre.close-1)*100:null,pnl:mp.pnl,open:mp.open}:null;
      rows.push({call:c,by,ex,late,pre,mine,hb,sp,ft:get('feat.'+c.id,null),rug:get('rug.'+c.id,null),gm:get('gm.'+c.id,null)});
    }
    const scored=d=>rows.filter(r=>r.by[d].status==='scored');
    const entries=BT_DELAYS.map(d=>({delay:d,dead:rows.length-scored(d).length,...VTCore.summarize(scored(d).map(r=>r.by[d]),cost)}));
    const med=a=>{const v=a.filter(Number.isFinite).sort((x,y)=>x-y);return v.length?v.length%2?v[v.length>>1]:(v[v.length/2-1]+v[v.length/2])/2:null;};
    const speed=VTCore.SPEED_AT.map(s=>{const ok=rows.filter(r=>r.sp[s]?.status==='scored');return {s,fill:med(ok.map(r=>r.hb.px.pct?.[s])),base:VTCore.summarize(ok.map(r=>r.by[0]),cost),...VTCore.summarize(ok.map(r=>r.sp[s]),cost)};});
    const allIns=rows.map(r=>r.gm?.allIn).filter(Number.isFinite), lat=Object.fromEntries(speedRows().map(r=>[r.k,r.med]));
    const grades=LATE_AT.flatMap(d=>['ABOVE','BELOW','DOWN30','NOTRADES','NOPRICE'].map(g=>{const all=rows.filter(r=>r.late[d]===g), sc=all.filter(r=>r.by[d].status==='scored');
      return {delay:d,grade:g,total:all.length,...VTCore.summarize(sc.map(r=>r.by[d]),cost)};}).filter(x=>x.total));
    const moveInto=(r,d)=>r.pre.close>0&&r.by[d].status==='scored'?(r.by[d].entry/r.pre.close-1)*100:null;
    const rugFeat=r=>{const x=r.rug;if(!x?.done||x.empty||!(x.v>=3))return null;const cOk=x.creatorVerified&&x.creatorCheck!=='conflict', hOk=x.holders==='verified';
      const s=cOk?rugSeen(r.call.id,r.call.messageAt,x.creator,x.funder):{dev:0,fund:0};
      const f={top10:hOk?x.top10:null,devPct:hOk&&cOk?x.devPct:null,devSold:hOk&&cOk?x.devSold:null,launchBuyers:cOk?x.launchBuyers:null,launchPct:cOk?x.launchPct:null,
        seen:cOk&&(x.creator||x.funder)?s.dev+s.fund>0:null,seenDev:cOk?s.dev:null,seenFund:cOk?s.fund:null};
      return {...f,grade:hOk&&cOk?VTCore.rugGradeAt(f,s).code:null};};
    for(const r of rows)r.rf=rugFeat(r);
    const gmAt=(r,d)=>r.gm&&r.gm.at<=r.call.messageAt+d*60000?r.gm:null;
    const items=scored(delay).map(r=>({call:{...r.call,entryMove:moveInto(r,delay),runUp15:r.pre.runUp15,rug:r.rf,gm:gmAt(r,delay)},score:r.by[delay]}));
    const isStale=r=>r.by[delay].exit==='stale-mark', staleExits=scored(delay).filter(isStale).length;
    const fresh=VTCore.summarize(items.filter(i=>i.score.exit!=='stale-mark').map(i=>i.score),cost), staleSum=VTCore.summarize(items.filter(i=>i.score.exit==='stale-mark').map(i=>i.score),cost);
    const worst=VTCore.summarize(items.map(i=>i.score.exit==='stale-mark'?{...i.score,ret:-100,outcome:'loss'}:i.score),cost);
    const exitRule=(key,label,list)=>{const ok=list.filter(r=>r.ex[key].status==='scored'&&r.ex.plain.status==='scored'), x=VTCore.summarize(ok.map(r=>r.ex[key]),cost), d=ok.map(r=>r.ex[key].ret-r.ex.plain.ret);
      const m=d.length?d.reduce((a,b)=>a+b,0)/d.length:null, sd=d.length>1?Math.sqrt(d.reduce((a,b)=>a+(b-m)**2,0)/(d.length-1)):null;
      return {key,label,...x,diff:m,diffLo:sd==null?null:m-1.96*sd/Math.sqrt(d.length),diffHi:sd==null?null:m+1.96*sd/Math.sqrt(d.length)};};
    const exitRules=list=>[exitRule('plain','Target +'+tp+'% / stop '+sl+'%',list),exitRule('early5','… and sell at 5 min if not up',list),exitRule('tp50','Target +50% / stop '+sl+'%',list),
      exitRule('trail','… and once up +'+trail.arm+'%, sell '+trail.drop+'% below the peak',list)];
    const fwd=rows.filter(r=>r.call.messageAt>=FORWARD_FROM);
    const all=VTCore.summarize(items.map(i=>i.score),cost);
    const report=VTCore.backtestReport(items,cost), mineRows=rows.filter(r=>r.mine);
    {const m={};for(const i of items){const z=i.call.gm?.x49;if(z?.rulesVer===VTCore.RULES_VER&&z.kind)(m[z.kind]??=[]).push(i.score);}for(const k in m){const x=VTCore.summarize(m[k],cost);m[k]={n:x.n,winRate:x.winRate,ev:x.ev};}set('bt.vx',m);}
    set('bt.summary',{n:all.n,winRate:all.winRate,ev:all.ev,evLo:all.evLo,evHi:all.evHi,be:VTCore.breakeven(tp,sl,cost),tp,sl,cost,delay,at:Date.now(),rulesVer:VTCore.RULES_VER,
      standouts:report.features.flatMap(f=>f.rows.filter(r=>r.standsOut).map(r=>({name:f.name,label:r.label,dir:r.standsOut,diff:r.diff,n:r.n})))});
    showReport(report,items,{my:{n:mineRows.length,delay:med(mineRows.map(r=>r.mine.delay)),prem:med(mineRows.map(r=>r.mine.prem))},tp,sl,cost,noData,delay,exit,fill,entries,grades,rows,moveInto,runUps:rows.filter(r=>r.pre.runUp15!=null).length,
      rug:{n:rows.filter(r=>r.rf).length,cut:rows.filter(r=>r.rf&&r.rug.holders!=='verified').length,old:rows.filter(r=>r.rug?.done&&!r.rug.empty&&!(r.rug.v>=3)).length},gmN:rows.filter(r=>r.gm).length,gmUsed:rows.filter(r=>gmAt(r,delay)).length,
      speed,speedN:rows.filter(r=>r.hb?.px).length,x49N:rows.filter(r=>r.gm?.x49).length,altered:rows.filter(r=>r.gm&&!VTCore.gmBase(r.gm)).length,speedOld:rows.filter(r=>r.hb&&!(r.hb.v>=3)).length,allIn:{n:allIns.length,med:med(allIns)},lat,
      noExit,incomplete,staleExits,fresh,staleSum,worst,legacyCache:rows.filter(r=>!get('bt.f.'+r.call.id,null)).length,
      exits:exitRules(rows),forward:{n:fwd.length,rules:fwd.length?exitRules(fwd):[]}});
  }
  function showReport(rep,items,o){
    document.getElementById('vts-report')?.remove();
    const pct=v=>v==null?'—':(v>=0?'+':'')+v.toFixed(0)+'%', rate=r=>r.winRate==null?'—':r.winRate.toFixed(0)+'% ('+r.lo.toFixed(0)+'–'+r.hi.toFixed(0)+'%)';
    const el=(tag,css,text)=>{const e=document.createElement(tag);if(css)e.style.cssText=css;if(text!=null)e.textContent=text;return e;};
    const C={card:'#16202b',line:'#263243',muted:'#8d9bac',green:'#3ecf8e',red:'#f06b6d',amber:'#f2c45a'};
    const wrap=el('div','position:fixed;inset:0;z-index:2147483647;background:#05080ccc;font:13px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#e8eef6');wrap.id='vts-report';
    const box=el('section','position:absolute;inset:4vh max(4vw,calc(50vw - 520px));overflow:auto;background:#0f151c;border:1px solid '+C.line+';border-radius:14px;padding:18px 22px;box-shadow:0 10px 40px #000c');
    wrap.onclick=e=>{if(e.target===wrap)wrap.remove();};wrap.append(box);
    const btn=(text,name)=>{const b=el('button','font:inherit;border:1px solid #33445a;border-radius:7px;background:#1b2735;color:#e8eef6;padding:6px 10px;cursor:pointer',text);b.dataset.r=name;return b;};
    const head=el('div','display:flex;gap:8px;align-items:center;margin-bottom:10px'), csv=btn('Download CSV','csv'), close=btn('Close','close');
    head.append(el('h2','margin:0;flex:1;font-size:18px','Backtest of saved VolTrak calls'),csv,close);box.append(head);close.onclick=()=>wrap.remove();
    csv.onclick=()=>{
      const later=LATE_AT, f=v=>v==null?null:v.toFixed(1);
      const cols=['name','symbol','mint','alert_time','call_mc','age_min','largest_cluster','bot_share','fresh_share','top_holder','holders','outcome','trade_return','peak','peak_min','trough','r5','r10','r15','r30','r60',
        'outcome_min','trough_min','r1','r2','r3','early5_outcome','early5_return','tp50_outcome','tp50_return','set_entry_min','set_tp','set_sl','set_cost','set_fill','set_early_exit',
        ...later.flatMap(d=>['grade','outcome','trade_return','peak','peak_min','r15','r60'].map(x=>'buy'+d+'_'+x)),
        'bots_pre_share','bots_pre_wallets','bots_pre_buyers','bots_2m_share','bots_2m_wallets','bots_2m_buyers','bots_trades','bots_truncated','live_bots_60s','live_bots_120s','live_buyers_120s','live_bots_complete',
        'entry_move','run_up_15','migrated','trail_outcome','trail_return','bots_2m_organic_share','bots_2m_organic_trades','live_organic_120s',
        'rug_top10','rug_dev_pct','rug_dev_buy_pct','rug_dev_sold','rug_launch_buyers','rug_launch_pct','rug_seen_dev','rug_seen_funder','rug_complete','rug_creator','rug_funder','rug_grade',
        'live_grade','live_score','live_checks','live_delay_s','live_insider_bag','live_bundlers','live_snipers','live_real_traders','live_fresh','live_dev_launches','live_vol_mc','live_smart','live_top10','live_dev_pct','live_cluster_wallets','live_cluster_pct','live_holders','live_first70_hold','live_dev_status',
        'live_rules','live_risk','live_demand','live_entry','live_confidence','live_exit_cost','live_trade_sol','live_retention','live_profit_share','live_move','live_all_in',...VTCore.SPEED_AT.flatMap(s=>['buy_'+s+'s_fill','buy_'+s+'s_return']),'my_entry_s','my_entry_premium','my_return','my_open','x49_verdict','x49_grade','x49_holding','x49_stealth','x49_smart_net','x49_same_size_buys','x49_almost_no_sells','x49_top_buyer','x49_launchpad','x49_rules_ver','x49_fees_sol','x49_fee_tier','x49_verdict_type','x49_dev_side','x49_crash_odds','x49_mc_per_holder','x49_known_buyers','x49_known_buyers_usual'];
      const q=v=>v==null?'':/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);
      const lines=o.rows.map(r=>{const {call:c,by,ex,late,hb,ft}=r, s=by[0];return [c.name,c.symbol,c.mint,new Date(c.messageAt).toISOString(),c.callMc,c.ageSeconds==null?null:(c.ageSeconds/60).toFixed(1),c.clusters?.length?Math.max(...c.clusters):null,
        c.holders>0&&c.bots!=null?(100*c.bots/c.holders).toFixed(1):null,c.holders>0&&c.fresh!=null?(100*c.fresh/c.holders).toFixed(1):null,c.topHolder,c.holders,s.outcome,f(s.ret),f(s.peakPct),f(s.peakMin),f(s.troughPct),f(s.r5),f(s.r10),f(s.r15),f(s.r30),f(s.r60),
        f(s.outcomeMin),f(s.troughMin),f(s.r1),f(s.r2),f(s.r3),ex.early5.outcome,f(ex.early5.ret),ex.tp50.outcome,f(ex.tp50.ret),o.delay,o.tp,o.sl,o.cost,o.fill,o.exit||0,
        ...later.flatMap(d=>{const x=by[d];return [late[d],...(x.status==='scored'?[x.outcome,f(x.ret),f(x.peakPct),f(x.peakMin),f(x.r15),f(x.r60)]:[null,null,null,null,null,null])];}),
        hb?.pre?.share,hb?.pre?.bots,hb?.pre?.buyers,hb?.post?.share,hb?.post?.bots,hb?.post?.buyers,hb?.trades,hb?hb.truncated:null,ft?.vb60?.share,ft?.vb120?.share,ft?.vb120?.buyers,ft?.vb120?ft.vb120.complete:null,
        f(o.moveInto(r,0)),f(r.pre.runUp15),c.migrated,ex.trail.outcome,f(ex.trail.ret),hb?.post?.org,hb?.post?.orgN,ft?.vb120?.org,
        ...(r.rf?[r.rf.top10,r.rf.devPct,r.rug.devBuyPct,r.rf.devSold,r.rf.launchBuyers,r.rf.launchPct,r.rf.seenDev,r.rf.seenFund,r.rug.complete,r.rug.creator,r.rug.funder,['clean','risky','avoid'][r.rf.grade]??null]:Array(12).fill(null)),
        ...(r.gm?[r.gm.grade,r.gm.score,r.gm.known,r.gm.delay,r.gm.insiderHold,r.gm.bundlerPct,r.gm.sniperPct,r.gm.platformRate,r.gm.freshRate,r.gm.launches,r.gm.volMc,r.gm.smart,r.gm.top10,r.gm.devPct,r.gm.clusterN,r.gm.clusterPct,r.gm.holders,r.gm.first70Hold,r.gm.devStatus,
          r.gm.v>=2?(VTCore.gmBase(r.gm)?'4.3':'4.5-4.8 add-ons'):'old',r.gm.risk,r.gm.demand,r.gm.entry,r.gm.conf,r.gm.exitCost,r.gm.tradeSol,r.gm.retention,r.gm.profitShare,r.gm.move]:Array(29).fill(null)),r.gm?.allIn,...VTCore.SPEED_AT.flatMap(s=>[r.hb?.px?.pct?.[s],r.sp[s]?.status==='scored'?f(r.sp[s].ret):null]),r.mine?Math.round(r.mine.delay):null,f(r.mine?.prem),f(r.mine?.pnl),r.mine?r.mine.open:null,...(r.gm?.x49?[r.gm.x49.verdict,r.gm.x49.grade,r.gm.x49.holding,r.gm.x49.stealth,r.gm.x49.smartNet,r.gm.x49.clone,r.gm.x49.zeroSell,r.gm.x49.top1,r.gm.x49.pad,r.gm.x49.rulesVer||4.9,r.gm.x49.feesSol,r.gm.x49.feeTier??(r.gm.x49.feeBacked?'fee-backed (5.2.0)':null),r.gm.x49.kind??null,r.gm.x49.team??null,r.gm.x49.odds??null,r.gm.x49.perHolder??null,r.gm.x49.crowd??null,r.gm.x49.crowdUsual??null]:Array(18).fill(null))].map(q).join(',');});
      const url=URL.createObjectURL(new Blob([[cols.join(','),...lines].join('\n')],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download='voltrak-backtest-'+Date.now()+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    };
    const a=rep.all, t=rep.timing;
    const at=d=>d?d+' min after the alert':'the alert';
    box.append(el('p','margin:0 0 12px;color:'+C.muted,'Rules: buy at '+at(o.delay)+' (close of that minute); sell at +'+o.tp+'% or '+o.sl+'%, whichever comes first'+(o.exit?', or at the 5-min close if the price is not above entry':'')+', otherwise at the price '+BT_H+' min after the alert. Fills: '+(o.fill==='cautious'?'cautious (stops at the worse of stop and candle close; targets need a close above, or a high 10% beyond)':'at the exact target/stop (optimistic)')+'. Costs '+o.cost+'% per trade. '+o.noData+' saved call'+(o.noData===1?'':'s')+' had no price data.'
      +(o.delay?' '+o.entries.find(e=>e.delay===o.delay).dead+' had no trades at '+at(o.delay)+' (dead) and are left out.':'')));
    document.body.append(wrap);
    if(!o.rows.length){box.append(el('p','color:'+C.amber,'No scored calls yet. Scroll back through the VolTrak channel, then press "Score calls" in the Calls tab.'));return;}
    const widths=['22%','10%','26%','14%','14%','14%'];
    const table=(first,rows)=>{
      const tb=el('table','border-collapse:collapse;width:100%;max-width:900px;table-layout:fixed'), cg=el('colgroup');
      widths.forEach(w=>{const c=el('col');c.style.width=w;cg.append(c);});tb.append(cg);
      const hr=el('tr');[first,'Calls','Win rate (95% range)','Avg per trade','Median peak',''].forEach(h=>hr.append(el('th','text-align:left;color:'+C.muted+';font-weight:600;padding:4px 8px;border-bottom:1px solid '+C.line,h)));tb.append(hr);
      for(const [cells,color] of rows){const tr=el('tr',color?'color:'+color:'');cells.forEach(v=>tr.append(el('td','padding:4px 8px;border-bottom:1px solid #1b2531',v)));tb.append(tr);}
      box.append(tb);
    };
    if(a.n){
      const tiles=el('div','display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-bottom:12px'), tile=(label,value,color,sub)=>{
        const d=el('div','background:'+C.card+';border:1px solid '+C.line+';border-radius:10px;padding:8px 10px');
        d.append(el('div','color:'+C.muted+';font-size:10.5px;text-transform:uppercase;letter-spacing:.05em',label),el('div','font-size:20px;font-weight:700;color:'+(color||'inherit'),value));
        if(sub)d.append(el('div','color:'+C.muted+';font-size:11px',sub));tiles.append(d);};
      tile('Calls scored',String(a.n));
      tile('Win rate',a.winRate.toFixed(0)+'%',null,'95% range '+a.lo.toFixed(0)+'–'+a.hi.toFixed(0)+'%');
      tile('Avg per trade',pct(a.ev),a.ev>=0?C.green:C.red,a.evLo==null?'after '+o.cost+'% costs':'95% range '+pct(a.evLo)+' to '+pct(a.evHi));
      tile('Break-even',VTCore.breakeven(o.tp,o.sl,o.cost).toFixed(0)+'%',null,'win rate needed at '+o.cost+'% costs');
      tile('Median peak',pct(a.medianPeak),null,'median '+(t.peakMin==null?'—':t.peakMin.toFixed(0)+' min')+' to peak');
      tile('After 5 / 15 / 60 min',pct(t.r5)+' '+pct(t.r15)+' '+pct(t.r60),null,'median change from entry');
      box.append(tiles);
      const verdict=a.evHi!=null&&a.evHi<0?['Losing: the whole 95% range of the average is below zero.',C.red,'#2a0e14']:a.evLo!=null&&a.evLo>0?['Positive on these calls: the whole 95% range is above zero. Check it holds on new calls (forward test below).',C.green,'#0c2318']:['Can’t tell yet: the 95% range of the average includes zero.',C.amber,'#241c07'];
      box.append(el('p','margin:0 0 10px;padding:8px 10px;border-radius:8px;font-weight:600;background:'+verdict[2]+';color:'+verdict[1],verdict[0]));
      if(o.allIn.n){const low=o.allIn.med>o.cost+1;box.append(el('p','margin:0 0 10px;'+(low?'padding:8px 10px;border-radius:8px;background:#3d3214;color:'+C.amber:'color:'+C.muted),'Measured cost: your all-in round trip (Jupiter quote + platform fee + priority fee and tip) had a median of '+o.allIn.med.toFixed(1)+'% over '+o.allIn.n+' call'+(o.allIn.n===1?'':'s')+'; this report uses '+o.cost+'%.'+(low?' The averages here are too rosy by about '+(o.allIn.med-o.cost).toFixed(0)+' points per trade: raise Costs in the Calls tab.':'')));}
      if(o.noData&&!o.delay)box.append(el('p','margin:0 0 10px;color:'+C.muted,'Survivorship check: '+o.noData+' call'+(o.noData===1?'':'s')+' had no price data and '+(o.noData===1?'is':'are')+' left out above. If '+(o.noData===1?'it':'they all')+' had lost the stop, the average would be '
        +pct((a.ev*a.n+(o.sl-o.cost)*o.noData)/(a.n+o.noData))+' per trade over '+(a.n+o.noData)+' calls.'));
      if(a.n<30)box.append(el('p','margin:0 0 12px;padding:8px 10px;border-radius:8px;background:#3d3214;color:'+C.amber,'Only '+a.n+' calls scored: too few to trust any pattern. Scroll further back in the channel and score again; 100+ calls gives usable ranges.'));
      box.append(el('h3','margin:4px 0 4px;font-size:14px','Three ways to count the exits'));
      table('Counting',[[['Fills only',String(o.fresh.n),rate(o.fresh),pct(o.fresh.ev),pct(o.fresh.medianPeak),'stale exits left out'],''],
        [['All (the numbers above)',String(a.n),rate(a),pct(a.ev),pct(a.medianPeak),o.staleExits?o.staleExits+' at their last price':'no stale exits'],''],
        [['Worst case',String(o.worst.n),rate(o.worst),pct(o.worst.ev),pct(o.worst.medianPeak),o.staleExits?o.staleExits+' counted as −100%':'same as all'],o.staleExits?C.amber:'']]);
      box.append(el('p','margin:4px 0 12px;color:'+C.muted,'A stale exit is a coin still open at the end of the window with no trade in its last 15+ min: the price is a mark, not proof you could sell. Left out of all three: '+o.noExit+' with no trade after the entry, '+o.incomplete+' with candles that stop early.'));
    }
    box.append(el('h3','margin:4px 0 4px;font-size:14px','When to buy: same calls, same target and stop'));
    table('Buy at',o.entries.map(e=>[[e.delay?'+'+e.delay+' min':'Alert',String(e.n),rate(e),pct(e.ev),pct(e.medianPeak),
      [e.delay===o.delay?'this report':'',e.dead?e.dead+' dead by then':''].filter(Boolean).join(' · ')],e.delay===o.delay?'':'#9aa7b6']));
    box.append(el('p','margin:4px 0 12px;color:'+C.muted,'"Dead" = no trades within 5 min of the entry time, so there was nothing to buy. Change "Buy at" in the Calls tab to see the splits below for another entry time.'));
    box.append(el('h3','margin:4px 0 4px;font-size:14px','Speed: what each second after the alert costs'));
    const old=o.speedOld?' '+o.speedOld+' call'+(o.speedOld===1?' has':'s have')+' trades read before 4.4.1: their speed prices are left out until "Add trades to past calls" reads them again.':'';
    if(o.speed.some(x=>x.n)){
      table('Buy',o.speed.filter(x=>x.n).map(x=>[['+'+x.s+'s after the alert',String(x.n),rate(x),pct(x.ev),pct(x.medianPeak),'fill '+pct(x.fill)+' · minute close '+pct(x.base.ev)],x.evHi!=null&&x.evHi<0?C.red:x.evLo!=null&&x.evLo>0?C.green:'']));
      const you=o.lat.open!=null?' Your own median (Speed table, Calls tab): coin page open '+o.lat.open.toFixed(1)+'s after the alert'+(o.lat.grade!=null?', first grade at '+o.lat.grade.toFixed(1)+'s':'')+'. Add your reaction time and read the row nearest to that.':'';
      box.append(el('p','margin:4px 0 12px;color:'+C.muted,'From every trade Helius returned around each alert ('+o.speedN+' calls). "Fill" = the median volume-weighted price in the 3 seconds from that moment, against the price just before the alert. "Minute close" = the average on the same calls when buying at the close of the alert minute.'+you+old));
    }else box.append(el('p','margin:4px 0 12px;color:'+C.muted,'No trade data yet. Press "Add trades to past calls" in the Calls tab (needs a Helius key).'+old));
    if(o.my.n){
      const mine=o.rows.filter(r=>r.mine), my=VTCore.summarize(mine.map(r=>({ret:r.mine.pnl,outcome:r.mine.pnl>o.cost?'win':'loss',peakPct:null})),o.cost), same=VTCore.summarize(mine.map(r=>r.by[0]),o.cost);
      box.append(el('h3','margin:4px 0 4px;font-size:14px','Your real trades ('+o.my.n+' call'+(o.my.n===1?'':'s')+')'));
      table('',[[['Your fills',String(my.n),rate(my),pct(my.ev),'—','median entry '+(o.my.delay==null?'?':Math.round(o.my.delay)+'s')+' after the alert'+(o.my.prem==null?'':', '+pct(o.my.prem)+' vs pre-alert')],''],
        [['Same calls · this report’s rule',String(same.n),rate(same),pct(same.ev),pct(same.medianPeak),'buying the alert-minute close'],'#9aa7b6']]);
      box.append(el('p','margin:4px 0 12px;color:'+C.muted,'Your own buys and sells on these calls, read from GMGN while each coin was open in your coin tab. For your fills a "win" is a net profitable trade after '+o.cost+'% costs.'));
    }
    const exitRows=list=>list.map(x=>[[x.label,String(x.n),rate(x),pct(x.ev),pct(x.medianPeak),x.key==='plain'||x.diff==null?'baseline':(x.diff>=0?'+':'')+x.diff.toFixed(1)+' pts vs baseline ('+pct(x.diffLo)+' to '+pct(x.diffHi)+')'],'']);
    box.append(el('h3','margin:4px 0 4px;font-size:14px','Exit rules: same calls, buying at '+at(o.delay)));
    table('Exit',exitRows(o.exits));
    box.append(el('p','margin:4px 0 12px;color:'+C.muted,'Exit strategies evaluated on the exact same call entries.'));
    box.append(el('h3','margin:4px 0 4px;font-size:14px','Forward test: calls after Oct 11 03:30 UTC ('+o.forward.n+')'));
    if(o.forward.n)table('Exit',exitRows(o.forward.rules));
    box.append(el('p','margin:4px 0 12px;color:'+C.muted,o.forward.n<30?'Needs about 30–70 new calls to judge exit variants out-of-sample.':'Enough calls to start judging out-of-sample exit variants.'));
    box.append(el('h3','margin:4px 0 4px;font-size:14px','Late checks: buying at the check, by where the price was'));
    const gName={ABOVE:'above call',BELOW:'below call (0 to −30%)',DOWN30:'down 30%+',NOTRADES:'no trades',NOPRICE:'no price'};
    table('At the check',o.grades.map(g=>[['+'+g.delay+' min · '+gName[g.grade],String(g.n),rate(g),pct(g.ev),pct(g.medianPeak),g.total>g.n?(g.total-g.n)+' had nothing to buy':''],'']));
    const postOf=r=>r.ft?.vb120?.n>0&&r.ft.vb120.complete?r.ft.vb120:r.hb?.post?.n>0&&r.hb.post.complete?r.hb.post:null;
    const preR=o.rows.filter(r=>r.hb?.pre?.n>0&&r.hb.pre.complete), postR=o.rows.filter(postOf), orgR=postR.filter(r=>postOf(r).org!=null&&postOf(r).orgN>=5);
    if(preR.length||postR.length){
      box.append(el('h3','margin:4px 0 4px;font-size:14px','Volume bots and organic flow on past calls'));
      const bands=(cuts,unit)=>v=>{if(v==null)return null;const i=cuts.findIndex(x=>v<x);return i===0?'under '+cuts[0]+unit:i<0?cuts[cuts.length-1]+unit+'+':cuts[i-1]+'–'+cuts[i]+unit;};
      const split=(list,val,d,band,labels)=>labels.map(b=>{const sc=list.filter(r=>band(val(r))===b&&r.by[d].status==='scored').map(r=>r.by[d]), x=VTCore.summarize(sc,o.cost);return [[b,String(x.n),rate(x),pct(x.ev),pct(x.medianPeak),''],''];}).filter(x=>x[0][1]!=='0');
      const botB=bands([20,40],'%'), botL=['under 20%','20–40%','40%+'], orgB=bands([40,60],'%'), orgL=['under 40%','40–60%','60%+'], buyB=bands([10,25],''), buyL=['under 10','10–25','25+'];
      if(preR.length){box.append(el('p','margin:4px 0;color:'+C.muted,'Bot-like share of $ volume in the 5 min before the alert → buying at the alert ('+preR.length+' calls):'));table('Bots before alert',split(preR,r=>r.hb.pre.share,0,botB,botL));}
      if(postR.length){box.append(el('p','margin:8px 0 4px;color:'+C.muted,'Bot-like share in the first 2 min after the alert → buying at +10 min ('+postR.length+' calls):'));table('Bots first 2 min',split(postR,r=>postOf(r).share,10,botB,botL));}
      if(orgR.length){
        box.append(el('p','margin:8px 0 4px;color:'+C.muted,'Organic (bot-free) buy share of $ volume in the first 2 min → buying at +10 min ('+orgR.length+' calls):'));table('Organic buy share',split(orgR,r=>postOf(r).org,10,orgB,orgL));
        box.append(el('p','margin:8px 0 4px;color:'+C.muted,'Real buyers ($15+ bought, still net long) in the first 2 min → buying at +10 min:'));table('Real buyers',split(orgR,r=>postOf(r).buyers,10,buyB,buyL));
      }
    }
    const eachCall=()=>{
      box.append(el('h3','margin:16px 0 4px;font-size:14px','Each call at +10 and +30 min (newest first)'));
      const tb=el('table','border-collapse:collapse;width:100%;max-width:900px;table-layout:fixed'), gc={ABOVE:C.green,BELOW:C.amber,DOWN30:C.red}, oc={win:C.green,loss:C.red}, cg=el('colgroup');
      ['28%',...LATE_AT.flatMap(()=>['14%','22%'])].forEach(w=>{const c=el('col');c.style.width=w;cg.append(c);});tb.append(cg);
      const hr=el('tr');['Call',...LATE_AT.flatMap(d=>['+'+d+' check','Bought at +'+d])].forEach(h=>hr.append(el('th','text-align:left;color:'+C.muted+';font-weight:600;padding:4px 8px;border-bottom:1px solid '+C.line,h)));tb.append(hr);
      const td=(text,color)=>el('td','padding:4px 8px;border-bottom:1px solid #1b2531;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'+(color?';color:'+color:''),text);
      for(const r of o.rows.slice().sort((x,y)=>y.call.messageAt-x.call.messageAt).slice(0,100)){
        const tr=el('tr');tr.append(td(r.call.name+' · '+new Date(r.call.messageAt).toLocaleString([], {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})));
        for(const d of LATE_AT){
          const s=r.by[d];tr.append(td(['NOTRADES','NOPRICE'].includes(r.late[d])?gName[r.late[d]]:pct(r.by[0]['r'+d])+' · '+gName[r.late[d]].split(' (')[0],gc[r.late[d]]||C.muted));
          tr.append(td(s.status!=='scored'?'—':s.outcome+' '+pct(s.ret)+' · peak '+pct(s.peakPct),oc[s.outcome]||C.muted));
        }
        tb.append(tr);
      }
      box.append(tb);
    };
    if(!a.n){box.append(el('p','color:'+C.amber,'None of these calls still traded '+at(o.delay)+'. Pick an earlier "Buy at" time.'));eachCall();return;}
    box.append(el('p','margin:0 0 4px;color:'+C.muted,'Peaks (from entry): '+t.peakWithin5.toFixed(0)+'% of calls peaked within 5 min, '+t.peakWithin15.toFixed(0)+'% within 15, '+t.peakWithin60.toFixed(0)+'% within 60.'));
    box.append(el('p','margin:0 0 8px;color:'+C.muted,'Each bucket\'s average per trade is compared with the rest using Bonferroni-corrected two-family Student-t tests ('+rep.tested.primary+' primary ★ buckets, '+rep.tested.explore+' exploratory buckets).'));
    const gap=r=>r.diff==null?'':(r.diff>=0?'+':'')+r.diff.toFixed(0)+' pts vs the rest';
    for(const f of [...rep.features].sort((x,y)=>y.primary-x.primary)){
      box.append(el('h3','margin:16px 0 4px;font-size:14px',(f.primary?'★ ':'')+f.name));
      table('Bucket',f.rows.map(r=>[[r.label,String(r.n),rate(r),pct(r.ev),pct(r.medianPeak),r.standsOut==='above'?'better than the rest ('+gap(r)+')':r.standsOut==='below'?'worse than the rest ('+gap(r)+')':r.few?'too few calls':gap(r)?gap(r)+' (within chance)':''],
        r.standsOut==='above'?C.green:r.standsOut==='below'?C.red:r.few?'#6f7d8d':'']));
    }
    eachCall();
  }
  // One coin tab receives calls. It must be on the site chosen in Settings ("Open coins on"): a tab on the other site only
  // displays, gives the role back if it still holds it, and a tab on the right site takes over from one on the wrong site.
  // "Use this tab for calls" (force) is the owner's explicit choice and wins.
  async function ownReceiver(force=false){
    return locked('receiver',()=>{
      const r=receiver(), want=wantSite(), mine=r?.id===TAB;
      // A coin tab that holds the role proves the script runs on this site: Discord's count of tabs that never started is cleared.
      const claim=()=>{set('receiver',{id:TAB,at:Date.now(),site:SITE});if(get('spawnMiss',0))set('spawnMiss',0);return true;};
      // The owner's press writes the claim before the site setting, so tabs that re-decide on the new setting already see who holds the role.
      if(force){claim();if(COIN&&SITE!==want)set('openOn',SITE);return true;}
      if(SITE!==want){if(mine)set('receiver',null);return false;}
      return !receiverAlive(r)||mine||receiverSite(r)!==want?claim():false;
    });
  }
  let receiving=false;
  async function receiveLatest(){
    if(receiving||!get('autoload',true))return;
    receiving=true;
    try{
      if(receiver()?.id!==TAB&&!await ownReceiver())return;
      await locked('handoff',()=>{
        const call=get('latest',null), receipts=get('receipts',{});
        const action=VTCore.handoff(call,receipts,VTCore.mintFromURL(location.href),Date.now());
        if(action!=='navigate'&&action!=='already-open')return;
        const skipped=calls().filter(c=>!c.historical&&!c.manual&&!c.unverified&&c.id!==call.id&&!receipts[c.id]&&c.messageAt<call.messageAt&&Date.now()-c.messageAt<120000);
        for(const c of skipped)receipts[c.id]=-Date.now();
        latMark(call.mint,'handoff');
        receipts[call.id]=Date.now();set('receipts',Object.fromEntries(Object.entries(receipts).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,1000)));
        notice(skipped.length?'Opened '+call.name+' (newest); skipped '+skipped.map(c=>c.name).join(', ')+': see Calls':'Received '+call.name+' once');
        if(root.hidden)launch.pulse();
        if(action==='navigate')goCoin(call.mint);
      });
    }finally{receiving=false;}
  }
  async function poll(force=false){
    if(!COIN||polling||!current)return;
    const now=Date.now(), visible=!document.hidden||onCall;
    if(!force&&now<dexPause)return;
    const dueTracked=isReceiver&&(force||now-lastTracked>=TRACK_MS), dueCurrent=force||(visible&&now-lastResponse>=(liveFresh()?TRACK_MS:CURRENT_MS));
    if(!dueTracked&&!dueCurrent)return;
    polling=true;
    const mintAtStart=current;
    try{
      const tracked=dueTracked?[...new Set([current,...calls().filter(c=>!c.historical&&now-c.receivedAt<90*60000).map(c=>c.mint)])].slice(0,20):[current];
      const res=await http(DEX+tracked.join(',')), at=Date.now(), rows=Array.isArray(res.data)?res.data:null;
      if(current===mintAtStart)lastResponse=at;if(dueTracked)lastTracked=at;
      if(res.status===429){dexPause=at+30000;fetchError='DEX Screener rate limit; paused 30s';render();return;}
      if(rows===null){fetchError='DEX request failed ('+(res.status||'network')+'); gauge withheld';render();return;}
      fetchError='';
      for(const mint of tracked){
        const key='samples.'+mint, samples=dueTracked?get(key,[]):[], previous=samples[samples.length-1];
        const pair=VTCore.selectPair(rows,mint,(mint===current&&snapshot?.pair)||previous?.pair), s=VTCore.normalize(pair,at,rows);
        if(mint===current){snapshot=s;fetchError=s?'':'No indexed pool yet; this does not mean zero trading';}
        if(!s||!dueTracked)continue;
        const f=mint===current?freshFlow():null;
        if(f)s.trades1m={buys:f.m1.buys,sells:f.m1.sells,buyUsd:f.m1.buyUsd,sellUsd:f.m1.sellUsd,wallets:f.m1.wallets,complete:f.m1.complete};
        const L=mint===current?liveNow():null;
        if(L?.stat&&at-L.stat.at<=15000){s.gmgn1m={...L.stat.m1};s.gmgn5m={...L.stat.m5};}
        set(key,[...samples.filter(x=>at-x.at<2*3600000),s].slice(-720));
      }
      if(dueTracked){
        const keys=get('recordedMints',[]);const merged=[...new Set([...tracked,...keys])];set('recordedMints',merged.slice(0,100));
        for(const mint of merged.slice(100))GM_deleteValue(PREFIX+'samples.'+mint);
      }
      render();
    }finally{polling=false;}
  }
  async function pollFlow(force=false){
    if(!COIN||flowing||!current||!get('trades',true)||liveFresh()||Date.now()-get('bt.busy',0)<30000)return;
    const now=Date.now(), mint=current, dexPair=snapshot?.pair;
    if(!force&&(now<flowPause||now-lastFlow<FLOW_MS||idle()))return;
    if(!dexPair)return;
    flowing=true;lastFlow=now;
    try{
      let pool=gtPools[dexPair]||dexPair, r=await http(GT+'pools/'+pool+'/trades');
      if(r.status===404&&!gtPools[dexPair]){
        const p=await http(GT+'tokens/'+mint+'/pools'), found=p.status===200?VTCore.gtPool(p.data,mint,dexPair):null;
        if(p.status===429)r=p;
        else if(p.status!==200){flowError='Trade feed request failed ('+(p.status||'network')+')';return;}
        else if(!found){flowError='Trade feed has not indexed this token yet';flowPause=Date.now()+20000;return;}
        else{gtPools[dexPair]=pool=found;r=await http(GT+'pools/'+pool+'/trades');}
      }
      if(mint!==current)return;
      if(r.status===429){flowPause=Date.now()+60000;flowError='Trade feed rate limit; paused 60s';return;}
      if(!Array.isArray(r.data?.data)){flowError='Trade feed request failed ('+(r.status||'network')+')';return;}
      flow={...VTCore.tradeFlow(r.data.data,mint,Date.now()),mint};flowError='';
    }finally{flowing=false;render();}
  }
  function every(ms,fn){
    setInterval(fn,ms);
    try{const w=new Worker(URL.createObjectURL(new Blob(['setInterval(()=>postMessage(0),'+ms+')'],{type:'text/javascript'})));w.onmessage=()=>{if(document.hidden)fn();};}catch(_){}
  }
  $('claim').onclick=async()=>{await ownReceiver(true);{const e=$('open-on');if(e)e.value=wantSite();}isReceiver=true;notice('This tab receives calls · new calls open on '+SITE_NAME[SITE]);render();await poll(true);pollFlow(true);};
  $('refresh').onclick=()=>{poll(true);pollFlow(true);};
  $('bt-run').onclick=()=>runBacktest();$('bt-history').onclick=()=>loadHistory();$('test-calls').onclick=()=>testCalls();$('bt-report').onclick=()=>openReport();$('copy').onclick=()=>{if(current)GM_setClipboard(current,'text');};
  $('initials').onclick=()=>{
    const raw=['cost','proceeds','bag','fee','fixed'].map(k=>$(k).value.trim());
    if(raw.some(x=>x==='')){$('initials-result').textContent='Fill every amount first.';return;}
    const r=VTCore.initials(...raw.map(Number));
    $('initials-result').textContent=r.error|| (r.already?'Initial cost already recovered.':r.covered?'Estimated sale: '+r.pct.toFixed(2)+'% of remaining tokens to recover '+r.need.toFixed(6)+' before any unmodelled costs.':'Even 100% would not recover initials; estimated shortfall '+r.shortfall.toFixed(6)+'.');
  };
  $('open').onclick=()=>{const c=calls().find(c=>c.id===$('call-list').value);if(c)goCoin(c.mint);};
  $('import').onclick=async()=>{
    const input=$('paste').value.trim(), parsed=VTCore.parseAlert(input);
    const c=parsed||(VTCore.MINT.test(input)?{mint:input,name:input.slice(0,8),clusters:[]}:null);
    if(!c){notice('Paste a contract or the complete alert text');render();return;}
    await addCall({...c,id:'manual-'+crypto.randomUUID(),messageAt:Date.now(),receivedAt:Date.now(),historical:true,manual:true});notice('Added for review; paste time is not original alert time');$('paste').value='';render();
  };
  // Everything needed to test the calls elsewhere: the alerts, prices, what the script said live and its chain checks. No keys, no wallet, no trades of yours.
  function exportData(lean=false){
    const all=[...new Map([...passed.values(),...calls()].map(c=>[c.id,passed.has(c.id)?{...c,text:passed.get(c.id).text}:c])).values()].sort((a,b)=>b.messageAt-a.messageAt).map(({authorId,...c})=>c), done=get('bt.done',{}), mints=get('recordedMints',[]);
    const kept=(key,list)=>Object.fromEntries(list.map(c=>[c.id,get(key+c.id,null)]).filter(x=>x[1])), scored=all.filter(c=>done[c.id]==='ok');
    const payload={version:VERSION,rules:VTCore.RULES_NAME,exportedAt:new Date().toISOString(),calls:all,scored:done,prices:kept('bt.c.',scored),pricesAt:kept('bt.f.',scored),live:kept('gm.',all),chain:kept('rug.',all),
      coverage:{prices:'1-minute candles from 15 min before to 2 h after the alert, GeckoTerminal: [time s, open, high, low, close, volume]',feed:'DEX Screener rolling snapshots summed over indexed pools; gmgn1m/gmgn5m from GMGN\'s page feed and trades1m from GeckoTerminal, open token only',tradeByTrade:false,upstreamTimestamps:false,marketWide:false,retention:'2000 calls (more right after loading the channel history); 100 observed mints; at most 2h/720 observations per mint (10s cadence); only while receiver runs'},
      samples:lean?{}:Object.fromEntries(mints.map(m=>[m,get('samples.'+m,[])]))};   // up to 20 MB: too big to send, so not in the file of “Test my calls”
    const name='voltrak-calls-'+new Date().toISOString().slice(0,10)+'.json', url=URL.createObjectURL(new Blob([JSON.stringify(payload)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);return name;
  }
  $('export').onclick=()=>exportData();
  GM_addValueChangeListener(PREFIX+'calls',()=>{callsCache=null;render();});
  GM_addValueChangeListener(PREFIX+'myWallet',(k,o,v,remote)=>{if(!remote)return;myWallet=String(v||'').trim();$('my-wallet').value=myWallet;live.mine=myWallet&&live.mint?get('mine.'+live.mint,[]):[];render();});
  GM_addValueChangeListener(PREFIX+'manual',()=>{callsCache=null;render();});
  GM_addValueChangeListener(PREFIX+'marketSnap',()=>{if(!(COIN&&isReceiver))renderMarket();});
  GM_addValueChangeListener(PREFIX+'openOn',(k,o,v,remote)=>{if(remote){const e=$('open-on');if(e)e.value=wantSite();}if(get('spawnMiss',0))set('spawnMiss',0);render();});
  GM_addValueChangeListener(PREFIX+'bt.done',()=>renderBt());
  GM_addValueChangeListener(PREFIX+'late',()=>renderLate());
  every(5000,lateChecks);every(15000,renderLate);every(5000,rugTick);
  GM_addValueChangeListener(PREFIX+'rugIds',()=>{rugIdx=null;});
  // pump.fun has no GMGN socket to listen to, so the same trades are read from GMGN's trade list every few seconds.
  // Up to 4 pages per round, until a trade already held shows up or a row older than the 6 minutes this tab keeps.
  // If neither does, trades were missed in between: the minute windows are marked incomplete from that point
  // (live.first) instead of looking whole, and the chain is asked sooner (live.gapAt). A round that gets no answer
  // slows the next ones down: 8, 16, 32, then 60 s apart until one works.
  let tpBusy=false, tpAt=0, tpFail=0;
  async function tradePoll(){
    if(!PUMP||tpBusy||!current||live.mint!==current||!get('gmOn',true)||Date.now()<gmS.pauseTill||live.fill?.busy)return;
    if(idle())return;
    const now=Date.now(), mint=current;
    if(now-tpAt<Math.min(60000,TP_MS*2**Math.min(tpFail,4))*(document.hidden?2:1))return;
    tpBusy=true;tpAt=now;
    let end='fail';
    try{
      const fresh=[], seen=new Set(), R={joined:false,met:false,oldest:null};let cursor=null;
      for(let page=0;page<4&&!R.joined;page++){
        const r=await gmGet('/vas/api/mul-region/token_trades_v2/sol/'+mint+'?limit=50'+(cursor?'&cursor='+encodeURIComponent(cursor):''));
        if(live.mint!==mint){end='moved';return;}
        if(r.limited){gmS.pauseTill=Date.now()+60000;break;}
        const list=r.data?.data?.history;if(!Array.isArray(list))break;
        end='ok';
        const rows=[];
        for(const x of list){putProf(VTCore.gmgnMaker(x));const t=VTCore.gmgnApiTrade(x);if(t&&!(t.mint&&t.mint!==mint))rows.push(t);}
        const p=VTCore.tradePage(rows,live.keys,seen,now-KEEP_MS);
        fresh.push(...p.fresh);R.joined=p.joined;R.met=R.met||p.met;if(p.oldest!=null)R.oldest=Math.min(R.oldest??p.oldest,p.oldest);
        cursor=r.data?.data?.next||null;
        if(!list.length||!cursor)R.joined=true;
      }
      if(end!=='ok')return;
      const at=Date.now();
      live.first=VTCore.tradeSince(live.first,R,live.at,now,KEEP_MS);
      if(!R.joined)live.gapAt=at;
      for(const t of fresh.sort((a,b)=>a.at-b.at)){
        live.trades.push(t);live.keys.add(tradeKey(t));mineAdd(t,mint);
        const RL=rugLive.get(mint);if(RL?.status==='ok'){const ev=rugFeed(RL,t);if(ev)devAlert(RL,ev);}
        gmOnTrade(t,mint);
        if(t.sol>0&&t.usd>0){solUsd=t.usd/t.sol;solAt=at;}
      }
      live.at=at;live.first=live.first||at;latMark(mint,'feed');
      pruneLive(at);
      soon();
    }catch(_){}
    finally{tpBusy=false;tpFail=end==='ok'||end==='moved'?0:tpFail+1;}
  }
  if(COIN){
    GM_addValueChangeListener(PREFIX+'latest',()=>receiveLatest());
    // Hook history navigation so SPA token switches kick data pulls immediately instead of waiting for the 1s poll timer.
    try{
      const H=history, pS=H.pushState, rS=H.replaceState;
      H.pushState=function(...a){const r=pS.apply(this,a);setTimeout(()=>kick(),0);return r;};
      H.replaceState=function(...a){const r=rS.apply(this,a);setTimeout(()=>kick(),0);return r;};
      addEventListener('popstate',()=>setTimeout(()=>kick(),0));
    }catch(_){}
    VTLive.on(frame=>{
      const now=Date.now(), pageMint=VTCore.mintFromURL(location.href);
      if(!pageMint)return;
      if(live.mint!==pageMint)switchLive(pageMint);
      let changed=false;
      for(const x of frame.items){
        const a=VTCore.addrOf(x);if(a!==pageMint)continue;
        if(frame.channel==='token_stat'){live.stat=VTCore.gmgnStat(x,now);changed=true;continue;}
        if(frame.channel==='token_activity_info_all'){putProf(VTCore.gmgnMaker(x));changed=true;continue;}
        const t=VTCore.gmgnTrade(x), key=t&&tradeKey(t);if(!t||key&&live.keys.has(key))continue;
        if(key)live.keys.add(key);live.trades.push(t);changed=true;mineAdd(t,pageMint);
        const RL=rugLive.get(pageMint);if(RL?.status==='ok'){const ev=rugFeed(RL,t);if(ev)devAlert(RL,ev);}
        gmOnTrade(t,pageMint);
        if(t.sol>0&&t.usd>0){solUsd=t.usd/t.sol;solAt=now;}
      }
      if(!changed)return;
      live.at=now;live.first=live.first||now;latMark(pageMint,'feed');
      pruneLive(now);
      soon();
    });
    addEventListener('pagehide',()=>{try{recordBots(true);}catch(_){}const r=receiver();if(r?.id===TAB)set('receiver',{...r,leaving:Date.now()});});
    let ticking=false, lastBeat=0;
    // The site setting changed: decide at once whether this tab should receive calls, not at the next 5 s beat.
    GM_addValueChangeListener(PREFIX+'openOn',()=>{lastBeat=0;kick();});
    async function tick(){
      if(ticking)return;ticking=true;
      try{
        const next=VTCore.mintFromURL(location.href);
        if(next!==lastMint){if(get('autoTab',true)&&VTMon){if(next&&root.dataset.tab==='scanner')showTab('live');else if(!next&&root.dataset.tab==='live'){showTab('scanner');monView?.render(true);}}
          lastMint=next;current=next;snapshot=null;flow=null;gtPools={};fetchError='';flowError='';lastResponse=0;lastFlow=0;if(live.mint!==next)switchLive(next);}
        if(Date.now()-lastBeat>=5000){lastBeat=Date.now();isReceiver=await ownReceiver();}
        onCall=!isReceiver&&!!current&&VTCore.callDuty(SITE,wantSite(),current,callFor(current),Date.now());
        status=(isReceiver?'Receiving calls':SITE!==wantSite()?'Display only: calls open on '+SITE_NAME[wantSite()]:'Display only: another tab receives calls')+' · '+(liveFresh()?(PUMP?'GMGN trades every '+TP_MS/1000+'s':'live from GMGN'):'fallback data');
        if(isReceiver)receiveLatest();
        if(isReceiver&&get('marketOn',true)){
          marketConnect();refreshSol();
          if(Date.now()-lastSnap>=10000){lastSnap=Date.now();tape.prune(lastSnap);if(ppSince)set('marketSnap',marketView());}
        }else if(pp)marketDisconnect();
        if(current&&live.mint===current&&!live.fill)backfillTrades(current);
        if(current)latMark(current,'open');
        recordBots();rugAuto();rugCatchTick();gmTick();tradePoll();jupTick();rcTick();toolsTick();poll();pollFlow();render();
      }finally{ticking=false;}
    }
    kick=()=>tick();setTimeout(tick,200);every(1000,tick);
  }
  if(DISCORD){
    let initial=true,lastChannel='',timer=null,scanning=false,again=false,others=new Set(),firstSeen=new Map();
    // Opening calls from this tab (VTCore.callPlan). A call handed to a coin tab is looked at again a few seconds later:
    // a tab closed moments ago, or one the browser froze, still counts as alive for a while, and a call that no tab
    // signed for is opened from here. That tab then takes the role, so the next call goes straight to it.
    const pend=new Map(), ownSite=call=>VTCore.coinSite(call.mint,wantSite())===wantSite();
    // Two Discord tabs on the channel see a message at the same moment, and one tab's copy of the shared storage can be
    // a few milliseconds behind the other's, so "is it saved already?" does not tell them apart. The browser's own lock
    // does: the first tab to take this call's lock announces and opens it and keeps the lock for 10 s; the other tab
    // finds it taken and stays quiet. (Later than that, the saved call itself stops a second tab.)
    const claimCall=id=>!hasLocks?Promise.resolve(true):new Promise(done=>{
      try{navigator.locks.request(PREFIX+'call.'+id,{ifAvailable:true},lock=>{done(!!lock);return lock?new Promise(r=>setTimeout(r,10000)):null;}).catch(()=>done(true));}catch(_){done(true);}
    });
    const planFor=(call,alive=wantAlive())=>VTCore.callPlan({alive,own:ownSite(call),auto:get('autoload',true),sinceSpawn:Date.now()-get('spawnAt',0),misses:get('spawnMiss',0)});
    function openCall(call,sign){
      const own=ownSite(call);
      if(own){set('spawnAt',Date.now());set('spawnMiss',get('spawnMiss',0)+1);}
      // A coin opened on the other site, or because no tab answered, is signed for here: no coin tab will do it.
      if(!own||sign){const rc=get('receipts',{});rc[call.id]=Date.now();set('receipts',Object.fromEntries(Object.entries(rc).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,1000)));}
      try{GM_openInTab(coinLink(call.mint),{active:true,insert:true});}catch(_){}
    }
    function confirmCalls(){
      const now=Date.now();
      for(const [id,p] of [...pend]){
        if(now-p.at<VTCore.SPAWN.confirmMs)continue;
        if(get('receipts',{})[id]||get('latest',null)?.id!==id||now-p.call.messageAt>120000){pend.delete(id);continue;}
        const plan=planFor(p.call,false);
        if(plan==='opening')continue;   // a tab opened from here is still loading: look again at the next check
        pend.delete(id);if(plan!=='open')continue;
        set('receiver',null);openCall(p.call,true);
        GM_notification({title:'VolTrak · '+p.call.name,text:'No coin tab took this call: opened on '+SITE_NAME[VTCore.coinSite(p.call.mint,wantSite())]+'.',timeout:6000});
      }
    }
    const headerOf=li=>{for(let n=li,i=0;n&&i<500;n=n.previousElementSibling,i++){const u=n.querySelector?.('[id^="message-username-"]');if(u)return {u,li:n};}return null;};
    const fromVolTrak=li=>{
      const h=headerOf(li);if(!h)return null;
      const name=(h.u.querySelector('[class*="username"]')||h.u).textContent.trim().replace(/(?:APP|BOT)$/,'').trim().toLowerCase();
      if(name!==AUTHOR)return false;
      return !AUTHOR_ID||h.li.querySelector('img[src*="/avatars/"]')?.src.match(/\/avatars\/(\d+)\//)?.[1]===AUTHOR_ID;
    };
    const authorIdOf=li=>headerOf(li)?.li.querySelector('img[src*="/avatars/"]')?.src.match(/\/avatars\/(\d+)\//)?.[1]||null;
    const trustedId=()=>AUTHOR_ID||get('authorId','');
    const senderMode=()=>AUTHOR_ID?'':get('authorMode','');
    // Alerts of the account that is now known as VolTrak lose their "unverified" mark, or "Re-learn VolTrak sender" would only help new calls.
    const trustSender=id=>{
      const clean=c=>{if(!c.unverified||c.authorId!==id)return c;const {unverified,sender,authorId,...rest}=c;return rest;};
      for(const [k,c] of passed)passed.set(k,clean(c));
      return locked('write.calls',()=>{const list=get('calls',[]);if(list.some(c=>clean(c)!==c)){set('calls',list.map(clean));callsCache=null;}});
    };
    const originalTime=li=>{const t=li.querySelector('time[datetime]');if(t)return Date.parse(t.getAttribute('datetime'));const id=li.id.match(/-(\d+)$/)?.[1];try{return id?Number(BigInt(id)>>22n)+1420070400000:NaN;}catch(_){return NaN;}};
    // Keep embedDescription ahead of embedFieldName values (matches Discord visual layout so description CA comes before creator/pool fields).
    const alertText=li=>{const title=li.querySelector('[class*="embedTitle"]')?.textContent?.trim();if(!title)return li.innerText||'';const labels=[...li.querySelectorAll('[class*="embedFieldName"]')];
      const desc=li.querySelector('[class*="embedDescription"]')?.textContent||'';
      return title+(desc?'\n'+desc:'')+'\n'+labels.map(e=>e.textContent+'\n'+(e.parentElement.querySelector('[class*="embedFieldValue"]')?.textContent||'')).join('\n');};
    async function scan(){
      if(scanning)return;scanning=true;let added=false;
      try{
        const channel=location.pathname.split('/')[3], wantCh=activeChannel();
        if(channel!==lastChannel){lastChannel=channel;initial=true;others=new Set();}
        if(channel!==wantCh){if(status!=='Waiting for the configured VolTrak channel'){status='Waiting for the configured VolTrak channel';render();}return;}
        const existing=new Set(calls().map(c=>c.id)), saved=histRunning?new Map(calls().map(c=>[c.id,c])):null;
        const lis=[...document.querySelectorAll('li[id^="chat-messages-"]')];
        if(!lis.length)return;
        if(!trustedId()&&!senderMode()){const n=new Map();let none=0;for(const li of lis){if(fromVolTrak(li)!==true||!VTCore.parseAlert(alertText(li)))continue;const a=authorIdOf(li);if(a)n.set(a,(n.get(a)||0)+1);else none++;}
          const best=[...n].sort((a,b)=>b[1]-a[1])[0];if(best&&best[1]>=3){set('authorId',best[0]);authorNote();await trustSender(best[0]);}else if(!n.size&&none>=3){set('authorMode','name-only');authorNote();}}
        const old=[];   // read the whole page first: Discord drops messages from the page while more are loading
        for(const li of lis){
          const id=li.id.match(/-(\d+)$/)?.[1];if(!id||others.has(id)||passed.has(id))continue;
          if(existing.has(id)){if(saved)passed.set(id,{...saved.get(id),text:alertText(li)});continue;}   // saved before this page load: keep its full text for the file
          const who=fromVolTrak(li);if(who===false){const k='o'+id,t=firstSeen.get(k)||Date.now();if(li.querySelector('[id^="message-username-"]')||Date.now()-t>2000){others.add(id);firstSeen.delete(k);}else firstSeen.set(k,t);}if(!who)continue;
          const text=alertText(li), parsed=VTCore.parseAlert(text);if(!parsed)continue;
          const messageAt=originalTime(li), now=Date.now();if(!Number.isFinite(messageAt))continue;
          const historical=initial||now-messageAt>30000||messageAt>now+5000;
          if(!historical&&parsed.callMc==null&&parsed.holders==null){const t0=firstSeen.get(id)||now;if(!firstSeen.has(id)){for(const [k,t] of firstSeen)if(now-t>60000)firstSeen.delete(k);firstSeen.set(id,t0);setTimeout(request,160);}if(now-t0<150)continue;}
          const aid=authorIdOf(li), trust=VTCore.senderTrust(aid,trustedId(),senderMode()), unverified=trust!=='ok';
          const call={...parsed,id,messageAt,receivedAt:now,historical,...(unverified?{unverified:true,sender:trust,authorId:aid}:{})};
          if(historical){old.push({...call,text});continue;}
          if(!await addCall(call))continue;existing.add(id);added=true;
          if(!await claimCall(id))continue;   // another Discord tab has this call
          if(unverified){
            const why={mismatch:'sent by a different account than usual',['no-id']:'its account could not be read',unknown:'the VolTrak account is not learned yet'}[call.sender]||'sender not verified';
            GM_notification({title:'Unverified VolTrak sender · '+call.name,text:'Named VolTrak but '+why+'. Saved in Calls; not opened, pinged or checked. If VolTrak changed its bot, use Settings → Re-learn VolTrak sender.',timeout:15000});
          }else{
            await locked('publish',()=>{
              const sent=get('published',{});if(now-(sent[call.mint]||0)<60000)return;
              sent[call.mint]=now;set('published',Object.fromEntries(Object.entries(sent).filter(([,t])=>now-t<600000)));set('latest',call);
              GM_setClipboard(call.mint,'text');announce(call);
              // A coin tab on the wanted site takes the call; with none, this tab opens the coin (VTCore.callPlan).
              const site=VTCore.coinSite(call.mint,wantSite()), plan=planFor(call);
              if(plan==='open')openCall(call,false);
              else if(plan==='receiver'||plan==='opening'){pend.set(call.id,{call,at:now});setTimeout(confirmCalls,VTCore.SPAWN.confirmMs+200);}
              GM_notification({title:'VolTrak · '+call.name,timeout:6000,text:[hintLine(call),{
                receiver:site===wantSite()?'Sent to your '+SITE_NAME[site]+' tab.':'Opening on '+SITE_NAME[site]+': '+SITE_NAME[wantSite()]+' has no page for this coin.',
                open:'Opened on '+SITE_NAME[site]+'.',opening:'A coin tab is still opening: it picks this call up.',
                paused:'Not opened: the last '+VTCore.SPAWN.maxMiss+' coin tabs never started the script. The VolTrak panel on Discord says what to do.',
                off:'Auto-open is off. Open the call from the Calls tab.'}[plan]].filter(Boolean).join('\n')});
              tgCall(call);
            });
          }
        }
        if(old.length){if(await addCalls(old.map(({text,...c})=>c)))added=true;for(const c of old)passed.set(c.id,c);}
        initial=false;
        const st='Watching VolTrak · '+calls().length+' calls saved';if(added||st!==status){status=st;render();}
      }finally{scanning=false;if(again){again=false;request();}}
    }
    readPage=async()=>{while(scanning)await sleep(30);await scan();while(scanning)await sleep(30);};
    const request=()=>{if(scanning){again=true;return;}scan();clearTimeout(timer);timer=setTimeout(()=>{if(scanning)again=true;else scan();},120);};
    const mo=new MutationObserver(mutations=>{if(mutations.every(m=>root.contains(m.target)||m.type==='characterData'&&!m.target.parentElement?.closest('li[id^="chat-messages-"]')))return;request();});
    mo.observe(document.body,{childList:true,subtree:true,characterData:true});setTimeout(scan,2000);every(5000,()=>{scan();confirmCalls();render();});
  }
  render();
}
if (typeof document !== 'undefined') {
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once: true}); else start();
  if (typeof location !== 'undefined' && location.hostname === 'photon-sol.tinyastro.io') { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', startPhoton, {once: true}); else startPhoton(); }
}
