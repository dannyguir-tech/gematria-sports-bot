# Filter search

Question (Dec 30, 2026): "find the best filters too idk if what we have is good", "there has to be a combination of filters that print".

**Answer: no combination of filters printed on days it had not seen.**

- **Our own filters (script 5.4.0) tell bad coins from less bad ones, but every group loses.** After costs, sold after 10 minutes: any call −19%, "high crash risk"
  −24 to −30%, "no trap signs" −16%, "low crash odds" −3 to −8%. The Scan tab's 🔥 MOVING alert is no better than any coin on its list (−19 to −24%).
- **The best new lists come out around zero, not above.** On 36 unseen days the best list with a useful number of trades (105 + 55) made −4 to +1% per trade.
- **Picking the best list from the past is itself a losing method.** The whole search was repeated 12 times, each time without one period. On the period left out,
  the winner made −0.5% on average with about 6 trades a day and **−5%** with about 15 (above zero in 3 of 12 periods).
- **The computer model of `research/edge-search` is dead for now.** The same recipe, learned up to Oct 7, lost **14 to 24% per trade** on Nov 1 – 8 (416 and 193 trades).
  Before that it had made +10% on paper.

Nothing in the script or the bot was changed for this: no list deserves a buy signal.

## The test

- **Practice:** every normal pump.fun coin launched Aug 13 – Oct 7, 2026, first hour of its life, 2.9 million moments, about 90 signs each: price and flow, buyers,
  holders, dev, launch bundle, first buyers, equal and same-second buys, share of typed-in amounts, and what every wallet did on the days before.
- **Trade:** 0.5 SOL, bought 3 s after the signal (fast bot) or 10 s (hand). 1.25% fee each way, own price push both ways, 0.5% slippage each way, 0.001 SOL per
  transaction. A coin that leaves the curve is sold for 98% of the pool's opening price. 14 ways to sell.
- **Search:** lists of up to six conditions, built up step by step over all signs and limits, scored by the average over the periods minus three times its uncertainty.
- **Unseen days:** 28 older days (Nov 19 – Dec 5, 2025; Mar 27 – 31 and May 11 – 16, 2026) and Nov 1 – 8, 2026, opened once, last. All recipes were frozen before: `SPEC.md`.
- **"It prints" means:** average above zero with the whole 95% range above zero at 3 s, still above zero at 10 s, at least 100 trades, at least 70% green days, not
  carried by one day or the best 1% of trades. Nothing met this.

## Results per trade, after costs, 3 s behind

| | 28 older days | Nov 1 – 8, 2026 |
|---|---|---|
| Every coin, first moment, 10 min | −22% | −24% |
| Every call (100 holders, $10K cap, $10K in 5 min), 10 min | −20% (10,065) | −19% (4,186) |
| 🟡 high crash risk | −30% (3,095) | −24% (1,912) |
| 🟡 too quiet | −11% (142) | −20% (67) |
| 🔵 no trap signs | −16% (6,268) | −16% (1,950) |
| 🔵 low crash odds | −8% (507) | −3% (226) |
| BOT SAYS BUY | −11% (2,542) | −7% (378) |
| 🔥 MOVING alert (Scan tab) | −24% (53,761) | −19% (11,994) |
| **Best list, about 15 a day in practice** (sold after 10 min) | −3.5 to +0.9% (105) | −3.9 to −1.7% (55) |
| Best list, about 6 a day | −15 to −7% (43) | −4% (14) |
| Best list for a bot that may buy in the first 10 s, 6 a day | −17 to −13% (36) | −9 to −8% (12) |
| Search with the older days added, 6 a day | (used for the search) | −3.0 to +2.8% (64) |
| Search with the older days added, 15 a day (sold after 5 min) | (used for the search) | −0.7 to +7.5% (201) |
| Model, 20 a day, 5 min | – | −24 to −19% (193) |
| Model, 50 a day, 5 min | – | −19 to −14% (416) |

Numbers in brackets are trades. A range means: with and without the coins whose rebuilt price cannot be trusted (below).

The one that looks good (+7.5%) does not count: 121 of its 201 trades are coins with doubtful prices. On the 75 with good prices it made −0.7%, and the same kind of search
lost 5% per trade on the 12 left-out periods.

**What the best list says**, in words: the dev bought about a third of all tokens, at least 470 SOL traded so far, price at least twice the launch price, 18 or more trades in the
last 15 seconds, not clearly more sellers than buyers, and the pace is not dying. It is a fast gamble on a coin that one person controls, the opposite of "strong coins with no rugs".

## The data behind the unseen days, and its fault

There is no free full trade record after Oct 8, 2026. These days were rebuilt from the raw token moves on the chain (`BigData3/solana-pumpfun-launches`): the curve's formula gives
the price from the tokens left. Checked on Aug 12 against real trades, the rebuilt trades are 0.4 to 0.7 points too good, so 0.7 points were taken off everywhere.

Before November was opened, 7 to 12% of its busy coins turned out to have an impossible price path. Two causes: since Oct 8 a coin moves to the pool with 194 – 206.9M tokens instead of
exactly 206.9M, and the archive keeps failed transactions of bots, which looked like real buys and pushed the rebuilt price up. `data/btrfix.cpp` repairs most of it (on Aug 12, coins
touched by the repair: entry price wrong in 30% instead of 77% of cases). 2.3% stay impossible, and in about a third of the November moments the price cannot be confirmed.

How a price is confirmed: people type round amounts (0.5 SOL). If the rebuilt price is right, a good part of the buys comes out round. Where almost none does, the price is doubtful.

This matters. A model that was also shown Nov 1 – 3 "made" +63% per trade on Nov 4 – 8. 177 of its 192 picks were coins with doubtful prices: it had learned to spot data errors.
On the 14 others it made −1.6%.

## Limits

- November is a weak test for the short lists (12 to 64 trades). The verdict rests on the 28 older days, the 12 left-out periods and November together.
- First hour of a coin's life only, normal coins only (no Mayhem mode), one trade size. Later hours were part of `research/edge-search` and gave nothing either.
- The script's own filters were judged by moments like a VolTrak call, not by real VolTrak calls.

## Files

Research scripts, kept as they were run, with `/work` in place of the work folder. Data is not included.

- `SPEC.md` the rules, written before the results; `f2.cpp` signs and trades; `cbeam.cpp`, `beam2/3/4.py` the search (practice, practice + older days, first seconds allowed)
- `open_nov2.py` the one opening of November; `trust.py`, `m3check.py` the price check; `reopen2.py` the older days; `final_model4.py` the model
- `data/` token moves → prices (`btr3`), repair (`btrfix`), check against real trades (`val6.py`)
- `now/` today's filters: variants of `research/coin-replay` that stop at the end of a coin's first hour
- `output/` what the runs printed

Credits: `Slinky21/Pumpfun_v2_dataset`, "Data provided by [Slink21]. Pumpfun Solana Dataset (2026).", CC-BY 4.0 (practice); `BigData3/solana-pumpfun-launches` (unseen days; no
licence stated, used for analysis only, not passed on).
