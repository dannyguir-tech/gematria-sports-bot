# VolTrak: decisions, design notes and roadmap

Everything agreed in the planning conversation, in one place. **Status:** the userscript and the backtest engine exist.
The worker, database, harness, paper trading, optimization loop and live engine below are designs; not built yet.

## 1. Where things stand

- **Userscript 5.4.1** (scoring rules 5.4.0; `voltrak-steroids.user.js`), copy page: https://claude.ai/artifact/Do2dTMB3GAhTZSxyqMT2sD
  - Discord → coin page handoff (pump.fun by default, GMGN on request and for Bonk / Stonk.fun coins), live panel,
    chain checks (Helius key), GMGN data, verdict bar, monitor (GMGN Scan tab, Photon dock), backtest report with a
    table per rule, CSV export.
  - 4.9.3 was built on the user's own 4.9.2 (4.9.0 + a launchpad filter added outside this repo).
  - 4.9.4 adds "Copy for AI" (list + fixed instructions for Grok etc.) and an AI pick log checked 1 h / 4 h later
    against same-list coins not picked.
  - 4.9.6: monitor keeps scanning in a hidden tab; alerts (desktop, beep, Telegram); signals: winner wallets, VolTrak call,
    second leg, holder speed, graduation run, hot themes; browser paper trader; Photon cards open GMGN or copy the CA.
    Coin page tools: bot rules (ported, parity-tested with the engine), mint safety, sell check, slippage + priority
    fee, organic volume, exit coach (parity-tested exits), daily limits.
  - 5.2.0 was edited outside this repo with another tool: fees paid as a signal, rat / bait tags, dev team and side
    wallets, net buyers, two-sided organic share, a position-aware verdict bar, "strong runner" green light.
  - 5.2.1 = an audit of 5.2.0 (13 fixes, listed in the README; the main one: fees no longer cancel holder risk) +
    coins open on pump.fun (setting "Open coins on") + hide-to-corner button + version shown from the installed header.
    Every saved call carries `x49.rulesVer` (5.21); the verdict record and tables count only the running version.
  - 5.2.2 = fixes from an independent review of 5.2.1's pump.fun code (11, listed in the README). No rule changed, so
    `RULES_VER` stays 5.21. Main ones: the trade list on pump.fun no longer re-adds old trades; a call that no coin
    tab took is opened from Discord after 6 s; bot stats are counted while the panel is hidden; a Bonk / Stonk.fun
    call's GMGN tab keeps that call's records.
  - 5.3.0 = the verdict rules rebuilt on a test with real trades (§3, §19). The old rules warned against almost every coin,
    including all 141 that later went 10x. Red is now kept for one team holding half the supply, a trap or a broken exit;
    crash odds are a number; everything that changed nothing in the test is shown as information only. `RULES_VER` = 5.3.
  - 5.3.1 = "Test my calls": one button that reads the channel's old alerts, prices the newest 300, shows the report and
    saves everything in one file. Loading a channel with more than 2,000 alerts no longer freezes the tab. No rule changed.
  - 5.4.0 = "Known buyers": a yellow dump warning when mostly strangers are buying (§3, §20.1). Winner wallets no longer set
    off an alert. The Scan alert's number is corrected from −6.5% to −12% (§19.8). `RULES_VER` = 5.4.
  - 5.4.1 = the Scan tab's 🔥 MOVING alert is gone: tag, pop-up, sound, Telegram message and its settings (§19.8, §22). The browser's
    paper trader still uses the same gate, without a sound. "Test my calls" stops and says so when the price site is silent,
    announces calls that came in meanwhile, and its file has the full text of every alert. No verdict rule changed.
  - The same test on the **paper bot's rules** (they beat random coins and still lose 6 to 9% per trade, §19.7) and on the
    **Scan tab's alert** (−12%, §19.8).
  - **Copying wallets** was tested on 60 days of trades and is not worth building (§20.2, `research/copy-test/`).
  - **An edge on paper** was found for the first time: a model on the full trade feed, +7 to +10% per trade on two unseen weeks for a
    fast bot (§20.4, `research/edge-search/`). It fades within weeks. **On Nov 1 – 8, 2026 it lost 14 to 24% per trade** (§22), so nothing is built on it.
  - **Filter combinations** were searched again with more data (§22, `research/filter-search/`): none prints. **Low-fee rules** outside memecoins: §23.
- **Backtest engine** (`engine/`, see `engine/README.md`): point-in-time features, rules with safety vetoes, exit
  simulation (runner / steady), day-by-day portfolio, random-coin baseline, filter ablation, Markdown report.
  Runs on fake coins now; waiting for real data from the backfill. 13 tests (`node --test engine/test/engine.test.mjs`).
- **Paper bot** (`bot/`, deploy guide `bot/DEPLOY.md`): live Pumpfun feed (logs or Helius transactions mode,
  reconnects, stale watchdog), coin book, the engine's rules every 30 s, paper desk with the agreed limits and the
  engine's exit code (shared `makePosition`), Telegram alerts + daily report, JSONL events / daily / collected coins,
  state save + restore, `/health` and `/status`. Dockerfile and systemd unit. No wallet. 6 tests with a fake websocket.
  Hosting: Devin sets it up on an always-on server (Devin itself is not a host); the owner types the keys.
- **Tests:** `npm test` (126: 104 userscript, 16 engine, 6 bot). Browser checks (`npm run test:browser`, 478 checks) were run on simulated pages only: the real
  data sites are blocked from the build environment. Never run against real pump.fun or GMGN: pump.fun's page rules
  and in-page navigation, GMGN answering requests made from a pump.fun page, GMGN's fee field names and units.

## 2. Standing decisions

