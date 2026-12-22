// 5.3: who the dev side is and what it sold, read from the chain and from the trade list. The red verdict hangs on these figures:
// a curve or a burn address taken for a side wallet, or a dev sale counted twice, turns the bar red for nothing.
import {readFileSync} from 'node:fs';
import {createHash, generateKeyPairSync} from 'node:crypto';
import test from 'node:test';
import assert from 'node:assert/strict';

const src = readFileSync(new URL('../voltrak-steroids.user.js', import.meta.url), 'utf8');
const V = new Function(src.slice(src.indexOf('/* CORE START'), src.indexOf('/* CORE END */')) + '\nreturn VTCore;')();
const PUMP = '6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P', near = (a, b, m) => assert.ok(Math.abs(a - b) < 1e-6, (m || '') + ' ' + a + ' vs ' + b);
const wallet = () => V.b58encode(generateKeyPairSync('ed25519').publicKey.export({type: 'spki', format: 'der'}).subarray(-32));
// Solana's own rule for a program's account: hash the seeds with a counter from 255 down until the result is NOT on the curve
function pda(seeds, program) {
  for (let bump = 255; bump >= 0; bump--) {
    const h = createHash('sha256'); for (const s of [...seeds, Uint8Array.of(bump), V.b58decode(program), Buffer.from('ProgramDerivedAddress')]) h.update(s);
    const a = V.b58encode(h.digest()); if (!V.onCurve(a)) return a;
  }
}

test('a wallet passes the key test, the accounts that hold pools and curves do not', () => {
  for (let i = 0; i < 40; i++) assert.equal(V.onCurve(wallet()), true, 'a real key pair');
  // the five known pool authorities come out of the derivation exactly: one wrong answer at any step would give another address
  for (const [program, seed, want] of [['LanMV9sAd7wArD4vJFi2qDdfnVhFxYSUg6eADduJ3uj', 'vault_auth_seed', 'WLHv2UAZm6z4KyaaELi5pjdbJh6RESMva1Rnn8pJVVh'], ['CPMMoo8L3F4NbTegBCKVNunggL7H1ZpdTHKxQB5qKP1C', 'vault_and_lp_mint_auth_seed', 'GpMZbSM2GgvTKHJirzeGfMFoaZ8UR2X7F4v8vHTvxFbL'],
    ['675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8', 'amm authority', '5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1'], ['cpamdpZCGKUy5JxQXB4dcpGPiikHawvSWAd6mEn1sGG', 'pool_authority', 'HLnpSz9h2S4hiLQ43rnSD9XkcUThA7B8hQMKmDaiTLcC'], ['dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN', 'pool_authority', 'FhVo3mqL8PW5pH5U2CN4XE33DokiyZnUwuGpH2hmHLuM']])
    assert.equal(pda([Buffer.from(seed)], program), want);
  for (const a of ['WLHv2UAZm6z4KyaaELi5pjdbJh6RESMva1Rnn8pJVVh', 'GpMZbSM2GgvTKHJirzeGfMFoaZ8UR2X7F4v8vHTvxFbL', V.BURN_ADDRESS]) assert.ok(V.NOT_HOLDERS.has(a), a);
  for (const a of ['', 'x', 'not an address', null, undefined, '11111']) assert.equal(V.onCurve(a), true, 'unreadable: never quietly taken for a program account');
});

