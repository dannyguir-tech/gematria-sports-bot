# Coin replay

The test behind the 5.3 and 5.4 verdict rules and the check of the paper bot's rules. Real pump.fun trades go through the
userscript's own code (`VTCore`), moment by moment, and every verdict is compared with what the coin did next. Results,
definitions and limits: `docs/voltrak-roadmap.md` §19 and §20.

Run this again before changing a rule: a check may move the verdict only if it matters in every period here.

These are research scripts, not part of the userscript or the bot. The data is not in this repo (about 20 GB).

## Data

| Folder | Period (UTC, 2026) | Source on Hugging Face |
|---|---|---|
| `bin_sep` | Sep 15, 15:16 – Sep 17, 03:16 | `Slinky21/Pumpfun_v2_dataset` (CC-BY 4.0), files `20260916T031625`, `20260916T151655`, `20260917T031705` |
| `bin_oct` | Oct 3, 15:27 – Oct 5, 03:26 | same dataset, the files of those 36 hours |
| `bin` | Oct 15, all day | `pumpdatafun/pump-fun-trades-sample` |
| `bin_n1` | Aug 29, 06:00 – Aug 30, 18:00 | first dataset, through `../copy-test/` |
| `bin_n2` | Sep 22, 15:00 – Sep 24, 03:00 | same |
| `bin_n3` | Sep 28, 15:00 – Sep 30, 03:00 | same |

Data provided by [Slink21]. Pumpfun Solana Dataset (2026).

"Do not chase" was also checked on `Smurfetc/solana-memecoin-calls` (CC0), 16,465 public calls with their later peak.

## Steps

Needs Node 22+, Python 3 with `duckdb`, `numpy`, `pandas`, and about 12 GB of memory. Work in a data folder outside the repo.

```
python build.py sep <file times>  &&  python export.py sep <file times>      # same for oct
python build_sample.py            &&  python export_sample.py                 # Oct 15
python clean.py                                                               # repairs price spikes in sep and oct
python ../copy-test/export_tr.py <work> n1 <start> <end> <sol usd>            # n1, n2, n3, from the trades of the copy test
run.sh ../voltrak-steroids.user.js mytag                                      # who is buying (crowd.mjs), then the verdicts; about 8 minutes
python table.py mytag; python tested.py mytag; python verdicts.py mytag       # results per verdict; tested.py prints VTCore.TESTED
python moves.py mytag                                                         # by the move since the call and by the dev side's share
python fit.py mytag                                                           # the weights of the crash odds
run.sh ../voltrak-steroids.user.js bot;  python botstat.py                    # the paper bot's rules, under a minute
run.sh ../voltrak-steroids.user.js mon;  python monstat.py                    # the Scan tab's alert, under a minute
```

**`bot` and `mon` need every coin.** The six folders above hold only coins with 150+ trades. For the verdicts that is harmless:
with every coin of 30+ trades, n1–n3 give the same 4,265 calls plus one. The Scan alert fires in a coin's first minute, so
there it made the result look far too good (−6.5% instead of −12%). `../copy-test/export_all.py` writes folders with every coin
of 30+ trades.

`lib.mjs` holds the fees, delays and exit plans; `features.mjs` decides which moment counts as a call.

**The dev** is the creator named at launch. About one coin in ten names a program account there, which never trades; the two
export scripts then take the wallet that paid for the launch (`oncurve.py`), as the userscript does. "Sold" is what the dev
sold in the last 10 minutes and did not buy back (`VTCore.soldFromPeak`; older scripts without it get the plain sum of sales).
