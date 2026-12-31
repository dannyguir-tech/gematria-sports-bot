"the bets the rule would have made in the last 14 days on questions ending in 2027: what are they worth now (order books of today)?"
import sys,pickle,json,numpy as np,pandas as pd,os
sys.path.insert(0,'/work/mm/v2_check')
from client import iso
now0,M,X,k=pickle.load(open('cand.pkl','rb')); t0,t1,T=pickle.load(open('tapes_now2.pkl','rb')); NOW,DS,S,Z,EV=pickle.load(open('sig.pkl','rb')); F=pd.read_pickle('bk.pkl').set_index('market')
G=S[S.good].copy(); G['neg']=-G.cum; G=G.sort_values(['D','ev','neg']).drop_duplicates(['D','ev']); G=G[G.D<NOW]
def fill(i,D,p):
    t,bn,pn,sh,usd=T[i]; L=p+M[i]['tick']; q=np.searchsorted(t,D,side='right'); z=np.searchsorted(t,D+86400,side='right')
    for r in range(q,z):
        if bn[r] and pn[r]<=L+1e-9 or not bn[r] and pn[r]<L-1e-9: return t[r]
    return np.nan
done=set(); W=[]; first={}
for r in G.itertuples():
    ft=fill(r.market,r.D,r.p); L=r.p+M[r.market]['tick']; x=X[r.market]
    b=F.loc[r.market] if r.market in F.index else None; mid=(b.bid+b.ask)/2 if b is not None else (x['bestBid'] and 1-(x['bestBid']+x['bestAsk'])/2); 
    if M[r.market]['close']: mid=M[r.market]['no']
    if r.ev not in first: first[r.ev]=(L,mid,r.cat,r.q,b.bid if b is not None else np.nan)
    if ft==ft and r.ev not in done: done.add(r.ev); W.append((iso(r.D)[5:10],r.cat,r.q[:80],L,mid,b.bid if b is not None else np.nan,x.get('lastTradePrice'),r.ev))
w=pd.DataFrame(W,columns='day cat q L mid bid lastyes ev'.split()); w['ch']=100*(w.mid-w.L); pd.set_option('display.width',220); print(w.sort_values('ch').to_string(index=False)); print('fills',len(w),'mid now minus price paid, cents: mean',w.ch.mean().round(2),'median',w.ch.median().round(2),'| best bid minus price paid',(100*(w.bid-w.L)).mean().round(2))
f=pd.DataFrame(first.values(),columns='L mid cat q bid'.split()); print('first signals of 14 days, bought at once at the limit:',len(f),'mid now minus limit',(100*(f.mid-f.L)).mean().round(2),'median',(100*(f.mid-f.L)).median().round(2))
