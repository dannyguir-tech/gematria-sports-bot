# Copy test

Question (Dec 25, 2026): "find a system to find daily winners to copy, and then consistent winners to copy, without getting
dumped on". Every wallet that bought a pump.fun coin in 60 days was followed by a pretend copier, trade by trade.

**Answer: no system here is worth real money.** Copying the best wallets of yesterday, or the steadiest ones of the last two
weeks, loses 23 to 45% per trade, because launch insiders fill those lists. Without them it loses 5 to 11%, about as much as
copying random wallets. One way of ranking wallets ended above zero on days it had not seen, but too little and too unevenly to
tell it from luck.

These are research scripts, kept as they were run. They are not part of the userscript or the bot. The data is not in this
repo. The rules of the test were written down before any result was seen: `SPEC.md`.

## Data

Data provided by [Slink21]. Pumpfun Solana Dataset (2026): `Slinky21/Pumpfun_v2_dataset` on Hugging Face, CC-BY 4.0. Every
trade of SOL-paired pump.fun coins, on the curve and in the coin's own PumpSwap pool, Aug 8 – Oct 8, 2026. Nothing for Sep 5–7;
a few shorter holes of 2 to 19 hours are left out as well.
Coins in pump.fun's "Mayhem mode" are left out: there pump.fun's own agent moves the price with almost no money.

## The copier

Buys 0.5 SOL some seconds after the wallet's first buy of a coin, sells the same number of seconds after the wallet has sold
half, or at −30%, at the latest after 24 h. All pump.fun fees, the copier's own price impact, 0.5% slippage and 0.001 SOL per
transaction are taken off. A copy bot's own fee (about 1% per side) is **not**, unless it says so. "Dumped on" = the copier
loses half or more of the trade.

## Results on days that were not used to choose anything (Sep 8 – Oct 6)

| Who is copied, 3 s behind | Trades | Average trade | Dumped on |
|---|---|---|---|
| Yesterday's 10 best wallets by profit | 4,166 | **−40.2%** | 44% |
| … with a win rate of 60%+ | 3,708 | −44.9% | 52% |
| … only wallets that did not dump on copiers before | 3,938 | −8.9% | 3–5% |
| 7 days: 10 best, green on 6+ of 7 days | 4,705 | **−25.6%** | 28% |
| 14 days: 10 best, green on 11+ of 14 days | 3,464 | **−23.2%** | 20% |
| 7 and 14 days, only wallets that did not dump on copiers | 4,845 and 5,741 | −5.6% and −4.8% | 3–5% |
| Random active wallets | 42,521 | about −11% | 9% |
| **C7**: the 10 wallets whose *copiers* did best over 14 days | 965 | **+7.5%** | 14% |
| C7, places 11–30 | 1,894 | −0.5% | |

**Why yesterday's winners lose so much.** Mostly one scam. The creator buys out the whole launch (about 85 SOL) and a partner
wallet buys big in the same second. The price is already about 8 times higher when a copier gets in. About 16 minutes later
the partner sells everything at once and the price falls over 90%. On paper the partner is a top winner, because its own
group's money flows to it. These launches are 39% of the copies and 82% of the loss (−84% each). All other copies of the same
wallets lose 11%, the same as random wallets.

**What C7 is really worth.** +7.5% needs exactly 3 seconds, no copy-bot fee and no failed transaction.

| | Average trade | 95% range |
|---|---|---|
| 3 s, no copy-bot fee | +7.5% | +0.4 to +15.4 |
| 3 s, 1% per side | +5.4% | −1.5 to +13.1 |
| 10 s, 1% per side | +1.6% | −4.7 to +8.9 |
| 30 s, 1% per side | 0.0% | −5.2 to +5.7 |
| 3–10 s at random, 1% per side, 15% of sales failing once | +2.6% | −3.7 to +9.8 |

- 7 of 10 trades lose, the middle one a quarter of the stake. 10 of the 965 trades made more than the whole profit, 5 of the 67
  wallets made all of it, one day (Sep 26) 41% of it. With every trade capped at +300% the average is +0.5% before the fee.
