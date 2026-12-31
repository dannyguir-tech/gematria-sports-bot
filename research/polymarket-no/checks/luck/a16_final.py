exec(open('/work/mm/v2_check/luck/pot.py').read())
from scipy.stats import norm
rng=np.random.default_rng(77); t0=time.time(); A=pd.read_pickle(HERE+'tab.pkl'); tt,R_=pickle.load(open(HERE+'refresh.pkl','rb'))
def fresh(i,p):
    m=R_.get(int(i)); return p+.01 if m is None or m.get('bestAsk') is None else 1-(float(m.get('bestBid') or 0)+float(m['bestAsk']))/2
for w in (A,W): w['now']=[fresh(i,p) if o else p for i,o,p in zip(w.market,w.open,w.pay)]; w['y']=w.now-w.c
new=A[(A.set=='T2')&(A.opened==False)]; un=pd.concat([A[A.set=='T1'],A[A.set=='T1b']]).sort_values('D').drop_duplicates('ev'); un2=pd.concat([un,new]).sort_values('D').drop_duplicates('ev'); r2h=pd.concat([A[A.set=='R2'],un]).sort_values('D').drop_duplicates('ev'); un3=pd.concat([un,A[A.set=='T2']]).sort_values('D').drop_duplicates('ev')
sets={'practice':A[A.set=='practice'],'T2 all 86':A[A.set=='T2'],'T2 new 16':new,'T1':A[A.set=='T1'],'T1b':A[A.set=='T1b'],'T1+T1b':un,'T1+T1b+T2new':un2,'their pool (315)':un3,'Jul-Dec 2026 all':r2h,'ALL since 2024':W}
def sim(w,rt,rm,N=20000,k=1.):
    th=norm.ppf(np.clip(k*(1-w.p.values),1e-9,1)); g=pd.factorize(w.fine+'|'+w.endm)[0]; m=pd.factorize(w.endm)[0]; n=len(w); nl=np.zeros(N); var=np.zeros(N); q=norm.cdf(th)
    for a in range(0,N,1000):
        l=(math.sqrt(rt)*rng.standard_normal((1000,g.max()+1))[:,g]+math.sqrt(rm)*rng.standard_normal((1000,m.max()+1))[:,m]+math.sqrt(1-rt-rm)*rng.standard_normal((1000,n)))<th; nl[a:a+1000]=l.sum(1)
        r=l-q; G=np.zeros((1000,g.max()+1)); 
        for j in range(n): G[:,g[j]]+=r[:,j]
        var[a:a+1000]=(G**2).sum(1)/(q*(1-q)).sum()
    return nl,var
def boot(w,key,B=20000):
    x=w.y.values; g=pd.factorize(key)[0]; m=g.max()+1; s=np.bincount(g,x,m); n=np.bincount(g,minlength=m).astype(float); r=np.empty(B)
    for k in range(0,B,2000): i=rng.integers(0,m,(2000,m)); r[k:k+2000]=s[i].sum(1)/n[i].sum(1)
    return r
print('open questions valued at the middle of the order book of 01:56 UTC'); out=[]
for k,w in sets.items():
    o=w.open.values; ob=w.lost.values[~o].sum()+((rng.random((20000,int(o.sum())))>w.now.values[o]).sum(1) if o.any() else 0); ps=[]
    for rt,rm in ((0,0),(.2,0),(.3,.05)): nl,_=sim(w,rt,rm); ps.append(np.mean(nl<=ob))
    b=[boot(w,key) for key in (np.arange(len(w)),w.fine,w.fine+w.endm)]; tv=(w.c*.045*w.held/365).mean()
    out.append((k,len(w),int(w.lost.sum()),round(w.lost.sum()+(1-w.now[w.open]).sum(),1),round((1-w.p).sum(),1),round((w.lost.sum()+(1-w.now[w.open]).sum())/(1-w.p).sum(),2),round(100*w.y.mean(),2),*[f'{100*np.quantile(z,.05):+.1f}..{100*np.quantile(z,.95):+.1f}' for z in b],*[round(p,4) for p in ps],round(100*tv,2),round(float(np.mean(b[2]<=tv)),3)))
T=pd.DataFrame(out,columns='set bets lost lost+exp implied ratio c/share 90%single 90%theme 90%themeXmonth p_ind p_shock.2 p_shock.3+.05 timevalue P(below_timevalue)'.split()); print(T.to_string()); T.to_csv(HERE+'null_fresh.csv',index=False); print(round(time.time()-t0),'s',flush=True)
w=sets['practice']; print('how strongly do losses come together? seen 1.04 (practice, theme x month). Expected:',{f'{rt}/{rm}':[round(x,2) for x in (lambda v:(v.mean(),np.quantile(v,.05),np.quantile(v,.95)))(sim(w,rt,rm,2000,.46)[1])] for rt,rm in ((0,0),(.2,0),(.3,.05),(.5,.1))})
# drop one theme at a time; year-end group against the rest
a=W; print('without one theme, lowest gain',sorted((round(100*a[a.fine!=f].y.mean(),2),f) for f in a.fine.value_counts().index[:15])[:3]); d=pd.to_datetime(a.end-6*3600,unit='s'); ye=(d.dt.month==12)&(d.dt.day>=30); print('ends Dec 30-31:',len(a[ye]),'lost',int(a[ye].lost.sum()),'implied',round((1-a.p[ye]).sum(),1),round(100*a[ye].y.mean(),2),'c | other days',len(a[~ye]),'lost',int(a[~ye].lost.sum()),'implied',round((1-a.p[~ye]).sum(),1),round(100*a[~ye].y.mean(),2),'c')
# three-year histories from whole months drawn at random: worst rolling 12 months
em=pd.to_datetime(W.ft,unit='s').dt.to_period('M'); months=sorted(em.unique()); byM={m:np.flatnonzero((em==m).values) for m in months}; first={m:int(m.start_time.timestamp()//86400) for m in months}
def draw(K):
    idx=[];sh=[]
    for k in range(K): m=months[rng.integers(len(months))]; i=byM[m]; idx.append(i); sh.append(np.full(len(i),int(round(k*30.4375))-first[m]))
    return np.concatenate(idx),np.concatenate(sh)
for stake in (.01,.02,.03):
    o=[]
    for _ in range(250):
        idx,sh=draw(40); e,A_,T0=run(idx,sh,stake,T0=0,T1=122+3*365+2); x=e[122:]; m=x[30::30]/x[:-30:30][:len(x[30::30])]-1; r=x[365:]/x[:-365]-1; o.append((m.min(),r.min(),(x/np.maximum.accumulate(x)-1).min()))
    o=100*np.array(o); print(f'three years drawn from whole months, stake {stake:.0%}: worst month average {o[:,0].mean():.1f}%, 1 in 20 {np.quantile(o[:,0],.05):.1f}% | worst 12 months average {o[:,1].mean():+.1f}%, 1 in 20 {np.quantile(o[:,1],.05):+.1f}% | worst fall average {o[:,2].mean():.1f}%, 1 in 20 {np.quantile(o[:,2],.05):.1f}%',flush=True)
print(round(time.time()-t0),'s')
