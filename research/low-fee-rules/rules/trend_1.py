"""RULE 1 (lane trend): strong against weak among the 30 most traded coins - market neutral, seven weekly sub-books, for a bot.
usage: python -I final_1.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD>      (the spot dir is not used by this rule)
writes date,ret (net return per calendar day on the money set aside) to final_1_<from>_<to>.csv next to this file and prints lib.report

THE RULE (everything is decided with data up to 23:59 UTC of the day before, trades at the 00:00 UTC open)
universe   USDT perpetuals that are coins (no stablecoin, index, metal, stock contracts: name list, and automatically every contract with less than 10% of its
           28-day volume on Saturday+Sunday), listed 60 days or more, median daily volume of the last 30 days at least $20M; of these the 30 with the highest median volume.
           fewer than 15 such coins: no position.
strength   for n = 7, 14, 28, 56 days: (a) log return over n days divided by the standard deviation of the last 30 daily log returns,
           (b) place of the last close between the lowest low and the highest high of the last n days (0 = at the low, 1 = at the high).
           each of the 8 numbers is turned into a percentile rank among the universe; strength = mean of the 8 ranks.
sub-book   there are seven sub-books, one per weekday, each with 1/7 of the money. a sub-book changes only on its weekday:
           longs = coins it already holds long that are still in the strongest third (top 10 of 30), filled up to 5 with the strongest coins not held; shorts mirrored with the weakest.
size       inside each side the weight is proportional to 1/volatility (30-day standard deviation, at least 20% a year); long side = short side in dollars.
           the sub-book is scaled so that its own last 60 days (today's weights on the last 60 daily returns) would have had 25% yearly volatility, gross at most 2x.
           then times (0.5 + 0.5 x share of BTC's 20, 50, 100, 200 day averages that lie below the BTC price): full size in a BTC uptrend, half size in a downtrend.
orders     every day the seven sub-books are added up. a position is adjusted only when it is new, closed, turned, or more than 20% away from its target. market orders.
stop       every short has a stop order 40% above its average entry price; after a stop the coin is not traded for 7 days. no stop on longs.
costs      lib.cost one way (0.05% fee + 0.01-0.12% slippage), stops 0.5% extra and filled at the worse of stop price and next hourly open; funding paid or received every time;
           a coin that stops trading: last close minus 1% (plus 1% for shorts)."""
import sys,os,warnings; warnings.filterwarnings('ignore')
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ.setdefault(k,'1')
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE))
import numpy as np, pandas as pd, numba as nb, lib
NAMES=30; KEEP=3; K_SIDE=5; MINCOINS=15; FLOOR=2e7; MINAGE=60; WINDOWS=(7,14,28,56); TARGET=.25; CAP=2.; BAND=.2; STOP=.40; COOL=7; STOPSLIP=.005
NOCOIN={'USDC','BUSD','TUSD','FDUSD','USDP','PAX','DAI','USD1','USDE','XUSD','BFUSD','RLUSD','USDS','EUR','EURI','GBP','AUD','BTCDOM','DEFI','FOOTBALL','BLUEBIRD','ALL#INDEX','XAU','XAG','XPT','XPD','PAXG','XAUT'}

@nb.njit
def days(h,l,c,qv,first,last,D):
    "per day boundary d (00:00 UTC of day d): close, high, low and volume of the 24 hours before; NaN when the coin did not trade in the last hour before the boundary"
    T,N=c.shape; C=np.full((D,N),np.nan); H=np.full((D,N),np.nan); L=np.full((D,N),np.nan); V=np.zeros((D,N))
    for j in range(N):
        x=np.nan
        for d in range(1,D):
            hi=-1.; lo=1e300; v=0.
            for t in range(24*d-24,min(24*d,T)):
                if t<first[j] or t>last[j]: continue
                if c[t,j]==c[t,j]:
                    x=c[t,j]; hi=max(hi,h[t,j]); lo=min(lo,l[t,j]); v+=qv[t,j]
            V[d,j]=v
            if 24*d-1>=first[j] and 24*d-1<=last[j]: C[d,j]=x; H[d,j]=hi if hi>0 else x; L[d,j]=lo if hi>0 else x
    return C,H,L,V

