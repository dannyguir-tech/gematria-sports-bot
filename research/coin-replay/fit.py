# The crash odds: weights of the six signs, checked on the period left out. Coins whose dev side holds under 50%.
# usage: python fit.py <tag>
import sys, numpy as np, pandas as pd
D = pd.read_pickle(f'r2-{sys.argv[1]}.pkl'); D['y'] = (D.crash > 0).astype(float); D['mig'] = D.mig.astype(float)
A = D[(D.v5 >= 5000) & (D.mc >= 10000) & (D.dev < 50)].copy()
G = [('stage', [A.mig > 0, (A.mig == 0) & (A.curvePct >= 60), (A.mig == 0) & (A.curvePct >= 40) & (A.curvePct < 60)]),
 ('age', [A.age < 3, (A.age >= 3) & (A.age < 8), (A.age >= 20) & (A.age < 45), (A.age >= 45) & (A.age < 90), A.age >= 90]),
 ('top10', [A.top10 < 15, (A.top10 >= 15) & (A.top10 < 18)]),
 ('first70', [A.ret70 >= 70, (A.ret70 >= 50) & (A.ret70 < 70), (A.ret70 >= 30) & (A.ret70 < 50)]),
 ('buyers', [A.buyers >= 100]), ('volmc', [A.volMc >= 6])]
S = np.column_stack([np.asarray(m, float) for _, ms in G for m in ms]); y = A.y.to_numpy(); W = (1 / A.groupby(['per','c']).c.transform('size')).to_numpy(); per = A.per.to_numpy()
def fit(M, y, w, l2=1.0):
    Z = np.column_stack([np.ones(len(M)), M]); b = np.zeros(Z.shape[1]); R = np.eye(Z.shape[1])*l2; R[0,0] = 0
    for _ in range(50):
        p = 1/(1+np.exp(-Z@b)); H = (Z*(w*p*(1-p))[:,None]).T@Z + R; d = np.linalg.solve(H, Z.T@(w*(y-p)) - R@b); b += d
        if np.abs(d).max() < 1e-7: break
    return b
b = fit(S, y, W); mu = (S*W[:,None]).sum(0)/W.sum(); i = 1; print(len(A), 'moments,', A.groupby(['per','c']).ngroups, 'coins; base', round(b[0], 2))
for g, ms in G: print(f'  {g:8s}', [round(float(v), 2) for v in b[i:i+len(ms)]], 'average', round(float((b[i:i+len(ms)]*mu[i-1:i-1+len(ms)]).sum()), 2)); i += len(ms)
def auc(p, y, w): o = np.argsort(p, kind='stable'); y, w = y[o], w[o]; cn = np.cumsum(w*(1-y)); return (w*y*cn).sum()/((w*y).sum()*(w*(1-y)).sum())
out = np.zeros(len(A))
for t in ('sep','oct','oct15'):
    tr, te = per != t, per == t; bb = fit(S[tr], y[tr], W[tr]); out[te] = 1/(1+np.exp(-(bb[0] + S[te]@bb[1:])))
print('AUC on unseen periods', ' '.join(f'{auc(out[per==t], y[per==t], W[per==t]):.3f}' for t in ('sep','oct','oct15')))
A['p'] = out; full = 1/(1+np.exp(-(b[0] + S@b[1:]))); A['f'] = full
for lab, X in (('at the call', A[A.s == 0]), ('first 5 min', A[(A.s > 0) & (A.s <= 300)]), ('later', A[A.s > 300]), ('age 45-90', A[(A.age >= 45) & (A.age < 90)]), ('age 90-240', A[(A.age >= 90) & (A.age < 240)]), ('age 240+', A[A.age >= 240])):
    w = 1 / X.groupby(['per','c']).c.transform('size'); T = X.assign(w=w, q=pd.cut(X.p, [0,.1,.2,.3,.45,.6,.75,.9,1.01]))
    print(f'{lab}: said → real ', '  '.join(f"{np.average(g.p, weights=g.w):.0%}→{np.average(g.y, weights=g.w):.0%} ({g.groupby(['per','c']).ngroups})" for _, g in T.groupby('q', observed=True)))
for lab, X in (('at the call', A[A.s == 0]), ('first 5 min', A[(A.s > 0) & (A.s <= 300)]), ('later', A[A.s > 300])):
    for nm, m in (('75%+', X.p >= .75), ('under 75%', X.p < .75), ('under 30%', X.p < .3)):
        g = X[m].assign(win=(X.race == 1)*1., x10=(X.mx >= 10)*1.).groupby(['per','c'])[['y','win','x10','runner']].mean(); fast = X[m & (X.crash > 0)].crash
        print(f'  {lab} {nm}: {len(g)} coins, crash {g.y.mean():.0%}, doubled first {g.win.mean():.0%}, 10x {g.x10.mean():.1%}, runner {g.runner.mean():+.0%}, median time to the crash {fast.median()/60:.0f} min')
