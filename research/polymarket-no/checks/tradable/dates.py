"when losses came, how long after the scheduled end the money came back, how many bets share a theme and a date"
import pandas as pd,numpy as np,re
R=pd.read_pickle('cap.pkl'); A=R[R.filled].sort_values('D').drop_duplicates('ev'); RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05); A['c']=A.L+A.cat.map(RATE)*A.L*(1-A.L); A['x']=A.pay-A.c
c=A[A.close>0]; dly=(c.close-c.end)/86400; w=c[c.pay>.5]; print('settled bets',len(c),'days from scheduled end to settlement: 10/50/90/95/99/max',np.round(np.quantile(dly,[.1,.5,.9,.95,.99,1]),1),'| later than 7 days',int((dly>7).sum()),'later than 30',int((dly>30).sum()),'| settled more than 3 days early',round((dly<-3).mean(),2))
L=A[A.pay<.5].copy(); L['day']=pd.to_datetime(L.close.where(L.close>0,1798681372),unit='s').dt.date; print('lost bets:',len(L)); print(L[['day','set','cat','q','L','pay']].sort_values('day').to_string(index=False))
A['dec']=pd.to_datetime(A.D,unit='s'); h=A.dec.dt.year.astype(str)+np.where(A.dec.dt.month<=6,'H1','H2'); print('by half year of the bet:'); print(A.groupby(h).agg(n=('x','size'),lost=('pay',lambda z:int((z<.5).sum())),implied=('L',lambda z:(1-z).sum()),cents=('x',lambda z:100*z.mean())).round(2).to_string())
th=[('Iran/Israel/Houthi/Lebanon/Gaza',r'iran|israel|houthi|hezbollah|lebanon|gaza|hormuz|khamenei|hamas|netanyahu|aden|ben gurion|kharg|saudi|syria|yemen|qatar'),('Cuba/Venezuela',r'cuba|canel|castro|venezuela|maduro|machado'),('Russia/Ukraine',r'russia|ukrain|putin|zelensk|kostyan|crimea|nato|oleksi|donetsk|kyiv'),('China/Taiwan',r'china|taiwan|xi jinping|cheng li'),('Trump/US government',r'trump|hegseth|rubio|bondi|impeach|vance|patel|gabbard|us troops|government shutdown|insurrection|supreme court|epstein')]
def theme(q):
    q=q.lower()
    for n,p in th:
        if re.search(p,q): return n
    return 'rest'
A['th']=A.q.map(theme); print('history by theme:'); print(A.groupby('th').agg(n=('x','size'),lost=('pay',lambda z:int((z<.5).sum())),implied=('L',lambda z:(1-z).sum()),cents=('x',lambda z:100*z.mean())).round(2).to_string())
now=1798681372.95; d0=int(A.D.min()//86400); d1=int(now//86400)
M=pd.DataFrame(0,index=range(d0,d1+1),columns=sorted(set(A.th)))
for r in A.itertuples(): M.loc[int(r.ft//86400):int((r.close or now)//86400),r.th]+=1
M.index=pd.to_datetime(M.index*86400,unit='s'); m=M[M.index>='2025-01-01']; print('open at once on one theme since 2025: mean',m.mean().round(0).to_dict(),'max',m.max().to_dict())
e=pd.to_datetime(A.end,unit='s').dt.date; print('most bets ending on one day:',A.groupby(e).size().sort_values(ascending=False).head(8).to_dict())
F=pd.read_pickle('bk.pkl'); f=F[F.kind!='near'].copy(); f['th']=f.q.map(theme); print('today, themes (now / last 7 days):',f[f.kind=='now'].th.value_counts().to_dict(),'/',f.th.value_counts().to_dict()); print('events in the 61:',f.ev.nunique())
