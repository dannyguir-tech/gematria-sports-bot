# What followed each verdict: at the call, in the first 5 min, up to 2 h, and with the dev side unknown.
# usage: python verdicts.py <tag>
import sys, numpy as np, pandas as pd
tag = sys.argv[1]
D = pd.read_pickle(f'r2-{tag}.pkl'); print(D.shape, sorted(D.s.unique())[:20])
D['cr'] = (D.crash > 0)*1.; D['win'] = (D.race == 1)*1.; D['x10'] = (D.mx >= 10)*1.
def show(n, X):
    if len(X) < 12: print(f'  {n:34s} {len(X):5d}'); return
    q = X.crash[X.crash > 0]
    print(f"  {n:34s} {len(X):5d} ({len(X)/T:4.0%})  crash {X.cr.mean():4.0%} (half in {q.median()/60:5.1f} min, 1 min {(q<=60).mean():.0%})  dbl {X.win.mean():4.0%}  10x {X.x10.mean():5.1%}  runner {X.runner.mean():+4.0%} ±{2*X.runner.std()/len(X)**.5:.0%} [{' '.join(f'{X.runner[X.per==p].mean():+.0%}' for p in ('sep','oct','oct15'))}]  steady {X.steady.mean():+4.0%}")
for nm, X in (('AT THE CALL', D[D.s == 0]), ('FIRST 5 MIN (all moments)', D[(D.s > 0) & (D.s <= 300)]), ('5 MIN TO 2 H (all moments)', D[D.s > 300])):
    T = len(X); print(nm, T)
    X = X.assign(k=X['mode'] + '/' + X.kind.fillna('-'))
    for k, g in sorted(X.groupby('k'), key=lambda z: -len(z[1])): show(k, g)
X = D[D.s == 0]; T = len(X)
print('AT THE CALL, dev side unknown');
for k, g in sorted(X.assign(k=X.m2 + '/' + X.k2.fillna('-')).groupby('k'), key=lambda z: -len(z[1])): show(k, g)
print('coins that went 10x+ after the call:')
W = X[X.mx >= 10]; print(len(W), (W['mode'] + '/' + W.kind.fillna('-')).value_counts().to_dict())
for a in (2, 5, 20, 50):
    W = X[X.mx >= a]; print(f'{a}x+', len(W), (W['mode'] + '/' + W.kind.fillna('-')).value_counts().to_dict())
