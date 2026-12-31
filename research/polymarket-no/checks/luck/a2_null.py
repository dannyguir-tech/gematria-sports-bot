exec(open('/work/mm/v2_check/luck/common.py').read())
from scipy.stats import norm,binom
rng=np.random.default_rng(7); A=pd.read_pickle(HERE+'tab.pkl')
# whole history, one bet per event ever, as in markd.py 'everything since 2024'
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; Mp,Zp,Tp=practice()
def merge(L_):
    M={};Z={};T={}
    for m,z,t in L_: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
    return M,Z,T
now=S['T1b'][3]; MA=merge([(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]); W=bets(*MA,.90,.985,30,120,now=now)
W['open']=~W.market.map(lambda i: bool(MA[0][i]['close'])); W['x']=W.pay-W.c; W['fine']=[fine(q,e) for q,e in zip(W.q,W.ev)]; W['broad']=W.fine.map(broad); W['endm']=pd.to_datetime(W.end-6*3600,unit='s').dt.strftime('%Y-%m'); W['lost']=W.pay<.5; W['held']=(W.close-W.ft)/86400; W['dte']=(W.end-W.ft)/86400; W['set']='ALL'; W['tick']=W.market.map(lambda i:MA[0][i]['tick']); W.to_pickle(HERE+'all_once.pkl')
un=pd.concat([A[A.set=='T1'],A[A.set=='T1b']]).sort_values('D').drop_duplicates('ev'); un2=pd.concat([un,A[(A.set=='T2')&(A.opened==False)]]).sort_values('D').drop_duplicates('ev'); un3=pd.concat([un,A[A.set=='T2']]).sort_values('D').drop_duplicates('ev'); r2h=pd.concat([A[A.set=='R2'],un]).sort_values('D').drop_duplicates('ev')
sets={'practice':A[A.set=='practice'],'seen 30-60':A[A.set=='seen'],'T2 (86)':A[A.set=='T2'],'T2 new only':A[(A.set=='T2')&(A.opened==False)],'T1':A[A.set=='T1'],'T1b':A[A.set=='T1b'],'T1+T1b':un,'T1+T1b+T2new':un2,'T1+T1b+T2 (their pool)':un3,'2nd half 2026 all':r2h,'ALL one bet per event':W}
N=20000
def sim(w,rt,rm,tilt=0.,N=N):
    "loss matrix sums under fair prices: chance of losing = 1-p (times value of money tilt); shared shocks per theme x end month (rt) and per end month (rm)"
    q=1-w.p.values
    if tilt: q=np.clip(1-w.p.values*(1+tilt*w.dte.values/365),0,1)
    th=norm.ppf(np.clip(q,1e-9,1)); g=pd.factorize(w.fine+'|'+w.endm)[0]; m=pd.factorize(w.endm)[0]; n=len(w); nl=np.zeros(N); gain=np.zeros(N); c=w.c.values; B=1000
    for k in range(0,N,B):
        F=rng.standard_normal((B,g.max()+1)); G_=rng.standard_normal((B,m.max()+1)); z=math.sqrt(rt)*F[:,g]+math.sqrt(rm)*G_[:,m]+math.sqrt(1-rt-rm)*rng.standard_normal((B,n)); l=z<th; nl[k:k+B]=l.sum(1); gain[k:k+B]=((~l)-c).mean(1)
    return nl,gain
def obs(w,K=N):
    "observed losses and gain; open questions drawn from their last price (no 1 cent taken off)"
    o=w.open.values; last=np.where(o,w.pay.values+.01,0); fx=w.lost.values[~o].sum(); payfx=w.pay.values[~o].sum(); lo=(rng.random((K,int(o.sum())))>last[o]).sum(1) if o.any() else np.zeros(K); return fx+lo,(payfx+o.sum()-lo-w.c.sum())/len(w)
print('fair-price test; p = chance under fair prices of as few losses / as much gain as seen')
rows=[]
for k,w in sets.items():
    ol,og=obs(w); out=[k,len(w),int(w.lost.sum()),round(ol.mean(),1),round((1-w.p).sum(),1),round(100*w.x.mean(),2),round(100*og.mean(),2)]
    for rt,rm in ((0,0),(.2,0),(.3,.05),(.5,.1)):
        nl,ga=sim(w,rt,rm); out+=[round(float(np.mean(nl<=ol)),4),round(float(np.mean(ga>=og-1e-12)),4)]
    nl,ga=sim(w,.3,.05,.045); out+=[round(float(np.mean(ga>=og-1e-12)),4),round(float(nl.mean()),1)]
    rows.append(out)
R=pd.DataFrame(rows,columns=['set','bets','lost','lost incl. exp. of open','implied','c/share marked','c/share open at last price','p loss ind','p gain ind','p loss .2','p gain .2','p loss .3/.05','p gain .3/.05','p loss .5/.1','p gain .5/.1','p gain .3/.05 +4.5%/y','fair losses with 4.5%/y']); pd.set_option('display.width',260); pd.set_option('display.max_columns',30); print(R.to_string()); R.to_csv(HERE+'null.csv',index=False)
# group resampling
def boot(w,key,B=20000,x=None):
    x=w.x.values if x is None else x; g=pd.factorize(key)[0]; m=g.max()+1; s=np.bincount(g,x,m); n=np.bincount(g,minlength=m).astype(float); r=np.empty(B)
    for k in range(0,B,2000): i=rng.integers(0,m,(2000,m)); r[k:k+2000]=s[i].sum(1)/n[i].sum(1)
    return r,m
print('\n90% range of cents a share by resampling whole groups (marked values: open = last trade less 1c)')
for k,w in sets.items():
    o=[f'{k:24s} n {len(w):4d} {100*w.x.mean():+.2f}c']
    for nm,key in (('single',np.arange(len(w))),('theme',w.fine),('end month',w.endm),('theme x month',w.fine+w.endm),('block x month',w.broad+w.endm)):
        if len(w)<5: continue
        r,m=boot(w,key); o.append(f'{nm}({m}): {100*np.quantile(r,.05):+.2f}..{100*np.quantile(r,.95):+.2f} P(<=0) {np.mean(r<=0):.3f}')
    # two-way cluster se (theme, month)
    x=w.x.values-w.x.mean(); f=lambda key: (pd.Series(x).groupby(np.asarray(key)).sum()**2).sum()
    v=f(w.fine)+f(w.endm)-f(w.fine+w.endm); se2=math.sqrt(max(v,0))/len(w); o.append(f'two-way se {100*se2:.2f}c -> 90% {100*(w.x.mean()-1.645*se2):+.2f}..{100*(w.x.mean()+1.645*se2):+.2f}'); print(' | '.join(o))
# how much do losses cluster? overdispersion of losses per theme x month against independent losses at the scaled rate
for k in ('practice','ALL one bet per event'):
    w=sets[k]; q=(1-w.p.values)*w.lost.sum()/(1-w.p).sum(); r=w.lost.values-q
    for nm,key in (('theme x month',w.fine+w.endm),('month',w.endm),('theme',w.fine)):
        s=(pd.Series(r).groupby(np.asarray(key)).sum()**2).sum(); s0=(q*(1-q)).sum(); print(k,nm,'variance of lost bets per group / independent',round(s/s0,2))
    t=w[w.lost]; print(t.groupby(['fine','endm']).size().sort_values(ascending=False).head(12).to_dict())
