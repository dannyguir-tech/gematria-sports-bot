# Copy test: rules fixed on 2026-12-25 before any result was seen

Question (user): "find a system to find daily winners to copy, and then consistent winners to copy, without getting dumped on".

Data: Slinky21/Pumpfun_v2_dataset, every trade of SOL-quoted pump.fun coins launched since Aug 8 2026, on the curve and in the coin's own
PumpSwap pool. AMM trades below 0.005 SOL are dropped. Time = slot, turned into seconds with the block times of the same file.

Development stretch A: entries Aug 10 - Sep 4. Final check stretch B: entries Sep 8 - Oct 7. B is looked at once per chosen system.

Signal: a wallet's first buy of a coin of at least 0.1 SOL (no earlier sale of that coin). One signal per wallet and coin. Never the coin's creator or launch payer.
Copier: buys 0.5 SOL worth d seconds after the wallet (d = 1, 3, 10, 30), sells everything d seconds after the wallet has sold half of what it bought,
at the latest 24 h after the entry (M). Variant MS: also sells d seconds after the price is 30% below the copier's entry price.
Costs: pump.fun fee 1.25% per side on the curve, PumpSwap tiers by market cap, own price impact, 0.5% slippage and 0.001 SOL per transaction.
No copy-bot fee (GMGN and others take about 1% per side on top): results are therefore the best case.
Main reading: d = 3 s, MS.

"Dumped on" = the copier loses 50% or more on the trade.

Selection happens at 00:00 UTC of day D with data before that moment only. Positions still open at that moment count at their value at that moment.
Minimum activity: 1 day look-back: 5 signals; 7 days: 20 signals on 5+ days; 14 days: 40 signals on 9+ days. At most 100 signals per active day.
Systems tried on A (N = 10, 30, 100 wallets):
  D1 yesterday's own profit in SOL            D2 the same, own win rate at least 60%      D3 yesterday's copier result
  C1 7 days own profit, green on 6+ of 7      C2 7 days copier result, green on 5+ of 7
  C3 14 days own profit, green on 11+ of 14   C4 14 days copier result, green on 9+ of 14
  each also with "no dumpers": in the look-back the copier was dumped on in at most 10% of trades and the wallet's median hold is 60 s or more.
Baselines: the same number of random wallets with the same minimum activity; all wallets with that activity.
Each coin is bought once per day (first signal of any chosen wallet).

A system "works" only if, in B: average per trade after costs above 0 with the 95% range (bootstrap over days) above 0, at least 60% green days, at least 100 trades.
Everything that was tried is reported, not only the best.

Change 1 (before stretch B was looked at): coins in pump.fun's "Mayhem mode" are left out. On stretch A nearly all of the profit of the copier-ranked
systems came from one wallet in such coins. There pump.fun's own agent moves the price with almost no money: a price step is 19 times the money paid (median),
so a copier could not have sold at those prices. For normal coins the price step equals the money paid in 97-99% of trades.

Extra versions, written down before they were run (stretch A only; whatever looks best there gets one look at B):
  X1 "copy the buy, sell by my own rules": Runner, Steady (the agreed rules), Quick (-15% / +25% / 15 min), Let-run (-50% stop, half at +100%, 50% trail, 24 h); buy 3, 10 or 30 s after the wallet, standing sell orders fill 3 s after the trigger
  X2 "out on the first sale": sell 3 or 10 s after the wallet's FIRST sale (not after half), or at -30%
  X3 "do not chase": no buy if the price has moved more than 5 / 10 / 20% since the wallet's own buy (a price limit on the order)
  X4 "several winners in the same coin": buy when the 2nd / 3rd / 5th wallet of the best 100 / 300 has bought the coin within 10 minutes
  X5 a model that scores every buy (wallet's past + coin state), limits for about 15 / 50 / 200 buys a day

FROZEN before stretch B was opened (2026-12-25). Stretch A gave: no fixed system of the first list above zero with its whole range; of 5,000 versions (X1-X4) 18 had a range above zero, 17 of them "C7";
the model (X5) about break-even. What gets its one look at B:
  1. every fixed system of the first list (D1-D3, C1-C4; 10/30/100 wallets; with and without "no dumpers"), main reading 3 s MS. 1-day look-back Sep 9 - Oct 6, 7-day Sep 15 - Oct 6, 14-day Sep 22 - Oct 6
  2. the best of A: C7 = 14-day careful copier average (each trade capped at +300%, sum / (n + 20)), the 10 best wallets, 10 s, sell 10 s after the wallet sold half or at -30%, price limit +20% (A: +25.6% per trade, range +10 to +41, 199 trades);
     beside it: the same without limit, and the 30 best wallets
  3. the model with Runner exits, limit for about 50 a day (main) and 200 a day, retrained on earlier days only: test Sep 15-21 (train Aug 17-31, limit from Sep 1-2), Sep 22-28 (train Aug 24 - Sep 2 + Sep 15-19, limit from Sep 20-21), Sep 29 - Oct 6 (train Aug 27 - Sep 2 + Sep 15-26, limit from Sep 27-28)
  4. for information: the whole grid of versions on B, and how the best 50 versions of A do there
"Works" = the rule at the top of this file (average above 0 with the whole range, 60% green days, 100 trades).

After the look at B (results in README.md). Two follow-ups, named as follow-ups because B is no longer unseen for C7:
  5. C7 with coins above 50,000 SOL market cap left out (a scam type: about 70 buyers, only goes up, then zero), other settings, and two extra weeks (Sep 8-21; look-back = last 14 days with data, across the outage)
  6. C8 = the same idea with a learned wallet score: predict tomorrow's copier average (capped at +300%) of a wallet from its last 3 / 7 / 14 days. Settings chosen on Aug 17 - Sep 2 only, then one look at Sep 8 - Oct 6, trained on earlier days only.

## Rule K, "who is buying" (written 2026-12-25, before looking at the three new windows)

Found on the five days of the 5.3 test (Sep 15-17, Oct 3-5, Oct 15): when few of the recent buyers are wallets seen in other coins, the coin much more often dumps on a buyer.

- List: wallets that bought (0.1 SOL+) in at least 2 of the coins "opened" in the previous 10 days: 15 random listed coins a day, buyers from 10 minutes before to 5 minutes after the coin reached the list. No outcome is used. At most 6,000 wallets.
- Share: known wallets / distinct wallets whose first buy of 0.1 SOL+ was in the last 15 minutes; at least 10 such buyers, else no reading.
- Usual share: the median share of the last 100 calls (at least 20; until then the window's first 20 calls are left out).
- STRANGERS = share below 0.6 x usual.
- Claim to test: among calls the 5.3.1 rules show as blue, STRANGERS calls lose half or more (Runner exits) at least twice as often as the others, in every new window, and the average result is lower.
- New windows (36 hours each, never used for any rule of the script): Aug 29 06:00 - Aug 30 18:00, Sep 22 15:00 - Sep 24 03:00, Sep 28 15:00 - Sep 30 03:00 UTC (no data gaps), calls made by the same stand-in rule, verdicts by the script's own code (5.3.1).
- Second reading with a list that is 4-7 weeks old (Aug 10-19) and the same relative limit.
