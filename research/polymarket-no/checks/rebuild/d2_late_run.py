# would the rule have bet on the 13 markets the practice set dropped for settling late?
import sys,pickle,json
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from c1_reread import events,trades
from a5_run import build
from a4_rule import *
K=pickle.load(open(R+'d1_late.pkl','rb')); EV=events(sorted({m['events'][0]['id'] for m in K.values()})); TR=trades([(m['conditionId'],m['volumeNum'] or 0) for m in K.values()])
pickle.dump((K,EV,TR),open(R+'d2_late.pkl','wb')); X,sibl,T=build(K,EV,TR)
for i,x in X.items():
    s=collections.Counter(); W=engine({i:x},sibl,T,stats=s); print(i,x['cat'],x['q'][:70],'end',iso(x['end'])[:10],'settled',iso(x['close'])[:10] if x['close'] else None,'No pays',x['no'],'orders>=100:',len(T[i]),dict(s),[(iso(w['t'])[:10],w['c'],round(w['gain'],3)) for w in W])
