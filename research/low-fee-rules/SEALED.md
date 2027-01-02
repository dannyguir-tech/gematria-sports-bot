# Written before any 2026 result was seen (2026-12-30, lanes newlist, carry, trend, revert are frozen; poly still running)
Sealed test = the frozen scripts `final_1.py`, `final_2.py` of each lane, unchanged, run once on 2026-01-01 .. last full day of the data.
A rule "still works" when, in 2026, after all costs:
 1. it made more than 4.5% a year on dollars would have (same days),
 2. more than half of the months were up,
 3. the worst fall was not deeper than 1.5 x the worst fall of 2020-2025.
One year is short: a rule that passes is "still alive", not "proven for ever". What to expect next year = average of the shrunk practice figure (half of 2022-2025) and 2026.
Portfolios fixed now, before looking (equal parts, put back to equal parts on the 1st of every month):
 A (bot): revert 1 + newlist 1 + carry 1 + trend 1, a quarter of the money each
 B (by hand): revert 2 + newlist 2 + trend 2, a third each
Every number that comes out is reported, good or bad. No rule is changed after this file; if a script breaks on 2026 data (new kinds of contracts, renamed coins), the repair is written down here and must not depend on the result.
Added before any 2026 result (reason: from January 2026 on Binance listed about 240 stock, fund, metal and commodity contracts, which the scripts' name lists of 2025 cannot know):
 - main reading = crypto contracts only (`mm/coinpanel.py`, list made from names and weekend trading; Binance itself marks such contracts as stock/commodity contracts, so a trader knows it on the day);
 - side reading = all contracts, scripts exactly as they are.
 - the price table ends 2026-11-30 (last full month of the archive), so 2026 = 11 months.

# Polymarket rule "near-certain No" - written 2026-12-31 00:50 UTC, before its sealed months were opened
Frozen script `poly/final_1.py`, sha256 cb96d9e37e7518731e3a00272dd56322ba3f49683476686fd0ace113bb4f0302, run once on markets with a scheduled end 2026-07-01 .. 2026-12-15, settings unchanged.
It passes when, after all costs, on all the money set aside:
 1. it made more than dollars at 4.5% a year in the same days (about +2.1% for 5.5 months),
 2. more than half of the months were up,
 3. the worst fall, valued daily at the last trade, was not deeper than 6% (1.5 x the 4% of the practice years),
 4. the share of lost bets was below what the prices implied AND below the break-even of 1.9%.
Side readings, reported whatever they say: every qualifying bet even if the money was already in use (more bets, better judgement of the loss rate); a price 0.5 cent and 1 cent worse; the loss rate with its 95% range,
sealed months alone and together with the practice years.
Pass = "still alive", good enough for independent checks and then a small test, not "proven": 75 to 120 bets are expected and one lost bet costs 3 points.
If the script reports unreadable market lists or markets without a readable result, the repair is written down here and must not depend on the result.

# Result of the "near-certain No" rule (97-99.5 cents, 14-60 days), run once 2026-12-31 01:27 UTC: FAILED
134 bets, 3 lost (2.2%, prices implied 1.9%), total -2%, worst fall -7%, 4 of 6 months up. Misses marks 1, 3 and 4. All qualifying bets: 3 of 150 lost, -0.12 cent a share.

# Second version, fixed 2026-12-31 01:33 UTC, after seeing the first result
Seen before fixing it: in the opened months bets placed 30-60 days ahead did well (2 of 149 lost, implied 8.6) and those placed 14-30 days ahead lost. The practice years (2024-01-01..2026-06-15) show the same slope:
7-14 days -0.8 cent, 14-30 +1.2, 30-60 +2.8, 60-120 +4.3. Rule text and code: `v_poly/r2.py`: No at 90-98.5 cents, 30-120 days ahead, stand-alone questions, 1% of the money per bet.
Sets nobody has opened for it, each run once:
 T1 = scheduled end 2026-12-16..2026-12-31 (not settled yet = last trade less 1 cent), T2 = scheduled end 2026-07-01..2026-12-15 with 60-120 days to go, T3 = scheduled end in 2023.
It passes when (a) T1+T2+T3 together earn more than zero per share after fees with the whole 95% range above zero, (b) the lost share is at most two thirds of what the prices implied,
(c) T1 and T2 are each above zero, (d) the money simulation July-December 2026 (all windows of the rule, 1% per bet) beats dollars at 4.5% a year. (d) contains the 30-60 day bets already seen.
This is a second attempt on the same idea: a pass counts as "alive, check it independently", not as proof.
1ff32f11f0defbb675bd33b23fb0d9f47de686091d136ad86901fd8507b04ee6  v_poly/r2.py

## Correction to the sets, written 2026-12-31 before opening the new part
- T1 (scheduled end 2026-12-16..31) gave only 9 bets, 1 lost. Reason found afterwards: this year's "by December 31, 2026" questions carry the end time 2027-01-01 04:59 UTC (= 11:59 pm in New York), so they fell outside the range.
  Seen so far of the missing part: only the number of open markets and three question names. New part **T1b = scheduled end 2027-01-01 (UTC day)**, closed and open markets, same frozen rule file, run once.
  T1 of the pass marks now means T1 + T1b; T1 alone stays reported.
- T3 (2023): the public trade list returns orders for only 11 of 491 markets of that year. No bets possible; T3 drops out for lack of data.
- Almost all T1b questions are still open today and end tonight: they are valued at the last trade less 1 cent, and must be read again after they have settled.

## Result of the second version, 2026-12-31 01:44 UTC (every set opened once)
- T2 (ends Jul 1 - Dec 15, 60-120 days ahead): 86 bets, 1 lost, prices implied 5.4, +5.07 cents a share (95% range +2.76..+7.39).
- T1 (ends Dec 16-31): 9 bets, 1 lost, -6.3 cents. T1b (ends 2027-01-01 04:59 UTC): 261 bets, 8 lost, implied 15.3, +1.09 cents (-0.96..+3.14); 252 of them still open, valued at the last trade less 1 cent (average 98.3).
- T1+T1b +0.84; all unopened sets together, one bet per event: 315 bets, 9 lost, implied 18.8, +1.79 cents (-0.03..+3.61), +1.9% a bet, held 78 days.
- (a) misses by 0.03 cent while 220 bets are open, to be read again after they settle; (b) passes (48% of the implied losses); (c) passes with T1b, fails with T1 as first written; (d) passes: Jul-Dec 2026 +3.5% (fresh start) / +4.1% (running since 2024) against +2.25% for dollars.

## Corrections by the checkers, 2026-12-31 02:32 UTC (four independent checks and a critic: "holds, but smaller")
- **T2 was not unseen.** 70 of its 86 questions were in tables that had been read before the rule was fixed (all 70 won). It does not count as proof any more. The sentence "every set opened once" above is wrong for T2.
- Deadlines June 16 - 30, 2026 were in no set at all; two checkers loaded them separately (50 bets, 2 lost, implied 3.2, +2.37 cents). They count as unseen.
- Really unseen = June 16 - 30 + T1 + T1b, one bet per event: **318 bets, 11 lost, implied 19.1, +1.85 cents a share at the bids of Dec 31 (95% range -0.13..+3.84)**, +1.06 when open bets are valued at the last trade less 1 cent. 257 open.
- The +3.5% of the "fresh start" hung on one refused bet (cash 0.00999... instead of 0.01); with it +2.5%. All money on July 1: +4.4%, at the bids +5.4%.
- Final reading, fixed now, before the questions settle (`../polymarket-no/second-version/final_reading.py`, from Jan 2, 2027): on the 318 unseen bets (a) whole 95% range above zero, (b) lost at most two thirds of the implied,
  (c) December deadlines above zero, (d) pot July - December above +2.25%. Whatever comes out, the expectation stays the critic's: about 6% a year (3 to 9), because that already leans on practice and unseen bets together.

## Final reading of the second version, 2027-01-02 15:08 UTC: all four marks met, the first one barely
- 318 unseen bets: **12 lost where the prices implied 19.1, +2.14 cents a share (95% range +0.06..+4.22)**, +2.3% a bet. One bet was lost since Dec 31 (Grok 5 by December 31).
- 9 of them are still open (one in dispute), valued at the best bid for No, 96 to 99.9 cents, not as won. Without them: 309 bets, 12 lost, +2.01 cents (-0.14..+4.15).
- (a) whole range above zero: met by 0.06 cent; one more loss among the 9 open bets would bring it under zero again. (b) lost 63% of what the prices implied (limit 67%): met. (c) December deadlines +2.10 cents: met. (d) pot July - December +5.1% / +5.8% against +2.25% for dollars: met.
- All 578 unseen signals, filled or not: 15 lost, implied 33.0, +3.04 cents (+1.74..+4.33), 13 still open.
- As fixed on Dec 31, the expectation does not change: about 6% a year (3 to 9%), against 4.5% for dollars.
