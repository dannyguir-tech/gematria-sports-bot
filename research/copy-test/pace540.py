# The final 5.4 rule for people who open 25 to 1,000 pages a day: strangers count where the other signs say 30-74%. usage: pace540.py <scratch>
import sys, numpy as np, pandas as pd
X=pd.read_pickle(sys.argv[1]+'/copy/crowdslow.pkl'); W=('sep','oct','oct15','n1','n2','n3'); B=X[X.kind.isin(['clear','low','cost'])&(X.page>=20)].copy(); q=B.share/B.u30.where(B.u30>0); B=B[q.notna()].copy(); B['str']=(q[q.notna()]<.6)&(B.odds>=30)
n={'sep':1299,'oct':2207,'oct15':782,'n1':1247,'n2':1398,'n3':1620}
for st in (1,3,8,16,24,40):
    g=B[B.step==st]; a,b=g[g.str],g[~g.str]; pd_=np.mean([n[p]/((24 if p=='oct15' else 36)/24)/st for p in W])
    print(f"~{pd_:4.0f} pages a day: strangers {len(a):4d} lost half+ {100*a.half.mean():4.1f}% ev {100*a.runner.mean():+5.1f}% dbl {100*(a.race==1).mean():.0f}% | stays blue {len(b):4d} {100*b.half.mean():4.1f}% ev {100*b.runner.mean():+5.1f}% dbl {100*(b.race==1).mean():.0f}% | caught {100*a.half.sum()/g.half.sum():.0f}% of the heavy losses |",' '.join(f"{100*a[a.per==p].half.mean():.0f}/{100*b[b.per==p].half.mean():.0f} ({(a.per==p).sum()})" for p in W))