@nb.njit
def account(o,h,l,c,fr,hasfr,last,W,K,d0,d1,band,stop,cool,stopslip):
    """hour by hour account. W[d,j] target weight for the 00:00 open of day d. returns the net return per day and some counters"""
    T,N=o.shape; q=np.zeros(N); lp=np.zeros(N); ref=np.zeros(N); ban=np.full(N,-1); cash=1.; prev=1.; R=np.zeros(d1-d0); G=np.zeros(d1-d0); fee=0.; fund=0.; ntr=0; nst=0; low=0.
    for d in range(d0,d1):
        for t in range(24*d,min(24*d+24,T)):
            for j in range(N):                                   # coins that stopped trading
                if q[j]!=0. and t>last[j]: cash+=q[j]*lp[j]*(0.99 if q[j]>0 else 1.01); q[j]=0.
            if hasfr:                                            # funding at the start of the hour, paid by positions held before
                for j in range(N):
                    if q[j]!=0. and fr[t,j]==fr[t,j] and fr[t,j]!=0.:
                        p=o[t,j] if o[t,j]==o[t,j] else lp[j]; f=q[j]*p*fr[t,j]; cash-=f; fund+=f/prev
            if t==24*d:
                eq=cash
                for j in range(N):
                    if q[j]!=0.: eq+=q[j]*(o[t,j] if o[t,j]==o[t,j] else lp[j])
                for j in range(N):
                    x=W[d,j]
                    if not x==x or ban[j]>d: x=0.
                    if (x==0. and q[j]==0.) or t>last[j]: continue
                    p=o[t,j]
                    if not p==p: continue
                    cur=q[j]*p; tgt=x*eq; dv=tgt-cur
                    if x*cur>0 and abs(dv)<band*max(abs(tgt),abs(cur)): continue
                    f=abs(dv)*K[d,j]; cash-=dv+f; fee+=f/eq; ntr+=1; nq=tgt/p
                    if nq==0.: ref[j]=0.
                    elif q[j]*nq<=0.: ref[j]=p
                    elif abs(nq)>abs(q[j]): ref[j]=(ref[j]*abs(q[j])+p*(abs(nq)-abs(q[j])))/abs(nq)
                    q[j]=nq; lp[j]=p
            for j in range(N):
                if q[j]==0.: continue
                if stop>0. and q[j]<0 and h[t,j]==h[t,j] and h[t,j]>=ref[j]*(1+stop):
                    p=max(ref[j]*(1+stop),o[t,j]);
                    if t+1<T and o[t+1,j]==o[t+1,j]: p=max(p,o[t+1,j])
                    f=abs(q[j]*p)*(K[d,j]+stopslip); cash+=q[j]*p-f; fee+=f/prev; q[j]=0.; ref[j]=0.; ban[j]=d+cool; nst+=1; continue
                if c[t,j]==c[t,j]: lp[j]=c[t,j]
            e=cash; w=cash
            for j in range(N):
                if q[j]!=0.:
                    e+=q[j]*lp[j]; b=l[t,j] if q[j]>0 else h[t,j]; w+=q[j]*(b if b==b else lp[j])
            low=min(low,w/prev-1)
        g=0.
        for j in range(N): g+=abs(q[j]*lp[j])
        R[d-d0]=e/prev-1; G[d-d0]=g/e; prev=e
    return R,G,fee,fund,ntr,nst,low

@nb.njit
def bookvol(A,LR,n):
    D,N=A.shape; o=np.full(D,np.nan)
    for d in range(n,D):
        s=0.; ix=np.flatnonzero(A[d])
        if len(ix)==0: continue
        for i in range(d-n+1,d+1):
            r=0.
            for j in ix:
                if LR[i,j]==LR[i,j]: r+=A[d,j]*LR[i,j]
            s+=r*r
        o[d]=(s/n*365)**.5
    return o

def lagged(A,n): o=np.full(A.shape,np.nan); o[n:]=A[:-n]; return o
def prepare(P):
    "daily arrays and the pieces every decision needs"
    D=(P.T-1)//24+1; f=lambda k: np.asarray(getattr(P,k)); C,H,L,V=days(f('h'),f('l'),f('c'),f('qv'),P.first,P.last,D); N=P.N; X=dict(C=C,H=H,L=L,V=V,D=D)
    LR=np.full((D,N),np.nan); LR[1:]=np.log(C[1:]/C[:-1]); X['LR']=np.clip(LR,-1.5,1.5); X['SD']=np.maximum(pd.DataFrame(X['LR']).rolling(30,min_periods=20).std(ddof=0).to_numpy()*365**.5,.2)
    LQ=np.zeros((D,N))
    for d in range(D): LQ[d]=np.median(V[max(0,d-29):d+1],0)
    X['LIQ']=LQ; X['K']=lib.cost(LQ,'perp' if hasattr(P,'fr') else 'spot').astype(float); b=24*np.arange(D); X['dow']=(np.arange(D)+2)%7      # 2020-01-01 was a Wednesday, Monday=0
    X['LIVE']=(P.first[None]<=b[:,None]-1)&(P.last[None]>=b[:,None])&np.isfinite(C); X['AGE']=(b[:,None]-P.first[None])/24.
    wk=np.isin((X['dow']-1)%7,(5,6))[:,None]; a=pd.DataFrame(V).rolling(28,min_periods=1).sum().to_numpy(); w=pd.DataFrame(V*wk).rolling(28,min_periods=1).sum().to_numpy(); X['WEEKEND']=np.where(a>0,w/np.maximum(a,1),0)
    X['COIN']=np.array([s.split('#')[0].removesuffix('USDT') not in NOCOIN for s in P.sym]); X['dates']=np.datetime64('2020-01-01','D')+np.arange(D); return X
