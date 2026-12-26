# Polymarket's 5-minute crypto rounds

Question (Dec 26, 2026): a post on X shows an AI agent on "tiny" that turned $0.28 into $281 in one 2-minute BTC round. It leaves bids at
0.1 cent on every round and waits for a last-second flip. "why can't u find stuff like this"

**Answer: the win is real, and it is a lottery ticket at fair odds.** 1 in 1,000 such bids wins, and it pays 1,000 to 1. All 2,985 wallets
that did it on Polymarket this year are about even together, one lucky minute made more than the whole profit, and since June they are down.
tiny's own trades are not public, so this was tested on Polymarket's 5- and 15-minute rounds.

A better version was looked for as well: a bot that knows the odds, the last minute, and copying the wallets that win. **None of them has a
proven profit now.** The one clear edge is speed, and it takes orders that arrive in less than a twentieth of a second.

Three independent checkers rebuilt the main numbers with their own code, two more the later ones. Their corrections are in here. Scripts are
kept as they were run (first argument: data folder). The data is not in this repo.

## The bet in the post

| Resting bids at 0.1 cent, all short crypto rounds, 321 days of 2026 | |
|---|---|
| Wallets / filled bets | 2,985 / 424,979 |
| Won | 585 = 1.38 per 1,000 by count, 1.12 by money (1.00 is break-even) |
| Paid / result if everything was held to the end | $55,899 / +$6,708, about $21 a day for everybody together |
| Honest range | −$52 to +$109 a day |
| Best single moment (Mar 25) | paid $6,839, more than the whole profit |
| January to May / June to December | +$9,319 / **−$2,611** |
| Wallets ahead / never won once | 50 / 2,911 (pure luck gives the same) |
| The two wallets that bid all year (170,985 bets) | −13% of their stake |
| $0.28 on every BTC 5-minute round, always first in line, 273 days | −$28, three full wins |

The newest weeks (Nov 28 – Dec 20) cover BTC, ETH, SOL and XRP in 5-minute rounds only.

## Who makes money there

All four coins, Nov 28 – Dec 20, from the chain:

- People who press buy or sell at once lost $784k, and $2.8M after fees. Orders that wait in the book made those $784k.
- 454 busy bots that only leave orders waiting: 67% ahead, the middle one $16 a day. Picked in advance it is 52% and $2.50 a day.
  20 wallets made half of the money. From May to October waiting orders as a whole earned nothing.
- Waiting orders on the favorite at 91–97 cents earned 1.7% for those who had them. A simple bot of one's own that does the same earns about zero:
  it always gets the losing ones and only half of the winning ones.

| BTC, wallets that buy in at least a fifth of the rounds (complete rounds) | Ahead | Middle, per day | The 20 biggest winners, next block |
|---|---|---|---|
| Nov 28 – Dec 3 | 33% | −$9 | −0.7% |
| Dec 4 – 8 | 46% | −$2 | 0.0% |
| Dec 9 – 13 | 40% | −$5 | −0.7% |
| Dec 16 – 20 | 39% | −$5 | |

**Last minute only:** 618 wallets that buy there regularly, 44.7% ahead, the middle one lost $6 in three weeks, the best five made $129 to $229 a
day. Those ahead in the first half were ahead later in 46% of the cases, the others in 42%. On Dec 21 – 25 the group was at +0.3% (±0.6) and 58%
of the regulars were ahead.

## Speed decides

After a sharp Binance move, this share of the final price move had already happened:

| After | 0.1 s | 0.2 s | 0.5 s | 1 s | 2 s |
|---|---|---|---|---|---|
| Old exchange engine, Nov 30 – Dec 13 (8 hours) | 2% | 4% | 21% | 51% | 88% |
| New engine, Dec 17 | 33% | 74% | 95% | 98% | 100% |
| New engine, Dec 20 | 50% | 94% | 103% | 103% | 100% |
| New engine, Dec 21 – 23 (other recorder, exchange clock) | 73% | 101% | 104% | 103% | 101% |

The exchange switched engines on Dec 14 about 06:00 UTC. The first days may include delays of the recorder. A checker's own measure gives 5% (old
engine), 85% (Dec 19 – 20) and 97% (Dec 21 – 23) after 0.2 s. The old engine was really slow: the trades on the chain were just as late.

## A bot that knows the odds

Odds from Binance and the settlement feed 0.1 to 0.2 s old, mixed with the market's own price, learned on other or earlier days. Replayed on the
recorded order book, 100 shares at most, after fees. Return per dollar (t by hour):

| Buys the shown price when it is this much too cheap | Nov 28 – Dec 13 | Dec 16 – 18 | Dec 19 – 23 |
|---|---|---|---|
| 2 cents, order 0.2 s late | +5.0% (7.2) | +4.0% (2.2) | **−3.7% (−4.1)** |
| 4 cents, 0.2 s | +9.2% (8.6) | +13.2% (5.0) | −0.2% (−0.1) |
| 4 cents, 1 s | +4.3% (2.7) | +14.7% (5.1) | +0.3% (0.2) |
| last minute only, 4 cents, 0.2 s | +5.1% (3.2) | +12.1% (3.4) | −2.0% (−0.7) |

