"""RULE 2 (lane trend): once a week by hand - strong against weak (10 positions) plus a BTC/ETH spot trend holding.
usage: python -I final_2.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD>       (needs final_1.py in the same folder: universe, strength and sub-book are the same code)
writes date,ret (net return per calendar day on the money set aside) to final_2_<from>_<to>.csv next to this file and prints lib.report

THE RULE   every Monday 00:00 UTC (Sunday evening in America), with data up to Sunday 23:59 UTC. nothing is done on other days except the resting stop orders.
part A     the Monday sub-book of rule 1 with all the money: 5 strongest long, 5 weakest short of the 30 most traded coins (keep a coin while it is in the strongest / weakest third),
           inverse-volatility weights, long side = short side, scaled to 20% yearly volatility over its last 60 days, gross at most 1.5x, times (0.5 + 0.5 x share of BTC's
           20/50/100/200-day averages below the price). perpetual futures, taker orders, short stop 40% above the average entry price, stopped coin not traded for 7 days.
part B     spot, no borrowing: BTC gets 20% of the money x (share of its own 20/50/100/200-day averages that lie below its price), ETH the same with 20%. the rest stays in dollars as collateral.
orders     a position is changed on Monday when it is new, closed, turned, or more than 20% away from its target.
costs      as rule 1; spot 0.10% fee + slippage by lib.cost. on the first day of a test range the account is built from the list of the last Monday."""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import final_1 as F; import numpy as np, pandas as pd, lib
TARGET=.20; CAP=1.5; SPOT=.20; WEEKDAY=0
def rule2(P,Q,start,end,wd=WEEKDAY,X=None,Y=None,parts='AB',cm=1.,delay=0,target=TARGET,spot=SPOT,stop=F.STOP,cap=CAP):
    X=X or F.prepare(P); Y=Y or F.prepare(Q); U=F.universe(X); S=F.strength(X,U); D=min(X['D'],Y['D']); day=lambda x:int((np.datetime64(x,'D')-np.datetime64('2020-01-01','D')).astype(int)); d0=day(start); d1=min(day(end)+1,D)
    W=F.subbook(X,U,S,wd,P.idx['BTCUSDT'],target,cap)[d0:d1] if 'A' in parts else np.zeros((d1-d0,P.N)); use=np.flatnonzero(np.abs(np.nan_to_num(W)).sum(0)>0); B=np.zeros((d1-d0,2)); sj=[Q.idx['BTCUSDT'],Q.idx['ETHUSDT']]
    if 'B' in parts:
        for k,j in enumerate(sj):
            s=F.uptrend(Y['C'][:,j])*spot; last=0; w=np.zeros(D)
            for d in range(D):
                if X['dow'][d]==wd: last=d
                w[d]=s[last]
            B[:,k]=w[d0:d1]
    a=24*d0+delay; b=min(24*d1+1+delay,P.T,Q.T); J=lambda k: np.concatenate([np.asarray(getattr(P,k)[a:b])[:,use],np.asarray(getattr(Q,k)[a:b])[:,sj]],1); o,h,l,c=[J(k) for k in 'ohlc']; fr=np.concatenate([np.asarray(P.fr[a:b])[:,use],np.zeros((b-a,2),np.float32)],1)
    act=np.array([d==d0 or X['dow'][d]==wd for d in range(d0,d1)]); WW=np.concatenate([np.nan_to_num(W[:,use]),B],1); K=np.concatenate([X['K'][d0:d1][:,use],Y['K'][d0:d1][:,sj]],1)*cm; last=np.r_[P.last[use],Q.last[sj]]-a
    R,G,fee,fund,ntr,nst,low=weekly(o,h,l,c,fr,last,WW,K,act,F.BAND,stop,F.COOL,F.STOPSLIP); n=len(R)
    return R,X['dates'][d0:d1],dict(gross=G.mean(),maxgross=G.max(),cost_year=fee/n*365,funding_paid_year=fund/n*365,trades_week=ntr/n*7,stops_year=nst/n*365,worst_mark_inside_a_day=low)
@F.nb.njit
def weekly(o,h,l,c,fr,last,W,K,act,band,stop,cool,stopslip):
    "same account as final_1.account, but orders only on days with act=True. row 0 of the arrays is the first hour of the range"
    T,N=o.shape; q=np.zeros(N); lp=np.zeros(N); ref=np.zeros(N); ban=np.full(N,-1); cash=1.; prev=1.; nd=len(W); R=np.zeros(nd); G=np.zeros(nd); fee=0.; fund=0.; ntr=0; nst=0; low=0.
    for d in range(nd):
        for t in range(24*d,min(24*d+24,T)):
            for j in range(N):
                if q[j]!=0. and t>last[j]: cash+=q[j]*lp[j]*(0.99 if q[j]>0 else 1.01); q[j]=0.
                if q[j]!=0. and fr[t,j]==fr[t,j] and fr[t,j]!=0.: p=o[t,j] if o[t,j]==o[t,j] else lp[j]; f=q[j]*p*fr[t,j]; cash-=f; fund+=f/prev
            if t==24*d and act[d]:
                eq=cash
                for j in range(N):
                    if q[j]!=0.: eq+=q[j]*(o[t,j] if o[t,j]==o[t,j] else lp[j])
                for j in range(N):
                    x=W[d,j]
                    if ban[j]>d: x=0.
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
                    p=max(ref[j]*(1+stop),o[t,j])
                    if t+1<T and o[t+1,j]==o[t+1,j]: p=max(p,o[t+1,j])
                    f=abs(q[j]*p)*(K[d,j]+stopslip); cash+=q[j]*p-f; fee+=f/prev; q[j]=0.; ref[j]=0.; ban[j]=d+cool; nst+=1; continue
                if c[t,j]==c[t,j]: lp[j]=c[t,j]
            e=cash; w=cash
            for j in range(N):
                if q[j]!=0.: e+=q[j]*lp[j]; b=l[t,j] if q[j]>0 else h[t,j]; w+=q[j]*(b if b==b else lp[j])
            low=min(low,w/prev-1)
        g=0.
        for j in range(N): g+=abs(q[j]*lp[j])
        R[d]=e/prev-1; G[d]=g/e; prev=e
    return R,G,fee,fund,ntr,nst,low
if __name__=='__main__':
    perp,spot,start,end=sys.argv[1:5]; P=lib.Panel(perp); Q=lib.Panel(spot); X=F.prepare(P); Y=F.prepare(Q); R,dates,info=rule2(P,Q,start,end,X=X,Y=Y)
    pd.DataFrame({'date':dates.astype(str),'ret':R}).to_csv(f'{HERE}/final_2_{start}_{end}.csv',index=False); lib.report(R,dates,'final_2 weekly by hand (Monday): strong against weak + BTC/ETH spot trend'); print('   ',{k:round(float(v),3) for k,v in info.items()})
    print('for information only, not the rule: the two parts alone and the other weekdays (timing luck)'); lib.report(*rule2(P,Q,start,end,X=X,Y=Y,parts='A')[:2],'   part A alone (Monday)'); lib.report(*rule2(P,Q,start,end,X=X,Y=Y,parts='B')[:2],'   part B alone (Monday)')
    for wd,nm in enumerate('Tue Wed Thu Fri Sat Sun'.split(),1): lib.report(*rule2(P,Q,start,end,wd=wd,X=X,Y=Y)[:2],f'   {nm}')
