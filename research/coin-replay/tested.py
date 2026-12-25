# The numbers printed under each verdict (VTCore.TESTED in the script), and how "mostly strangers are buying" did per period.
# usage: python tested.py <tag>
import sys, numpy as np, pandas as pd
D = pd.read_pickle(f'r2-{sys.argv[1]}.pkl'); D['cr'] = (D.crash > 0)*1.; D['win'] = (D.race == 1)*1.; D['x10'] = (D.mx >= 10)*1.; D['half'] = (D.runner <= -.5)*1.
P = list(dict.fromkeys(D.per))
def line(n, X):
    q = X.crash[X.crash > 0]/60
    print(f"{n:10s} n {len(X):5d} crash {100*X.cr.mean():5.1f} fast {q.median():4.1f} dbl {100*X.win.mean():4.1f} x10 {100*X.x10.mean():.2f} half {100*X.half.mean():4.1f} ev {100*X.runner.mean():6.1f} ±{196*X.runner.std()/len(X)**.5:.1f}  steady {100*X.steady.mean():6.1f} | per period: crash",
          ' '.join(f'{100*X.cr[X.per == p].mean():.0f}' for p in P), '| half', ' '.join(f'{100*X.half[X.per == p].mean():.0f}' for p in P), '| ev', ' '.join(f'{100*X.runner[X.per == p].mean():+.0f}' for p in P))
print('periods', {p: int(D[(D.per == p) & (D.s == 0)].c.nunique()) for p in P})
C = D[D.s == 0]
for k in ('team', 'crash', 'strangers', 'clear', 'low'): line(k, C[C.kind == k])
line('quiet1st', D[D.kind == 'quiet'].sort_values(['c', 's']).groupby('c').head(1)); line('not team', C[C.kind != 'team']); line('all', C)
print('went 10x or more after the call:', C[C.x10 > 0].kind.value_counts().to_dict())
print('crash odds at the call:')
for a, b in ((0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 90), (90, 101)):
    X = C[(C.odds >= a) & (C.odds < b) & (C.kind != 'team')]
    if len(X): print(f'  said {a}-{b}: {len(X)} coins, mean {X.odds.mean():.0f}%, crashed {100*X.cr.mean():.0f}% |', ' '.join(f'{100*X.cr[X.per == p].mean():.0f}' for p in P))
if 'strangers' in C and C.strangers.notna().any():
    print('who is buying, at the call, by what the verdict would be without it (lost half or more: strangers / others, per period)')
    B = C[C.strangers.notna() & (C.kind != 'team') & (C.kind != 'quiet')].copy(); B['str'] = B.strangers.astype(bool)
    z = np.log(B.odds.clip(1, 99)/(100 - B.odds.clip(1, 99))) - .9*B.str; B['was'] = np.where(100/(1 + np.exp(-z)) >= 75, 'yellow, crash odds 75%+', 'blue')
    for k, X in B.groupby('was'):
        a, b = X[X.str], X[~X.str]; print(f"  {k}: strangers {len(a)} lost half+ {100*a.half.mean():.1f}% crash {100*a.cr.mean():.0f}% dbl {100*a.win.mean():.0f}% ev {100*a.runner.mean():+.1f}% | others {len(b)} lost half+ {100*b.half.mean():.1f}% crash {100*b.cr.mean():.0f}% dbl {100*b.win.mean():.0f}% ev {100*b.runner.mean():+.1f}% |",
              ' '.join(f"{100*a.half[a.per == p].mean():.0f}/{100*b.half[b.per == p].mean():.0f} ({(a.per == p).sum()})" for p in P))
