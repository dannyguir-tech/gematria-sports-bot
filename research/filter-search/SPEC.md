# Filters, second try: is there a combination that prints on days nobody has tested?

Written on Dec 30, 2026, 22:15 UTC, before any result of the November days was looked at (only row counts, hours covered and
how many accounts could be matched to wallets).

User: "find the best filters too idk if what we have is good", "there has to be a combination of filters that print".

## Data
- Practice: every trade of normal pump.fun coins (30 SOL start, no Mayhem), launched Aug 13 - Oct 7, 2026, first hour of each coin (Slinky21, CC BY 4.0).
- Sealed: normal coins launched Nov 1 - 8, 2026 (Nov 5, 6 and 8 are incomplete days), first hour of each coin, rebuilt from the raw token moves on the
  chain (BigData3 archive). Check on Aug 12 against real trades: same moments, 60 s and 5 min results agree with a correlation of 0.98-0.99,
  the rebuilt ones are 0.4 - 0.7 points per trade too rosy. So **0.7 points per trade are taken off every November result.**

## Trade
0.5 SOL, bought 3 s after the signal (bot) and 10 s (slow bot / hand). Fee 1.25% each way, own price push both ways, 0.5% slippage each way, 0.001 SOL
per transaction. When a coin leaves the curve it is sold 3 s later at 95% of the pool's opening price (measured on Aug 12: 97.6% on average, 94.6% for fast coins).
If the curve is (nearly) sold out no purchase happens. A coin is bought at most once.
Ways to sell: after 15 s, 30 s, 1, 2, 5, 10, 30 min; Runner, Steady, +25/-15, +15/-10, double, 5 min with a 20% stop, +50% or 10 min.

## Signs
About 90, all known at that moment, computed by one program for both data sets: price and flow, buyers, holders, dev, launch block, first 20 buyers, equal and
same-second buys, share of round-amount (human) buys, who is buying and holding (each wallet's results on the 1 or 3 days before).

## Recipes (all choices on practice days only; the exact text is added below before November is opened)
1. The model (all signs), learned on practice, limit fixed beforehand.
2. A filter list with at most 6 conditions, as a person could type into a scanner.
3. The model learned again with the first November days added, tested on the later ones.
4. The filters we have now (script 5.4.0 verdicts, bot rules, scan alert) on the same November days.

## What counts as "it prints"
Average per trade after costs above 0 with the whole 95% range (days resampled, and coins resampled) above 0 at 3 s, still above 0 at 10 s, at least 100 trades,
at least 70% green days, not carried by one day or by the best 1% of trades. Everything opened is reported, also what fails.

## Added 2026-12-30, before opening anything (repair and exact recipes)
- Repair: the sign "bought in the first 10 s" (snpL) saw up to 10 s ahead for younger coins. Now it counts only what has happened, and only moments 10 s (24 slots) or older are used. Tables of wallets know a copier's result (3 s behind, 5 min hold) as a new sign; makers' history only from makers who sold. GF = 0.98 (measured on Oct 15 after the rule change), 0.7 points off every rebuilt-day result.
- Two groups of unseen days: OLD = 28 days (2025-11-19..12-05, 2026-03-27..31, 2026-05-11..16), rebuilt the same way, no wallet history; NOV = 2026-11-01..08 (final test, opened last and once).
- Recipe 2a (filters a person can see), chosen on Aug 13 - Oct 7: files rules2/r_vis_3_-1_{3,6,15}.npz (240 lists each, best first). Read on OLD and on NOV: list #1 of each, and all trades of the best 100 lists together (= "a typical good filter combination").
- Recipe 2a-all (with wallet history, bots only): r_all_3_-1_6.npz, NOV only.
- Recipe 2b: the same search on practice + OLD together (leave one period out for control), NOV only.
- Recipe 1 (model): average of the versions mood, h600, mix6, learned on Aug 13 - Oct 7, 20 and 50 coins a day, 5 and 10 min hold, NOV only. Recipe 3: the same model learned again with Nov 1-3 added, test Nov 4-8.
- Recipe 4: today's script (5.4.0) verdicts, paper-bot rules and Scan alert through the script's own code, on OLD and NOV.

## Added 2026-12-30, 23:25 UTC (2a has been read on OLD, November is still closed)
- Recipe 2b is frozen: rules3/r_vis_3_-1_{6,15}.npz (240 lists, practice + OLD together). Its control (leave one of 12 periods out) gave about zero. NOV only.
- Recipe 2c, a fast bot that may also buy in a coin's first 10 s: rules4/r_vis_3_-1_{6,15}.npz, chosen on Aug 13 - Oct 7 only, all moments. Control on the left-out practice weeks: best list +6.7%, best 100 +4.7% (3 s and 10 s alike), newest week clearly negative. Read on OLD and NOV.
- Recipe 4 runs through copies of research/coin-replay (flt/now) that stop at the end of a coin's first hour, because the rebuilt days hold only that. Read: verdict colour at the call, paper-bot rules, Scan alert (first "strong"), each with 5 and 10 min hold, 3 s and 10 s behind, against every coin that passes the same size filter.
- Recipe 1 and 3, limits (fixed 23:35 UTC, November closed): score = average of the ranks... no ranks: each version's score is divided by its standard deviation on that day before (Nov 1: the walk-forward scores of Oct 1-7), then averaged. A moment is bought when its score is at least the 20th / 50th best coin score of the day before (Nov 1: of Oct 1-7, walk-forward model F4). Only moments 10 s or older, each coin once. Main reading: 20 a day, 5 min hold (recipe 1). Side: 50 a day, 10 min.
- Only the main readings decide: 2a #1 with 6 a day (10 min), 2b #1 with 6 a day, 2c #1 with 6 a day, model 20 a day. Everything else is context.

## Added 2026-12-30, 23:38 UTC (November still closed; only counts of picks were looked at in a dry run)
- Fault found in the rebuilt November days: 7-12% of the busy coins had an impossible price path. Causes: (1) since Oct 8 the move into the pool is 194-206.9M tokens instead of exactly 206.9M, (2) failed transactions of bots are kept in the archive and were counted as buys.
- Repair (hist/btrfix.cpp): the smaller move into the pool is recognised; for coins with an impossible path, runs of nearly equal buys by accounts that never sell are marked as failed (six ways, the one with the best fit wins). Check on Aug 12 against the true prices, touched coins only: entry price off by more than 1% falls from 77% to 30%, correlation of the 5-minute change rises from 0.21 to 0.84.
- A coin counts as gone from the curve at the first of: first pool trade, marked move, or 279.95M tokens left with no sale afterwards. (A first version without "no sale afterwards" threw out real winners; corrected before opening.)
- After the repair 829 of 36,074 coins (2.3%) still have an impossible path somewhere. Both readings are reported: "all" (can be too rosy: fake profits) and "without them" (can be too gloomy: big winners show such errors more often). The truth lies between. If the two readings disagree about the sign, the answer is "not proven".
- November is a WEAK test for the short lists: only 10-64 trades. Under 100 trades nothing can count as "prints", whatever the average.
- OLD days read again with the repair: 2a 15/day #1 between -3.5% and +0.9%, 6/day #1 between -10.9% and -6.7%, 2c 6/day #1 about -13%, 15/day #1 between -5.7% and -3.9%.
- Recipe 3 (model with Nov 1-3 added) is trained after the opening by the frozen script flt/final_model4.py without any change, and read once.
