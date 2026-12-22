# The numbers printed under each verdict (VTCore.TESTED in the script).
# usage: python tested.py <tag>
import sys, numpy as np, pandas as pd
D = pd.read_pickle(f'r2-{sys.argv[1]}.pkl'); D['cr'] = (D.crash > 0)*1.; D['win'] = (D.race == 1)*1.; D['x10'] = (D.mx >= 10)*1.
def line(n, X):
    q = X.crash[X.crash > 0]/60
    print(f"{n:8s} n {len(X)} coins {X.c.nunique()} crash {100*X.cr.mean():.1f} fast {q.median():.1f} dbl {100*X.win.mean():.1f} x10 {100*X.x10.mean():.2f} ev {100*X.runner.mean():.1f} ±{200*X.runner.std()/len(X)**.5:.1f}  steady {100*X.steady.mean():.1f}  2x {100*(X.mx>=2).mean():.0f}%")
C = D[D.s == 0]
line('team', C[C.kind == 'team']); line('crash', C[C.kind == 'crash']); line('clear', C[C.kind == 'clear']); line('low', C[C.kind == 'low']); line('quiet@call', C[C.kind == 'quiet'])
Q = D[D.kind == 'quiet'].sort_values(['c', 's']).groupby('c').head(1); line('quiet1st', Q)
P = D[D.kind.isin(['low'])].sort_values(['c','s']).groupby('c').head(1); line('low1st', P)
A = C[C.kind != 'team']; line('not team', A); line('all', C)
print('odds buckets at the call:');
for a, b in ((0,15),(15,30),(30,45),(45,60),(60,75),(75,90),(90,101)):
    X = C[(C.odds >= a) & (C.odds < b) & (C.kind != 'team')];
    if len(X): print(f'  said {a}-{b}: {len(X)} coins, mean {X.odds.mean():.0f}%, crashed {100*X.cr.mean():.0f}%')
