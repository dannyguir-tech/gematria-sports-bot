"today's list: signals now and at 14:00 UTC of each of the last days, on markets ending 30-120 days after the decision; standalone check with the event's own market list"
import sys,pickle,json,time,numpy as np,pandas as pd
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA
from collections import defaultdict
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
now0,M,X,k=pickle.load(open('cand.pkl','rb')); t0,t1,T=pickle.load(open('tapes_now2.pkl','rb')); NOW=t0
D14=np.floor((NOW-14*3600)/86400)*86400+14*3600; DS=[D14-86400*j for j in range(13,-1,-1)]+[NOW]
rows=[]
for i,(t,bn,pn,sh,usd) in T.items():
    m=M[i]; cu=np.cumsum(usd)
    for D in DS:
        q=np.searchsorted(t,D,side='right'); tl=(m['end']-D)/86400
        if m['close'] and m['close']<=D: continue
        k_=np.flatnonzero(bn[:q])
        if not len(k_) or not (30<=tl<120): continue
        p=pn[k_[-1]]; age=(D-t[k_[-1]])/3600; ok1=q>=3 and cu[q-1]>=300; ok2=age<=48; ok3=.90<=p<.985
        rows.append((D,i,m['ev'],m['cat'],m['q'],p,age,q,cu[q-1],tl,m['end'],ok1,ok2,ok3))
S=pd.DataFrame(rows,columns='D market ev cat q p age norders cum days end ok_size ok_fresh ok_price'.split())
S['pre']=S.ok_size&S.ok_fresh&S.ok_price
near=S[(S.D==NOW)&~S.pre&S.ok_size&(S.p>=.86)&(S.p<.993)&(S.age<=24*14)]
need=sorted(set(S[S.pre].ev)|set(near.ev)); need=[e for e in need if e>0]; print('pre-qualifying rows',int(S.pre.sum()),'markets',S[S.pre].market.nunique(),'near misses',near.market.nunique(),'events to read',len(need),flush=True)
Z=defaultdict(dict); EV={}
def two(x):
    o=[]
    for c in ('false','true'):
        d=get(GAMMA+'/events',[('id',i) for i in x]+[('closed',c),('limit',100)]); o+=d if isinstance(d,list) else d.get('events',d.get('data',[]))
    return o
with ThreadPoolExecutor(3) as ex:
    for o in ex.map(two,[need[i:i+10] for i in range(0,len(need),10)]):
        for e in o:
            EV[int(e['id'])]=e.get('title')
            for x in e.get('markets') or []:
                en,op=ts(x.get('endDate')),ts(x.get('acceptingOrdersTimestamp') or x.get('startDate'))
                if en and op: Z[int(e['id']),int(en//86400)][int(x['id'])]=op
for i in set(S.market): Z[M[i]['ev'],int(M[i]['end']//86400)].setdefault(i,0)
Z={a:sorted(b.values()) for a,b in Z.items()}
S['same']=[bisect_right(Z[e,int(en//86400)],D) for e,en,D in zip(S.ev,S.end,S.D)]; S['read']=[e in EV or e<0 for e in S.ev]
S['good']=S.pre&(S.same<=1)
pickle.dump((NOW,DS,S,Z,EV),open('sig.pkl','wb')); print('events read',len(EV),'of',len(need))
print('raw signals per decision (markets / events):'); print(S[S.good].groupby('D').agg(markets=('market','nunique'),events=('ev','nunique')).rename(index=lambda d:iso(d)).to_string())
print('failed only on stand-alone, now:',int((S.pre&(S.same>1)&(S.D==NOW)).sum()))
