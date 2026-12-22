// A small Tampermonkey stand-in: several tabs (discord.com, pump.fun, gmgn.ai) share one GM storage, GM_openInTab opens real tabs.
const {chromium} = require('playwright'); const fs = require('fs');
exports.make = async (scriptPath, opt = {}) => {
  const SRC = fs.readFileSync(scriptPath, 'utf8'), STUBS = fs.readFileSync(__dirname + '/stubs-mt.js', 'utf8'), REPLIES = fs.readFileSync(__dirname + '/replies.js', 'utf8');
  const version = (SRC.match(/@version\s+(\S+)/) || [])[1], name = (SRC.match(/@name\s+(.+)/) || [])[1].trim();
  const shared = {...(opt.store || {})}, log = [], errs = [], seen = {pumpApi: 0, gmgnFetch: 0, gmgnFetchPaths: []};
  require('./replies.js'); const R = globalThis.__replies;
  // each scenario starts clean. opt.coin, opt.world: this browser's own coin and scenario (see replies.js), for pump.fun tabs; gmgn.ai tabs are
  // answered from Node and share one world. opt.clock: pages start at this time and it only moves when the test says so (page.clock)
  Object.assign(globalThis.__world, {gmgn: 'ok', tradeMode: 'steady', t0: opt.clock || Date.now(), seq: 0}); const world = opt.coin || opt.world ? {...globalThis.__world, coin: opt.coin, ...opt.world} : globalThis.__world;
  const browser = await chromium.launch(), context = await browser.newContext({viewport: {width: opt.width || 1300, height: opt.height || 900}, deviceScaleFactor: opt.dsf || 1});
  const body = {
    'discord.com': () => '<ol id="msgs"></ol>',
    'pump.fun': () => '<main style="color:#9aa">pump.fun coin page</main>',
    'gmgn.ai': () => '<main style="color:#9aa">gmgn page</main>',
    'photon-sol.tinyastro.io': () => { const pool = i => ('PxxQ' + 'ABCDEFGH'[i]).padEnd(43, 'y') + 'z', m = i => ('Mxnt' + 'ABCDEFGH'[i]).padEnd(40, 'x') + 'pump';
      return Array.from({length: 6}, (_, i) => `<div class="row" style="color:#9aa"><a href="/en/lp/${pool(i)}">PH${i}</a> <span>MC $${20 + i}K</span> <span>Vol $${5 + i}K</span><button data-address="${m(i)}">copy</button></div>`).join(''); },
  };
  const wire = page => { page.on('pageerror', e => errs.push(new URL(page.url()).hostname + ': ' + String(e).slice(0, 300))); page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|net::ERR|Content Security Policy|Refused to|TrustedHTML|TrustedScriptURL/.test(m.text())) errs.push('console ' + m.text().slice(0, 200)); }); };
  await context.exposeBinding('__gmPush', async ({page}, k, v, del) => { if (del) delete shared[k]; else shared[k] = v;
    for (const p of context.pages()) if (p !== page) p.evaluate(([k, v, del]) => window.__gmRemote && window.__gmRemote(k, v, del), [k, v, del]).catch(() => {}); });
  await context.exposeBinding('__gmLog', async ({page}, kind, text) => { log.push({kind, host: new URL(page.url()).hostname, text}); });
  await context.exposeBinding('__gmOpen', async ({page}, url) => { log.push({kind: 'open', host: new URL(page.url()).hostname, text: url}); const p = await context.newPage(); wire(p); p.goto(url).catch(() => {}); });
  await context.route('**/*', async route => {
    const req = route.request(), u = new URL(req.url());
    if (u.pathname === '/__stubs.js') return route.fulfill({contentType: 'text/javascript', body: STUBS});
    if (u.pathname === '/__replies.js') return route.fulfill({contentType: 'text/javascript', body: REPLIES});
    if (u.pathname === '/__vts.js') return route.fulfill({contentType: 'text/javascript', body: SRC});
    if (req.isNavigationRequest() && body[u.hostname.replace(/^www\./, '')]) {
      const csp = u.searchParams.get('csp'), headers = csp === 'style' ? {'content-security-policy': "style-src 'self'"} : csp === 'tt' ? {'content-security-policy': "require-trusted-types-for 'script'"} : {};
      if (opt.slowMs && /pump\.fun$/.test(u.hostname)) await new Promise(r => setTimeout(r, opt.slowMs));   // a real coin page takes seconds to load
      const html = '<!doctype html><html><head><meta charset="utf-8"><script>window.__seed=' + JSON.stringify({store: shared, version, name}) + ';window.__world=' + JSON.stringify(world) + ';</script>'
        + '<script src="/__stubs.js"></script><script src="/__replies.js"></script>' + (opt.head || '') + '<script src="/__vts.js"></script></head><body style="background:#0b0e11;margin:0;min-height:100vh">' + body[u.hostname.replace(/^www\./, '')]() + '</body></html>';
      return route.fulfill({contentType: 'text/html', headers, body: html});
    }
    if (u.hostname === 'gmgn.ai') {   // the GMGN page asking its own site (relative fetch)
      seen.gmgnFetch++; seen.gmgnFetchPaths.push(u.pathname);
      const r = R.gmgn(u.pathname + u.search, req.postData());
      return r.__status ? route.fulfill({status: r.__status, body: r.body}) : route.fulfill({contentType: 'application/json', body: JSON.stringify(r)});
    }
    if (/pump\.fun$/.test(u.hostname)) { if (/^\/(api|vas|defi)\//.test(u.pathname)) seen.pumpApi++; return route.fulfill({status: 404, contentType: 'application/json', body: '{}'}); }
    return route.abort();
  });
  const open = async url => { const p = await context.newPage(); wire(p); if (opt.clock) await p.clock.install({time: opt.clock}); await p.goto(url); return p; };
  const setWorld = async patch => { Object.assign(world, patch); for (const p of context.pages()) await p.evaluate(patch => Object.assign(window.__world, patch), patch).catch(() => {}); };
  return {browser, context, shared, log, errs, seen, open, setWorld, world, version, name};
};
// One VolTrak alert as Discord renders it.
exports.discordMsg = (id, mint, name, sym, at, authorId = '999') => `<li id="chat-messages-1531866550968254514-${id}"><div><img src="https://cdn.discordapp.com/avatars/${authorId}/abc.png"><h3><span id="message-username-${id}"><span class="username_x">VolTrak</span></span><time datetime="${new Date(at).toISOString()}"></time></h3>
<article><div class="embedTitle_x">${name} ($${sym})</div><div class="embedDescription_x">CA: ${mint}\n#1 holder: 3.2%\nCluster 1: 12.5%\nTotal Holders: 1,204</div>
<div><div class="embedFieldName_x">MC</div><div class="embedFieldValue_x">$24.5K</div></div><div><div class="embedFieldName_x">Age</div><div class="embedFieldValue_x">12m 30s</div></div><div><div class="embedFieldName_x">Bonding Curve</div><div class="embedFieldValue_x">Not migrated</div></div></article></div></li>`;
exports.mint = (tag, suffix = 'pump') => (tag).padEnd(44 - suffix.length - 3, 'x').replace(/[0OIl]/g, 'x') + suffix;
exports.sleep = ms => new Promise(r => setTimeout(r, ms));
