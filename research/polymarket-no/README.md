# Polymarket: buying "No" long before the deadline

Question (Dec 30, 2026): "ok then find something that actually makes money". This is the only idea from that search that is still alive.

**Status on Dec 31, 2026: promising, small, not proven. Four independent checks are running; 252 of the newest bets settle in the night to January 1.**

The idea: many people buy "Yes" on exciting questions ("US strike on Cuba by December 31?") because a win pays 10 to 60 times the stake. That makes "Yes" too expensive and "No" slightly too cheap,
as long as the deadline is still far away. Whoever buys "No" at 90 to 98 cents and waits gets 1 dollar nearly every time.

## Two versions, one of them failed

| | First version | Second version |
|---|---|---|
| Buys "No" at | 97 – 99.5 cents | 90 – 98.5 cents |
| Days before the deadline | 14 – 60 | 30 – 120 |
| Money per bet | 3% | 1% |
| Practice, deadlines Jan 2024 – mid-June 2026 | 532 bets, 1 lost, +12% a year | 932 bets, 26 lost (prices implied 57), +3.3 cents a share |
| Unseen, deadlines from July 2026 on | **134 bets, 3 lost, −2%: failed** | 315 bets, 9 lost (prices implied 19), +1.8 cents a share, 220 of them still open |

The first version was frozen, its pass marks were written down, and it was run once on the unseen months. It missed three of four marks: three lost bets ate all the small wins.

The second version was fixed **after** seeing that failure, so it counts as a second attempt. Its own test sets had not been opened by anybody:

| Set | Bets | Lost | Prices implied | Per share after fees |
|---|---|---|---|---|
| Deadlines July 1 – Dec 15, bets 60 – 120 days ahead | 86 | 1 | 5.4 | +5.1 cents |
| Deadlines Dec 16 – 31 | 9 | 1 | 0.7 | −6.3 cents |
| Deadline Dec 31, midnight New York (252 still open, valued at the last trade less 1 cent) | 261 | 8 | 15.3 | +1.1 cents |
| Already seen when the rule was fixed: July 1 – Dec 15, 30 – 60 days ahead | 149 | 2 | 8.6 | +4.4 cents |

Whole pot with 1% per bet: about 11% a year since 2024, deepest fall −3%, July to December 2026 +3.5% to +4.1% (dollars at 4.5% a year: +2.25%).

## The rule in words

`second-version/r2.py` has it in code. Once a day at 14:00 UTC, for every stand-alone Yes/No question in geopolitics, politics, culture, tech or "other" (no sports, crypto, finance, weather, elections; no
lists with several answers) whose deadline is 30 to 120 days away: if the last order of 100 dollars or more that bought "No" is at most two days old and paid 90 to 98.5 cents, place an order at that price
plus one tick for 24 hours. One bet per event, 1% of the money, hold until it is settled. The test only counts a bet when real trades show that the order would have been filled, always pays the full limit
and the fee, and looks only at orders of 100 dollars or more.

## Files

Scripts as they were run, with `/work` in place of the work folder. The downloaded trades are not included; the scripts fetch them again from Polymarket's public data.

- `first-version/` rule text, frozen script, the leak check before opening, the side readings promised beforehand
- `second-version/` the frozen rule (`r2.py`), helpers, the table that led to it (`grid.py`, `clean.py`) and the opening of each set (`t2.py`, `t13.py`, `t1b.py`), the whole pot (`bank.py`, `markd.py`)
- `results/` every bet of the first version (practice, unseen) and every unseen bet of the second
- The log with all pass marks and results in the order they were written: `../low-fee-rules/SEALED.md`

Polymarket's international site is closed to people in the USA and several other countries; that decides first whether any of this can be used.
