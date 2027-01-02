# Polymarket: buying "No" long before the deadline

Question (Dec 30, 2026): "ok then find something that actually makes money". This is the only idea from that search that the checkers could not break.

**Answer: it probably makes money, but hardly more than a savings product: about 6% a year (3 to 9%), dollars pay 4.5%.** On $1,000 that is about $5 a month instead of $3.75. One year in six ends with a
loss, four in ten end below plain dollars, and a fall of 11 to 15% must be planned for. It is no daily profit, it needs a small program that reads about 1,200 questions a day, and Polymarket's international
site is closed to people in the USA and many other countries. No bot was built.

The idea: many people buy "Yes" on exciting questions ("US strike on Cuba by December 31?") because a win pays 10 to 60 times the stake. That makes "Yes" too expensive and "No" slightly too cheap, as
long as the deadline is far away. Whoever buys "No" at 90 to 98 cents and waits gets 1 dollar nearly every time. About a quarter of the gain is only the interest on locked money.

## Two versions, one of them failed

| | First version | Second version |
|---|---|---|
| Buys "No" at | 97 – 99.5 cents | 90 – 98.5 cents |
| Days before the deadline | 14 – 60 | 30 – 120 |
| Money per bet | 3% | 1% |
| Practice, deadlines Jan 2024 – mid-June 2026 | 532 bets, 1 lost, +12% a year | 932 bets, 26 lost (prices implied 57), +3.3 cents a share |
| Unseen | **134 bets, 3 lost, −2%: failed** | **318 bets, 12 lost (prices implied 19), +2.1 cents a share: held, barely** |

The first version was frozen, its pass marks were written down, and it was run once on the unseen months. It missed three of four marks: three lost bets ate all the small wins.

The second version was fixed **after** seeing that failure, so it counts as a second attempt.

| Set of the second version, as of Dec 31 | Bets | Lost | Prices implied | Per share after fees |
|---|---|---|---|---|
| Deadlines July 1 – Dec 15, 30 – 60 days ahead (this table gave the idea) | 149 | 2 | 8.6 | +4.4 cents |
| Deadlines July 1 – Dec 15, 60 – 120 days ahead (**wrongly called unseen**, see below) | 86 | 1 | 5.4 | +5.1 cents |
| Deadlines Dec 16 – 31 (unseen) | 9 | 1 | 0.7 | −6.3 cents |
| Deadline Dec 31, midnight New York (unseen, 252 still open) | 261 | 8 | 15.3 | +1.1 cents at the last trade less 1 cent, **+2.1 at the real bids** |

## What the checkers found

Four independent checks (a blind rebuild from the rule text, a hunt for hidden look-ahead, the real order books, luck and risk) and a critic who settled their differences. All five: **"holds, but smaller".**

- **The past is real.** The blind rebuild gave the same 76 of 76 bets on a test window. All 1,437 bets show the same result on the server today; no look-ahead was found. Entering 1 or 24 hours later, needing two
  trades for a fill, or using only questions with a date in the text changes little (+2.3 to +3.8 cents in practice).
- **One of my "unseen" sets was not unseen.** 70 of its 86 bets are on questions whose results were already part of an earlier table. All 70 won; the other 16 say nothing.
- **What is really unseen** (318 bets with deadlines June 16 – 30 and Dec 16 – 31): 11 lost so far where the prices implied 19, +1.9 cents a share at the bids of Dec 31, range −0.1 to +3.8. If prices were fair,
  this would still happen in 7 to 20 of 100 cases. It supports the idea and does not prove it.
- **Practice is too good.** Picking the best cell on one half of the data and scoring it on the other keeps 50 to 80% of the gain. Many questions below 96 cents only accept whole cents; that costs
  about 1% a year. With whole cents, two later trades per fill and half a cent extra the pot made 6.5% a year instead of 11%.
- **The deepest fall of 3% was lucky.** On Dec 31, 9 of the 30 open choices were about Cuba and 6 about Iran or Lebanon. One piece of news can lose several bets at once. In a simulated year the worst fall is
  4% in the middle case, 11% one time in 20, 15% one time in 100.
- **It can be done with small money.** Smallest order about $5. In half of the questions the price is there at once; in the others one waits, or pays about half a cent more for $50 to $200. Up to $20,000 fits.
  About 7 to 9 new bets a week, 75 open at a time, money locked for about 60 days.

## The rule in words

`second-version/r2.py` has it in code. Once a day at 14:00 UTC, for every stand-alone Yes/No question in geopolitics, politics, culture, tech or "other" (no sports, crypto, finance, weather, elections; no
lists with several answers) whose deadline is 30 to 120 days away: if the last order of 100 dollars or more that bought "No" is at most two days old and paid 90 to 98.5 cents, place an order at that price
plus one tick for 24 hours. One bet per event, 1% of the money, hold until it is settled. The test only counts a bet when real trades show that the order would have been filled, always pays the full limit
and the fee, and looks only at orders of 100 dollars or more.

## Final reading, January 2, 2027

The year-end questions have settled, and the rule held: **12 of the 318 unseen bets lost where the prices implied 19, +2.1 cents a share (95% range +0.1 to +4.2), +2.3% a bet.** All four marks fixed on
December 31 are met, the first one barely.

- 9 bets are still open, one of them in dispute. They are valued at the best bid for No (96 to 99.9 cents), not as won. One more loss among them would put zero back inside the range.
- Whole pot from July to December 2026: +5.1% (only questions ending from July on) and +5.8% (running since 2024). Dollars: +2.25%.
- The expectation stays **about 6% a year (3 to 9%)**. It already leaned on practice and unseen bets together, and one good half-year does not raise it.

`python3 second-version/final_reading.py` reads the open ones again, `results/final-reading.csv` has every bet.

## Files

Scripts as they were run, with `/work` in place of the work folder. The downloaded trades are not included; the scripts fetch them again from Polymarket's public data.

- `first-version/` rule text, frozen script, the leak check before opening, the side readings promised beforehand
- `second-version/` the frozen rule (`r2.py`), helpers, the table that led to it (`grid.py`, `clean.py`), the opening of each set (`t2.py`, `t13.py`, `t1b.py`), the whole pot (`bank.py`, `markd.py`, `savepot.py`)
- `results/` every bet of both versions, the 318 unseen bets, all 578 unseen signals (filled or not), and the pot day by day
- `checks/` the brief and the scripts of the checkers (blind rebuild, look-ahead, order books, luck, critic) and the list of questions that qualified on Dec 31
- The log with all pass marks and results in the order they were written: `../low-fee-rules/SEALED.md`
