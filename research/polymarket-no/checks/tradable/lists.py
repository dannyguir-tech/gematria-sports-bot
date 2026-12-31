import sys,pickle,json,time,numpy as np,pandas as pd
sys.path.insert(0,'/work/mm/v2_check')
from client import iso
now0,M,X,k=pickle.load(open('cand.pkl','rb')); t0,t1,T=pickle.load(open('tapes_now2.pkl','rb')); NOW,DS,S,Z,EV=pickle.load(open('sig.pkl','rb')); F=pd.read_pickle('bk.pkl')
R=pd.read_pickle('cap.pkl'); old=set(R[R.filled].ev); print('events with an earlier bet in the known sets',len(old))
# orders and fills day by day in the last 14 days, one order per event and day (most dollars traded first)
G=S[S.good].copy(); G['neg']=-G.cum; G=G.sort_values(['D','ev','neg']); G=G.drop_duplicates(['D','ev'])
def fill(i,D,p):
    t,bn,pn,sh,usd=T[i]; L=p+M[i]['tick']; q=np.searchsorted(t,D,side='right'); z=np.searchsorted(t,D+86400,side='right')
    for r in range(q,z):
        if bn[r] and pn[r]<=L+1e-9 or not bn[r] and pn[r]<L-1e-9: return t[r]
    return np.nan
G['ft']=[fill(i,D,p) for i,D,p in zip(G.market,G.D,G.p)]; H=G[G.D<NOW]
print('signals per 14:00 decision and test fills within 24 h (last decision has only 12 h so far):'); print(H.groupby('D').agg(events=('ev','nunique'),filled=('ft',lambda x:int(x.notna().sum()))).rename(index=iso).to_string())
def walk(start,known):
    done=set(known); n=[]; 
    for D,g in H[H.D>=start].groupby('D'):
        for r in g.itertuples():
            if r.ev in done or r.ft!=r.ft: continue
            done.add(r.ev); n.append((D,r.ev))
    return pd.Series([a for a,b in n]).value_counts().sort_index() if n else pd.Series(dtype=int)
w=DS[-1]-7.6*86400; a=walk(DS[0],old); print('running follower (events already bet on in the known sets are out), new test fills per day:',{iso(d)[5:10]:int(v) for d,v in a.items()},'sum 14 days',int(a.sum()))
b=walk(w,set()); print('person who started 7 days ago with nothing: test fills per day',{iso(d)[5:10]:int(v) for d,v in b.items()},'sum',int(b.sum()))
# first signal ever within the last 7 / 14 days (events new to the list)
first={}
for D,g in G.groupby('D'):
    for e in g.ev: first.setdefault(e,D)
fr=pd.Series(first); n7=fr[fr>=DS[-1]-7.6*86400]; print('events seen in 14 days',len(fr),'new in the list in the last 7 days (not on it in the 7 days before)',int((fr>=w).sum()),'of these never bet on before in known sets',int(sum(e not in old for e in fr[fr>=w].index)))
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',86)
for kd in ('now','last7'):
    f=F[F.kind==kd].sort_values(['end','cat']); print(f'\n{kd}:'); print(f.assign(p=(100*f.p).round(2),ask=(100*f.ask).round(1),bid=(100*f.bid).round(1),seen=[iso(d)[5:10] for d in f.D],again=[e in old for e in f.ev],at_L=f.at_L.round(0))[['end_date','cat','q','p','bid','ask','at_L','seen','again']].to_string(index=False))
f=F[F.kind!='near']; print('\ncategories',f.groupby('kind').cat.value_counts().to_dict()); print('end dates',f.groupby('kind').end_date.value_counts().to_dict())
f.sort_values(['kind','end'],ascending=[False,True])[['kind','end_date','cat','q','p','tick','L','bid','ask','spread','at_L','in_1c','a10','a50','a200','a1000','a5000','D','vol','market','ev','hold']].to_csv('list_today.csv',index=False)
