# Browser checks (simulated pages)

The real sites (Discord, pump.fun, GMGN, Photon) cannot be reached from the build machine, so these run the
userscript in headless Chromium against **fake pages**: a stand-in for Tampermonkey (`GM_*` functions, one storage
shared by every tab, `GM_openInTab` opening real tabs) and made-up answers for GMGN, DEX Screener, Jupiter and Telegram.
They show that the script's own logic works. They say nothing about how the real sites behave.

Needs [Playwright](https://playwright.dev) (`require('playwright')` must resolve). Not part of `npm test`.

```
npm run test:browser          # flow + edge + ui + review + verdicts + crowd + chain + history + the monitor side by side, about 2 minutes
node test/browser/flow.cjs voltrak-steroids.user.js             # one suite
ONLY=P node test/browser/review.cjs voltrak-steroids.user.js    # one case (letters in edge.cjs and review.cjs, names in verdicts.cjs, chain.cjs and history.cjs)
```

| File | What it checks |
|---|---|
| `run.cjs` | Starts everything below except `single/coin.cjs`, each case in its own process. Logs and screenshots go to `test/browser/shots/`. |
| `flow.cjs` | Calls from Discord across tabs: the first call opens a pump.fun tab, later calls reuse it, a Bonk coin opens on GMGN, "Use this tab for calls", the "Open coins on" setting. |
| `edge.cjs` | GMGN answering 403 on pump.fun, a burst of trades, a coin with no trades yet, strict page rules (inline styles refused, Trusted Types), Auto-open off, a receiver saved by an older version, two calls 0.7 s apart. |
| `ui.cjs` | Name and version in the panel, hide to a corner and back (pump.fun, Discord, Photon). Writes screenshots to `test/browser/shots/` (set `DSF=2` for sharp ones). |
| `review.cjs` | 5.2.2: a Bonk call followed by a pump.fun call, a receiver tab that was closed or froze, tabs that never start the script, panel hidden from the start, Auto-open off, "Use this tab for calls" with two GMGN tabs, a Bonk tab sent to the background, a page that rebuilds itself, two Discord tabs seeing the same call. |
| `verdicts.cjs` | 5.3: one made-up coin per verdict (one team holding it, the team selling, no sell route, high and low crash odds, too quiet, no data, costly exit, up 5x, up 60x, dev sells a little, another launchpad, you are in, bar switched off). Checks the bar, the facts, the tiles, the collapsed bar, the corner button and the saved record; plus the Telegram messages and the desktop notification for a one-team alert and a normal one. `ONLY=<name>` runs one case. |
| `crowd.cjs` | 5.4: when the buyers are read. A busy coin with slow answers (voice, saved record and Telegram say what the bar says), a tab opened in the background and looked at 4 minutes later, and a verdict record made by older rules. |
| `chain.cjs` | 5.3: who counts as the dev side. A made-up blockchain and a clock the test moves (ten minutes pass at once). A launchpad's curve or pool and the burn address are not the dev, burned tokens are not a sale, coins that name a program as their creator, side wallets found late, sales before the page was open, buy-backs, GMGN figures that lag behind a sale, no way to sell, one spoken verdict once the checks are in, what Telegram and the saved call say. `ONLY=<name>` runs one scene, `ONLY=1/4` a quarter of them. |
| `history.cjs` | 5.3.1: "Test my calls" and "Load channel history" on a made-up Discord channel that loads old messages while you scroll up and drops the newest ones from the page. More alerts than the script saves, alerts without a name line, a call that comes in meanwhile, stopping and going on, the report's numbers, what is (and is not) in the saved file, a tab in the background, the wrong channel. 5.4.1: a price site that refuses, a call that comes in while old alerts load, a double click, a channel standing on an old message, alerts saved earlier, another sender. `ONLY=<name>` runs one scene. |
| `single/coin.cjs` | One GMGN coin page: the tools box (bot rules, mint, sell check, slippage, exit coach, daily limits). |
| `single/mon.cjs` | The coin monitor on a GMGN list page and the Photon dock: signals, no alert of any kind (5.4.1), paper trades, hidden tab, card clicks, the settings that are left. |

The made-up coin is `world.coin` in `replies.js` (price, holders, dev share, top 10, volume, age, stage, exit cost, dev
sales, older trades, side wallets, creator); a case passes its own values with `H.make(script, {coin: {...}})`. `world: {chain, fail}`
adds blockchain answers and failing GMGN or Jupiter requests, `clock: <start time>` a clock that only moves when the test calls `page.clock`.

`harness.cjs`, `stubs-mt.js` and `replies.js` are the shared stand-ins; `single/stubs.js` is the older one-tab stand-in.
