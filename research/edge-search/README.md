# Edge search

> **Update, Dec 30, 2026: the edge did not last.** The same recipe, learned up to Oct 7, was tried once on Nov 1 – 8, 2026. It lost **14 to 24% per trade** (416 and 193 trades). Those
> November prices are rebuilt and less exact than the data below, but on the coins with good prices the result is the same. Do not build on this without newer data:
> `research/filter-search/README.md`.

Question (Dec 25, 2026): "why don't you create an edge with data, any filters to add". Every pump.fun coin of 60 days was looked at
at many moments of its life, a model learned which moments made money, and the result was counted **once** on two weeks that no
choice had touched.

**Answer: one edge on paper, none to trade today.**

- A model that picks about 50 coins a day, buys 0.5 SOL and sells 5 minutes later made **+10.4% per trade after costs** on
  Sep 22 – Oct 6 (804 trades, 95% range +3.1 to +18.5, 10 of 15 days green). Five independent reviewers tried to break it and could
  not. Their fair estimate is **+7 to +10%** for a fast bot with small trades.
- By hand (10–30 s late, a terminal's 1% fee, failed transactions) it is **+4 to +6%, not proven to be above zero**.
- **It gets old.** Up to 30 days away from the days it learned from, such models made +9.6% per trade, further away +2.0%. The data
  ends on Oct 8, 2026. Switched on today without new data, the estimate is **about zero** (−3 to +4%).
- Simple filters do not work. The best of 603 million made +15% on the practice weeks and **−5.3%** on the sealed ones.

These are research scripts, kept as they were run. They are not part of the userscript or the bot. The data and the reviewers'
own scripts are not in this repo. The rules were written down before any result was seen: `SPEC.md`.

## What the model does

It looks at a coin that is still on the bonding curve and asks: will buyers push it off the curve in the next minutes? The
typical pick is 1.5 to 2 minutes old, at its highest price so far (about 220 SOL market cap), with about 80 buyers in the last
minute. About one pick in three leaves the curve for the pool within the 5 minutes and makes +80% on average. Those that stay on
the curve lose 27.5%. If only about 22 in 100 left the curve instead of 32, nothing would remain.

It is a bet with many small losses and a few big wins, not a list of strong coins:

| | |
|---|---|
| Trades that make money | 41% |
| The middle trade | −15% |
| Trades that lose half or more | 27% |
| Average without the 10 best of 804 trades | +2.8% |
| Average without the 20 best | −1.2% |

Good signs: buyers who trade many coins, top holders with no bad record, money flowing in for 5 minutes, big single buys. Bad signs:
launch snipers still holding more than 25%, a coin under a minute old, buyers who are nearly new wallets. No rule of two or three
such conditions stayed above zero on new days. It takes the whole model.

## Results

"Practice" days were used to choose the recipe. The sealed days were opened once per recipe.

| Recipe | Practice weeks | Sealed Sep 22 – Oct 6 | 95% range | 10 s late |
|---|---|---|---|---|
| **1. Model, about 50 a day, sold after 5 min** | +12.6% | **+10.4%** (804 trades) | +3.1 to +18.5 | +10.7% |
| … limit for 25 a day | +15.7% | +16.9% (409) | +5.4 to +29.5 | +14.7% |
| … limit for 15 a day | +14.6% | +17.2% (244) | +4.7 to +34.4 | +12.0% |
| **2. Best simple filter**, sold after 2 min | +15.2% | **−5.3%** (666) | −9.8 to −1.4 | −4.7% |
| All moments on the curve, no picking | | −14.2% | | |

The numbers for 25 and 15 a day are side readings and prove little. Other sensible versions make about +11% at 25 a day, and at 15
a day one of 14 models trained on shuffled results did just as well.

**Selling by the clock is part of it.** The same 804 trades with stop-loss, take-profit or trailing exits end between −3.5% and
+3.2%, with the agreed "Runner" plan at +1.2%. The stop sells the coins that dip first, and the trail cuts the few big winners.

## What the five reviewers found

| Reviewer | Verdict | Finding |
|---|---|---|
| Prices and execution | holds | Own simulator: +10.8%. With delays of 1–6 s, 15% failed transactions and higher fees +10.6% (+2.5 to +19.2). A person with a terminal +3.5 to +5.7% (−5.3 to +14.3). 1 SOL per trade +9.4%, 2 SOL +6.4%, 5 SOL −1.7%. The 15 best trades were real and could be sold |
| Future knowledge, missing coins | holds | 681 moments with all signs and 4 days of wallet records rebuilt from trades cut off at the moment: same signs, same decisions. With hours put back that were left out without need, and without trades that touch a gap in the data: +8.5% (+0.3 to +17.5) |
| Luck | smaller | None of 14 models trained on shuffled results reached +10%. All 18 other sensible versions with the 5-minute sale were above zero, the middle one at **+7.4%** |
| What it is, how it ages | smaller | Ordinary one-off coins, not a few teams. +9.6% up to 30 days from the learning period, +2.0% beyond. Only 10 days to learn from: +2.0% |
| Rebuilt from zero | holds | Own moments, signs and model from the raw trades: +8.0% (−6.1 to +22.0) with own settings, +15.3% (+9.5 to +21.6) over 37 unseen days with these settings |

What they corrected or added:

- The sealed weeks were not completely unseen for the wallet signs. The copy test (`research/copy-test`) had shown the same morning that
  wallets ranked in a similar way did well after Sep 22. Without those signs the model makes +6.9%, without any wallet history +5
  to +8%.
- With the agreed money rules (3% of the bankroll per trade, at most 15 a day, 4 open, stop after −10%) the two weeks end at 2.9 times the
  start with 80% green days. That is the lucky end: starting the day at another hour gives 1.0 to 3.7 times. If the true
  average is +5%, a two-week stretch ends in a loss 3 times out of 10, and a typical fall on the way is 29%.
- To tell a true +10% from zero takes 600–750 trades, a true +7% 1,200–1,500 (3 to 4 weeks at 50 a day, 11 to 14 weeks at 15 a day).
- `SPEC.md` was saved once more 41 seconds after the sealed run, so its date cannot prove the order. That was the correction of one
  time stamp (10:32 to 10:30). `sealed.py` holds the same recipe and was saved before the run.

## Newer days

| Day | Trades | Average |
|---|---|---|
| Oct 7, 2026 (same source, never opened before) | 33 | +42.7% |
| Oct 15, 2026 (another source, the model as it is, some signs filled with typical values) | 47 | +5.3% |
| Oct 15, a lighter model learned until Oct 3, limit for 200 a day | 87 | +3.3% ±8.5 |

Too few trades to prove anything. The order still held on Oct 15 (worst-rated moments −22%, best-rated −2%), a week after pump.fun
changed how a coin leaves the curve (Oct 8). Around such moments 89 of 100 wallets that tried to buy got in within about 10
seconds.

## What it could earn in a month

With the agreed money rules (3% of the bankroll per trade, at most 1 SOL, 15 trades a day, 4 open, stop for the day at −10%), 1,500 simulated
months from the sealed days, middle result in SOL. "After the feed" takes off 5 SOL a month for a live stream of every trade
(about $499 at Helius according to a search result, SOL at about $100, neither confirmed on the provider's page).

| True average per trade | Start with 10 SOL | after the feed | Start with 30 SOL | after the feed |
|---|---|---|---|---|
| 0%, the edge is gone | −2.5 | −7.5 | −6.9 | −11.9 |
| +4%, half as good as in the test | +2.5 | −2.5 | +11.6 | +6.6 |
| +7%, as good as in the test | +8.4 | +3.4 | +26.8 | +21.8 |

At +7% and 10 SOL 14 of 100 months lose before the feed, 37 of 100 after it, and a fall of 29% on the way is normal. Trades above 1 SOL move the
price too much, so it does not grow with the bankroll for long. Below about 10 SOL the feed eats the profit even if everything works.

## What it would take

A server that receives every pump.fun and PumpSwap trade live, keeps the last 7 days of every wallet and learns again every few
weeks from at least 4 weeks of trades. A browser script cannot do that: it sees single coins, not the whole market.

**Next step, before any bot:** run it on newer trades. About 30 days are enough: score them with the frozen model (`model/`), then with one
that learns again every week, always tested on the week after. The archive behind the Oct 15 sample sells 30 days for $100 and
gives one day free ([prices on its card](https://huggingface.co/datasets/pumpdatafun/pump-fun-trades-sample), Dec 24, 2026).

- Above zero with its whole 95% range, at 3 s and with all costs: build the paper bot (no wallet).
- Anything else: stop.

The first days only fill the wallet records, so 30 days leave about 1,200 trades. A true +10% would pass about 9 times in 10, a true
+7% about 6 times in 10.

## Limits

60 days of one market, Aug 10 – Oct 8, 2026. Prices are simulated from real trades, no order was ever sent. How other bots would react is
unknown. Several people using the same signal would push the price against each other: 5 SOL at once already loses.

## Data

Data provided by [Slink21]. Pumpfun Solana Dataset (2026): `Slinky21/Pumpfun_v2_dataset` on Hugging Face, CC-BY 4.0. Loaded and cleaned by
`research/copy-test`. Coins in Mayhem mode are left out. Oct 15: pumpdata.fun, "Pump.fun historical trades dataset" (one UTC day,
2026-10-15), https://huggingface.co/datasets/pumpdatafun/pump-fun-trades-sample, CC-BY 4.0.

## Steps

Needs what `research/copy-test` needs, its `tr/`, `meta/`, `plan.json`, `gaps.json` and `wd_*.parquet` under `<work>/copy`, and this folder as
`<work>/edge`. Every script takes `<work>` as its first argument.

| Step | Files |
|---|---|
| Every wallet's last 7 days, per day | `wtab.py` → `wt/` |
| 87 signs per moment and the result of 14 ways to sell | `coin.cpp` (`g++ -O3 -march=native -shared -fPIC coin.cpp -o coin.so`), `drive_coin.py <work> A\|B <worker> <workers>` → `mom/`, `co/` |
| Creator and name history, market mood | `prep.py` → `all.parquet` |
| Practice weeks | `cv.py`, `var.py`, `var2.py` (models), `filt.py` (simple filters), `lib.py` (settings and the buying rule), `holes.py` |
| The sealed weeks | `sealed.py`, output in `sealed-output.txt`, the four models in `model/` |
| Own checks | `own.py`, `raw.py` (prices from raw trades), `trunc.py` (signs with the data cut off) |
| A month with the money rules | `money.py` |
| Oct 15 | `oct15/conv.py`, `sig.py`, `fresh.py`, `fails.py` |