| Decision | Detail |
|---|---|
| Launchpads | Only **Pumpfun, Bonk, Stonk.fun**. Bonk = GMGN "bonkers", letsbonk / bonk.fun, or a mint ending in "bonk". Unknown or other launchpads are not listed in the monitor; the verdict bar says SKIP. |
| Other pools | Coins not traceable to those three stay SKIP (user does not want them). |
| Name / version | `@name` and `@version` both carry the version and **change on every edit**. |
| Team selling | "THE TEAM IS SELLING" always shows before SKIP, and only while one team controls the coin (it holds half the supply, or did before selling in the last 10 min and still has 5%+). Smaller dev and insider sales are a fact line: in the test they changed nothing. |
| Launchpad skip | Saved separately (`x49.pad`); the saved verdict is the trading rules' one. |
| Trading | The script never trades. Hotkeys (press GMGN's own buttons) are off by default and do not exist on pump.fun. |
| Coin page | Calls open on **pump.fun** by default (setting "Open coins on"). pump.fun only for addresses ending in `pump`; Bonk and Stonk.fun coins open on GMGN. One receiver tab; only a tab on the wanted site takes the role by itself. |
| GMGN data off-site | From a pump.fun page the script asks GMGN with a plain request (no Referer / Origin / User-Agent disguise, no relay tab). If GMGN refuses, the panel says so; the remedy is the setting, not a workaround. |
| GMGN refusal | One 403 or 429 pauses **every** GMGN read in that tab for 60 s (kept on purpose: a refusal means back off everything). Reads that get no answer slow to 8, 16, 32, then 60 s apart. |
| Who opens a call | A live coin tab on the wanted site takes it (`VTCore.callPlan`). With none, Discord opens one. A call no tab signed for within 6 s is opened from Discord. After 3 opened tabs in a row that never start the script, Discord opens no more and says why; one more try every 30 min; any tab that starts clears it. With two Discord tabs on the channel, the first to take the call's own browser lock announces and opens it. |
| Background tabs | A tab in the background works only if it receives the calls, or for the first 3 minutes of a call whose coin the wanted site has no page for (`VTCore.callDuty`: a Bonk / Stonk.fun coin on GMGN while calls open on pump.fun). Any other background tab reads nothing and saves no record. |
| Panel hidden | Hiding the panel to the corner stops nothing: data, bot counts and records go on. The red "do not buy" box is hidden with it; the corner button turns red instead. |
| Fees paid | Shown, no effect on the verdict (5.3): no effect in the test. |
| Winner wallets | A note, no reason for an alert and no plus (5.4): 9 alerts in 10 have them and the coins are no better (§20.3). |
| Copying wallets | Not built. No way of choosing wallets made money that can be told from luck (§20.2). |
| A coin that has already run | Never a reason to warn (5.3). The next double is as likely after 2x or 10x as at the call (§19.3). |
| Blue | Means "no trap signs", never "buy": nothing tested picks winners in advance (§19.6). The bar always says so. |
| New rules | A check may change the verdict only if a test with outcomes shows it matters in every period, or if it is certain (cannot be sold, selling costs half). |
| Missing data | Never counts as good data. Without the dev side, stage, age or top 10 the verdict is "NOT ENOUGH DATA YET"; the other crash signs count as the average coin while they are missing. |
| Rules version | `RULES_VER` changes with every rule change; records and tables never pool versions. |
| VolTrak | Keep it running alongside the new pipeline as a free comparison source. |
| Direction | Move from following VolTrak calls to scanning new pairs on chain directly. |
| Live money | Only after paper trading is profitable over ~100+ decisions, and only with the user's approval per rules version. |

## 3. The verdict rules (5.4)

Two layers. `scoreCoin` is the 4.3 baseline, frozen, saved next to every call as the comparison grade and shown when the
setting "Verdict bar and 5.4 rules" is off. `adjustScore` builds the 5.4 checks on top of it and `verdict` turns them into
the bar. The pillars of 5.2 (Risk, Demand, Entry, points added and subtracted) are gone: a test on real coins found that
their verdicts meant nothing (§19.1). Limits are in one place, `VTCore.RISK`.

The first line that applies wins:

| Order | Bar | When |
|---|---|---|
| 1 | 🚨 THE TEAM IS SELLING | the dev side controls the coin (below) and sold in the last 10 min, or insiders are leaving together |
| 2 | ⛔ SKIP | launchpad is not Pumpfun, Bonk or Stonk.fun, and you are not in the coin |
| 3 | 🔴 STAY AWAY ("GET OUT" if you are in) — one team controls this coin | dev side + what it sold in the last 10 min and did not buy back ≥ 50% of supply, unless under 5% is left |
| 3 | 🔴 STAY AWAY — looks controlled by one team | dev side unknown, MC ≥ $100K, coin at most 4 h old (or age unknown), MC per holder ≥ $1,500 |
| 3 | 🔴 STAY AWAY — trap | mint trap (mint or freeze authority, transfer hook, permanent delegate, frozen by default, pausable, transfer tax); Jupiter quotes the buy and answers "no route" (HTTP 400) for the sell; round trip costs ≥ 45% |
| 4 | YOU ARE IN — crash odds N% | you hold the coin (coach or your wallet) and nothing above applies; yellow with the reason first when 5–9 applies, else blue |
| 5 | 🟡 DUMP RISK — mostly strangers are buying | known buyers under 60% of your usual, and the other signs alone give crash odds of 30–74% (§3d) |
| 6 | 🟡 HIGH CRASH RISK — N% | crash odds ≥ 75% |
| 7 | 🟡 TOO QUIET | 5-min volume under $5K, or MC under $10K |
| 8 | 🟡 NOT ENOUGH DATA YET | dev side, stage, age, top 10, 5-min volume or market cap unknown, or two sources disagree |
| 9 | 🟡 EXPENSIVE TO EXIT | round trip ≥ 10%, or a migrated coin with under $12K in the pool and no quote |
| 10 | 🔵 LOW CRASH ODDS — N% / NO TRAP SIGNS — crash odds N% | none of the above; "low" under 30% |

- **Dev side** = the dev wallet plus the wallets it sent tokens to (chain check), or GMGN's dev-team total if that is higher.
  Only an address that can have a private key counts (a point on the ed25519 curve): a launchpad's curve, a pool, a lock and
  the burn address are programs, not the team. About 1 coin in 10 names such a program account as its creator. The chain
  check (Helius key) then takes the wallet that launched the coin; without it only GMGN's dev-team total is left.
- **Sold in the last 10 min** = the most the dev side held in those 10 min, minus what it holds now. Buying back cancels a
  sale, tokens sent to a pool or program count as sold, burned tokens do not. Trades from before the page was open count too.
  GMGN's own figure can lag behind a sale; `heldNow` works out which trades each answer already includes, so the same
  tokens are never counted as both held and sold.
- **Blue is not a buy signal.** The bar says so, with what happened to coins like it in the test, or with your own scored
  calls once there are some.
- **Fact lines** under the verdict never change it: how far the coin has run (with "about 4 in 10 coins doubled again from
  here"), dev or insider sales while the dev side is small, a dev side of 20–50%, GMGN rat / bait tags.
- **Alarms** (notification, Telegram, red flash) for dev and insider sales go off only while one team controls the coin.
- **The alert alone** (no data yet) already carries the per-holder hint: Telegram's first message and the desktop
  notification show it at once.
- The panel's grade letter follows the verdict: AVOID = red, RISKY = high crash odds, too quiet, mostly strangers buying or a
  costly exit, PARTIAL = data missing, CLEAN = blue.
- **One voice line per coin**, once the checks are in (30 s at most), and one more if the bar turns red later. The saved
  record and the Telegram update wait up to 55 s for missing data, so they say what the bar says.
- A failed Jupiter quote changes nothing: "no way to sell" stays until a quote succeeds.

### 3b. Crash odds

The chance that the price falls 60%+ within one minute, some time in the next 4 hours. `crashOdds` adds the points below to
−1.32 and turns the sum into a percentage (logistic). Stage, age and top 10 must be known; a missing one of the others
counts as the average coin.

| Sign | Points | Average coin |
|---|---|---|
| Stage | graduated +1.62 · curve 60%+ +1.28 · 40–60% +0.69 · below 0 | (required) |
| Coin age | under 3 min +1.17 · 3–8 min +0.67 · 8–20 min 0 · 20–45 min −0.67 · 45–90 min −0.91 · older −1.75 | (required) |
| Top 10 hold | under 15% +1.50 · 15–18% +0.93 · more 0 | (required) |
| First 70 buyers still hold | 70%+ +1.55 · 50–70% +0.98 · 30–50% +0.43 · less 0 | +0.39 |
| Net buyers, 5 min | 100+ +0.50 · fewer 0 | +0.18 |
| Volume in 1 h ÷ MC | 6× or more −0.97 · less 0 | −0.08 |
| Known buyers (5.4, §3d) | under 60% of your usual share +0.90 · more 0 | 0 |

A spread-out top 10 and buyers who have not sold raise the odds. That sounds wrong and is what the data shows, in all three
periods. The old rules gave both of them plus points. A likely reason, not tested: a wide, unsold holder list early on is
often one team's bundled wallets, which leave together, while early buyers who already sold can no longer dump.

### 3c. What became of the old checks

Shown under "Other numbers · no effect in the test", no longer part of the verdict: insider bag, bundlers, snipers, funder
cluster, launch block, dev launches and rug ratio, dev / funder seen before, rat / bait tags, app traders, fresh wallets,
smart money, holder growth, organic share, bots, holders in profit, fees, tape patterns (same-size buys, almost no sells),
move since the call. Not everything could be tested: GMGN's tags (rat, bait, smart, fresh, app) are not in the trade data,
so they are information because nothing shows they work, not because a test cleared them. Mint traps and the sell route
could not be tested either; they stay red because a coin that cannot be sold is a loss by definition.

The points of the old checks are in this file's history (commit `06446aa`, §3b).

### 3d. Known buyers (5.4)

- **Known** = a wallet this browser has already seen buying on two or more *other* coins. It says nothing about how good the
  wallet is. It tells people and bots who trade coin after coin from wallets nobody has met, often a coin's own team.
- One reading per coin page: everyone who bought in the last 200 trades, at most 5.5 minutes back, at least 10 buyers. It
  waits for the page's trade history. It counts for 10 minutes; later it told little.
- **Usual** = the middle of the last 30 pages, kept apart for `pump`, `bonk` and other addresses. At least 20 pages are needed.
- **Mostly strangers** = the share is under 60% of usual. Effect: +0.90 on the crash odds. Where the other signs alone say
  30–74%, the bar also reads DUMP RISK. Below 30% the sign told nothing (1 of 55 trades lost half); from 75% on the bar is
  yellow anyway and strangers made little difference. Never red, never a plus the other way round.
- Memory (`crowd` in the script's storage): the first 8 letters of up to 14,000 wallets, 500 coins. It never leaves the browser.
- The voice, the saved record and the Telegram message wait for this reading (up to 30 s and 25 s), so they say what the bar
  says. A pump.fun tab that was in the background first loads the newer trades.
- Limits are in `VTCore.CROWD`. Evidence: §20.1.

## 4. Gaps found in the current data

1. The hard-veto reasons are saved (`gm.<id>.hard`) but not in the CSV.
2. The saved record is a single snapshot 10–180 s after the alert; vetoes that fire later are never saved.
3. Few calls trigger the vetoes; testing them needs a few hundred calls.

The worker below closes 1 and 2 (timed `veto_events`).

## 5. Build order

Revised after "is this overkill": build only what proves or disproves an edge first.

0. **Backtest on past coins** (done: engine; next: backfill 2–4 weeks of Pumpfun / Bonk / Stonk.fun launches from
   Dune or Helius into the engine's JSONL format). Goals agreed with the user: no rugs (rug rate < 5%), strong coins,
   ≥ 70% green days after costs, worst day ≥ −10%, 2–5% of bankroll per trade, daily loss stop.
1. **Collector worker** (no trading): every Pumpfun / Bonk / Stonk.fun launch through cheap filters, snapshots at fixed
   ages, 1-in-20 sample of rejects, per-stage counts.
2. **Fake Helius harness** to break the worker before mainnet.
3. **Paper trading** with telemetry.
4. **Optimization loop** (needs a few weeks of collector data).
5. **Live trading**, only if 3 is profitable.

## 6. Collector and funnel

```
All launches (Pumpfun, Bonk, Stonk.fun)
  → stage 1, bulk numbers (GMGN/Photon lists, DEX Screener 30 per request, PumpPortal launches): MC > X, volume,
    fees paid by traders, buy share, top 10, bundlers, dev %
  → stage 2, cheap per coin: DEX paid / boosts, holder growth over 2 min, bot share
  → stage 3, Helius: dev history, funder, launch block, live insider exits, syndicate graph
  → paper trade
```

- Cost scales with coins that pass, not coins that launch.
- GMGN data only comes through the logged-in browser (GMGN blocks servers): the GMGN tab does stages 1–2 and passes
  survivors to the worker, which does stage 3.
- **1-in-20 sample of rejected coins** gets one cheap outcome (MC 30 min later, DEX Screener batched) so filters can be judged.
- Snapshots at 30 s, 2, 5 and 15 min after launch. Winner defined from the decision moment (e.g. doubles within 30 min of
  the 5-min mark without first dropping 50%, after costs).
- Default stage-1 thresholds to start: MC ≥ $15K, age ≥ 2 min, 60%+ buys over 5 min, top 10 < 35%, dev < 10%.
  **Open:** user to confirm, and what "paid fees" means (DEX paid profile, trader fees, or both).

## 7. Current ingestion (browser only)

- Discord tab reads alerts from the page → Tampermonkey shared storage → GMGN receiver tab opens the coin.
- GMGN tab: GMGN's own websocket (read-only) for live trades; HTTP polling: GMGN token data every 5 s (first 3 min) then 15 s,
  Helius history once 3 s after the alert, Helius catch-up every 20 s (feed quiet) or 2 min, DEX Screener 3–10 s,
  Jupiter 15 s, RugCheck 5 min, GeckoTerminal fallback.
- No Helius websocket, no backend. Three simultaneous calls: chain scans run one at a time; only the coin on screen stays live.

## 8. Worker: Helius websocket and rate limits

- One socket, all active calls (coin + dev + funder, 30 min each).
- Heartbeat ping 30 s; no message for 60 s while subscribed → reconnect. Backoff 1, 2, 4… 30 s with jitter.
- Resubscribe from a saved list; HTTP gap fill since the last seen transaction; de-dupe by signature; log every outage.
- One request queue paced to the plan's limit, priority: live gap fills / dev checks → holder checks → funder lookups →
  history scans (max 2 at a time). 429: honour the stated wait, halve the pace, recover slowly. Shared caches for funders
  and program accounts. Credit budget per call.
- Socket down > 2 min: poll live calls every 5 s within budget; panel shows "chain: polling".
- Browser link to the worker resends missed events by last event ID.

## 9. Telemetry

- Hot path writes to an in-memory buffer; a separate task writes batches every 1–2 s.
- Per call, ms after the alert: received → first chain event → checks done → decision → quote → fill.
- Slippage: paper = quote vs volume-weighted price of the next 3 s of trades; live = tokens received vs quoted.
- RPC health per endpoint: response time, errors, 429s, last websocket message age, **slot lag vs a second provider every
  5 s**. Rolled up per minute; status page, panel health light, Telegram only on state changes.

## 10. Database schema (Postgres, append-only, every derived row carries `rules_version`)

```sql
calls        (call_id PK, discord_msg_id UNIQUE, mint, alert_at, received_at, symbol, name, call_mc, launchpad, raw JSONB)
tokens       (mint PK, launchpad, creator, funder, created_slot, created_at, migrated_at, pool)
snapshots    (call_id, taken_at, rules_version, grade, risk, demand, entry, verdict,
              insider_pct, top10_pct, dev_pct, bundler_pct, org_share, ..., features JSONB)
chain_events (id, mint, slot, block_time, sig, wallet, role, kind, tokens, pct_supply, sol, source, seen_at,
              UNIQUE (sig, wallet, kind))
veto_events  (call_id, rule, fired_at, first_event_id, details JSONB)
prices_1m    (mint, minute, o, h, l, c, v, PRIMARY KEY (mint, minute))
paper_trades (trade_id PK, call_id, rules_version, decided_at, quote_px, fill_px, fill_at, size_sol, exit_reason,
              exit_px, exit_at, pnl_pct, pnl_sol_net, costs JSONB, degraded BOOL)
live_orders  (order_id PK, trade_id, side, signed_at, sig UNIQUE, sent_at, landed_slot, confirmed_at, expected_out,
              actual_out, slippage_bps, prio_fee, tip, status, error)
rpc_health   (endpoint, minute, p50_ms, p99_ms, errors, rate_limited, slot_lag_max, ws_reconnects, gap_tx_recovered)
wallet_funding (wallet PK, funder, amount, funded_at, hop)
rule_versions  (id, params JSONB, code_sha, dataset_id, metrics JSONB, status, created_at, promoted_at)
```

Indexes: `calls(alert_at)`, `chain_events(mint, block_time)`, `veto_events(rule, fired_at)`,
`paper_trades(rules_version, decided_at)`. View `call_outcomes`: call + snapshot + first veto + paper result + returns at
+10 / +30 / +120 min. Nightly Parquet export for DuckDB if per-trade data grows large.

## 11. Circuit breakers

| State | When | New entries | Open positions |
|---|---|---|---|
| Healthy | socket alive, slot lag < 20 slots, errors < 20% | allowed | normal |
| Degraded | socket silent 60 s+, lag > 20 slots, or a 429 storm | paper only, marked degraded | price exits continue; polling + second provider |
| Blind | no trustworthy chain data 60 s+ from either provider | none | price exits continue; default: sell after 60 s blind (or tighten stop) |

- No double sells: sign and save before sending; unconfirmed after 30 s → check the signature on the second provider
  before any resend; filled only when an in-sync provider confirms.
- Back to Healthy only after 2 clean minutes and a finished gap fill; vetoes that would have fired during the outage are
  logged as late.
- Always: daily loss cap, 3 failed orders in a row, kill switch (panel / Telegram) stop new entries.

## 12. Fake Helius harness

- Worker reads all endpoints from config and takes an injected clock (tests run 50× real time, deterministic).
- Fake chain generator (same transaction format the script parses), plus replays of recorded real traffic.
- Fake Helius HTTP + websocket, a second provider instance, fake Jupiter / DEX Screener, later fake Jito.
- Scenario files with a timeline of faults (seeded). Faults: socket close / half-open / refused reconnects / reset
  subscription IDs; dropped, duplicated, reordered, delayed frames; 429 storms, 500s, timeouts, broken JSON, looping
  pagination; slot lag and stuck providers; reorgs (confirmed tx disappears); orders that never land, expired blockhashes,
  late or one-provider confirmations; price sources down.
- Checks after every run: nothing lost, nothing invented, states switch on time, no live entries while degraded / blind,
  rate limit holds, price exits work while blind, no double sells, detection latency when healthy, bounded memory and CPU.
- Fixed scenarios on every change (incl. three simultaneous calls during a 429 storm and a socket drop), ~1,000 random
  seeds nightly, a 24-fake-hour soak.
- Check the fake against a few minutes of recorded real enhanced-websocket traffic before trusting results.

## 13. Paper trading

Every green light: simulated buy at that moment's real price, then the exit the rules would take (target, stop,
trailing, 5-min rule), logged with telemetry. Costs nothing; answers whether green lights make money after costs.

## 14. Optimization loop

```
nightly: freeze dataset → sweep → walk-forward → gates → shadow (3–7 days) → user approval (Telegram) → canary 10% → live,
         with automatic rollback
```

- Dataset: point-in-time features only, labels from the decision moment after measured costs, rugs count −100%, funnel
  rejects weighted ×20, Parquet with a fixed ID.
- Rules are one pure function `decide(features, params)` shared by backtest and worker; ≤ ~8 tunable settings in a file.
- Anti-overfitting: walk-forward (tune 14 days, judge next 3, step 3), 2-h gap between tune and judge data, 7-day lockbox
  checked once per candidate, plateau not peak, penalty for number of tries (deflated Sharpe or bootstrap), flag winners at
  the edge of a range, pause on meta shift, consistency across launchpads / time of day / windows.
- Gates: beats live rules on the same calls with the 95% range of the difference above zero, ≥ ~100 test trades, drawdown
  no worse, passes lockbox, tests and harness pass.
- `rule_versions` statuses: candidate → shadow → canary → live → retired; worker hot-loads the active version; every
  decision stamped. Rollback on drawdown limit, losing streak, or live results outside the predicted range.
- Nightly report page. Needs a few weeks of collector data first.

## 15. Live execution engine (only after paper trading is profitable)

**Landing and MEV**
- Main protection is a tight minimum-out from a fresh quote: allowed slippage = min(hard cap 3–5%, share of expected edge).
- Swap and Jito tip in the same transaction, sent as a one-transaction bundle; compute limit from simulation + 10%;
  priority fee from Helius's per-account estimate.
- Tip = min(value of landing now × 0.3, tip cap, share of expected profit), where value of landing now uses the speed
  table's return lost per second. Below Jito's current floor (≈ 50th–75th percentile of landed tips) → skip the trade.
  Exits (stop / insiders leaving) may pay more, capped by position value.

**Failover**
- Ladder: Jito bundle (nearest regional block engine, or two) → staked connection with priority fee, same tight limit →
  never a plain public send with loose slippage.
- Entries don't chase: not landed in ~3–5 slots → cancel, log as missed. Exits escalate fee per retry after checking the
  previous signature on two providers.
- Pause entries if < ~70% of the last 20 orders landed, or the tip floor stays above the cap for a minute.

**Leader schedule and routing** (aim: land reliably within a slot or two, not beat searchers)
- In memory: leader schedule per epoch (cached; 4 slots per leader), validator network addresses (refreshed every few
  minutes), which leaders run Jito, and the current slot from slot subscriptions on two providers, with the worker's
  measured lag behind the chain corrected for.
- Next leaders run Jito → bundle to the Jito block engine region nearest that leader (leader IP → region). Otherwise →
  staked connection (e.g. Helius Sender) with the same tight limit; no raw unstaked sends.
- Send to the current and next leader; skip a leader whose window ends before arrival (measured delay); fresh blockhash
  and short validity on every send. Server near Frankfurt, Amsterdam or New York. Log aimed slot vs landed slot per route.

**Slippage against toxic flow (PumpSwap)**
- limit = own price impact (exact, from reserves and fee) + drift buffer (recent volatility × √expected landing time)
  + fee; capped by a share of expected edge and the 3–5% hard cap.
- Pool toxicity: observed sandwiches on the pool (same wallet before and after a trade in one slot), share of MEV-tagged
  wallets, volatility. Higher → smaller size, tighter limit; above a threshold → skip. Private routing only.
- Every fill logs expected vs actual; a route or pool that keeps filling at the minimum out is flagged and avoided.

**Rent reclamation**
- Full sell: close-account instruction inside the sell transaction (atomic, rent back at once).
- Dust: background sweeper in the lowest-priority queue, only when no trade is in flight, minimal fee, ~10–20 accounts
  per transaction (burn dust + close); skip open positions, coins traded in the last hour, and Token-2022 accounts with
  withheld fees until cleared.
- Signer allows close-account only with rent returned to the trading wallet. Rent paid and returned count in net profit.
  (0.00203928 SOL is a standard token account; Token-2022 accounts with extensions cost more.)

**Keys**
- Separate trading wallet with a small float; profits auto-swept to one cold address; top-ups manual or capped per day.
- Separate signing service: the worker sends structured orders; the signer builds the transaction and enforces allowed
  programs (pump.fun, PumpSwap, Raydium LaunchLab, Jupiter, compute budget, Jito tip accounts), SOL out only to swaps,
  tips and the sweep address, per-trade / hour / day limits, kill switch.
- Key storage, strongest first: hosted policy signer (e.g. Turnkey), cloud KMS with Ed25519 (verify support), or encrypted
  on disk and unlocked into the signer's memory with a typed passphrase. Never plain text, env var or git.
- SSH keys only, firewall, 2FA on the provider, signer as its own user, every signature logged, Telegram alert on any
  non-trade transfer. Devin never gets the production key.
- Test with a fake Jito (rejects, throttling, tip spikes, expiry, late landing), then mainnet with a tiny float.

## 15b. Disaster recovery

**Crash recovery (worker dies after sending a bundle)**
- Write-ahead order log in Postgres: `INTENT → SIGNED → SENT → LANDED | FAILED | EXPIRED`. Each step is committed before the
  next action. SIGNED stores the signature, the raw signed transaction, the blockhash and its `lastValidBlockHeight`.
  A Solana signature is the transaction's ID, so it is known before sending.
- One open order per (wallet, coin, side): a unique partial index makes a second buy impossible even if two code paths race.
- Single writer: the worker holds a Postgres advisory lock (lease); a restarted process waits until the old one's lock is
  gone, so a zombie and a new process never trade at the same time. The signer refuses orders without the current lease.
- On boot, state = RECOVERING (a circuit-breaker state): no new entries until reconciliation finishes; exits allowed.
- Reconcile in ~3–4 RPC calls, not one per order:
  1. All unfinished signatures in one `getSignatureStatuses` call (up to 256, with transaction history search).
     Found and successful → LANDED; found with an error → FAILED.
  2. Not found and the chain's block height is past `lastValidBlockHeight` → EXPIRED: it can never land, safe to retry
     with a new transaction. Not found and still valid → resend the **same** signed bytes (idempotent) and wait until it
     lands or expires. Never sign a new transaction for an order whose old one can still land. Recent blockhashes only,
     no durable nonces (they never expire, so recovery could not prove a drop).
  3. Truth check: wallet token balances (`getTokenAccountsByOwner`, classic and Token-2022) against the positions table.
     Tokens with no position → "adopted" position, entry from the wallet's transaction history, normal exit rules.
     Position with zero balance → closed, matched to the sell found in `getSignaturesForAddress` since the last checkpoint.
- Sell size always comes from the on-chain balance at signing time, never from the database: no ghost sells, no
  oversized sells.
- Jito bundle status is only a hint (its in-flight status covers ~5 minutes); the signature status is the truth.
- Harness: kill -9 the worker at every state boundary; checks: no double buy, no lost or invented position, no sell larger
  than the balance, recovery finishes within ~10 s.

**Copy-traders and wallet tracking**
- Honest view: copy bots buy after we buy (that pushes the price up, which does not hurt the entry). The harm is on exits
  (they sell alongside us) and in the signal getting crowded. Solana has no public mempool to front-run from, and orders go
  privately through Jito / staked connections.
- Detect it: "followers" = wallets buying the same coin within a few slots after us. The same follower on ≥ 3 of the last
  10 trades → the wallet is tracked.
- Wallet pool in the signer: table `wallets (id, pubkey, key_ref, status active | cooling | retired, opened_at)`. Each
  position stays in one wallet from buy to sell. Rotation changes only which wallet new positions use; a retired wallet
  can still exit, then is swept and closed. Limits apply per wallet **and** across all wallets (rotation must not
  multiply them). Fee and rent float split across active wallets.
- Funding without an obvious link: fund new wallets by withdrawal from an exchange account, and sweep profits back through
  the exchange instead of straight to the cold wallet (a shared cold address links every hot wallet). No mixers (legal and
  sanction risk; mixer-funded wallets also get flagged).
- No fingerprints: no round sizes, no fixed tip, no fixed take-profit levels (split exits), small timing jitter on slow
  "waking up" entries (never on exits).
- Rotate on detection or every ~N trades, not on a fixed clock.

**Load spikes (message rate × 10)**
- Two lanes, two processes (or worker threads), two websocket connections:
  - Exit lane: only coins we hold (pool accounts, holder / insider moves). Small by design; never shares a queue, CPU loop
    or rate budget with discovery. Fallback: one `getMultipleAccounts` for all held pools every ~2 s if its socket lags.
  - Discovery lane: new pairs and candidates.
- Rate budget: token bucket with a reserved share (~40%) for exits and reconciliation; on 429s discovery backs off first.
- Filter at the source (subscribe only to the launchpad programs / accounts needed); the socket reader only parses,
  filters and stores the latest state per coin (updates for the same coin merge; nothing waits in an unbounded queue).
- Shedding ladder by queue fill, slot lag and event-loop delay, with hysteresis:
  - L1: merge updates, skip extra lookups for coins clearly failing stage 1.
  - L2: raise stage-1 thresholds, drop events older than a few slots (stale signals are worthless).
  - L3: disconnect discovery, Degraded breaker, no new entries; the exit lane is untouched.
- Telemetry sheds too: raw-frame archive is dropped first, decisions and orders never.
- Harness scenario: 10× message storm with a socket drop; checks: exit reaction time p99 unchanged, memory bounded,
  no lost exit signal.

## 15c. Searcher competition, blast radius, telemetry without jitter

**Tip auction (many bots on the same graduation tick or whale fill)**
- Jito works like a sealed first-price auction among bundles that touch the same accounts. A bundle that loses costs
  nothing: the tip sits in the same transaction as the swap, so it is paid only when the swap lands. The only way to lose
  money on tips is to win and overpay (winner's curse).
- Bid against the value *given that we win*, not the average value: in a contested race we tend to win when the others
  valued it less. value_if_win = expected profit after fees and slippage at the position we would land in (first in block
  vs later), measured from our own logs of contested trades.
- Shade the bid: tip ≤ value_if_win × (N−1)/N (first-price rule of thumb), with N = competing bots seen recently on that
  pool / event type; and never more than ~30–50% of value_if_win or the absolute cap.
- Concede: if the expected winning tip (landed tips on the same kind of event, recent percentiles) is above that limit →
  skip and log "conceded". Entries are one shot, no tip escalation. Only exits escalate, worth up to the loss avoided.
- Feedback: each contested trade logs tip, landed or not, predicted and realized profit. If realized profit on won races
  falls below predicted, shading increases automatically. If tips plus losses on contested trades are negative over the
  last ~50 → stop contesting that event type.
- Strategy: a co-located searcher wins the graduation tick. Our edge is in what they don't bid on (filters, slower
  "waking up" coins, syndicate and migration analysis), where tips stay near the floor.

**Blast radius (runaway loop from an optimizer bug or an agent)**
Each layer works even if everything above it fails:
1. Float: the hot wallet only holds what you accept losing in a day. Top-ups are manual. Nothing more can drain.
2. Signer policy, outside the worker: per trade max, orders per minute / hour, open positions max, buys in a row without a
   sell, net SOL out over a rolling 10 minutes. Breaking any → LOCKED, latched: only a human unlock (Telegram + passphrase).
   With a hosted policy signer (e.g. Turnkey) the policy is enforced at the provider, so even root on the server can't
   exceed it.
3. Parameters from the optimizer are checked against hard bounds the signer owns; out of bounds → rejected. Devin never
   gets production access.
4. OS: signer is its own user, key file unreadable by the worker, policy file read-only to the worker, systemd limits,
   firewall so only the signer path can send transactions.
5. Watchdog on a second cheap machine: reads the wallet balance every few seconds; an unexplained drop of X% in 5 minutes
   → revoke / stop the signer through its API and alert. A dead-man switch, independent of the main server.
6. Kill switch: Telegram command and, as a last resort, revoking the key at the signer provider.
- Worst case in 30 s with limits like 1 order / 2 s and 0.2 SOL per trade: a few trades, then latched.

**Telemetry without slowing the event loop**
- The hot path never does I/O, JSON or per-tick object creation: it writes fixed-size records into a preallocated ring
  buffer (shared memory). If the buffer is full, it drops and counts, never waits.
- A separate low-priority process (nice / ionice idle, other CPU cores) drains the buffer, batches it and writes Parquet
  every ~60 s or ~100k rows. DuckDB only reads finished files, never inside the hot process.
- Volume control: decisions and orders kept 100%; ticks become 1-second bars per coin; latencies go into histograms, with
  full traces only sampled or around orders.
- Main risk in Node is garbage collection, not disk: typed arrays, no allocation per tick, larger young generation.
- Measured: event-loop delay p99 alert above ~5 ms; harness storm test with the writer running.
- Honestly, sub-10 ms matters little here: network delay to the leader is tens of ms. If the hot path ever needs better,
  port it to Rust.

## 15d. Forks, fee forecasting, integer math

**Forks and commitment levels**
- Premise check (from memory, verify): short forks drop *processed* blocks. "Confirmed" means 2/3 of stake voted for the
  block, and no confirmed block is known to have been rolled back on mainnet since optimistic confirmation. Still designed
  for it.
- Three levels per order: processed = seen, nothing changes. Confirmed = act on it (free the slot, next decision, start
  exit timers). Finalized (~32 slots, ~13 s) = accounting truth: position closed, PnL booked.
- States: `SENT → CONFIRMED → FINALIZED`, plus `ORPHANED`. A confirmed signature whose status disappears before finalized
  (batch status checks every few seconds) → ORPHANED. The position goes back to open, the exit rules run again.
- Orphaned but blockhash still valid → resend the same signed bytes (usually lands in the next block). Expired → new
  sell, sized from the balance read at confirmed commitment.
- Sells are safe to repeat: sized from the balance, so if the old sell lands too, the second fails for lack of tokens
  (cost: a fee). Buys never: no new buy while the old one can still land (section 15b).
- Balances for sizing are read at confirmed, never processed (processed balances can come back after a fork).
- Harness: fake chain drops a confirmed block now and then; checks: no lost inventory, no double sell, exit retried in
  time.

**Priority fees**
- Fees are local: the price depends on the accounts the swap writes to (the pool), not the whole chain. Forecast per pool:
  Helius `getPriorityFeeEstimate` with the transaction's account keys, plus `getRecentPrioritizationFees` for those
  accounts, plus our own landing log.
- Biggest overpay is the compute limit: fee = price × limit. Limit = simulated units + 10%, never the 200k default.
- Percentile by urgency: entries ~50th–75th, exits ~75th–95th. Smoothed over recent slots, jumps on a detected spike.
- Our own calibration: from every send, P(lands within k slots | fee percentile, route). Pick the lowest fee that reaches
  the target landing rate.
- Caps in the signer: lamports per transaction and share of trade value; nothing pays 100× by mistake.
- Starvation: entries not landed in ~3–5 slots → cancel. Exits escalate ×1.5 per retry up to the cap.
- On the Jito route the tip decides ordering; priority fee stays near the floor there. The forecast matters for the
  staked-connection route.

**Integer math**
- All amounts are BigInt, read straight from account bytes (u64 little-endian). Never JS numbers (exact only to 2^53) or
  "UI amounts". Decimals come from the mint. Floats only for display and analytics.
- BigInt can't overflow, so the guard is range checks: every input and result must fit u64 (and intermediates u128, as
  in the program); otherwise reject the quote.
- "Zero precision loss" isn't possible with integer division; the goal is a bit-exact match with each program's own
  formula and rounding: outputs round down, inputs up, fees in the program's order (Pump curve, PumpSwap LP + protocol +
  creator fees, Raydium CPMM).
- Slippage in basis points with integers: `minOut = quote × (10000 − bps) / 10000`, rounded down.
- Safety: the program enforces the minimum on chain, so a math error causes a failed transaction (a fee), not a bad fill.
  The real risks are elsewhere: Token-2022 transfer fees and hooks (received < output), fake pools (check the pool
  account's owner program and mints), absurd supplies or reserves (range checks).
- Tests: golden tests comparing our quote with `simulateTransaction` on recorded pool states (must match exactly); fuzz
  against the program's own Rust code with random values up to u64 max; property tests (output never above reserves,
  round trip never profitable).

## 15e. Split-brain providers, fragmented pools, profit sweeping

**Providers disagree on the slot (A says N, B says N+12)**
- 12 slots ≈ 5 s. Almost always one provider is lagging, not lying.
- Each provider has its own cursor: latest confirmed slot, time since last update, rate of advance (~2.5 slots / s).
  Engine slot = highest confirmed slot from a healthy provider. It never goes backwards.
- A provider more than ~4 slots behind the engine slot is Degraded: its live events are tagged stale and used only for
  gap fill. Execution keeps running on the healthy one; no halt.
- Ahead or suspicious? A provider that jumps forward far faster than the chain can move, or that a third witness (a free
  endpoint's `getSlot` every few seconds) does not back up, is quarantined instead.
- No ghost slots: decisions use confirmed data only. An entry signal seen on one provider only is checked on the other
  (`getSignatureStatuses`) before buying. Exit signals act on one provider (a false exit costs little, a missed one a lot).
- Events from both providers are merged by signature (idempotent), ordered by slot then position in the block.
- Entries need at least one provider fresh within ~2 slots of the engine slot; exits are always allowed. Both stale or
  in disagreement → Degraded / Blind (section 11).

**Fragmented pools after graduation**
- Pool registry per coin. Canonical pool = the one the migration created (known address, section 16b). Other pools
  (Meteora, Raydium, …) are untrusted until: liquidity above X SOL, LP burned or locked, some minimum age, real volume
  from many wallets, pool owned by the expected program, correct mints.
- Fair price comes from the canonical pool (or volume-weighted across trusted pools), never from an untrusted pool.
- Minimum out is computed from the fair price minus our own price impact, not from the pool's own quote. A thin or
  pushed pool then fails the minimum and the transaction just doesn't fill.
- Routing: direct pool math (section 15d) or Jupiter restricted to trusted pools. Split across trusted pools only when it
  beats a single pool after fees, all legs in one transaction (no leg can be picked off between transactions).
- A pool trading more than ~X% away from the fair price is being arbitraged: don't trade into it.
- Volume on untrusted pools is excluded from the demand pillar (likely wash).

**Profit sweeping without linking wallets**
- Everything on Solana is public. This hides wallets from copy bots, not from the exchange or tax authorities: every
  sweep is logged in the database for taxes. No mixers or privacy pools (legal and sanction risk).
- Route: hot wallet → exchange deposit address → (you) → cold wallet. Never hot → hot or hot → cold directly.
- One exchange sub-account per hot wallet where the exchange offers it: a shared deposit address would link the wallets.
- Funding: withdrawals from the exchange (its hot wallet funds millions of users, so it links nothing).
- Sweeper lives in the signer. The only allowed destinations are the deposit addresses on an allowlist that only you can
  change (approval + passphrase).
- Not on a fixed schedule: sweep when the balance is above the float target by a margin, at a random time in a window of
  hours, with non-round amounts, and preferably when a wallet is retired.
- Exchange → cold: manual, or an exchange API key whose only withdraw address is the cold wallet (exchange whitelist),
  kept on a different machine from the trading server.

## 15f. Hardware-backed signing, malicious tokens, live canary

**Signing with KMS / Nitro Enclaves / YubiHSM**
- Threat model: an attacker with root on the VPS can't *copy* a key held in an HSM or enclave, but can still *ask it to
  sign*. A key store that signs any bytes it's given stops theft, not a drain. The policy has to sit inside the same
  protected boundary as the key.
- Options, best fit first:
  1. Hosted policy signer (e.g. Turnkey: keys in secure enclaves, policy engine checks each transaction). No hardware to
     run; cost per their pricing.
  2. AWS Nitro Enclave: an isolated VM with no network or disk; the parent instance (even root) can't read its memory.
     The key is encrypted with KMS; the KMS key policy only decrypts for an enclave whose attested image hash (PCRs)
     matches ours. The enclave decodes each Solana transaction, applies the policy (programs, destinations, amounts,
     rate limits, latched lock) and only then signs. Needs an enclave-capable EC2 instance (roughly $70–150 / month,
     check), not a $5 VPS.
  3. AWS KMS alone: verify current Ed25519 support. Even if supported, KMS can't read Solana transactions, so it gives no
     policy: an attacker signs a drain. Only useful inside option 2.
  4. YubiHSM 2: supports Ed25519, but it's a USB device (needs our own hardware, not a VPS) and can't apply a
     transaction policy either. Fine for the cold wallet, not for the hot path.
- No "ephemeral session keys" are needed: the hot key is long-lived and stays in the enclave; the session between worker
  and enclave is authenticated (vsock + attestation). Zero-knowledge proofs don't apply to this problem.
- The small float (section 15c) stays the final limit whatever the signer is.

**Malicious tokens and honeypots**
- Premise check: Solana tokens don't carry their own bytecode. Pumpfun, Bonk and Stonk.fun mints use the shared SPL Token
  / Token-2022 programs. The traps are in mint settings and fake launches, not custom contract code.
- Static checks, one `getAccountInfo` on the mint (usually already in hand from the create transaction), reject if:
  mint authority not revoked; freeze authority set; Token-2022 transfer hook, permanent delegate, non-transferable,
  default-frozen accounts, pausable, or transfer fee above a small cap.
- Launch provenance: the mint must be created by the launchpad program itself, with its curve account at the expected
  address owned by that program. A mint that merely ends in "pump" or "bonk" but was made elsewhere → reject. After
  graduation, pool owner program and mints are checked (sections 16b, 15e).
- Sell simulation, only for coins about to be bought: simulate buy then sell of the received amount in sequence (Jito
  `simulateBundle`, or local curve math for bonding curves). Sell fails or returns below X% → skip. Catches honeypots
  whatever the mechanism; adds ~50–150 ms.
- Upgradeable launchpad programs: watch the upgrade events of every program on our allowlist; an upgrade pauses entries
  on that program until re-verified (the honeypot risk at the platform level).
- Dev / funder history from the syndicate graph (section 16).

**Live canary and shadow execution**
- Shadow: every live decision also builds and simulates its transaction without sending it; logs expected fill and
  compute units, compared later with the actual price at the target slot.
- Canary: real sends with tiny amounts, on a random subset of the shadow decisions (random, so canary fills are
  comparable to the shadow predictions on the same decisions), from a separate wallet never reused.
- What tiny trades measure: landing rate, latency, fees and tips, quote math matching the program exactly, failure modes.
  What they don't: price impact at real size. That comes from the curve math (exact-match tests, section 15d) and a ramp:
  1% → 10% → 25% → 100% of target size, each step with its own gate.
- Cost per trade: base fee, priority fee, tip floor, 1% launchpad fee, and token-account rent (~0.002 SOL), which is
  returned by closing the account in the sell.
- Market makers: bonding curves have none, and a tiny order is invisible among bots. The real watcher is copy bots, hence
  the separate, single-use canary wallet.
- Telemetry: every order tagged `mode` (paper / shadow / canary / live) and size class. Canary rows are kept out of
  strategy statistics and the optimization dataset; used only for execution metrics, measured in basis points with
  medians and percentiles (fixed costs reported separately, since they dominate tiny trades).

## 15g. Launchpad adapters, location, the slippage formula

**One parser, one adapter per launchpad**
- The three launchpads are Pumpfun (graduates to PumpSwap), Bonk (built on Raydium LaunchLab, graduates to a Raydium
  pool) and Stonk.fun (program and graduation path still to be confirmed from recorded transactions). Verify each
  graduation and LP handling on recorded transactions before trusting it.
- One worker. Each instruction is routed by its program ID to an adapter; accounts are recognised by their 8-byte
  discriminator and decoded from layouts generated from the program's IDL (declarative, not hand-written parsers).
- Adapter interface: program IDs; decode create / trade; curve state → {virtual and real reserves, fee, complete};
  graduation detection → {new pool, pool program, LP mint, LP action: burned / locked / fee-key}; pool math for the
  destination pool; expected LP handling and timings.
- Adapters emit one shared event model: Launch, Trade, CurveProgress, GraduationStarted, PoolCreated, LpBurned / LpLocked,
  Migrated. The migration state machine (section 16b), the rules and the database only see these events.
- Unknown discriminator, layout mismatch or a program upgrade → that launchpad is marked unverified and its entries pause
  (section 15f). Adding a launchpad = one adapter file + recorded fixtures; golden tests per adapter.

**Location against co-located searchers**
- We won't win speed races against co-located Rust searchers and don't try (section 15c). Being beaten in a race isn't
  being front-run: min-out caps the damage and a bundle that misses its price fails at no cost. Sandwiches are prevented
  by private routing and tight limits.
- Server in Amsterdam or Frankfurt (Jito block engines there, a large share of stake in Europe), ~1–5 ms to the block
  engine. Jito forwards bundles to the leader over its own network.
- Optional small relays (~$5 each) in New York and Tokyo: hold signed transactions sent from the main worker and submit to
  the local block engine / staked endpoint when the leader is nearer to them. Worth it only if the landing log shows
  misses on far leaders.
- Data latency matters more than send latency: same-region data provider first; a gRPC stream (Yellowstone / LaserStream)
  instead of websockets if the funnel measures it as a bottleneck (costs more).

**Slippage formula (constant product: PumpSwap, Raydium, and bonding curves on virtual reserves)**
```
x, y   reserves in / out (bonding curve: virtual reserves; out capped by real reserves)
f      total fee share, a = Δx·(1−f) effective input
quote  Δy = y·a / (x + a)                     (integer, rounded down; section 15d)
impact I = 1 − (1−f)·x / (x + a)              (vs mid price; decides size, not tolerance)

tolerance covers what changes between quote and landing:
  drift   s_d = z·σ·√τ                         σ: EWMA volatility per √second of the pool, τ: expected landing time
                                               for the route (from the landing log), z ≈ 1.65
  crowd   s_c = 1 − x(x+a) / ((x+q')(x+q'+a))  q' = q·(1−f), q = same-direction volume expected ahead of us
                                               (p75 per slot × landing slots, raised for toxic pools)
  round   ε   = a few bps
  s = s_d + s_c + ε
  cap = min(hard cap 3–5%, κ · expected edge), κ ≈ 0.5
  s > cap → skip the trade (don't widen)
minOut = Δy · (10000 − ceil(s·10000)) / 10000   (integers)
```
- Sells use the same formula with token in, SOL out.
- Example: x = 60 SOL, buy 0.5 SOL, f = 1%: I = 1.81%. σ = 0.8% / √s, τ = 0.8 s → s_d = 1.18%.
  Calm (q = 0.3 SOL) → s_c = 0.98%, s ≈ 2.2% → trade. Crowded launch (q = 2 SOL) → s_c = 6.26%, above the cap → skip.
  Making the order smaller barely changes the crowd term, so crowded moments are skipped, not traded smaller.
- Every fill logs predicted vs actual; σ, τ and q are recalibrated from those logs.

## 15h. Cluster halt and restart

Context (from memory, verify): in the Feb 2024 outage (~5 h) validators restarted from an agreed slot with patched
software (a hard fork from the last optimistically confirmed slot). What happened before that slot survived; anything
seen only as processed after it was gone. No leverage here, so nothing can be liquidated; the real risks are stale signed
buys landing after restart, timers firing at once, and quotes on pre-halt reserves.

**Key fact:** a transaction's validity counts blocks, not time. No blocks during a halt → a buy signed before the halt can
still land in the first ~150 blocks after restart (~1 min), at a price assumption hours old.

**Detection: HALTED state (circuit breaker)**
- Engine slot not advancing for ~10 s on both providers and the third witness, while they still answer (if they time out,
  it's our network, not the cluster). Confirmed by the watchdog in another region.
- On HALTED: freeze all sends (no resend spam: queued transactions could land later), pause every exit timer (rules run
  on slot time, not wall-clock time, so a 5-minute rule doesn't fire the instant blocks resume), snapshot state, alert.

**Stale buys can't land late**
- Every buy carries a time bound: an on-chain assertion instruction (e.g. Lighthouse; verify current support) that fails
  the transaction if the cluster clock is more than ~30 s past signing time. Clock time jumps forward after a halt, so a
  pre-halt buy fails at no cost instead of filling. Slot-based bounds don't work here (slots don't move during a halt).
- Without that instruction: entries stay frozen until the block height passes every in-flight buy's last valid height;
  any that landed are adopted by reconciliation and exit normally.
- Sells need no bound: sized from the balance, a late one can't oversell (section 15b).

**Restart**
1. Restart detected: slots advancing again at a normal rate, both providers agree, software / shred version changed.
   Allow a rebase: the engine slot may go *back* to the restart slot. Everything seen after it that wasn't finalized is
   re-verified.
2. Reconcile (section 15b): one batch status call for all in-flight signatures, wallet balances against positions
   (adopt / close), Jito bundle status ignored (expired anyway).
3. Market state reset: every cached reserve, price, volatility and crowd estimate is dropped; all curve and pool accounts
   re-read at confirmed (`getMultipleAccounts`, ~100 per call). Price = unknown until a few slots of real trades.
4. Restart window (~5 min or N slots): no entries. Exits only on rug signals (dev selling, coordinated insider exit) or
   rules evaluated on fresh state; tolerance uses post-restart volatility, so most trades get skipped rather than
   dumped into a thin book. Emergency exits may raise the cap up to the position's value.
5. Back to Healthy only after the window and the normal 2-clean-minutes rule (section 11).

**Rent**
- Token accounts are created inside the buy transaction (idempotent create); a failed buy creates nothing. Tips sit
  inside the swap transaction, so a dead bundle pays nothing.
- Orphan or empty token accounts from any path appear in the balance scan and are closed by the dust sweeper.

**Harness:** halt scenario (blocks stop for 5 fake hours with orders in flight, restart from an earlier slot,
clock jump). Checks: no stale buy fills, no double spend, no timer fires on restart, no quote on pre-halt reserves, every
rent account accounted for.

## 15i. Zero-copy decoding, compute units, wash rings, off-box exits, migration buys

Tier per item: [now] before any money, [live] before live money, [later] only if logs show it costs money (section on
scope in the conversation: build the first tier first).

**Zero-copy decoding [later]**
- The plan is Node; Rust only if the hot path measures too slow (section 15c). Same ideas apply in both.
- Websocket frames are JSON with base64 account data: JSON parsing allocates, so zero-copy only pays off on binary feeds
  (gRPC / protobuf). Rust: pooled frame buffers, in-place parser (simd-json / sonic-rs) with borrowed strings, base64 into
  a reused scratch buffer, per-frame arena reset after each frame, mimalloc / jemalloc, no logging allocations.
- Fixed-layout accounts (8-byte discriminator + fixed fields, e.g. a bonding curve's reserves) are read in place:
  `zerocopy` / `bytemuck` on `#[repr(C)]` structs with unaligned field types, or direct little-endian reads at known
  offsets (`Buffer.readBigUInt64LE` in Node). Layouts and offsets come from the IDL and are checked by golden tests.
  Variable-length Borsh fields (strings, vectors) can't be cast; only the fixed prefix that's needed is read.

**Compute units [live]**
- "Exact" isn't possible: state can change between estimate and execution (e.g. token account exists or not).
- Profile table per (program, instruction path, token account exists?) built from landed transactions
  (`computeUnitsConsumed`): limit = p99 + small margin. No simulation on the hot path; simulate (limit 1.4M, read
  `unitsConsumed`) only for paths not in the table yet.
- The fee is price × *requested* limit, so a tight limit is the main saving; smaller requests also schedule more easily.
- An out-of-compute failure still pays the fee: alert if more than ~0.5% fail that way, then raise the margin.

**Wash trading and circular funding [now, simple version]**
- Only for coins that pass stage 1, and only their top ~30 buyers (bounded cost, cached).
- Funding lookup up to 2–3 hops back; exchange hot wallets and big shared services are stop nodes (everyone is funded by
  them, so they link nothing). Union-find clusters (section 16).
- Wash signals: the same cluster on both buy and sell sides; round trips (a cluster buys and sells back within minutes,
  net position ~0); SOL cycles A→B→C→A in a short window (bounded depth-first search, depth ≤ 4); fresh wallets funded
  minutes before whose first trade is this coin; same sizes / same timing (the script's existing tape checks).
- Output: organic volume = volume minus intra-cluster round trips. The demand pillar uses organic volume; organic share
  below X% → reject.

**Off-box dead man switch [live]**
- Watchdog on a $5 server in another region (not a cron service with minute granularity).
- Main worker sends a signed heartbeat every ~2 s. No heartbeat for ~20 s and the main box unreachable from two vantage
  points → takeover in exit-only mode, Telegram alert.
- Signing: the watchdog has its own credential at the hosted policy signer, whose policy allows only selling tokens the
  wallet already holds for SOL into the same wallet: no buys, no transfers. A compromised watchdog can at worst sell.
- Lease outside the main box (signer lock or a small hosted store) so the main worker, when it comes back, sees the
  takeover and stays in RECOVERING until handed back. Sells are sized from the balance, so overlap can't oversell.
- Exit policy: no instant dump. Fresh quotes, tightened stops, exit everything within N minutes with the normal
  slippage cap; immediate exit on rug signals. Telegram "sell all" also goes through the watchdog.

**Migration buys as a free oracle [live]**
- Solana has no public mempool (Jito's was shut down in 2024): a bundle sent directly to Jito or a trusted staked sender
  isn't visible before it lands. Never use RPCs or relays that sell order flow.
- Swap and tip in one transaction (an unbundled tip can't be paid without the swap).
- Jito's "don't front" marker account (verify current support), so nobody can be placed ahead of our transaction inside a
  bundle.
- Leader-aware sends: skip slots of leaders flagged for sandwiching (public MEV data), wait for the next leader.
- Tight minimum out from the destination pool's exact starting price (known from the migration parameters).
- Mostly moot: the plan doesn't buy in the migration block; it waits for LP verification (section 16b), so there's no
  first-in-block race to leak.

## 16. Syndicate / sybil detection

**Speed and cost**
- Build the funding graph continuously from launch, so the alert is a lookup.
- Free first: GMGN holder rows carry each wallet's first funder and funding time.
- Each wallet's first funder is looked up once and cached forever (`wallet_funding`); only launch-block / first-minute
  buyers and holders ≥ 0.3%; batched JSON-RPC.
- Second hop only for funders of 3+ buyers. High-fan-out addresses (exchanges, bridges) are not links; exchange-funded
  wallets link by pattern (same amount ±5% within 10 min).
- Union-find groups updated per new link.

**Organic vs wash**
- Count clusters as one buyer; Herfindahl concentration of buy volume across clusters; gross volume ÷ net tokens bought by
  independent buyers; loops (mirror and round-trip rules on clusters); independent buyers still holding after 2–5 min;
  share of fresh single-trade wallets (weak alone).
- Organic momentum = net buy volume from independent buyers over the last 1–2 min.

**Veto (starting points, untested)**
- Syndicate = 4+ buyers linked by funding within 24 h before launch (exchanges excluded) or same-source funding within
  10 min with amounts within 5%.
- AVOID if: one syndicate holds 25%+ of supply; all syndicates 40%+; a dev- or dev-funder-linked syndicate 10%+; buy-volume
  Herfindahl ≥ 0.25; gross ÷ independent net ≥ 5× with syndicates doing 50%+ of trades; a syndicate sells 3%+ of supply in
  2 min. Below that: a risk penalty.
- Blind spots: many-hop or mixer funding; old exchange withdrawals of random sizes. The live exit veto is the backstop.

## 16b. Migration (graduation)

Facts to verify against each program's published layout before coding: pump.fun graduates to **PumpSwap** (not Raydium)
almost instantly; Bonk (Raydium LaunchLab) graduates to **Raydium CPMM**; Stonk.fun's mechanics are unknown.

**States:** CURVE → NEAR_FILL (90%+) → COMPLETE (curve closed, trading frozen) → MIGRATING → POOL_VERIFIED → TRADING;
STUCK (no verified pool within a timeout) → alert, no entries.

- **Fill instant:** websocket subscription to the bonding-curve account; decode reserves and the `complete` flag on every
  change. Fill % = 1 − real token reserves left ÷ starting real token reserves.
- **Freeze:** cancel pending curve orders; send nothing and enter nothing in COMPLETE / MIGRATING.
- **New pool before indexers:** PumpSwap and Raydium CPMM pool addresses are derived from known inputs (coin, SOL, pool
  settings, program), so compute the address while on the curve and subscribe to it in advance. Backups: the migration
  transaction in the coin's stream, PumpPortal's migration feed.

**Pool verification (all must pass):** created by the official migration (allowed program, launchpad's migration account
signed); at the precomputed address; created right after the curve completed with reserves matching the curve's final
reserves minus the fee; LP burned or held by the lock program (LP mint supply and largest holders); no mint authority and
no freeze authority; reject Token-2022 coins with transfer hooks, transfer fees or a permanent delegate. Trade only on the
verified pool (pass it explicitly or restrict Jupiter to it). Four or five account reads, high-priority queue.

**Hold / scalp / exit:** paper trade all three on every graduating coin and let the optimization loop decide:
A) sell on the curve at 90–95% filled, B) hold through, C) buy the new pool's open (usually loses to snipers).
Until then: never enter in the last ~10% of the curve; sell 50–75% at 90%+ filled, keep the rest on a tight stop restarted
on the verified pool; no new entries until the pool is verified and the first post-migration sell-off has played out.
Log per graduation: fill time, freeze length, verification time, first 30 min on the new pool, results of A, B and C.

## 17. Costs (from memory; check current prices)

| Item | Start | Comfortable |
|---|---|---|
| Server (worker + Postgres) | $5–10 / month | $20–40 |
| Helius | free (~1M credits) | ~$50 Developer; enhanced websocket may need a higher plan |
| Second RPC | free tier | ~$50 |
| PumpPortal trade stream | $0 (use Helius) | paid key, price unknown |
| GMGN, DEX Screener, Jupiter | free | free |
| Devin | per Cognition pricing | |

Start ≈ $5–60 / month; full setup ≈ $100–600 / month. Live trading costs ~1% per side plus priority fees, tips and
slippage (5–15% round trip on small trades), so paper trading comes first.

## 18. Open items for the user

- Server: VPS or Fly.io (~$5 / month).
- Helius plan: rate limit, and whether it includes the enhanced websocket.
- Second RPC provider (needed by step 2).
- Stage-1 filter thresholds, or "use the defaults".
- Meaning of "paid fees".
- Check how real GMGN and Photon label Bonk and Stonk.fun coins (send the Photon / GMGN data report if they don't show up).
- 5.4.0 on the real sites (nothing could be run against them from the build machine):
  - does the panel fill with GMGN data on a pump.fun page, or does it say "GMGN refused this page's request (403)"?
  - does a second call move the same pump.fun tab without a full reload?
  - does the panel's Fees number match the fee total GMGN shows for the same coin (field names and units are guesses)?
  - does "Known buyers" count up ("learning, 7 of 20 coins") as coin pages are opened?
  - does a pump.fun tab opened by a call start the script at all? If three in a row do not, Discord stops opening tabs
    and its panel says how to switch back to GMGN.
- Test your own past VolTrak calls (Discord, VolTrak channel open: Calls tab → "Test my calls") and share the file it saves.
  Trades of every pump.fun coin are at hand for Aug 10 – Oct 8 and Oct 15, 2026 (§19); calls outside those days need the
  prices in the file. The 5.3 rules come from pump.fun
  trades in general, not from VolTrak's picks; the report shows whether they hold there. Tables to look at: "Verdict at
  the call", "Crash odds", "Dev side", "Market cap per holder".
- pump.fun callouts tool: are callouts made in the phone app only or also on the website, and what is the cooldown?

## 19. The test behind the 5.3 rules

Question from the user: the script "says be careful or don't chase to even 50x", so no coin ever looks like a winner. Is
the warning right? It was not. This section is the evidence, including what it does not show. The scripts are in
`research/coin-replay/`, so the test can be repeated before the next rule change.

**Data.** Every pump.fun trade on SOL-paired coins from three periods of 2026 (public datasets on Hugging Face,
`Slinky21/Pumpfun_v2_dataset` and `pumpdatafun/pump-fun-trades-sample`):

| Period (UTC) | Coins with 150+ trades | Trades | Calls |
|---|---|---|---|
| Sep 15, 15:16 – Sep 17, 03:16 | 7,909 | 15.0 M | 1,299 |
| Oct 3, 15:27 – Oct 5, 03:26 | 10,031 | 21.1 M | 2,207 |
| Oct 15, all day | 6,316 | 10.9 M | 782 |

A **call** is the first moment a coin is at least 1 min old with 100+ holders, $10K+ market cap and $10K+ traded in 5 min,
with 4 h of data after it. That stands in for a VolTrak alert, whose own history was not available. The script's own code
(`VTCore`) was then run on the real trades at the call and at up to 41 later moments in the next 2 h: 131,701 verdicts in total.

**Who is the dev in the data.** The creator named at launch. On 11% of the coins (2,764) that is a program account, a
different one each time, and none of them ever trades; the wallet that paid for the launch trades the coin in 99.5% of
them. There that wallet is taken, as the script does. 5.2.2 took the declared creator, so its verdicts were replayed that way. The change moved no verdict's average by more than a point: none of the 427
calls on such coins was a one-team coin.

**Result columns.** *Crashed*: the price fell to 40% or less of its high of the last 60 s within 4 h. *Doubled first*: it
hit +100% before −50% within 4 h (a fair coin toss gives 33%). *10x*: it reached ten times the price of that moment later
in the data. *Average trade*: 0.5 SOL, bought 10 s later, sold with the paper bot's "Runner" plan (−25% stop, half at +40%,
25% trail, out after 4 h, or after 60 min if it never made +15%), all fees, slippage and price impact included. ± is two
standard errors.

### 19.1 What the old rules (5.2.2) said at the call

| Verdict | Share | Crashed | Doubled first | 10x | Average trade | Of the 141 coins that went 10x |
|---|---|---|---|---|---|---|
| DUMP NOW | 44% | 69% | 31% | 3.6% | −10% | 69 |
| STAY AWAY | 33% | 91% | 28% | 1.8% | −33% | 26 |
| WAIT ("do not chase", "observe") | 22% | 51% | 30% | 4.9% | −7% | 46 |
| Green light | 1% (37 coins) | 35% | 22% | 0% | −12% ±11 | 0 |

Take the coins held by one team out and the verdicts are the same coin: STAY AWAY −9%, DUMP NOW −8%, WAIT −7%, green −12%.
The 23 coins that went 50x+ were 14 DUMP NOW, 7 WAIT and 2 STAY AWAY. The user was right.

### 19.2 What the new rules (5.3) say at the call

| Verdict | Share | Crashed (half of them within) | Doubled first | 10x | Average trade | Of the 141 |
|---|---|---|---|---|---|---|
| 🔴 one team | 21% (886) | 97% (6 min) | 24% | 0.8% | **−50% ±2** | 7 |
| 🟡 high crash risk | 31% (1,309) | 90% (5 min) | 36% | 2.8% | −9% ±3 | 37 |
| 🟡 too quiet | 2% (67) | 25% (3 min) | 16% | 4.5% | −10% ±9 | 3 |
| 🔵 no trap signs | 42% (1,801) | 55% (3 min) | 29% | 4.4% | −8% ±2 | 80 |
| 🔵 low crash odds | 5% (225) | 20% (10 min) | 25% | 6.2% | −7% ±6 | 14 |

Per period the one-team average is −59%, −49%, −49% (STAY AWAY) and −29%, −28%, −50% (THE TEAM IS SELLING). All other coins
together: −8.2% ±1.7. The rule removes the worst fifth. **It does not turn the rest into winners: every group still loses
after costs.**

With the dev side unknown (GMGN refusing, no chain key) the per-holder hint alone still catches 762 one-team coins (−52%,
98% crashed); 2,087 calls then read "not enough data".

A coin that has gone quiet (first quiet moment of 3,423 coins) rarely crashes (11%) and rarely moves (14% doubled first,
2.4% 10x, −11% average): it bleeds. That is why "too quiet" comes before the odds.

### 19.3 "Do not chase"

Trading coins not held by one team, first 5 min after the call, by how far they had moved since the call:

| Move since the call | Coins | Doubled again later | Average trade |
|---|---|---|---|
| below −50% | 349 | 24% | −17% ±12 |
| −50% to −25% | 865 | 37% | −5% ±4 |
| −25% to 0 | 1,847 | 35% | −9% ±2 |
| 0 to +40% | 2,303 | 37% | −9% ±2 |
| +40% to +100% | 1,324 | 36% | −8% ±3 |
| +100% to +200% | 587 | 36% | −7% ±4 |
| +200% to +400% | 179 | 40% | −3% ±5 |
| +400% to +900% | 35 | 49% | +5% ±10, too few to tell |

Second source, 16,465 public calls with their later peak (`Smurfetc/solana-memecoin-calls`): of the coins that reached a
level, this share doubled once more from there: at the call 36%, 1.5x 39%, 2x 40%, 3x 39%, 5x 41%, 10x 40% ±4, 20x 40% ±6,
50x 40% ±11. How far a coin has already run says nothing about its next double, in either direction. How often a call gets
there at all: 5x 10.6%, 10x 4.3%, 50x 0.52% (1 in 191), 100x 0.21%.

### 19.4 One team

| Dev side at the call | Calls | Crashed | Average trade |
|---|---|---|---|
| 0–1% | 2,538 | 66% | −8% ±2 |
| 1–5% | 702 | 67% | −10% ±4 |
| 5–10% | 106 | 58% | −4% ±9 |
| 10–50% | 67 | 64% | −2% ±14, too few to tell |
| 50–75% | 18 | 61% | −1% ±29, too few to tell |
| 75%+ | 857 | 98% | **−52% ±2** |

There is a cliff, not a slope: a dev with 8% is no worse than one with 1%. The limit is 50% because "more than half" is
control; the data only proves it from 75% up.

After a team with half or more has sold, what counts is what it still holds. Under 5% left: 8% crashed, −10% ±4 (93 coins, up
to 2 h after the call), so the bar lets go of red there. 20–50% left: 74% crashed, −9% ±11, on 28 coins only.

The market cap per holder finds the same coins without holder data. From $1,500 up (MC $100K+, coin under 4 h old): 762
calls, 96% held by one team, 98% crashed, −52%; it catches 84% of the one-team coins.

### 19.5 Crash odds

Logistic fit on 41,372 moments of 3,384 coins whose dev side held under half, each period also predicted from the other
two: AUC 0.81, 0.84, 0.81 (0.5 = guessing, 1 = perfect), and 0.78–0.82 when the three optional readings are missing.
Said against happened at the call:

| Said (average) | 10% | 22% | 34% | 50% | 69% | 84% | 95% |
|---|---|---|---|---|---|---|---|
| Crashed | 11% | 25% | 36% | 54% | 70% | 85% | 94% |

The odds tell how violent the next hours are, not whether a trade makes money: high-odds coins also double more often (36%
against 25%), and the averages come out the same.

### 19.6 No clear winner in advance

- Doubled before halving: 32% ±2 against 33% for a coin toss. Alive and above the entry price after 4 h: 4%.
- About 26,000 pairs of conditions were tried on the features above. None that looked good in some periods held in the
  ones it had not seen.
- Every exit plan tried (Runner, Steady, quick targets, wide trails, plain holding) loses on average. One round trip costs
  about 6%.
- Without an edge, 15 trades a day at 3% of the bankroll end a median month at −59%, 5 a day at −28%. About two green days
  in three would need an average of roughly +6% per trade after costs.
- This is about signs a browser can see on one coin. With every trade of every coin and each wallet's last 7 days a model finds a
  small edge on paper: §20.4.
- No effect on the result once one-team coins are out: launch bag, insiders selling while the dev side is small, net
  buyers, holder growth, volume ÷ MC, organic share, bots, holders in profit, drop from the high, fees, largest buyer,
  same-size buys, almost no sells, a cooling price, the dev's earlier crashed coins (−9% ±5 on 340 calls).

### 19.7 The paper bot's rules on the same data

The bot's own rules (`engine/src/rules.mjs`, the script's Bot row) were run on all 24,256 coins of the three periods: checked
every 15 s from 2 to 120 min of age, one buy per coin at the first moment they say buy, Runner exits, 0.5 SOL.

| Entry | Trades | Average trade | Won | Crashed within 4 h | Lost half or more | Doubled first |
|---|---|---|---|---|---|---|
| Bot rules | 677 | **−6.3% ±3** (Steady exits −5.0% ±3) | 36% | 25% | 4% | 27% |
| Any active coin, first moment | 5,931 | −14.0% ±1 | 32% | 57% | 18% | 26% |
| Any active coin, random moment | 5,931 | −30.1% ±1 | 18% | 49% | 24% | 10% |

"Active" = the bot's size limits only (age, market cap, 40+ buyers, 5+ SOL in 5 min). Per period the bot averages −7%, −13%
and −1%. A faster fill (2 s instead of 10 s) changes nothing (−6.9%). The filters do keep the worst coins out, but what is
left still loses. At 15 trades a day and 3% per trade that is about 27% green days and a median month of about −60%.

**Against the agreed bar** (beats random coins, 60–70%+ green days, rugs under 5%, 100+ trades): it beats random and stays
under 5% heavy losses, and fails on green days by a wide margin. Hosting the paper bot for three weeks with these rules
would most likely end in "stop". Recommendation: do not host it unless the rules change and pass this test first.

Three caveats, all in the bot's favour or neutral: coins with under 150 trades in total are not in the data (they mostly
died early); a crash is priced at the real fill 5 s later, while the paper bot books it as a total loss; the "organic
volume" filter needs funding data and was skipped, as the bot does when it is missing.

**Later check, all coins.** Three more periods (n1–n3 in §20.1), this time with every coin that had 30+ trades: 632 trades,
**−9.3% ±3.5**, 34% won, 7% lost half or more. Any active coin: −14.2% at the first moment, −30.5% at a random one.

### 19.8 The Scan tab's alert

**Corrected in 5.4.0.** The first version of this test (table below) had only coins with 150+ trades in it and came out at
−6.5%. With every coin of 30+ trades, on five periods:

| | Coins | Average trade | Won | Lost half or more | Crashed | Reached 2x | 10x |
|---|---|---|---|---|---|---|---|
| First alert | 20,754 | **−11.9% ±0.6** (per period −10, −11, −12, −14, −12%), Steady −10.1% | 29% | 12% | 36% | 22% | 2.3% |
| On the list, never an alert | 2,850 | −24.3% ±1.3 | | | | | |

By score 6 / 7 / 8 / 9 / 10: −12.7, −13.7, −10.5, −9.7, −6.5%. By market cap: under $8K −13.0%, $8–15K −10.8%, $15–40K −4.7%
±3, above $40K −8.9%. No group is above zero. The rest of this section is the first version, kept for the record.

All 24,256 coins again. `monEval` + `monAlertReasons` (now `monSignals`) at the default minimum score 6, lists read every 10 s from launch to 4 h of age, one entry per
coin at its first alert. Unknown in the data and left out: smart and winner wallets, VolTrak calls, hot themes.

| | Coins | Average trade | Won | Crashed | Doubled first | 10x |
|---|---|---|---|---|---|---|
| First alert | 10,179 | **−6.5% ±1** (per period −6%, −6%, −9%) | 34% | 50% | 27% | 3.7% |
| On the list, never an alert | 1,140 | −15.9% ±3 | 23% | 59% | 18% | 2.5% |

A higher score is not a better trade (6: −8%, 7: −8%, 8: −7%, 10: −11%). Score 9 came out at −1.0% ±2.5 on 2,138 coins: the
best group, still not above zero, and no more than one good group among many. Most first alerts (7,366) come in a coin's first
minute, where coins that died before 150 trades are missing from the data, so the true result there is worse.

The card therefore said "🔥 MOVING" instead of "🔥 STRONG" from 5.3 on. **5.4.1 removed the alert** at the user's request, after the third test in a row without a gain (§22). The gate lives on
as `monSignals` (`.paper`), only for the browser's paper trader.

### 19.9 Limits

- Six periods from one autumn (about 8 days of trades). A different market can look different; the periods agree with each other.
- A trader's own price push is charged at the buy and again at the sale, as if other bots took it away at once. If it stays in
  the coin, each average is about 1 point better. No conclusion changes.
- "Calls" are a stand-in, not VolTrak's. If VolTrak picks better or worse coins than this, the averages shift.
- The insider bag was rebuilt from trades; GMGN's own tags, smart money, fresh wallets, mint traps and the sell route were
  not testable.
- The largest single coins move the averages. Read a difference of a few points as none.
- The panel prints the numbers of §20.1 under each verdict (`VTCore.TESTED`). Once your own calls are scored it shows those.

## 20. Who is buying, and whom to copy (5.4)

Question from the user: "find a system to find daily winners to copy, and then consistent winners to copy, or without getting
dumped on". Data: every pump.fun trade of Aug 8 – Oct 8, 2026 (`Slinky21/Pumpfun_v2_dataset`, "Data provided by [Slink21].
Pumpfun Solana Dataset (2026).", CC-BY 4.0), and Oct 15 from the second source of §19.

### 20.1 Known buyers

The six periods: the three of §19 and three more that no rule had been fitted on: n1 Aug 29 06:00 – Aug 30 18:00 (1,247
calls), n2 Sep 22 15:00 – Sep 24 03:00 (1,398), n3 Sep 28 15:00 – Sep 30 03:00 (1,620), all UTC. The script's own functions were
run as one browser that opens every call in time order, reads the buyers and learns from them (`research/coin-replay/crowd.mjs`).

**The 5.4 verdicts at the call, 8,553 calls:**

| Verdict | Share | Crashed (half of them within) | Doubled first | 10x | Lost half or more | Average trade | Of the 277 that went 10x |
|---|---|---|---|---|---|---|---|
| 🔴 one team | 16% (1,344) | 96% (6 min) | 25% | 0.9% | 49% | −48% ±2 | 12 |
| 🟡 dump risk, mostly strangers | 5% (463) | 82% (4 min) | 35% | 3.0% | 24% | −7% ±6 | 14 |
| 🟡 high crash risk | 32% (2,724) | 91% (5 min) | 36% | 3.0% | 17% | −9% ±2 | 83 |
| 🟡 too quiet | 1% (110) | 21% (4 min) | 15% | 4.5% | 5% | −9% ±8 | 5 |
| 🔵 no trap signs | 41% (3,491) | 51% (4 min) | 28% | 4.0% | 7% | −7% ±1 | 141 |
| 🔵 low crash odds | 5% (421) | 22% (7 min) | 26% | 5.2% | 2% | −7% ±4 | 22 |

**What the sign adds.** Without it, 4,375 calls would be blue. Where mostly strangers were buying and the other signs said 30–74%
(463 calls), 24% of the trades lost half or more. On the calls that stay blue (3,912) it was 6%. Per period (sep, oct, oct15,
n1, n2, n3): 17% / 7%, 19% / 7%, 43% / 6%, 16% / 6%, 24% / 6%, 26% / 5%. The difference is 18 points (95% range 14 to 22). The
average trade is the same, −7.2% on both sides.

**How it was found.** The idea came from the three periods of §19. It was written down with its limits, then checked on n1–n3:
at least twice as many heavy losses in every one, as claimed. The second half of that claim, a worse average trade, did
**not** hold. Learning from the user's own pages, the 30 pages for "usual", the +0.90 and the 30–74% band were set with all six
periods in view, so they still have to prove themselves on new days.

**It does not need a heavy user.** Pages opened per day → trades that lost half or more, strangers against the calls that stay
blue (from page 20 on): 994 → 25% / 6%, 331 → 23% / 6%, 124 → 23% / 6%, 62 → 25% / 6%, 41 → 26% / 6%, 25 → 29% / 7%. It
catches about a third of the heavy losses. Worse in every period at every pace, except on Aug 29–30 at 25 pages a day (none
of 10).

**It is no profit filter.** The coins of strangers also double more often (35% against 28%), so the average comes out the
same. The sign moves the big losses, not the average.

Tried and dropped: a ready-made list of known wallets instead of learning (works as well, even when weeks old, but thousands of
addresses would have to be shipped), reading again later on the same page (fades after 10 minutes), a plus for many known
buyers (small).

### 20.2 Copying wallets

Full results and method: `research/copy-test/README.md`. A pretend copier follows every wallet's first buy of a coin 3 s later
and sells 3 s after it, or at −30%. On days not used to choose anything:

- Yesterday's 10 best wallets: **−40% per trade**, 44% of the copies lose half or more. 7-day and 14-day steady winners: −26%
  and −23%. Random wallets: −11%.
- The gap is one scam. The creator buys the whole launch, a partner buys big in the same second, the price is already about 8
  times higher when a copier gets in, and the partner sells it all about 16 minutes later. Without such launch insiders the
  lists lose 5 to 11%.
- Ranking wallets by what their *copiers* made over 14 days: +7.5% on 965 trades, the only one of the fixed lists that stayed
  above zero. After a copy bot's fee and normal delays 0 to +3%, carried by 10 trades and 5 wallets, and the list changes from
  day to day. As written down before the unseen days were opened it fails its own rule (+5.7%, range −1.5 to +13.4). Telling it
  from zero would take 4,000 to 5,000 paper trades.
- Five independent reviewers checked it. No information from the future, same numbers from the raw trades.
- Recommendation: no copy bot. It would mean paying for speed to follow a list that may earn nothing.

### 20.3 Winner wallets

The script's own sign (early buyers of coins that doubled, two or more such coins) on the same trades: coins where two or more
of them bought lose 10.5% (August) and 12.2% (September) per trade with the Runner plan, about as much as any alert.
9 alerts in 10 have two or more of them, so the sign says nothing new. Since 5.4 it is a note only.

### 20.4 A model on every coin

Question from the user: "why don't you create an edge with data, any filters to add". Full results, rules and scripts:
`research/edge-search/`. The rules were written down before the first result, and two weeks (Sep 22 – Oct 6) were opened once.

- **The model:** about 50 coins a day that are still on the curve, 0.5 SOL each, sold 5 minutes later by the clock. **+10.4% per
  trade after costs** on the sealed weeks (804 trades, 95% range +3.1 to +18.5; +10.7% when bought after 10 s instead of 3).
- **Five independent reviewers could not break it.** Prices, signs and wallet records rebuilt from the raw trades are the same, no
  sign knows the future, models trained on shuffled results never reach it, and a version built from zero is above zero too. Their
  fair number is **+7 to +10%** for a fast bot.
- **What it earns on:** about one pick in three is pushed off the curve within the 5 minutes (+80%), those that stay lose 27.5%.
  6 trades in 10 lose, 1 in 4 loses half or more, and without the 20 best of 804 trades there is no profit.
- **By hand** +4 to +6%, range including zero. With the Runner exits +1.2%. With 5 SOL per signal it is gone.
- **It gets old:** +9.6% up to 30 days from the learning period, +2.0% beyond. The data ends on Oct 8, so the estimate
  for switching it on today is about zero (−3 to +4%). It has to learn again every few weeks from at least 4 weeks of all trades.
- **What a month could bring** (10 SOL to start, agreed money rules, after about 5 SOL for a live feed): −7.5 SOL if the edge is gone, −2.5 at half
  strength, +3.4 if it is as good as in the test. With 30 SOL −12, +7, +22. Below about 10 SOL it does not pay.
- **Simple filters fail.** The best of 603 million made +15% in practice and −5.3% on the sealed weeks. Nothing to add to the script.
- It misses the agreed definition of a win: green days 67% against 70%, and far more than 5% heavy losses.

Decision needed from the user: newer trades (30 days for $100 from pumpdata.fun, one day free), then the frozen and a freshly
learned model on them. Above zero with the whole 95% range: paper bot without a wallet, on a server with the full trade feed.
Otherwise: stop.

### 20.5 Who wins by hand

Question from the user: "how can you find no edge … not everyone is using a bot". Full results: `research/hand-traders/`.

- **Some do win by hand:** 1 to 2 in 100 active solo hand traders, chosen in August, still +4.4% per coin in September after app fees.
  Not luck, but small: about 1 SOL in the month for the typical one, and 44 in 100 of them lost money.
- 77% of the top wallets have partner wallets buying the same coins in the same second. They are teams or one owner, not a person to learn from.
- **They let few coins halve** (3 in 100 against 25 in 100) and pick better coins. Copying them loses 6% per coin, even 1 second later.
- **Time limit:** the same buys sold after 2 minutes at the latest turn −16.6% into −6.7% (app fee included). That is about the cost of
  trading, so less loss, not a profit. 30 s to 2 min are the same, every longer limit costs more.
- **Why it is so hard:** of every 100 SOL traders lose, about 70 go to insiders (creators, launch wallets, wallets that were handed coins),
  about 16 to fees, the rest is stuck in dead coins. In 997 of 1,000 coins traders as a group lose, bots included.
- Open: a "time is up" timer in the coin panel. The exit plans in the script (hours) are far longer than what this data supports for
  fresh coins. Only if the user wants it.

Advice given: no real money by hand. The one open road to a profit is the model of §20.4 on newer trades, then a paper bot, or stop.
The user does not want to share a wallet address (`mine.py` could compare it with the winners).

## 21. Polymarket's 5-minute rounds

Question from the user, with a post about an AI agent that turned $0.28 into $281 on a 2-minute BTC round: "why can't u find stuff like this".
Full results: `research/polymarket-5m/`. Nothing in the script or the bot was changed for this.

- **The post's bet is a lottery ticket at fair odds.** 424,979 bids at 0.1 cent this year, 585 won. 2,985 wallets, about even together, down since June.
  The two wallets that did it all year lost 13%.
- **Speed decides.** Until Dec 13 prices needed 1 to 2 s to follow Binance, and a quick bot made 3 to 9% per bet on paper. Since the exchange's
  new engine (Dec 14) they need 0.2 s. The same bot is at −4 to +1%, a second one built from scratch by a checker at −3 to −10%, and none of its 406
  versions works. Only an order without any delay earns (+2.5%).
- **Last minute:** real BTC buyers did a little better than the price where the bot's odds said so (Dec 21 – 25: +4.9%, t 1.9). ETH, SOL and XRP show nothing, and
  a bot of one's own does not get it (−22 to +3%). Not proven, so nothing to build.
- **Copying winners loses 1 to 4% per bet.** The best wallet of the newest days made $46,000 in five days. It is about 0.2 s behind Binance; 1 s behind
  it there is nothing left. On Dec 26 it was down $5,400 by the morning.
- Trap for later work: Polymarket's public trade list gives 1,000 trades per page. With the first page only, 73% of the busy buyers look like winners. It is 39%.

If this is picked up again: score new days of the last minute on BTC with the fixed weights (`last-minute-weights.json`) first. A bot only on paper, without a
wallet, and only if Polymarket is allowed where the user lives.

## 22. Is there a combination of filters that prints?

Question from the user: "find the best filters too idk if what we have is good", "there has to be a combination of filters that print". Full results: `research/filter-search/`.
Nothing in the script or the bot was changed for this.

- **No.** Lists of up to six conditions over about 90 signs were searched on Aug 13 – Oct 7, 2026 (2.9 million moments) and read on 36 days no choice had touched. The best useful list made
  −4 to +1% per trade after costs. Every coin: about −22%.
- **Choosing the best list from the past does not carry over.** Repeated 12 times with one period left out each time, the winner made −0.5% (about 6 trades a day) and −5% (about 15) on that period.
- **Our own filters** sort coins the right way round, but all groups lose (sold after 10 min, older days / November): high crash risk −30 / −24%, no trap signs −16 / −16%, low crash odds
  −8 / −3%, "BOT SAYS BUY" −11 / −7%. The Scan tab's **🔥 MOVING alert adds nothing** (−24 / −19%, the same as any coin on its list).
- **The model of `research/edge-search` failed on Nov 1 – 8:** −14 to −24% per trade. Do not build on it without newer data.
- Trap for later work: prices rebuilt from token moves break where bots' failed transactions are kept in the archive. A model finds such coins and "earns" +63% on them. Check that typed-in SOL amounts
  still come out round before believing a profit.

The 🔥 MOVING alert was dropped in 5.4.1. The Scan tab's score does not pick better coins either; it only sorts the list.

## 23. Something that makes money outside memecoins?

Question from the user: "ok then find something that actually makes money". Full results: `research/low-fee-rules/` (crypto futures) and `research/polymarket-no/` (Polymarket).
Nothing in the script or the bot was changed for this.

- **Crypto futures: no.** Eight rules were fixed on 2020 – 2025 and opened once on 2026. The mixes chosen beforehand made +6% (bot) and +1% (by hand); dollars in a savings product pay 4.5%.
  "Buy sudden crashes" and "strong against weak coins" looked best until November, then one coin that fell 98% in three days took back the year of the by-hand version.
- **Polymarket, buying "No":** people overpay for exciting "Yes" answers. The first version (97 – 99.5 cents, 14 – 60 days before the deadline) made +12% a year in practice and **lost 2% on its
  unseen months**. The second version (90 – 98.5 cents, 30 – 120 days) was fixed after that and tested again.
- **The second version was checked five times over: "holds, but smaller".** Practice said 11% a year; the honest expectation is **about 6% a year (3 to 9%)**, against 4.5% for plain dollars, with a loss in one
  year out of six and falls of 11 to 15%. On $1,000 that is about $5 a month instead of $3.75. Not worth a bot at this size.
- One set I had called unseen was not: most of its questions had already been part of an earlier table. The 318 bets that really were unseen lost 11 where the prices implied 19. That supports the idea and
  does not prove it. 257 of them settle on January 1; `research/polymarket-no/second-version/final_reading.py` reads the result.
- Trap for later work: year-end questions of 2026 carry an end time of 2027-01-01 04:59 UTC. A range that stops on December 31 misses nearly all of them.

If this is picked up again: the country decides first (the international site is closed to the USA, the UK, France, Germany and many more), then paper only, and only with money that would otherwise lie in dollars.