- +7.5% is near the best this rule gives. Drop a random 3% of what the ranking knows and choose again: the middle result is
  +5.0% (300 repeats, only 3 in 100 reach +7.5%). Leave the holes in the data out of the ranking too: +2.8%. Neighbouring
  settings: +3 to +4%. After the copy-bot fee that is **0 to +3% per trade at 3 seconds and about zero at 10**.
- With the agreed money rules (3% per trade, 15 a day, 4 open, stop after −10%) only 38% of days are green. One path through
  the month ends at +40%, but the same rules on resampled days end anywhere from −50% to +327%, below the start in 3 of 10
  months, with a typical deepest fall of −40%.
- The list goes stale: 62% of the ten wallets are still in it a day later, 20% after five days. A list one week old loses 7%.
- To tell +5% from 0 a paper test needs 4,000–5,000 trades, about 4 to 5 months. 100 or 300 trades show nothing.

The trades themselves were possible: the best ones are in busy coins with real money, and the sale price held afterwards.

**Also tried, not better:** about 5,000 versions (other exits, price limits, "several winners in the same coin", fewer or more
wallets), a model that scores every buy (−1.6%), a learned wallet score, and C7 without coins that mostly strangers buy.

**Checked independently:** five reviewers tried to refute these results. Two rebuilt them from the raw trades with their own code
and got the same numbers, a third deleted everything after midnight and got the same ten wallets. Nothing in the wallet choice
knows the future. What they corrected:

- C7 as it was written down **before** the unseen days were opened (10 s behind, at most 20% above the wallet's price) makes
  +5.7% before the copy-bot fee, range −1.5 to +13.4, 52% green days. That fails the test's own rule ("above zero, and the
  whole range too"). The +7.5% is a reading chosen afterwards.
- The data has many more holes of 15 s and longer than the listed ones. If the copier sells whenever the data stops, C7 falls from
  +7.5 to +4.6%; its best trade ran through a 3-minute hole just above its stop.
- One path of the money rules falls 39% from its top, not 30%.
- The top lists lose more than random wallets only because of the launch insiders. Without wallets that dumped on copiers before,
  they lose less than random wallets, but they still lose.
- The copier pays its own price impact twice, so all results are 1 to 2 points too strict.

## What came out of it for the script

The share of buyers who are **known** (seen buying other coins) tells where a buyer gets dumped on. That is the "Known buyers"
check of 5.4: `docs/voltrak-roadmap.md` §20. The script's own "winner wallets" sign was tested on the same data and does not
find better coins, so it no longer sets off alerts.

## Steps

Needs Python 3 with `duckdb`, `numpy`, `pandas`, `pyarrow`, `lightgbm`, a C++ compiler, 12 GB of memory and 40 GB of disk. Copy
this folder to `<work>/copy` and pass `<work>` as the first argument; `REPLAY` points to `research/coin-replay`.

| Step | Files |
|---|---|
| Load the trades | `addr.py`, `rng.py`, `etl.py`, `plan.py`, `cover.py` |
| Follow every wallet | `sim.cpp` + `drive.py` → `sig/`; other exits: `sim2.cpp` + `drive2.py` → `sig2/`; checks: `check.py`, `check2.py` |
| One row per wallet and day | `wd.py`, `wd2.py` |
| The fixed systems of `SPEC.md` | `sel.py` (first stretch), `selb.py` (unseen stretch) |
| All versions | `x.py`, `xrep.py` |
| C7 | `c7.py`, `rank.py`, `sens.py`, `sensrep.py`, `luck.py`, `money.py`, `money2.py`, `payable.py`, `c7crowd.py` |
| Models | `cand.py`, `cand2.py`, `ml2.py`, `mlrep.py`, `wal.py`, `c8.py` |
| Winner wallets of the script | `winw2.py`, `winmon.py` |
| Who is buying | `lists.py`, `lists2.py`, `crowdold.py`, `crowdnew.py`, `crowdnew2.py`, `crowdfit.py`, `selflearn2.py`, `selflater.py`, `crowdslow.mjs`, `crowdslow2.py`, `pace540.py` |
| New periods for the coin replay | `solpx.py`, `export_tr.py` (coins with 150+ trades), `export_all.py` (30+ trades), `monall.py`, `botnew.py` |
