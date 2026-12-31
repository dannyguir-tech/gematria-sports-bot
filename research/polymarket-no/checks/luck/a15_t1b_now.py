import pickle,numpy as np,pandas as pd,math
H='/work/mm/v2_check/luck/'; A=pd.read_pickle(H+'tab.pkl'); t,R=pickle.load(open(H+'refresh.pkl','rb')); rng=np.random.default_rng(4)
b=A[A.set.isin(['T1','T1b'])].copy(); mid=[];bid=[];miss=0
for i,o,p in zip(b.market,b.open,b.pay):
    m=R.get(i,{}); yb,ya=m.get('bestBid'),m.get('bestAsk')
    if not o: mid.append(p); bid.append(p); continue
    if ya is None: miss+=1; print('no ask for Yes in the list:',i,m.get('question'),{k:m.get(k) for k in ('bestBid','bestAsk','lastTradePrice','outcomePrices')}); mid.append(p+.01); bid.append(p); continue
    yb=float(yb or 0); ya=float(ya); mid.append(1-(yb+ya)/2); bid.append(1-ya)
b['mid']=mid; b['bid']=bid; print('without a quote',miss)
for nm,w in (('T1b',b[b.set=='T1b']),('T1',b[b.set=='T1']),('T1+T1b one per event',b.sort_values('D').drop_duplicates('ev'))):
    n=len(w); x=(w.mid-w.c); los=w.lost.sum()+(1-w.mid[w.open]).sum(); d=np.array([(w.pay[~w.open].sum()+(rng.random(int(w.open.sum()))<w.mid[w.open].values).sum()-w.c.sum())/n for _ in range(20000)]); print(nm,n,'lost',int(w.lost.sum()),'+ expected of the open ones',round((1-w.mid[w.open]).sum(),2),'=',round(los,1),'implied',round((1-w.p).sum(),1),f'| marked last-1c {100*(w.pay-w.c).mean():+.2f}, sold now at the bid {100*(w.bid-w.c).mean():+.2f}, middle price {100*x.mean():+.2f}, final 5-95% {100*np.quantile(d,.05):+.2f}..{100*np.quantile(d,.95):+.2f}, no further loss {100*((w.pay[~w.open].sum()+w.open.sum()-w.c.sum())/n):+.2f}')
    if nm!='T1':
        u=w.copy(); u['ahead']=pd.cut(u.dte,[0,45,60,90,121]).astype(str); u['y']=u.mid-u.c; print(u.groupby('ahead').agg(bets=('y','size'),lost=('lost','sum'),implied=('p',lambda x:round((1-x).sum(),1)),c=('y',lambda x:round(100*x.mean(),2))).to_string()); print(u.groupby('cat').agg(bets=('y','size'),lost=('lost','sum'),implied=('p',lambda x:round((1-x).sum(),1)),c=('y',lambda x:round(100*x.mean(),2))).to_string())
d=b[[R.get(i,{}).get('umaResolutionStatus')=='disputed' for i in b.market]]; print('in dispute now:'); print(d[['q','p','mid']].round(3).to_string())
