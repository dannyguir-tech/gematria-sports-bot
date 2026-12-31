# Low-fee rules

Question (Dec 30, 2026): "ok then find something that actually makes money". Memecoin trades cost 3 to 6% each, so this time the search went to markets with tiny fees:
crypto futures on Binance (0.05% per trade, this page) and Polymarket ([`../polymarket-no/`](../polymarket-no/README.md), the only idea still alive).

**Answer for the futures: nothing that can be called an income.**

- **Eight rules were fixed on 2020 – 2025 and then opened once on 2026.** The two mixes chosen beforehand made about **+6% (bot)** and **+1% (by hand)** up to Dec 29. Dollars in a
  savings product pay 4.5%. Bitcoin lost 45%.
- Four of the eight still made money from January to November: buying sudden crashes (+10% as a bot, +15% by hand) and long the strongest / short the weakest coins (+15% and +8%).
- **Then December came.** Nobody had looked at it when these four were picked. The by-hand version lost 16% in that month, most of it on one coin (EVAA, −98% in three days while it was one
  of the most traded coins). It ends the year at **about zero**, 32% under its top.
- The bot version of the same pair stands at **about +26%** for the year ($1,000, realistic orders). All of it was made before July; since then −3%. It was picked after seeing 2026,
  so this number is too good. The checker's estimate for the future is **about $8 a month on $1,000**, with one losing year in three.

No bot was built and nothing in the script was changed for this.

## How it was tested

Five independent searches, each with its own idea, on hourly prices of every Binance contract and spot pair from 2020 on, dead coins included. Costs: 0.05% fee plus slippage by liquidity,
funding paid and received, resting orders at 0.02% and only filled when the price goes clearly through them. 660 to 2,700 variants per search. Two rules per search were written down and
frozen (`rules/`), then 2026 was opened once with the pass marks of `SEALED.md`.

| Rule | How | 2020 – 2025 a year | Jan – Nov 2026 | December (to the 29th) |
|---|---|---|---|---|
| `revert_1` crash bids 8 / 12 / 18% under the price in the 20 most traded coins, sold at the next full hour | bot | +43% | **+9.6%** | −0.4% |
| `revert_2` the same three times a day, 10 coins, 12 / 20% under | hand | +53% | **+15.1%** | **−17.7%** |
| `trend_1` long the 5 strongest, short the 5 weakest of 30 | bot | +40% | **+15.0%** | −2.3% |
| `trend_2` the same on Mondays, plus BTC / ETH while they rise | hand | +68% | **+8.1%** | −0.1% |
| `newlist_1` short fading new coins against ETH | bot | +47% | +6.5%, fall too deep | not run |
| `newlist_2` short a coin's Binance debut for a week | hand | +38% | −2.0% | not run |
| `carry_1` collect funding from many small positions | bot | +65% | −6.6% | not run |
| `carry_2` BTC / ETH funding when it pays, else dollars | hand | dollars | +4.2% = dollars | not run |
| Mix fixed beforehand: four bot rules | bot | | +6.9% | about +6.2% for the year |
| Mix fixed beforehand: three hand rules | hand | | +7.5% | about +1.1% for the year |

Crypto contracts only; Binance listed about 240 stock and metal contracts in 2026 that the rules could not know.

## What the checkers found

Each of the two surviving ideas was rebuilt from the text by somebody who had not seen the code, and a third checker ran both in one account.

- **The arithmetic is right.** Rebuilds match to the decimal, no look-ahead, fills checked on minute prices.
- **Strong against weak:** in 2026 15 to 23 of 100 random rankings did as well or better. Without the best 5 coins the year is −13 to −16%, without May about +2%. July to November lost.
- **Crash bids, by hand: does not hold.** January 1 to December 29: about **−5%**, worst fall −27% (twice the limit fixed beforehand). One coin (RIVER) had made 13.8 of the 14.9 points up to
  November, one coin (EVAA) took it all back. With other times of day the year lies between −13 and +20%, about zero on average.
- **Crash bids, by bot: holds, but much smaller.** All 1,487 fills of 2026 are confirmed by the exchange's own trade prints. With real sale prices the year stands at about +8.5%, with strict costs at
  +4%. To expect: 5 to 10% a year and, some day, a loss of 20% in a single day. The full hour was the luckiest of 12 possible starting minutes in 2025 (+20% against +3% on average) and the
  unluckiest in 2026.
- What earns is a general bounce after sharp falls. The choice of coins adds nothing: random coins from the top 50 do as well. The gain per fill has shrunk from 3.4% (2024) to 1.5% (2025) and
  0.4% (2026). Coins that simply die are now common among the most traded ones: 15 of 257 hand fills lost more than 30% in 2026, 4 of 594 in the four years before.
- **Size kills:** with twice the size the account is gone on Oct 10, 2025.
- **Small accounts:** $300 does not work because of minimum orders, $500 barely.

What $1,000 would bring per month, before tax (checker's estimate): bot about $8, by hand about $3.50, dollars at 4.5% $3.75. A fall of 17% is normal, nearly 30% possible, and one must
be ready for five losing months in a row. Whether Binance futures are allowed depends on the country.

## Files

Research scripts, kept as they were run, with `/work` in place of the work folder. The price data (Binance's public archive) is not included.

- `BRIEF.md` the task, `SEALED.md` the pass marks, both written before 2026 was opened
- `rules/` the frozen rules in words (`.txt`) and code (`.py`), `results-2026/` their daily results, `lib.py` costs and data, `panel.py`, `trim.py`, `coinpanel.py` the price table
- `port.py`, `stack.py` the mixes; `checks/account-daily.csv` the third checker's daily results for one account ($500 / $1,000 / $5,000, full and half size)
