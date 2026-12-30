# Goal
A retail trader (small account, $500 - $10,000, no special speed, no insider access) wants a method that really makes money after ALL costs, month after month.
We look for it in markets with small fees. Finding nothing is an allowed and useful result; a false "yes" is the worst result, because real money would follow it.

# Data (local, already clean; do not download market data for lanes 1-4)
S=/work . Python: `$S/venv/bin/python -I` (numpy, pandas, scipy, numba, lightgbm, scikit-learn, statsmodels, duckdb, pyarrow). Tools: `$S/mm/lib.py` (read its comments first; `sys.path.insert(0,S+'/mm'); import lib`).
- `$S/mm/data/perp` : Binance USDT perpetual futures, hourly, 2020-01-01 to 2025-12-31, 646 coins, dead and delisted ones included (o,h,l,c, qv = USDT volume, tb = taker-buy base volume, fr = funding rate paid at the start of that hour; info.json has first/last hour per coin, `ended`=true when the coin stopped trading).
  A coin that ended: assume you get the last close minus 1% (you may not assume you knew the end in advance).
- `$S/mm/data/spot` : Binance spot USDT pairs, hourly, same shape, no fr.
- 2026 is SEALED: it is kept apart and is opened once, by the lead, after all rules are frozen. Never look for it, download it, or use what you remember about 2026 prices.

# Rules of the test
- No look-ahead: a decision that uses hour t (close, high, volume ...) trades at the OPEN of hour t+1 or later. Universe choice (liquidity, listing age) only from the past. Never drop a coin because it died later.
- Costs on every trade: `lib.cost(P.liq(...))` one way (fee 0.05% + slippage by liquidity; spot fee 0.10%). Funding is always paid/received. Resting (maker) orders: fee 0.02%, filled only when the price trades through the limit by at least 0.05%; stop orders fill at the worse of stop and next open, plus slippage.
- Shorts: no more than 2x gross exposure of the money set aside, and check hourly highs for liquidation (a coin that triples in hours must hurt you in the test as it would in life). Returns are measured on the money set aside, collateral included.
- Only trade coins with median daily volume of at least $5M (state it if you use another floor), so that orders of $100 - $5,000 are realistic.
- Judge by: money in most years AND most months, not one lucky year or coin; results without the best 5 coins / best 10 days; neighbouring parameter values; costs doubled; one extra hour of delay; last two years (2024, 2025) separately, because old edges fade. Count honestly how many variants you tried.
- Compare with the free alternative: 4-5% a year on dollars with no work, and with just holding BTC.

# Machine
4 cores, 15 GB shared by six workers: one thread each (`export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1`), at most 2.5 GB of memory, start programs with `nice -n 10`, keep each command under about 60 seconds (use coarse grids first, daily or 4-hour steps where possible). Work only inside your own folder `$S/mm/<lane>/`. Do not touch other folders, do not stop programs you did not start, no git, no installs.

# What to hand back
At most 2 frozen rules (0 is fine). For each rule a script `$S/mm/<lane>/final_1.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD>` that works on any panel of the same shape (also a longer one: read sizes and dates from the panel, warm up on the data before <from>, count only days in the range), writes `date,ret` (net daily return on the money set aside) to `$S/mm/<lane>/final_1_<from>_<to>.csv` and prints `lib.report`. Test it on 2024-01-01..2025-12-31 yourself.
The rule text must be complete enough that another person can rebuild it with own code without seeing yours: universe, signal, timing, size, exits, costs.
Report plainly, including what did not work. No sales talk.