def universe(X):
    ok=X['LIVE']&X['COIN'][None]&(X['AGE']>=MINAGE)&(X['LIQ']>=FLOOR)&(X['WEEKEND']>=.10); r=pd.DataFrame(np.where(ok,-X['LIQ'],np.nan)).rank(axis=1,method='first').to_numpy(); return r<=NAMES
def strength(X,U):
    C=X['C']; S=0
    for n in WINDOWS:
        hi=pd.DataFrame(X['H']).rolling(n,min_periods=n).max().to_numpy(); lo=pd.DataFrame(X['L']).rolling(n,min_periods=n).min().to_numpy()
        for s in (np.log(C/lagged(C,n))/X['SD'],np.where(hi>lo,(C-lo)/np.where(hi>lo,hi-lo,1),np.nan)): r=pd.DataFrame(np.where(U&np.isfinite(s),s,np.nan)).rank(axis=1,pct=True).to_numpy(); S=S+np.where(np.isfinite(r),r,.5)
    return np.where(U,S/(2*len(WINDOWS)),np.nan)
def members(X,U,S,wd):
    "+1 long, -1 short, changed only on weekday wd (00:00 UTC of that day)"
    D,N=S.shape; pos=np.zeros(N); O=np.zeros((D,N))
    for d in range(D):
        if X['dow'][d]==wd:
            n=int(U[d].sum()); new=np.zeros(N)
            if n>=MINCOINS:
                keep=max(K_SIDE,n//KEEP); ix=np.flatnonzero(U[d]); order=ix[np.argsort(-S[d,ix],kind='stable')]; place=np.full(N,10**6); place[order]=np.arange(n)
                new[(pos>0)&(place<keep)]=1; new[(pos<0)&(place<10**6)&(place>=n-keep)]=-1
                for j in order:
                    if (new>0).sum()>=K_SIDE: break
                    if new[j]==0: new[j]=1
                for j in order[::-1]:
                    if (new<0).sum()>=K_SIDE: break
                    if new[j]==0: new[j]=-1
            pos=new
        O[d]=pos
    return O
def uptrend(c):
    s=pd.Series(c); return sum((s>s.rolling(n,min_periods=n).mean()).to_numpy()*1. for n in (20,50,100,200))/4
def subbook(X,U,S,wd,btc,target=TARGET,cap=CAP):
    "weights of the sub-book of weekday wd, frozen between its weekdays"
    M=members(X,U,S,wd)*X['LIVE']; A=M*np.where(np.isfinite(X['SD']),1/X['SD'],0); p=np.maximum(A,0); m=np.maximum(-A,0); A=p/np.maximum(p.sum(1,keepdims=True),1e-12)-m/np.maximum(m.sum(1,keepdims=True),1e-12)
    v=bookvol(A,X['LR'],60); g=np.abs(A).sum(1); f=np.where((g>0)&np.isfinite(v)&(v>0),np.minimum(target/np.where(v>0,v,1),cap/np.where(g>0,g,1)),0)*(.5+.5*uptrend(X['C'][:,btc])); A=A*f[:,None]
    last=0; O=np.zeros_like(A)
    for d in range(X['D']):
        if X['dow'][d]==wd: last=d
        O[d]=A[last]
    return O*X['LIVE']
def simulate(P,X,W,start,end,cm=1.,band=BAND,stop=STOP,delay=0):
    f=lambda k: np.asarray(getattr(P,k)); day=lambda x:int((np.datetime64(x,'D')-np.datetime64('2020-01-01','D')).astype(int)); d0=day(start); d1=min(day(end)+1,X['D']); hasfr=hasattr(P,'fr'); q=[f(k) for k in ('o','h','l','c')]
    if delay: q=[a[delay:] for a in q]
    R,G,fee,fund,ntr,nst,low=account(*q,(f('fr')[delay:] if hasfr else q[0]),hasfr,P.last-delay,np.nan_to_num(W),X['K']*cm,d0,d1,band,stop,COOL,STOPSLIP); n=len(R)
    return R,X['dates'][d0:d1],dict(gross=G.mean(),maxgross=G.max(),cost_year=fee/n*365,funding_paid_year=fund/n*365,trades_day=ntr/n,stops_year=nst/n*365,worst_mark_inside_a_day=low)
def rule1(P,X=None):
    X=X or prepare(P); U=universe(X); S=strength(X,U); btc=P.idx['BTCUSDT']; return X,sum(subbook(X,U,S,w,btc) for w in range(7))/7
if __name__=='__main__':
    perp,spot,start,end=sys.argv[1:5]; P=lib.Panel(perp); X,W=rule1(P); R,dates,info=simulate(P,X,W,start,end)
    pd.DataFrame({'date':dates.astype(str),'ret':R}).to_csv(f'{HERE}/final_1_{start}_{end}.csv',index=False); lib.report(R,dates,'final_1 strong against weak, 7 sub-books'); print('   ',{k:round(float(v),3) for k,v in info.items()})
