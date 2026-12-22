# Results of monitor.mjs: the Scan tab's STRONG alert.
import json, glob, numpy as np, pandas as pd
rows = []
for d, per in (('bin_sep', 'sep'), ('bin_oct', 'oct'), ('bin', 'oct15')):
    for f in glob.glob(d + '/mon-*.jsonl'):
        for l in open(f):
            z = json.loads(l)
            for k in ('strong', 'pass'):
                if k in z: rows.append(dict(z[k], who=k, per=per, c=z['c'], also='strong' in z))
D = pd.DataFrame(rows)
def line(n, X):
    if len(X) < 20: print(f'{n:34s}{len(X):6d}'); return
    f = lambda c: f"{100*X[c].mean():+6.1f}% ±{200*X[c].std()/len(X)**.5:3.1f}"; by = ' '.join(f'{100*X[X.per == p].runner.mean():+.0f}%' for p in ('sep', 'oct', 'oct15'))
    print(f"{n:34s}{len(X):6d}  runner {f('runner')} [{by}] steady {f('steady')} | won {100*(X.runner > 0).mean():.0f}% crash {100*(X.crash > 0).mean():.0f}% lost 50%+ {100*(X.runner <= -.5).mean():.0f}% dbl first {100*(X.race == 1).mean():.0f}% 10x {100*(X.mx >= 10).mean():.1f}%")
T = D[D.who == 'strong']; line('STRONG, first alert', T); line('on the list, never STRONG', D[(D.who == 'pass') & ~D.also])
print('by age'); [line(f'  {a}-{b} s', T[(T.s >= a) & (T.s < b)]) for a, b in ((0, 60), (60, 120), (120, 300), (300, 900), (900, 3600), (3600, 14401))]
print('by market cap'); [line(f'  ${a/1e3:g}K-{b/1e3:g}K', T[(T.mc >= a) & (T.mc < b)]) for a, b in ((5e3, 1e4), (1e4, 2e4), (2e4, 5e4), (5e4, 1.5e5), (1.5e5, 4e6))]
print('by score'); [line(f'  score {a}', T[T.score == a]) for a in range(4, 11)]
print('by holders'); [line(f'  {a}-{b}', T[(T.hold >= a) & (T.hold < b)]) for a, b in ((0, 30), (30, 100), (100, 300), (300, 1e5))]