// ---- a small ledger: one coin, whole transactions as the RPC gives them ----
const str = s => { const b = Buffer.from(s), n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
const createIx = (mint, user, creator, disc = '181ec828051c0777', userAt = 7) => { const accounts = Array.from({length: 14}, (_, i) => 'acc' + i); accounts[0] = mint; accounts[userAt] = user;
  return {programId: PUMP, accounts, data: V.b58encode(Buffer.concat([Buffer.from(disc, 'hex'), str('Test coin'), str('TST'), str('https://example.com/a.json'), ...(creator ? [V.b58decode(creator)] : [])]))}; };
function ledger() {
  const mint = wallet().slice(0, 40) + 'pump', curve = pda([Buffer.from('bonding-curve'), V.b58decode(wallet())], PUMP), bal = new Map(); let n = 0;
  // moves: [[owner, tokens in % of supply]]
  const tx = (sec, signer, moves, ix = []) => {
    const owners = [...new Set(moves.map(m => m[0]))], pre = [], post = [];
    owners.forEach((o, i) => { const was = bal.get(o) || 0, now = was + moves.filter(m => m[0] === o).reduce((t, m) => t + m[1], 0); bal.set(o, now);
      const row = v => ({accountIndex: i + 1, mint, owner: o, uiTokenAmount: {amount: String(Math.round(v * 1e13)), decimals: 6}}); if (was > 0) pre.push(row(was)); post.push(row(now)); });
    n++;
    return {slot: 1000 + n * 5, blockTime: sec, transaction: {signatures: ['sig' + n], message: {accountKeys: [{pubkey: signer, signer: true}, ...owners.map(o => ({pubkey: 'ata' + o, signer: false})), {pubkey: mint, signer: false}], instructions: ix}},
      meta: {err: null, fee: 5000, preTokenBalances: pre, postTokenBalances: post, innerInstructions: []}};
  };
  const create = (sec, dev, pct, declared = dev) => tx(sec, dev, [[curve, 100 - pct], [dev, pct]], [{program: 'spl-token', programId: 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA', parsed: {type: 'initializeMint2', info: {mint}}}, createIx(mint, dev, declared)]);
  return {mint, curve, tx, create, buy: (sec, w, p) => tx(sec, w, [[curve, -p], [w, p]]), sell: (sec, w, p) => tx(sec, w, [[w, -p], [curve, p]]), send: (sec, a, b, p) => tx(sec, a, [[a, -p], [b, p]]), burn: (sec, a, p) => tx(sec, a, [[a, -p]])};
}
const read = (L, txs) => { const S = V.rugState(L.mint); V.rugCatch(S, txs); return S; };
const T = 1766000000, MS = T * 1000;

test('a coin that names a program account as its creator: the dev is the wallet that made it', () => {
  const mint = 'M'.padEnd(43, 'x'), user = wallet(), other = wallet(), shared = pda([Buffer.from('some-program'), V.b58decode(user)], PUMP);
  assert.equal(V.pumpCreator(createIx(mint, user, other), mint), other, 'a declared creator with a key counts, as before');
  assert.equal(V.pumpCreator(createIx(mint, user, shared), mint), user, 'a program account never holds or sells the coin');
  assert.equal(V.pumpCreator(createIx(mint, user, shared, 'd6904cec5f8b31b4', 5), mint), user, 'the newer create instruction, too');
  assert.equal(V.pumpCreator(createIx(mint, user, null), mint), user, 'no creator field (coins from before it existed)');
  assert.equal(V.pumpCreator(createIx(mint, shared, shared), mint), null, 'nobody with a key: the fee payer decides');
  assert.equal(V.pumpCreator(createIx(mint, user, other), 'another mint'), null);
  // read through a whole transaction
  const L = ledger(), dev = wallet(), cfg = pda([Buffer.from('some-program'), V.b58decode(dev)], PUMP), S = read(L, [L.create(T, dev, 60, cfg), L.sell(T + 100, dev, 20)]);
  assert.equal(S.creator, dev); assert.equal(S.creatorSrc, 'pump'); near(S.devBuy, 60); near(V.devSoldNet(S, MS + 200000, 600000), 20, '5.2.2 followed the fee account and saw a dev that held 0% and sold nothing');
});

test('GMGN’s creator: a program account says nothing about the dev, a wallet does', () => {
  const dev = wallet(), cfg = pda([Buffer.from('some-program'), V.b58decode(dev)], PUMP), g = creator => V.gmgnParse({stat: {data: {creator_hold_rate: 0, dev_team_hold_rate: 0.03}}, info: {data: [{dev: {creator_address: creator, creator_token_status: 'creator_close'}}]}});
  const a = g(dev), b = g(cfg), c = g('');
  assert.deepEqual([a.creator, a.devPct, a.devStatus], [dev, 0, 'creator_close']);
  assert.deepEqual([b.creator, b.devPct, b.devStatus], [null, null, null], 'its 0% would read as "the dev holds nothing"');
  assert.equal(b.devTeamPct, 3, 'the dev team figure stays'); assert.deepEqual([c.creator, c.devPct], [null, 0], 'no address given: the figure is kept');
});

test('what was sold is counted down from the highest holding, so a launch buy hides nothing and a buy-back is no sale', () => {
  const sold = rows => V.soldFromPeak(rows.map(([at, side, pct]) => ({at, side, pct})));
  assert.equal(sold([]), 0); assert.equal(V.soldFromPeak(null), 0);
  assert.equal(sold([[1, 'buy', 80], [5, 'sell', 60]]), 60, 'bought 80% at launch, dumped 60% five minutes later');
  assert.equal(sold([[1, 'sell', 5], [2, 'buy', 5], [3, 'sell', 5], [4, 'buy', 5]]), 0, 'sells and buys back: holds what it held');
  assert.equal(sold([[1, 'sell', 5], [2, 'buy', 5], [3, 'sell', 5]]), 5);
  assert.equal(sold([[1, 'sell', 30], [2, 'buy', 10], [3, 'sell', 4]]), 24, 'from the top: 30 out, 10 back, 4 out');
  assert.equal(sold([[1, 'buy', 10], [2, 'sell', 3], [3, 'buy', 50]]), 0, 'it holds more than ever');
  assert.equal(sold([[7, 'sell', 12], [7, 'buy', 12]]), 0, 'one second, any order'); assert.equal(sold([[7, 'buy', 12], [7, 'sell', 12]]), 0);
  assert.equal(sold([[3, 'sell', 4], [1, 'buy', 80], [2, 'sell', 60]]), 64, 'the order of the rows does not matter');
});

test('dev sales from the chain: a sale counts, a move to another wallet and burned tokens do not', () => {
  const L = ledger(), dev = wallet(), side = wallet(), w = wallet();
  const S = read(L, [L.create(T, dev, 60), L.buy(T + 5, w, 3), L.send(T + 20, dev, side, 25), L.burn(T + 40, dev, 10), L.send(T + 60, dev, V.BURN_ADDRESS, 5), L.sell(T + 80, dev, 12), L.buy(T + 90, dev, 2)]);
  near(100 * V.rugHolding(S, dev) / S.supply, 10); near(100 * V.rugHolding(S, side) / S.supply, 25);
  assert.equal(S.devSales.length, 2, 'the move and the sale; nobody was paid for burned tokens'); assert.deepEqual(S.devSales[0].to, [side]);
  const moved = e => e.to.length > 0 && !e.to.includes(L.curve);
  near(V.devSoldNet(S, MS + 100000, 600000, moved), 10, '12% sold, 2% bought back');
  near(V.devSoldNet(S, MS + 100000, 600000), 35, 'the move would count without the wallet check');
  near(V.devSoldNet(S, MS + 85000 + 600000, 600000, moved), 0, 'only the last 10 minutes'); assert.equal(V.devSoldNet({devSales: [], devFlows: []}, MS, 600000), null, 'supply unknown');
  // sending most of it to the curve and burning a crumb is still a sale
  const M = ledger(), R = read(M, [M.create(T, dev, 40), M.tx(T + 9, dev, [[dev, -30], [M.curve, 29.5]])]); near(V.devSoldNet(R, MS + 20000, 600000), 30);
});

test('a live trade of the dev is counted once when the chain brings the same transaction later', () => {
  const L = ledger(), dev = wallet(), txs = [L.create(T, dev, 60), L.sell(T + 30, dev, 15)], S = read(L, txs.slice(0, 1));
  assert.ok(V.rugTrade(S, {side: 'sell', wallet: dev, tokens: S.supply * 0.15, at: (T + 30) * 1000, hash: 'sig2'}));
  near(V.devSoldNet(S, MS + 40000, 600000), 15, 'seen live'); V.rugCatch(S, txs.slice(1)); near(V.devSoldNet(S, MS + 40000, 600000), 15, 'and read from the chain'); near(100 * V.rugHolding(S, dev) / S.supply, 45);
});

test('a history too long to read: a wallet holds what the chain lists now plus its trades since, not the rebuilt figure', () => {
  const L = ledger(), dev = wallet(), side = wallet(), S = read(L, [L.create(T, dev, 60), L.send(T + 5, dev, side, 55)]);   // the rest, with the side wallet's exit, was never read
  const at = MS + 3600000, ver = {at, ranked: [[dev, S.supply * 0.05]]};
  near(100 * V.rugHolding(S, side) / S.supply, 55, 'the rebuilt figure is an hour old'); near(V.heldAt(S, ver, side), 0); near(100 * V.heldAt(S, ver, dev) / S.supply, 5);
  V.rugTrade(S, {side: 'buy', wallet: side, tokens: S.supply * 0.07, at: at + 9000, hash: 'later'}); V.rugTrade(S, {side: 'sell', wallet: dev, tokens: S.supply * 0.02, at: at - 9000, hash: 'before'});
  near(100 * V.heldAt(S, ver, side) / S.supply, 7); near(100 * V.heldAt(S, ver, dev) / S.supply, 5, 'a trade from before the list is already in it'); assert.equal(V.heldAt(S, null, wallet()), 0);
});

test('GMGN’s figure can lag behind a sale: the same tokens are not counted as held and as sold', () => {
  const held = (readings, trades) => V.heldNow(readings.map(([s, v]) => ({at: s * 1000, v})), trades.map(([s, side, pct]) => ({at: s * 1000, side, pct}))), sale = [[20, 'sell', 22]];
  assert.equal(held([], sale), null); assert.equal(held([[0, null]], sale), null); assert.equal(V.heldNow(null, null), null);
  assert.equal(held([[0, 30]], []), 30); assert.equal(held([[0, 30]], sale), 8, 'sold after the answer');
  assert.equal(held([[0, 30], [22, 30]], sale), 8, 'the next answer is still the old figure'); assert.equal(held([[0, 30], [22, 30], [27, 30], [32, 8]], sale), 8, 'then it follows');
  assert.equal(held([[0, 30], [22, 8]], sale), 8, 'or it follows at once');
  assert.equal(held([[0, 30], [22, 30], [100, 30], [145, 30]], sale), 30, 'not after two minutes: then GMGN knows better');
  assert.equal(held([[0, 30], [26, 8]], [[20, 'sell', 22], [30, 'buy', 5]]), 13); assert.equal(held([[0, 30], [36, 8]], [[20, 'sell', 22], [30, 'buy', 5]]), 13, 'the sale is in, the buy not yet');
  assert.equal(held([[0, 30], [36, 13]], [[20, 'sell', 22], [30, 'buy', 5]]), 13); assert.equal(held([[0, 40], [30, 40]], [[20, 'buy', 15]]), 55, 'a buy that GMGN has not counted yet');
  assert.equal(held([[0, 30], [10, 12], [22, 12]], sale), 0, 'tokens moved elsewhere, then a sale: never below zero'); assert.equal(held([[40, 8]], sale), 8, 'the first answer after a sale counts it');
  assert.equal(held([[0, 30], [45, 10]], [[20, 'sell', 12], [25, 'sell', 8], [44, 'sell', 3]]), 7, 'two of three sales are in');
});