- The old plus was real on paper and ended with the new engine. Dec 16 – 18 is flattered by quotes that stood still in the recording. With real trades
  the same days give +4.5% (t 1.6).
- Waiting orders placed with the same odds lose 3 to 4% on the new engine at every speed.
- **A checker built a second bot from scratch** (own odds, only prices that had changed within the last second, 2 cents). Dec 19 – 23: +2.5% (t 3.2) with
  no delay at all, −2.6% at 0.05 s, −4.9% at 0.1 s, −6.8% (t −4.1) at 0.2 s, −12.4% at 1 s. In the last minute −9.7% at 0.2 s. Of 406 versions 7 were
  slightly positive, none convincingly. With the same rule Dec 16 – 18 gives −3.6% instead of a plus.
- **Why it loses:** the good prices are gone and the bad ones stay. Bets whose price was still there after 0.2 s returned −7.1%. Those that were gone would
  have returned +7.5%.

## The last minute, on real trades

What did people earn who really bought when these odds (Binance only, 2 to 3 s old, learned Nov 28 – Dec 13) said "at least 3 cents too cheap"?

| | BTC | ETH, SOL, XRP |
|---|---|---|
| Nov 28 – Dec 13 (learned here) | +0.7% (t 0.4) | +2.2% (t 1.2) |
| Dec 16 – 20 | +4.5% (t 1.6) | −2.3% (t −0.9) |
| **Dec 21 – 25, never looked at before** | **+4.9% (t 1.9)** | 0.0% (t 0.0) |
| A bot of one's own with these odds, Dec 21 – 23, order 0.2 to 1 s late | −1 to +3% (t below 1) | |
| The checker's bot, Dec 21 – 23, order 0.2 to 1 s late | −11 to −22% | |

With odds 1 s older or fresher the BTC number for the new days is +7.6% (t 3.1) and +3.4% (t 1.5). Without the best 5 of the 322 rounds +4.9%
becomes +3.3%, without the best 20 it is +0.5%. So the people who bought at these moments may have earned something small on BTC. It is not proven, the
other coins do not show it, and a bot of one's own does not get it. The fixed weights are in `last-minute-weights.json`, so later days can be scored
without learning anything new.

## The best wallet of the newest days, and copying

One wallet (0x764fd57b…) made about **$46,000 after fees in five days** (Dec 21 – 25, BTC, 1,240 rounds, 62% of them ahead). Two rounds paid $25,500 of
it, with shares bought for 1 to 2 cents. In the three weeks before, it made about $2,400, and on Dec 26 (until 08:40 UTC) it **lost $5,400**. Binance moves
its way in the 0.2 s before its purchase, and 0.2 s after it the price is 1.8 cents higher. Buying the same side 1 to 10 s later gives −0.5 to −0.8%.

**Copying the winners** (picked on one block of days, copied on the next at the price that was shown): the 20 biggest winners give −3.9, −2.0, −1.4 and
−2.1% per bet in the four blocks, 3 s later. 1 s or 10 s is the same. Copying the losers gives −2.7 to −3.4%. In the last block only seconds 200 and later count.

## Traps

- **The public trade list gives 1,000 trades per page.** Busy rounds lose their early trades, calm rounds keep them. That makes everybody who buys
  favorites look like a winner: 73% of the busy buyers ahead instead of 39%, and winners that seem to repeat in 82 to 90% of the cases. Load every page
  (`dlfill.py`) or cut nothing.
- **Quotes that stand still** in a recording look like cheap prices. They made +13 to +20% per bet out of nothing.
- **Fees differ:** 0.05·p·(1−p) per share for BTC, 0.01·p·(1−p) for ETH, SOL and XRP.
- Block time is 0.2 to 0.8 s after the match for the weeks tested here (typical trade). In August it was 2.4 s.
- Return per round is a bad yardstick for wallets that add money after the price fell. Count dollars.

## Limits

- tiny's 2-minute rounds were not tested. Nobody outside can see them.
- The new engine is two weeks old. Three days of complete order book (139 of 864 rounds missing, wild ones more often), five days of public trades.
- The last-minute test on real trades, the copy test and the single wallet were not rebuilt by a checker.
- "Held to the end" is not the exact profit of a wallet: a fifth of the last-minute orders are sales.
- Polymarket is closed to people in some countries.

## Data

Hugging Face: `ieshuaganocry/polymarket-onchain-trades` (Jan – Oct, CC BY 4.0), `estradax/polymarket-5m-updown` (Nov 28 – Dec 20: order book and chain fills, no licence stated),
`mileswangs/polymarket-btc-updown-5m-orderbook-tick-data` (Aug, CC BY 4.0), `millibook/polymarket-btc-5m-l2-3d` (Dec 21 – 23, CC BY 4.0),
`RabbitGo777/polymarket-updown-10s` (CC BY 4.0). Binance public data (spot trades and 1-second prices). Polymarket's public market and trade lists.
