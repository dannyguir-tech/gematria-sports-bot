# step 4: whole pot, own bookkeeping, all sets together
exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'; sys.path.insert(0,R); sys.path.insert(0,'/work/mm/v2_check')
import collections
from b1_pot import pot,summary
import a4_rule as Q
DAY=86400
S={'practice':(*practice(),NOW)}
for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
M={};Z=collections.defaultdict(set);T={};src={}
for k in ('practice','T2','T1','T1b'):
    m,z,tt,_=S[k]; M.update(m); T.update(tt); [Z[a].update(b) for a,b in z.items()]; [src.setdefault(i,k) for i in m]
now=S['T1b'][3]; print('markets',len(M),'with trades',len(T),'data end',g['iso'](now))
X={i:dict(id=i,q=m['q'],cat=m['cat'],end=m['end'],listed=0,close=m['close'],no=(m['no'] if m['close'] else None),tick=m['tick'],ev=m['ev']) for i,m in M.items()}
SB={k:[(q,None) for q in sorted(v)] for k,v in Z.items()}
TT={i:list(zip(t[0].tolist(),t[1].tolist(),t[2].tolist(),t[4].tolist())) for i,t in T.items()}
W=Q.engine(X,SB,TT,now=now); print(Q.line(W,'my engine on the project data, everything since 2024:'))
O=None
pickle.dump((W,X,src),open(R+'b2_bets.pkl','wb'))
A=ts('2024-01-01T00:00:00Z'); B=ts('2026-12-31T01:45:00Z')
for name,kw in (('1% a bet, marks last trade -1c',{}),('marks at last trade',dict(mark_less=0.)),('2% a bet',dict(frac=.02)),('cash back 3 days after settlement',dict(back=3)),('half a cent worse',dict(cost_add=.005)),('1 cent worse',dict(cost_add=.01))):
    c,n,s=pot(W,TT,A,B,**kw); u=summary(c); print(f"{name}: bets {n} skipped {s} total {100*u['total']:.1f}% per year {100*u['per_year']:.1f}% worst fall {100*u['worst']:.1f}% free cash avg {100*u['avg_cash']:.0f}% | {u['halves']}",flush=True)
