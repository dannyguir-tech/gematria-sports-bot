import pickle,numpy as np,pandas as pd
NOW,DS,S,Z,EV=pickle.load(open('sig.pkl','rb')); now0,M,X,k=pickle.load(open('cand.pkl','rb')); t0,t1,T=pickle.load(open('tapes_now2.pkl','rb')); w=[d for d in DS if d>DS[-1]-7*86400]; print(len(w)-1,'daily decisions + now'); g=S[S.good&S.D.isin(w)]; print('questions',g.market.nunique(),'events',g.ev.nunique()); r=set(pd.read_pickle('cap.pkl').query('filled').ev)
f=S[S.good].groupby('ev').D.min(); print('events new on the list in these 7 days (not in the 7 before)',int((f>=w[0]).sum()),'never bet on before',int(sum(e not in r for e in f[f>=w[0]].index)))
def fill(i,D,p):
    t,bn,pn,sh,usd=T[i]; L=p+M[i]['tick']; q=np.searchsorted(t,D,side='right'); z=np.searchsorted(t,D+86400,side='right')
    return any((bn[r_] and pn[r_]<=L+1e-9) or (not bn[r_] and pn[r_]<L-1e-9) for r_ in range(q,z))
def walk(a,known):
    done=set(known); n=0; G=S[S.good&(S.D>=a)&(S.D<NOW)].copy(); G['neg']=-G.cum
    for r_ in G.sort_values(['D','ev','neg']).drop_duplicates(['D','ev']).itertuples():
        if r_.ev not in done and fill(r_.market,r_.D,r_.p): done.add(r_.ev); n+=1
    return n
print('fresh start 7 daily decisions ago: test fills',walk(w[0],()),'; running follower, last 7:',walk(w[0],r),'last 14:',walk(DS[0],r)); G=S[S.good&(S.D<NOW)]; d=G.drop_duplicates(['D','ev']); print('fill share per signal and day, last 13 full days:',round(np.mean([fill(i,D,p) for i,D,p in zip(d.market,d.D,d.p) if D<NOW-86400]),2))
# per day: share of signals whose question trades 1 cent steps
print('today: step 1 cent',round(float(np.mean([M[i]['tick']>.005 for i in S[S.good&(S.D==NOW)].market])),2))
