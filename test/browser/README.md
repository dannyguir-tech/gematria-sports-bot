# Browser checks (simulated pages)

The real sites (Discord, pump.fun, GMGN, Photon) cannot be reached from the build machine, so these run the
userscript in headless Chromium against **fake pages**: a stand-in for Tampermonkey (`GM_*` functions, one storage
shared by every tab, `GM_openInTab` opening real tabs) and made-up answers for GMGN, DEX Screener, Jupiter and Telegram.
They show that the script's own logic works. They say nothing about how the real sites behave.

Needs [Playwright](https://playwright.dev) (`require('playwright')` must resolve). Not part of `npm test`.

```
npm run test:browser          # flow + edge + ui + review, about 12 minutes
node test/browser/flow.cjs voltrak-steroids.user.js
```

| File | What it checks |
|---|---|
| `flow.cjs` | Calls from Discord across tabs: the first call opens a pump.fun tab, later calls reuse it, a Bonk coin opens on GMGN, "Use this tab for calls", the "Open coins on" setting. |
| `edge.cjs` | GMGN answering 403 on pump.fun, a burst of trades, a coin with no trades yet, strict page rules (inline styles refused, Trusted Types), Auto-open off, a receiver saved by an older version, two calls 0.7 s apart. |
| `ui.cjs` | Name and version in the panel, hide to a corner and back (pump.fun, Discord, Photon). Writes screenshots to `test/browser/shots/` (set `DSF=2` for sharp ones). |
| `review.cjs` | 5.2.2: a Bonk call followed by a pump.fun call, a receiver tab that was closed or froze, tabs that never start the script, panel hidden from the start, Auto-open off, "Use this tab for calls" with two GMGN tabs, a Bonk tab sent to the background, a page that rebuilds itself, two Discord tabs seeing the same call. |
| `single/coin.cjs` | One GMGN coin page: the tools box (bot rules, mint, sell check, slippage, exit coach, daily limits). |
| `single/mon.cjs` | The coin monitor on a GMGN list page and the Photon dock: signals, alerts, paper trades, hidden tab, card clicks. |

`harness.cjs`, `stubs-mt.js` and `replies.js` are the shared stand-ins; `single/stubs.js` is the older one-tab stand-in.
