exec(open('/work/mm/v2_check/luck/common.py').read())
from scipy.stats import norm
rng=np.random.default_rng(21); t0=time.time()
# 1. picked the way the second version was picked: the cell whose lost bets lie furthest below what prices implied (z); scored on the other half
C=pickle.load(open(HERE+'cells.pkl','rb')); allev=np.array(sorted({e for w in C.values() for e in w.ev})); ix={e:i for i,e in enumerate(allev)}; th={}; en={}
for w in C.values():
    for e,q,x in zip(w.ev,w.q,w.end): th.setdefault(e,fine(q,e)); en.setdefault(e,x)
thc=pd.factorize(pd.Series([th[e] for e in allev]))[0]; mon=pd.factorize(pd.to_datetime(pd.Series([en[e] for e in allev])-6*3600,unit='s').dt.strftime('%Y-%m'))[0]
CS={'all':None,'geo':{'geo'},'politics':{'politics'},'geo+politics':{'geo','politics'},'no geo':{'politics','culture','tech','other'},'no politics':{'geo','culture','tech','other'},'rest':{'culture','tech','other'}}
def fam(same_,cats_):
    F={}
    for (s,a,b,lo,hi),w in C.items():
        if s not in same_: continue
        e=np.array([ix[v] for v in w.ev])
        for k in cats_:
            m=np.ones(len(w),bool) if CS[k] is None else w.cat.isin(CS[k]).values
            if m.sum()>=60: F[s,a,b,lo,hi,k]=(e[m],(1-w.p).values[m],(w.pay<.5).values[m]*1.,(w.pay-w.c).values[m])
    return F
for nm,F in (('88 cells',fam((1,),('all',))),('wide family',fam((1,999),tuple(CS)))):
    K=list(F); zall=np.array([(q.sum()-l.sum())/math.sqrt((q*(1-q)).sum()) for e,q,l,x in F.values()]); print(nm,len(K),'the rule z',round(zall[K.index((1,30,120,.9,.985,'all'))],2),'rank',int((zall>zall[K.index((1,30,120,.9,.985,'all'))]+1e-9).sum())+1,'best',K[int(zall.argmax())],round(zall.max(),2))
    for kind in ('questions','themes','months'):
        o=[]
        for _ in range(300 if len(K)<200 else 150):
            m=rng.random(len(allev))<.5 if kind=='questions' else (rng.random(thc.max()+1)<.5)[thc] if kind=='themes' else (rng.random(mon.max()+1)<.5)[mon]
            best=None
            for k,(e,q,l,x) in F.items():
                a=m[e]
                if a.sum()<25 or (~a).sum()<15: continue
                z=(q[a].sum()-l[a].sum())/math.sqrt((q[a]*(1-q[a])).sum())
                if best is None or z>best[0]: best=(z,k,x[a].mean(),x[~a].mean(),l[a].sum()/q[a].sum(),l[~a].sum()/q[~a].sum(),(1-q)[a].mean())
            o.append(best)
        A_=np.array([[v[2],v[3],v[4],v[5]] for v in o]); print(f'   halves by {kind}: picked by z: {100*A_[:,0].mean():.2f}c -> {100*A_[:,1].mean():.2f}c, keeps {A_[:,1].mean()/A_[:,0].mean():.2f}; lost/implied {A_[:,2].mean():.2f} -> {A_[:,3].mean():.2f} (gain in lost bets keeps {(1-A_[:,3].mean())/(1-A_[:,2].mean()):.2f}); 10-90% of the other half {100*np.quantile(A_[:,1],.1):.2f}..{100*np.quantile(A_[:,1],.9):.2f}c; 30+ days picked {np.mean([v[1][1]>=30 for v in o]):.0%}',flush=True)
    # luck of the best of the family under fair prices
    mk={}; P=[]
    for (s,a,b,lo,hi,k),(e,q,l,x) in F.items(): P.append((e,norm.ppf(q),q.sum(),math.sqrt((q*(1-q)).sum())))
    best=[]; gt=pd.factorize(pd.Series(thc*1000+mon))[0]
    for _ in range(2000 if len(K)<200 else 800):
        z=math.sqrt(.2)*rng.standard_normal(gt.max()+1)[gt]+math.sqrt(.8)*rng.standard_normal(len(allev)); best.append(max((qs-(z[e]<t).sum())/s_ for e,t,qs,s_ in P))
    print(f'   best of the family under fair prices: 50/95/99% {np.round(np.quantile(best,[.5,.95,.99]),2)}, chance of 4.26 or more {np.mean(np.array(best)>=4.26):.4f}',round(time.time()-t0),'s',flush=True)
# 2. the general habit: lost/implied for all No prices .80-.995, by days ahead, and .90-.985 outside the picked windows
for a,b in ((7,14),(14,30),(30,60),(60,120)):
    q=sum((1-C[1,a,b,lo,hi].p).sum() for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995))); l=sum((C[1,a,b,lo,hi].pay<.5).sum() for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995))); print(f'all prices .80-.995, {a}-{b} days ahead: lost {int(l)} implied {q:.0f} ratio {l/q:.2f}')
