# Kalshi Gematria Bot

A Tampermonkey userscript that adds a floating gematria calculator to [Kalshi](https://kalshi.com) sports markets.

## What it does

- Adds a draggable panel to any Kalshi page
- Calculates English ordinal gematria (A=1, B=2, …, Z=26) and full reduction values
- Lets you enter two market sides and an optional date
- Suggests a pick based on the numbers
- Tries to auto-detect team/market names from the page title

## Install

1. Install the [Tampermonkey extension](https://www.tampermonkey.net/) in your browser.
2. Click the raw `kalshi-gematria-bot.user.js` file in this repo.
3. Tampermonkey will prompt you to install the script.

Or copy the contents of `kalshi-gematria-bot.user.js` into a new Tampermonkey script.

## How to use

1. Open any Kalshi sports market page.
2. The Gematria Bot panel appears on the top-right.
3. Enter Side A and Side B (team names, player names, or market titles).
4. Optionally enter the event date.
5. Click **Calculate**.

## Pick logic

1. If one side's reduced value matches the reduced date value, that side is the pick.
2. Otherwise, the side with the higher ordinal gematria value is the pick.
3. If both values are equal, it's a tie.

## Disclaimer

This is for entertainment only. Gematria is not a proven betting or trading strategy. Do not risk money based on this script.

---

# VolTrak Steroids

`voltrak-steroids.user.js` is a separate Tampermonkey userscript for Discord + pump.fun / GMGN (and Photon lists): VolTrak calls open on the coin's page with a live panel (holder data and trades read from GMGN, rug checks, a grade, a verdict bar), plus volume-bot detection, a coin monitor and a backtest of past calls. It is analysis only and never submits trades.

Regression tests for its pure core (`VTCore`): `node --test test/*.test.mjs` (107 tests). The verdict rules: `docs/voltrak-roadmap.md` §3; the tests behind them: §19 and §20.

### 5.4.1

- **The Scan tab's 🔥 MOVING alert is gone:** no tag, no pop-up, no beep, no Telegram message, and its four settings are out. 20,754 such coins lost 12% per trade on average, and in the newest test they did no better than any other coin on the list.
- The signals stay on the cards as plain tags (2nd leg, holders, curve, theme, VolTrak call), and so does the "Signals" filter.
- The browser's paper trader still takes the same coins, without a sound. A minimum score you had set before still counts for it ("Paper trader: min score").
- Alerts for a coin you have open are untouched: team selling, exit coach, call pings.
- **Reload open GMGN and Photon tabs** after the update: a tab keeps the old version until then.
- **"Test my calls" is harder to break:**
  - If the price site does not answer, it stops after 5 calls and says so. Before, it counted to 300 and said "Done" with no prices in the file.
  - It starts at the newest message, even when the channel stands on an old one, and a double click counts as one click.
  - A call that comes in while the old alerts load is announced afterwards. Before, it was saved without a word.
  - The file now holds the full text of every alert, also of those saved earlier, and no longer the 10-second price readings (up to 20 MB). Those stay in "Export data".
  - "Re-learn VolTrak sender" now also clears the "unverified" mark on alerts that are already saved.
- No verdict rule changed, so your record goes on.

### Tests of Dec 30 – 31, 2026

Two questions: is there a combination of filters that prints, and is there anything else that makes money. The only change that followed is 5.4.1.

- **Filters: no combination prints.** Best new list −4 to +1% per trade after costs on days it had never seen, any coin about −22%. Of the script's own groups "low crash odds" is the best (−8 / −3%); the Scan tab's 🔥 MOVING alert is no better than any other coin. The model that earned on paper until October lost 14 to 24% per trade in November (`docs/voltrak-roadmap.md` §22, `research/filter-search/`).
- **Outside memecoins:** crypto futures rules made +1 to +6% in 2026, about what dollars pay. Buying "No" on far-off Polymarket questions is the only idea that survived five checks and its unseen bets (final reading January 2, 2027), and it is worth about 6% a year (§23, `research/low-fee-rules/`, `research/polymarket-no/`).

### 5.4.0

**Why:** the question was which winners to copy, daily and steady ones, "without getting dumped on". 60 days of real pump.fun trades were replayed with a pretend copier behind every wallet. No copy system holds up (`research/copy-test/README.md`), but one sign tells where a buyer gets dumped on. That sign is now in the script.

**New: 🟡 "DUMP RISK — mostly strangers are buying"**
- When a coin page opens, the script looks at who bought in the last 5 minutes and how many of those wallets it has already seen buying on two or more of your other coins. Far fewer than usual (under 60% of your usual share) turns a blue bar yellow.
- In the test 1 in 4 of these trades lost half or more. On the coins that stay blue it was 1 in 16. It happened at least twice as often in every one of the six periods tested.
- It counts wallets this browser saw buying on **two or more** other coins. It learns by itself and needs about 20 coin pages first. Until then the new row "Known buyers" says "learning, 7 of 20 coins" and nothing else changes. The list of wallets stays in your browser.
- It protects against the big loss. It does not find winners: the average trade is the same.
- The same sign now counts in the crash odds, and it is the first reason shown while you are in the coin.

**Corrected: the Scan tab's alert is worse than I had said.** 5.3.0 said −6.5% per trade on 10,179 alerts. That test had left out every coin that died before its 150th trade. With them, on five periods: 20,754 alerts, **−12% per trade**, 29% won. The card, the settings and the Telegram text say so now.

**Winner wallets no longer set off an alert.** In the test 9 alerts in 10 had two or more of them, and coins with them lost 10 to 12% per trade. They are still shown, as a plain note.

**The 5.3 rules held up on three periods they had never seen** (4,265 more coins): one-team coins −44% per trade, blue ones −7%, and the crash odds were right (of the coins said to crash 84% of the time, 88% did). The line under each verdict now uses all 8,553 coins and also says how often a trade lost half or more.

- New report table "Known buyers at the call, against your usual" and two CSV columns (`x49_known_buyers`, `x49_known_buyers_usual`).
- Your verdict record starts again at zero, as with every rule change. Older records stay in their own table.
- Not tested on Bonk or Stonk.fun coins, nor on the real websites.

### 5.3.1

- **"Test my calls"**: one button on top of the Calls tab (on Discord, with the VolTrak channel open). It reads the channel's old alerts, gets 1-minute prices for the newest 300 calls (about 35 minutes), then opens the report and saves one file, `voltrak-calls-<date>.json`. Buys 1 minute after the alert, careful fills, 7% costs. Stop it any time to see the result so far; press again for the next 300.
- **"Load channel history" on a long channel.** On the simulated channel it froze the Discord tab as soon as there were more alerts than the script saves (2,000). It now saves a page of alerts in one go and always keeps the newest 2,000. It also waits while the tab is in the background and goes back to the newest message at the end, because Discord shows no new calls while you are scrolled up.
- **"Export data"** now also holds the prices, what the script said about each call when it came in, the chain checks and the full text of the old alerts. It holds no keys, no wallet and none of your trades.
- No rule changed (scoring rules 5.3.0).

### 5.3.0

**Why:** the script said "do not chase", "dump now" or "stay away" on almost every coin, including the ones that went 50x. So the old rules were checked against real coins: 4,288 pump.fun coins from three periods in September and October 2026, replayed trade by trade through the script's own code, plus 16,465 public calls with their later peak.

**What the check found**
- **The old warnings meant nothing.** 141 of those coins went 10x or more after the call. 5.2.2 had said DUMP NOW on 69 of them, WAIT on 46, STAY AWAY on 26 and green on none. Coins with a green light did no better than the rest.
- **"Do not chase" was wrong.** A coin doubled again about 4 times in 10 at every level: at the call, after 2x, after 10x, after 50x.
- **One sign does matter: one team holding half of the supply or more.** About 1 call in 5. 97% of them crashed, the average trade lost 50%.
- **Crashes can be estimated.** When the panel says 34%, 36% of such coins crashed; when it says 84%, 85% did.
- **Nothing picks winners in advance.** With the one-team coins taken out, every group still loses 7 to 10% per trade after costs. So there is no green light any more.

**What the bar says now**
- 🔴 **Red**: one team controls the coin, a trap (it cannot be sold, or tokens can be frozen or minted), or selling costs almost half.
- 🟡 **Yellow**: crash odds of 75% or more, hardly any trading, not enough data yet, or a costly exit. If you are in the coin you see the same reason first, then your exit plan.
- 🔵 **Blue**: none of these, with the crash odds. Not a buy signal, and the bar says so.
- Of the 141 coins that went 10x or more, 94 are blue at the call, 40 yellow and 7 red.
- Under the verdict: what happened to coins like it in the check, or your own results once you have scored calls.
- How far the coin already ran is a plain fact ("Now 9.3× the call price. About 4 in 10 coins doubled again from here"), never a warning.

**Also changed**
- The four tiles are now Dev side, Crash odds, Round trip and Data. The full list is sorted into trap signs, crash signs, your cost, and "other numbers · no effect in the test".
- "The team is selling" (notification, Telegram, red flash) goes off only while one team controls the coin. A dev selling a small bag changed nothing in the check, so it is a fact line now.
- The small collapsed bar and the hidden corner button turn red with the verdict and say why.
- A likely one-team coin is flagged with the call itself, before any data has loaded: very few holders for the market cap ($1,500 or more per holder above $100K). It is in the Telegram message and the desktop notification.
- "Copy for AI" tells the other AI the same findings.
- New report tables: verdict, crash odds, dev side and market cap per holder at the call. Records of older rules stay in their own table; the 5.3 record starts at zero.
- Four new CSV columns: `x49_verdict_type`, `x49_dev_side`, `x49_crash_odds`, `x49_mc_per_holder`.
- The Bot row says what the paper bot would do in plain grey. It used to show a green "BUY" or a red "NO".
- The Scan tab's "🔥 STRONG" is now "🔥 MOVING", and the alert text says it is not a buy signal. Which coins set it off has not changed.
- Four labels that were cut off now show in full, for example the crash odds in the header while another tab is open.
- The paper bot's rules, the monitor score and the 4.3 baseline grade are unchanged.

**Two more things checked on the same trade data (24,256 coins)**
- **The paper bot's rules**: 677 buys, −6.3% per trade on average, 36% won. Better than random coins (−14%), still losing. Hosting the bot with these rules is not recommended.
- **The Scan tab's alert**: 10,179 alerts, −6.5% per trade on average, 34% won. (Too good: see 5.4.0. The right number is −12%.)

**Who counts as the team (fixed after an independent review, before release)**
- A launchpad's curve, a pool, a token lock and the burn address are programs, not a side wallet of the dev. With a Helius key they could turn a clean Bonk coin red ("one team holds 70%").
- About 1 coin in 10 names a program, not a person, as its creator. The dev is then the wallet that launched it (this needs a Helius key; without one only GMGN's dev-team total counts).
- "Sold" now means sold and not bought back in the last 10 minutes, and includes sales from before you opened the page. Burning tokens is not selling.
- When GMGN's figure lags behind a sale, the same tokens no longer count as both held and sold. That could raise a false "the team is selling".
- Side wallets that sold later no longer count as still holding when the coin's history is too long to read.
- One failed Jupiter quote no longer turns a red "cannot be sold" back to blue.
- The voice speaks once, when the checks are in, and once more if the bar turns red. Telegram and the saved record wait up to 55 seconds for missing data, so they say what the bar says.
- The alert's own figures are ignored on a coin older than 4 hours, and coins on other launchpads are saved as SKIP.

**Limits.** About 3.5 days of pump.fun trades and one public call record, not VolTrak's own calls. GMGN's tags, smart money, mint traps and the sell route could not be tested. All numbers, methods and gaps: `docs/voltrak-roadmap.md` §19; the rules themselves: §3; the scripts to repeat the test: `research/coin-replay`.

**Under the hood**
- 117 tests in total (`npm test`): 95 userscript, 16 engine, 6 bot. Browser runs on simulated pages (`npm run test:browser`): call flow (30 checks), edge cases (31), panel and corner button (28), the review cases (62), one coin per verdict (188), who counts as the team on a made-up blockchain (46), testing past calls on a made-up channel (33). Of those 46, 20 fail on 5.3.0 as it was before the review.

### 5.2.2

Fixes only. The scoring rules did not change and are still named 5.2.1 (Settings shows "VolTrak Steroids 5.2.2 · scoring rules 5.2.1"), so the record and the report's tables carry on. An independent review of the pump.fun code in 5.2.1 found the first eight defects below; the last three turned up while fixing them.

**Fixed**
1. **Old trades came back after every clean-up (pump.fun).** On a slow coin the 4-second read went back past the 6 minutes the tab keeps, so those old trades were added again after each clean-up. The list swung between about 9 and 50 trades and the price, the drop from the high and the bot counts flickered with it. The read now stops at a trade it already holds or at the 6-minute edge, and no trade is handed on twice.
2. **A Bonk or Stonk.fun call held back the next pump.fun call.** The GMGN tab opened for it counted as "a coin tab is still opening", so a pump.fun call within 20 seconds was not opened. Only a tab on the site calls open on counts now.
3. **A call could go nowhere.** A coin tab closed a moment ago still counted as connected for 20 seconds, a frozen or crashed one for 90. A call handed to it was lost. Discord now looks again after 6 seconds and opens any call that no tab signed for; the notification says so.
4. **Grades were made without bot data.** With the panel hidden to the corner the bot counts stopped, so the corner button's colour, the saved verdict and the Telegram grade were made without them. They are counted while hidden now, a count older than 20 seconds is not used, and a background tab with no job saves no record.
5. **"Use this tab for calls" could hand the role to another tab.** It changed the setting before taking the role. It takes the role first now.
6. **Chain catch-up ran every 20 seconds on pump.fun** instead of every 2 minutes, which spends Helius credits. It is every 2 minutes again while the trade list has no hole.
7. **Two faults in reading the trade list.** A row repeated from the page before could end a read early, and a row with no transaction hash and no wallet was added again on every read.
8. **No stop when opened tabs never start the script** (the site blocking it, or Tampermonkey switched off for it). After 3 tabs in a row that never start, Discord opens no more, says why in its panel and in the notification, and tries once more every 30 minutes. Any coin tab that does start clears it.
9. **Bonk and Stonk.fun calls kept no records.** With calls opening on pump.fun, these coins open in a GMGN tab, and no tab holds the receiver role on GMGN. That tab recorded no bot stats for the call and stopped reading data the moment it went to the background, so the verdict was saved from whatever had loaded by then, or not at all. For the call's first 3 minutes it now does that record keeping itself, in front or not, then rests.
10. **Part of the panel's styles could be lost** when a page rebuilds itself after loading. All of the panel's styles now sit inside the panel, so they come back with it.
11. **Two Discord tabs opened the same call twice.** With Discord open on the VolTrak channel in two tabs and no coin tab open, both tabs opened the coin and both announced it. The first tab to see a call now takes it; the other stays quiet.

**Smaller**
- The Auto-open switch is on the Discord panel too. While it is off, no text claims a call was sent to a tab.
- The open tab of the panel is remembered per site, so pump.fun no longer changes GMGN's.
- Discord signs for a call it opens on the other site, so a coin tab cannot open it a second time.
- The verdict object the script leaves on GMGN's page for other tools is not put on pump.fun's page.
- Trade reads that get no answer slow down: 8, 16, 32, then 60 seconds apart until one works.
- A notification clicked while its coin tab is in the background opens a tab in front instead of moving the hidden one.

**Kept on purpose**
- One refusal from GMGN (HTTP 403 or 429) pauses every GMGN read in that tab for 60 seconds.
- The red "do not buy" box is hidden with the panel. The corner button turns red instead.

**Known, not changed**
- On a page with strict style rules, the panel's styles go in through Tampermonkey. If such a page also rebuilds its `<head>`, they are not added again.
- A spoken briefing can be blocked by the browser in a tab that has not been clicked yet.

**Not verified on the real sites** (the build machine cannot reach them): the same list as under 5.2.1.

**Under the hood**
- 105 tests in total (`npm test`): 83 userscript, 16 engine, 6 bot. Browser runs on simulated pages (`npm run test:browser`): call flow (30 checks), edge cases (31), panel and corner button (28), the review cases (62). Of the first 46 review checks, 29 fail on 5.2.1 as it was.

### 5.2.1

Built on 5.2.0, which was edited outside this repo with another tool (there is no 4.9.7 to 5.1.x here). Four parts: coins open on pump.fun, the panel hides to a corner, the name and version show in the panel, and the fixes from an audit of 5.2.0.

**Coins open on pump.fun**
- New setting **Open coins on**: pump.fun (default) or GMGN. A Discord call opens `pump.fun/coin/<address>`; later calls move that same tab.
- pump.fun only has pages for coins whose address ends in `pump`. Bonk and Stonk.fun coins open on GMGN, in a new tab.
- "Use this tab for calls" on a coin tab makes that tab's site the one calls open on.
- The panel's data still comes from GMGN (holder list, tags, trades), read-only, plus DEX Screener and Jupiter. A pump.fun page has no GMGN live stream, so trades are read every 4 seconds there (8 seconds in a hidden tab).
- If GMGN refuses requests made from a pump.fun page (HTTP 403), the panel says so, pauses those requests for 60 seconds and keeps running on DEX Screener data. The way back: Settings → Open coins on → GMGN.
- GMGN-only, so absent on pump.fun: the Scan tab, the census report button, the fee number read off GMGN's page, the quick-trade hotkeys.
- Links in alerts, Telegram messages and Photon card clicks follow the same setting.

**Hide to a corner**
- ✕ in the header, or Alt+V, hides the panel to a small ⚡ button. Click it, or press Alt+V again, to bring the panel back.
- The button's ring shows the verdict colour and its tooltip the coin and verdict. It pulses when a call arrives while hidden.
- Setting for the corner (bottom right by default). Hidden or shown is remembered per site: pump.fun, GMGN, Discord, Photon.
- Photon: the floating "copy report" pill is gone. Its button sits at the bottom of the dock. Alt+V now works on Photon (it did nothing before).

**Name and version**
- The header chip ("STEROIDS 5.2.1"), the About line in Settings and the Photon dock title read the version of the installed script, so they cannot drift from `@version`. A test fails if the header name, header version and fallback disagree.

**Audit of 5.2.0: fixed**
1. **Fees cancelled holder risk.** 8+ SOL of fees paid (or "DEX paid" + boosts with no fee data at all) set the insider, top 10, bundler, cluster and repeat-funder penalties to zero. A coin with 36% insiders and a 40% top 10 read GREEN LIGHT. Fees now score in Demand only (−2 to +2) and never touch a Risk check or a hard stop.
2. **Insider bag invented without the holder list.** 5.2.0 filled the bag from GMGN's totals when the holder list had not loaded. Unknown now stays unknown (grade PARTIAL) and the panel shows the totals as a floor ("≥X%").
3. **Monitor limits moved with fees.** High fees loosened the alert limits and unknown fees were treated better than low fees. One fixed set now: top 10 over 35%, bundlers over 30%, dev over 8% or rug ratio 0.35+ blocks a strong alert.
4. **The panel's Bot row no longer matched the paper bot.** It mirrors the bot's rules again (parity test).
5. **Paper trader rug exit softened.** A rug is a total loss again, as agreed.
6. **The saved rule verdict depended on your own open position.** It is saved as if flat.
7. **Record and tables mixed four rule versions.** Each saved call carries its rules version; the record and the report's verdict tables count only the running version (5.2.1 starts at zero).
8. **Every late bundler or sniper was dropped from the insider bag.** A wallet now leaves the bag only with GMGN's trading-app tag, a late or expensive entry, and no dev, rat, insider or bait tag.
9. **Slow round trips were overwritten by the mirror-trade rule** in the bot detector. Fixed.
10. **Slippage cap was 10%.** Back to the agreed 5%.
11. **A made-up tip address** in the code. Removed.
12. **A Jupiter rate limit or timeout read as "no sell route" (honeypot).** Only Jupiter's own "no route" answer (HTTP 400) counts now. Anything else shows as unknown.
13. **Good points and waivers without data.** Volume/MC gave +1 with no bot reading. The "liquid runner" exception passed with no exit quote. The absorbed-bundle waiver passed with no first-buyer reading (that one is older than 5.2.0). Each needs its reading now.

**Audit of 5.2.0: kept**
- Positive Risk points count only when no Risk check is negative, so a dispersed top 10 can no longer cancel a serial-rugger dev.
- Rat and bait tags, dev team and dev side wallets, GMGN's rug ratio from 0.30, mint traps and "no sell route" as hard stops.
- Two-sided organic buy share, net buyers, the all-in exit cost, the points for a coin far below its call.

**Not verified on the real sites** (the build machine cannot reach them): pump.fun's page rules and in-page navigation, whether GMGN answers requests made from a pump.fun page, and GMGN's fee field names and units. The thresholds have no track record: none was tested against outcomes.

**Under the hood**
- 87 tests in total (`npm test`): 65 userscript, 16 engine, 6 bot. Browser runs on simulated pages: call flow across Discord, pump.fun and GMGN tabs (30 checks), edge cases (31), panel and corner button (28). They are saved in `test/browser` (`npm run test:browser`, needs Playwright).

### 4.9.6

The scanning upgrades and the coin-page tools in one release (there is no 4.9.5).

**Monitor (GMGN Scan tab and the Photon dock)**
- **Keeps scanning when the tab is hidden** (it used to pause). GMGN's own data frames keep it running even when the browser slows background timers.
- **Alerts**: a desktop notification, a beep and Telegram when a coin turns strong. Strong means score 6+ while waking, 2+ winner wallets, or two signals together. Once per coin per 30 min, at most 20 an hour; settings to turn each off.
- **New signals on the cards**:
  - Winner wallets ×n
  - VolTrak call (the same coin was called on Discord)
  - 2nd leg (pump, pullback that held, climbing again)
  - Holders +n/min
  - Curve 70–95% (graduation run)
  - Theme (words trending in the names of coins pumping now)
  - A "Signals" filter
- **Winner wallets**: early buyers of coins that doubled (from the scoreboard), then looked for on the list's strongest coins. Needs your Helius key; capped at 200 calls an hour (setting).
- **Browser paper trader**: paper trades strong coins with the bot's exits while a GMGN or Photon tab is open; the scoreboard shows today, bankroll and green days. Rough: market cap stands in for price, flat 2.5% cost a side.
- **Photon cards open the coin on GMGN** in a new tab (never Photon's own page), or copy the contract address (Settings → Photon card click).

**Coin page (tools box under the verdict bar)**
- **Bot**: BUY / NO from the paper bot's own rules, with the reasons; hover for every rule. Unknown data blocks BUY.
- **Mint**: red flag if the dev can still mint or freeze, or the token has a transfer hook, permanent delegate, frozen-by-default accounts, pausable transfers or a transfer tax (Helius, once per coin).
- **Sell**: warns when Jupiter finds a buy route but no sell route (possible honeypot), or the round trip costs 15%+.
- **Slippage**: suggested slippage for your trade size from pool depth, recent volatility and buying ahead of you; "SKIP" when it is too crowded. Plus Helius's priority fee estimate.
- **Organic**: share of 5-min volume left after removing round trips inside funding clusters (who funded the 20 biggest wallets).
- **Exit coach**: "I'm in" (or automatic from your wallet's fills) applies the agreed exits and alerts "SELL HALF / SELL ALL" on the desktop and Telegram, also for coins not on screen. "Sold half / Sold all" log the result.
- **Daily limits**: today's P&L and trades against your bankroll, loss limit and trade cap. When a limit is hit the box turns red and the verdict bar reads "DAILY LIMIT HIT".

**Under the hood**
- The bot rules and exits in the script are tested against the engine's own code: same filters and the same exits, reasons and times on 200 random price paths.
- 73 tests in total (`npm test`).

### 4.9.4

- **Copy for AI** (monitor, on GMGN and Photon): copies the current list with fixed instructions for a chat agent such as Grok. The agent answers `PICK <mint> | reason` (at most 2) or `NONE`.
- **Log AI picks**: paste the agent's answer. Only coins from the copied list count (made-up addresses are ignored). Each pick is saved with its market cap, next to a coin from the same list it did not pick.
- **AI picks scoreboard**: what the picks did 1 hour and 4 hours later (median change, share higher, share down 80%+), against the not-picked coins. Checks run while a GMGN or Photon tab is open; a check more than 2 hours late is skipped. About 50 picks are needed before it means anything.
- The agent never trades and nothing is sent anywhere: you copy and paste by hand.

### Paper bot (`bot/`)

Runs 24/7 on a server: watches every new Pumpfun launch, applies the engine's rules, paper trades with the engine's exits (no wallet, no real money), sends Telegram alerts and a daily report, and saves every finished coin for the backtest. `npm test` runs everything. Deploy guide: `bot/DEPLOY.md`.

### Backtest engine (`engine/`)

Separate from the userscript: tests whether rules that scan new Pumpfun / Bonk / Stonk.fun coins make money after costs, day by day, against random coins. Runs on fake coins now; `engine/bin/backfill.mjs` pulls real past Pumpfun coins with a Helius key. See `engine/README.md`.

### 4.9.3

Built on the 4.9.2 file in use (4.9.0 plus a launchpad filter).

- **Three launchpads only: Pumpfun, Bonk and Stonk.fun.** Bonk covers GMGN's "bonkers" label, letsbonk / bonk.fun and mints ending in "bonk". Coins from any other launchpad, or whose launchpad is not known, are not listed in the monitor; the verdict bar says SKIP.
- **A dump warning comes before SKIP**, so a coin you already hold still warns you.
- **The launchpad skip is saved on its own.** The saved verdict is what the trading rules said, so the verdict table in the backtest stays a test of the rules. The report has a table per launchpad and the CSV a launchpad column.
- **DEX Screener lookups follow the settings again** (verdict bar on, tab visible or receiving calls).
- **Removed a stray word at the end of the file** that threw an error on every page.
- **The script name now carries the version** and changes with every release.

### 4.9.0

The 4.5–4.8 add-ons (wake-up monitor, Scanner tab, Photon dock, verdict bar, tape and bundle rules) rebuilt on top of the verified 4.4.2. The 4.8.3 file was a fork of 4.4.0: it had none of the 4.4.1/4.4.2 fixes and most of the backtest report had been cut out of it.

- **Back from 4.4.2.** The position-card, speed-table, bucket-test, bot-pairing and Discord fixes, and the full report: speed table, your real trades, measured cost, forward test, late checks, bots on past calls, CSV export.
- **Faster.** On a busy coin page the panel now costs about a third of the main-thread time (87 ms per second against 268, measured in Chromium on a simulated page). The causes were two endless CSS animations, four full rebuilds of the panel per second, and three add-ons that each parsed every websocket frame and every fetch response.
- **Monitor.** One module for GMGN (Scan tab) and Photon (dock). Photon cards open the coin: they use the row's own link, and DEX Screener resolves the pool to the mint for the GMGN link. Refresh button. Token names are written as text, never as HTML. A scoreboard records what flagged coins did 10 and 30 minutes later, next to a sample of coins that were seen and not flagged.
- **Rules.** The add-on rules are now pure functions with tests. Same-size buys ignore round button sizes (the old rule marked about 100% of ordinary tapes as a trap). A holding bundle is capped at RISKY and needs a known organic buy share from 20+ trades (the old one turned AVOID into CLEAN when the share was unknown). Stealth bundles need two signatures (the old equal-bag test fired on about 98% of ordinary holder lists). DS needs a sale that is 30+ minutes old. Chasing is monotonic.
- **Verdict bar.** Works from the panel's real values, not from its own text. The verdict is saved with each call and the backtest report has a table for it; the bar shows your own record for the verdict on screen. The base "4.3 rules" grade is saved unchanged, so its forward test stays clean.
- **Safety.** Quick-trade hotkeys are off by default (they press GMGN's own buttons, found by their text). The size tag copies the amount instead of typing into a GMGN field. The second PumpPortal socket per tab is gone. The link guard's OK and Cancel now do what the text says.

### 4.4.2

Eight small edge cases found by a second review of 4.4.1, all rated low.

- **Your position.** Two sells in the same second give the same result whichever order they arrived in; a rounding remainder is not counted as a bag still held.
- **Wallet.** Removing the address and later entering a different one starts with clean fills (entering the same one again keeps them).
- **Discord.** Text changing outside the message list (typing indicator, clocks) no longer triggers a scan. Two alerts with no numbers arriving together each wait at most about 160ms. A message whose header arrives late is judged from when it was first seen, not from its send time.
- **UI.** The state title wraps instead of being cut once the clock shows hours; a long check value wraps on a narrow panel.

### 4.4.1

Fixes for defects an independent review found in 4.4.0.

- **Your position.** The card shows only the position held now: an earlier round trip on the same coin is no longer blended into the entry, the profit or the 5-minute rule. A sale of tokens the tab never saw bought counts only for the part it did see, so it cannot appear as profit. The 5-minute notification fires once per entry, across tabs and reloads. A wallet saved in one tab is picked up by the others; a different address starts with clean fills.
- **Speed table.** A Helius window cut short at 40 pages no longer saves "price did not move": the two minutes after the alert are read again on their own. Rows whose SOL amount is only fees are left out. Speed prices saved by 4.4.0 are not used until "Add trades to past calls" reads those calls again.
- **Backtest.** A small bucket that happens to hold no winner no longer "stands out" (the test now uses the larger of the Welch and the pooled error).
- **Volume bots.** A held earlier buy can no longer take the sell of a 10-second round trip (which turned counted bots into "possible"). A slow flat trip from a trading-app wallet is not marked.
- **Discord.** The follow-up scan no longer re-arms itself (it scanned about 8 times a second forever); the panel refreshes on its own again; an alert whose embed arrives in parts is read when its text arrives.
- **UI.** Dial arcs render in Firefox; position row, state title, check values and grade title are no longer cut off.

### 4.4.0

- **Speed.** Discord alerts are read on the first page change instead of after a restarted 120ms wait. In a simulated busy channel the time from alert to published call went from 1.7–3.9s to about 5ms.
- **Speed table.** "Add trades to past calls" (Helius) now also prices a buy 2, 5, 10, 15, 30 and 60s after each alert from the real trades, and the report scores each: what every second of delay costs.
- **Real costs.** All-in round trip = Jupiter pool cost + platform fee + priority fee and tip (Settings). The report compares its measured median with the Costs setting.
- **Your own fills.** Optional wallet address: a live position card (profit, entry delay, entry vs the call price, 5-minute rule) and a "Your real trades" section in the report.
- **Backtest.** Five primary hypotheses (late fill, late call, the two grades, exit cost) are tested as their own family, so a real effect in them is easier to detect.
- **Volume bots.** The counted share is a floor (shown as ≥). Flat round trips taking 10–60s, the pattern of wash trading spread over one-use wallets, are reported as "possible".
- **GMGN data report.** Settings → Copy GMGN data report lists every field GMGN returns, to find data the script does not use yet.
- **UI.** Radial buy-share dial, hex grade badge, bar meters for risk / demand / entry / data, new frame.

### 3.7.0

- Live gauge reads organic (bot-free) flow first. Wash trades are ~50/50 by construction and dragged every other source toward 50%. Flags when bot-like trades are 40%+ of volume.
- Backtest "stands out" now compares each bucket with the rest on average per trade (Welch t) and corrects for the ~40 buckets tested (Bonferroni). On data with no real effect, the old rule showed a false edge in ~36% of reports; the new one in ~7%.
- New lookahead-free splits: move into entry (crowding after the call), 15-min run-up before the alert, migrated at call, hour (UTC); organic buy share and real buyers in the first 2 min (from GMGN live or Helius readings).
- New exit rule in the paired comparison and forward test: trailing exit (arm at half the target, give back 30% from the peak, earlier candles' highs only).
- Survivorship check in the report; default cost 5% (old default 3% was below typical fees + tips + price impact).
