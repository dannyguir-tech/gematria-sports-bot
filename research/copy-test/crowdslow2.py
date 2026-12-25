# Does the self-learned reading work for somebody who opens 25 pages a day, or 1,000? And how far back should "usual" look? usage: crowdslow2.py <scratch>
import sys, json, glob, numpy as np, pandas as pd
S=sys.argv[1]; P=S+'/copy'
W={'sep':S+'/realday/bin_sep','oct':S+'/realday/bin_oct','oct15':S+'/realday/bin','n1':P+'/win/n1','n2':P+'/win/n2','n3':P+'/win/n3'}
D=pd.read_pickle(S+'/realday/r2-530f.pkl'); D=D[D.s==0].copy(); D['c']=[int(c[len(p):]) for c,p in zip(D.c,D.per)]; key=['c','per','kind','runner','crash','race','odds','v5','mc','dev']
rows=[]
for p in ('n1','n2','n3'):
    for f in glob.glob(f'{P}/win/{p}/r2-531-*.jsonl'):
        for l in open(f):
            z=json.loads(l)
            for r in z['rows']:
                if r['s']==0: rows.append({**{k:r.get(k) for k in key if k not in('c','per')},'per':p,'c':z['c']})
O=pd.concat([D[key],pd.DataFrame(rows)[key]],ignore_index=True); O['half']=(O.runner<=-.5)*1.; O['cr']=(O.crash>0)*1.
X=pd.concat([pd.read_json(d+'/crowdslow.jsonl',lines=True).assign(per=p) for p,d in W.items()]).merge(O,on=['per','c'],how='inner').sort_values(['per','step','off','page']).reset_index(drop=True)
g0=X.groupby(['per','step','off']).share
for K in (20,30,50,100): X[f'u{K}']=g0.transform(lambda s:s.rolling(K,min_periods=20).median().shift(1))
X.to_pickle('crowdslow.pkl'); n=O.groupby('per').size()
def auc(p,y): r=pd.Series(p).rank().to_numpy(); y=np.asarray(y)>0; n1=y.sum(); n0=len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
B=X[X.kind.isin(['clear','low','cost'])&(X.page>=20)].copy()
for st in (1,3,8,16,24,40):
    g=B[B.step==st]; perday=np.mean([n[p]/((24 if p=='oct15' else 36)/24)/st for p in W]); print(f'every {st}th call, ~{perday:.0f} pages a day, {len(g)} blue readings')
    for K in (20,30,50,100):
        q=g.share/g[f'u{K}'].where(g[f'u{K}']>0); s=q<.6; a,b=g[s],g[~s&q.notna()]
        per=' '.join(f"{100*a[a.per==p].half.mean():3.0f}/{100*b[b.per==p].half.mean():.0f}({(a.per==p).sum()})" for p in W)
        print(f"  last {K:3d}: usual {g[f'u{K}'].median():4.1f}% none {100*q.isna().mean():.0f}% | strangers {len(a):4d} ({100*len(a)/len(g):.0f}%) lost half+ {100*a.half.mean():4.1f}% crash {100*a.cr.mean():.0f}% | others lost half+ {100*b.half.mean():4.1f}% crash {100*b.cr.mean():.0f}% | caught {100*a.half.sum()/g.half.sum():.0f}% | ranks {auc(-q[q.notna()],g[q.notna()].half):.2f} | {per}")
