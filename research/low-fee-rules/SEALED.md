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
