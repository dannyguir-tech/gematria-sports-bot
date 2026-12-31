# the hole between the practice set and T2: scheduled ends 2026-06-16 .. 2026-06-30 (contains the big "by June 30" date). My own download and engine.
import sys,pickle,numpy as np
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from a5_run import build
from a4_rule import *
from client import ts,iso
C,E=pickle.load(open(R+'g2_events.pkl','rb')); raw=pickle.load(open(R+'g3_trades.pkl','rb')); X,sibl,T=build(C,E,raw)
print('markets',len(X),'with orders>=100',sum(bool(v) for v in T.values()),'closed without clean payout',[(i,m['q'][:50],m['op'],m['uma']) for i,m in X.items() if m['closed'] and m['no'] is None][:10],'still open',sum(not m['closed'] for m in X.values()))
W=engine(X,sibl,T,now=ts('2026-12-31T00:00:00Z')); print(line(W,'GAP ends 2026-06-16..30, 30-120 days:'))
for c in sorted({w['cat'] for w in W}): print('  ',line([w for w in W if w['cat']==c],c))
print(line(engine(X,sibl,T,dmin=30,dmax=60),'   30-60:')); print(line(engine(X,sibl,T,dmin=60,dmax=120),'   60-120:'))
for w in W:
    if w['no']==0: print('   LOST',w['id'],w['cat'],w['q'][:90],'end',iso(w['end'])[:10],'bet',iso(w['tf'])[:10],w['c'],'settled',iso(w['close'])[:10] if w['close'] else None)
M_={int(i):dict(id=int(i),cid=x['cid'],q=x['q'],cat=x['cat'],end=x['end'],close=x['close'],no=x['no'] if x['no'] is not None else float('nan'),tick=x['tick'],vol=0.,ev=int(x['ev'])) for i,x in X.items()}
Z_={(int(e),d):sorted(q for q,_ in v if q) for (e,d),v in sibl.items()}
T_={int(i):(np.array([x[0] for x in t],float),np.array([x[1] for x in t],bool),np.array([x[2] for x in t],float),np.array([x[3] for x in t],float),np.array([x[3] for x in t],float)) for i,t in T.items() if t}
pickle.dump((M_,Z_,T_),open(R+'g4_sets.pkl','wb')); pickle.dump(W,open(R+'g4_bets.pkl','wb'))
