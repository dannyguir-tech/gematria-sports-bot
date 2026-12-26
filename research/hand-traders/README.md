# Hand traders

Question (Dec 26, 2026): "how can you find no edge no matter what test you do … but not everyone is using a bot". So this time no
rule was tested. The trades of every wallet that trades pump.fun coins like a person were looked at: which ones made money in
August **and** in September, and what do they do differently?

**Answer: some do win by hand, 1 to 2 in 100 active ones, and it is not luck. It is small, though:** the typical one made about 1 SOL in
the following month after a trading app's fee, and 44 in 100 of them lost money that month. They let few coins halve, and they pick better
coins. The first can be copied and makes the loss smaller, not a profit. No rule was found for the second.

Two independent checkers rebuilt the results from the raw data. Their corrections are in here. Scripts are kept as they were run.
The data is not in this repo (same data as `research/copy-test`).

## Who counts

A hand trader is a wallet that in the first month (Aug 10 – Sep 4) bought 50 or more coins, holds 30 seconds or longer, does not
buy at launch, buys at most 60 coins a day, takes breaks, and bought 15 or more coins in the second month (Sep 8 – Oct 7) as well.
13,622 wallets. Only the first month decided who belongs to which group. The second month is the result.

**Most of the top winners are not alone.** Of the 348 best, 267 (77%) have partner wallets that buy the same coins in the same second,
against 28% of similar traders. The price jumps 10% on average (typically 5%) in the half second after they buy. Teams or one owner with
several wallets fit that, copy bots mostly do not. Nobody can see who owns a wallet. They are left out, which leaves 9,966 solo hand traders.

## Do winners repeat?

| Solo hand traders, by their first month | Wallets | Per coin, second month | In profit |
|---|---|---|---|
| Clear winners (t ≥ 2) | 219 | **+6.9%** | 66% |
| … after 1% app fee each way, 0.001 SOL per order | | **+4.4%** (+2.0 to +6.4) | 56% |
| Clear losers (t ≤ −2) | 5,771 | −19.1% | 17% |
| Everybody | 9,966 | −14.0% | 25% |
| … after app fees | | −16.8% | 20% |

- It holds with the months swapped, on odd and even days, with stricter rules for "person" and "solo". Luck explains at most 39 of the 219.
- **The money is small.** Middle wallet +1 SOL in the month, +0.1 SOL with 0.003 SOL per order. One wallet made 74% of the group's profit
  and traded around the clock in the second month, so the average says nothing about a person.
- 1 to 2 in 100: 2.2% before the app fee, 1.1% after it. With those who stopped after the first month 1.6% and 0.8%.
- In plain profit after fees 5 in 100 were up in both months, 71 in 100 down in both.
- **Copying them loses 6% per coin**, 1 second later as well as 10 seconds later, before a copy app's fee.

## What they do differently

| First month, middle wallet | Winners | Losers |
|---|---|---|
| Coins that lost half or more | **3 in 100** | 25 in 100 |
| Coins that made money | 56% | 27% |
| Time until half is sold | 80 s | 187 s |
| Market cap when buying | 109 SOL | 312 SOL |
| Price below the coin's high so far | 38% | 23% |
| Coins a day | 8 | 8 |

About 60% of the gap between winners and losers is when they sell. The rest is what they buy: with everybody sold after exactly 2
minutes, the winners' coins still do 6 to 9 points better.

The share of halved coins also tells the next month (up to 2%: +0.9% per coin, over 50%: −35.8%), but most of that is past profit in
another form. Between wallets with the same past profit, size and entry it is worth about 3 points per coin.

## The same buys, sold sooner

Every buy of the second month again, 0.5 SOL right after the trader's own buy:

| Out at the latest after | 30 s | 1 min | 2 min | 5 min | 10 min | 30 min | 1 h | 4 h | own exit only |
|---|---|---|---|---|---|---|---|---|---|
| All solo hand traders, per coin | −4.5% | −4.6% | −4.8% | −6.0% | −7.8% | −10.6% | −11.7% | −13.5% | −14.9% |

- With an app fee: −16.6% becomes −6.7%, for the losers −20.4% becomes −7.6%. **A third to a half of the loss is left.**
- It works in both months, on every day, on the curve and in the pool, for old and big coins, 10 seconds late as well.
- What is left is the cost of trading (about 4% per round trip, plus the app). Anybody's buys sold after 2 minutes give the same −6%,
  so this is no edge. Two to three times as many trades lose the same again.
- 2 minutes is not a magic number, 30 s to 2 min are the same. A −20% stop alone saves about 40% of the loss and adds nothing to the time
  limit.
- `wi.cpp` counts the price impact twice, so its numbers are 1 to 2 points too low. That does not change the comparison.

Buys that look like a winner's buy do better too (−1.5% for the best 1%, −17.7% for the worst fifth). Two thirds of that is small market
cap, and at best it reaches break-even. It only sorts buys somebody already chose. At random moments it points the wrong way, so
it is no scanner.

On the Scan alert of the script a fast exit helps as well, without a profit: bought 10 s after the alert, −20% stop, out after
2 minutes −11%, held for an hour without a stop −43% (20,783 alerts).

## Where the money goes

Question: "what is so difficult about becoming profitable with memecoins". Every SOL that went into and came out of 597,724 coins launched
Sep 8 – Oct 6, every wallet, creators included. Unsold coins count as nothing. In minus out equals fees plus what is left in the coins,
so the sums can be checked.

| Of every 100 SOL traders lost | |
|---|---|
| Insiders: creators, wallets that bought in the launch second, wallets that sold coins they never bought | **about 70** (62 to 77) |
| Fees (pump.fun, pool, creator fee) | about 16 |
| Stuck in dead coins | about 11 |

- **In 997 of 1,000 coins traders as a group ended with a loss** (coins that went to the pool: 987 of 1,000). It takes insiders who lose
  more than all the fees for traders to come out ahead.
- Bots lost as a group too (−16% of what they paid in), hand traders −23%, wallets with fewer than 15 coins −34%.
- The range covers the open point: some of the wallets that sold coins they never bought are normal traders who moved coins between
  their own wallets. "Launch second" includes snipers who know nobody. App fees and tips are not in there and make it worse.
- Left out: 31,752 coins with missing trades, among them 1,876 big ones.

## Steps

| Step | File |
|---|---|
| One row per wallet and month | `w1.py`, first look `p1.py` |
| Partner wallets and price around every buy | `s1.py <scratch> A\|B <worker> <workers>` |
| Do winners repeat, habits | `s2.py`, `s3.py`, `s4.py`, `clean2.py` |
| Same buys, other exits | `wi.cpp` (`g++ -O3 -march=native -std=c++17 -shared -fPIC wi.cpp -o wi.so`), `wi.py`, `wi2.py` |
| Buys that look like a winner's | `like.py` |
| Scan alerts with a fast exit | `alert.py` |
| Where the money goes | `flow2.py` (sums by group), `flow3.py` and `flow4.py` (share of insiders with its range) |
| One wallet against the winners' habits | `mine.py <scratch> <public address>` |
