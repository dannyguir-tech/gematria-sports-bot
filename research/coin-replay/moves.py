# What followed by the move since the call (does a coin that already ran stop running?), by the dev side's share at the call,
# and what a high market cap per holder says.
# usage: python moves.py <tag>
import sys, numpy as np, pandas as pd
D = pd.read_pickle(f'r2-{sys.argv[1]}.pkl'); D['cr'] = (D.crash > 0)*1.; D['win'] = (D.race == 1)*1.; D['x2'] = (D.mx >= 2)*1.
def se(X):                                              # two standard errors, all moments of one coin counted together
    g = X.groupby(['per', 'c']).runner.agg(['sum', 'count']); r = g['sum'] - X.runner.mean()*g['count']; return 200*np.sqrt((r**2).sum())/len(X)
def row(n, X): print(f"  {n:16s} moments {len(X):6d} coins {X.groupby(['per','c']).ngroups:5d}  crash {100*X.cr.mean():3.0f}%  2x again {100*X.x2.mean():3.0f}%  doubled first {100*X.win.mean():3.0f}%  runner {100*X.runner.mean():6.1f} ±{se(X):4.1f}")
print('first 5 min after the call, by the move since the call (not one team, not quiet)')
F = D[(D.s > 0) & (D.s <= 300) & ~D.kind.isin(['team', 'quiet'])]
for a, b in ((-101, -50), (-50, -25), (-25, 0), (0, 40), (40, 100), (100, 200), (200, 400), (400, 900), (900, 1e9)):
    X = F[(F.move >= a) & (F.move < b)]
    if len(X) >= 30: row(f'{a:.0f}% to {b:.0f}%', X)
C = D[D.s == 0]
print('at the call, by the dev side\'s share')
for a, b in ((0, 1), (1, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 50), (10, 50), (50, 75), (75, 101)):
    X = C[(C.dev >= a) & (C.dev < b)]
    if len(X): row(f'{a}% to {b}%', X)
H = C[(C.mc >= 1e5) & (C.age <= 240) & (C.mc/C.holders >= 1500)]; T = C[C.dev >= 50]
print('at the call, $1,500+ of market cap per holder at $100K+'); row('all', H); print(f"  one team held {100*(H.dev >= 50).mean():.0f}% of them; that is {100*(H.dev >= 50).sum()/len(T):.0f}% of all coins with half or more in the dev side")
U = C[(C.k2 == 'team')]; print('at the call, dev side unknown: called one team'); row('all', U)
# The team held half or more within the last 10 min and has sold (what it holds + what it sold and did not buy back = half or more).
S = D[(D.sold >= 0.1) & (D.dev + D.sold >= 50)]
for nm, Y in (('all moments up to 2 h', S), ('at the call', S[S.s == 0])):
    print('a team with half or more has sold in the last 10 min; it still holds —', nm)
    for a, b in ((0, 5), (5, 20), (20, 50), (50, 101)):
        X = Y[(Y.dev >= a) & (Y.dev < b)]
        if len(X): row(f'{a}% to {b}%', X)
