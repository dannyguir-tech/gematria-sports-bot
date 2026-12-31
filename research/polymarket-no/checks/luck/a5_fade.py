exec(open('/work/mm/v2_check/luck/common.py').read())
W=pd.read_pickle(HERE+'all_once.pkl'); W['pay2']=np.where(W.open,W.pay+.01,W.pay); W['y']=W.pay2-W.c          # y = open questions at the last trade, nothing taken off
A=pd.read_pickle(HERE+'tab.pkl')
# --- 3a time value of money
for nm,w in (('practice',A[A.set=='practice']),('T1b',A[A.set=='T1b']),('T2',A[A.set=='T2']),('ALL once',W)):
    p=w.c.values; held=w.held.values; d=w.dte.values; tv=(p*.045*held/365).mean(); tv2=(p*.045*d/365).mean(); print(f'{nm}: time value at 4.5% a year for the days really held {100*tv:.2f}c a share (to scheduled end {100*tv2:.2f}c); gain {100*w.x.mean():.2f}c -> left {100*(w.x.mean()-tv):.2f}c; mean held {held.mean():.0f} d; fees {100*(w.c-w.p).mean():.2f}c')
def tabl(w,key,nm):
    o=[]
    for k,g in w.groupby(key,sort=True):
        if len(g)<3: continue
        y=g.y.values; e=y.std(ddof=1)/math.sqrt(len(y)); los=g.lost.sum()+(1-g.pay2[g.open]).sum(); o.append((k,len(g),int(g.lost.sum()),round(los,1),round((1-g.p).sum(),1),round(los/(1-g.p).sum(),2),round(100*y.mean(),2),round(100*e,2),round(100*g.p.mean(),1),round(g.held.mean()),round(100*(g.y/g.c).sum()/g.held.sum()*365,1),int(g.open.sum())))
    print(f'--- by {nm}'); print(pd.DataFrame(o,columns=[nm,'bets','lost','lost+exp','implied','ratio','c/share','+-','avg price','held','%/yr on money in use','open']).to_string(index=False))
W['qe']=pd.to_datetime(W.ft,unit='s').dt.to_period('Q').astype(str); W['he']=pd.to_datetime(W.ft,unit='s').dt.year.astype(str)+np.where(pd.to_datetime(W.ft,unit='s').dt.month<=6,'H1','H2'); W['qs']=pd.to_datetime(W.end-6*3600,unit='s').dt.to_period('Q').astype(str)
tabl(W,'qe','quarter of entry'); tabl(W,'qs','quarter of scheduled end'); tabl(W,'cat','category'); W['band']=pd.cut(W.p,[0,.92,.94,.96,.98,1.]).astype(str); tabl(W,'band','price paid'); W['ahead']=pd.cut(W.dte,[0,45,60,90,121]).astype(str); tabl(W,'ahead','days ahead'); tabl(W,'broad','block')
W['tk']=W.tick.astype(str); tabl(W,'tk','tick')
W['log10vol']=pd.cut(W.market.map(dict(zip(A.market,A.vol))),[0,1e4,1e5,1e6,1e7,1e12]).astype(str); tabl(W,'log10vol','final volume')
# trend test: is ratio lost/implied rising with time? logistic with offset
import statsmodels.api as sm
w=W[~W.open].copy(); t=(W.ft-W.ft.min())/(365*86400)
def fit(w,cols):
    "loss = logit(implied) + a + b*..; open questions enter with weight split by last price"
    X=[];Y=[];wt=[];off=[]
    for r in w.itertuples():
        o=math.log((1-r.p)/r.p); v=[1.]+[getattr(r,c) for c in cols]
        if r.open: X+=[v,v]; Y+=[1,0]; wt+=[1-r.pay2,r.pay2]; off+=[o,o]
        else: X.append(v); Y.append(int(r.lost)); wt.append(1.); off.append(o)
    return sm.GLM(np.array(Y),np.array(X),family=sm.families.Binomial(),offset=np.array(off),var_weights=np.array(wt)).fit()
W['yr']=(W.ft-pd.Timestamp('2025-07-01').timestamp())/(365*86400); W['d']=(W.dte-60)/30; W['px']=(W.p-.94)*100; W['geo']=(W.cat=='geo')*1.; W['t1b']=(W.endm=='2026-12')*1.
for cols in ([],['yr'],['yr','d','px','geo'],['t1b'],['t1b','d','px','geo']):
    f=fit(W,cols); print('logit(loss)=logit(price)+a+..',cols,'a',round(f.params[0],3),'+-',round(f.bse[0],3),[(c,round(p,3),round(s,3),'p',round(q,3)) for c,p,s,q in zip(cols,f.params[1:],f.bse[1:],f.pvalues[1:])])
# last 12 months only
for a,b in (('2024-01-01','2025-01-01'),('2025-01-01','2026-01-01'),('2026-01-01','2027-01-02')):
    g=W[(W.end-6*3600>=pd.Timestamp(a).timestamp())&(W.end-6*3600<pd.Timestamp(b).timestamp())]; y=g.y; print(a[:4],'ends',len(g),'lost',int(g.lost.sum()),'+exp',round((1-g.pay2[g.open]).sum(),1),'implied',round((1-g.p).sum(),1),f'{100*y.mean():+.2f}c +- {100*y.std()/len(g)**.5:.2f}')
W.to_pickle(HERE+'all_once.pkl')
# is T1b different from the rest?
from scipy.stats import binom
g=W[W.endm=='2026-12']; h=W[W.endm!='2026-12']; r=h.lost.sum()/(1-h.p).sum(); lam=r*(1-g.p); s=np.array([(np.random.default_rng(i).random(len(g))<lam).sum() for i in range(4000)]); ob=g.lost.sum()+(1-g.pay2[g.open]).sum(); print('Dec 31 group (one bet per event) n',len(g),'lost+exp',round(ob,1),'expected at the earlier ratio',round(r,2),'->',round(lam.sum(),1),'chance of as many or more',np.mean(s>=round(ob)))
g=A[A.set=='T1b']; ob=8+1.83; lam=r*(1-g.p); s=np.array([(np.random.default_rng(i).random(len(g))<lam).sum() for i in range(4000)]); print('T1b full 261: expected at earlier ratio',round(lam.sum(),1),'seen',ob,'chance of as many or more',np.mean(s>=10))
