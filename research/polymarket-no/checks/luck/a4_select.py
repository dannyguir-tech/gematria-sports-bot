exec(open('/work/mm/v2_check/luck/common.py').read())
rng=np.random.default_rng(11); C=pickle.load(open(HERE+'cells.pkl','rb')); t0=time.time()
allev=np.array(sorted({e for w in C.values() for e in w.ev})); ix={e:i for i,e in enumerate(allev)}; th={}; en={}; ft={}
for w in C.values():
    for e,q,x,f in zip(w.ev,w.q,w.end,w.ft): th.setdefault(e,fine(q,e)); en.setdefault(e,x); ft[e]=min(ft.get(e,9e18),f)
thc=pd.factorize(pd.Series([th[e] for e in allev]))[0]; mon=pd.factorize(pd.to_datetime(pd.Series([en[e] for e in allev])-6*3600,unit='s').dt.strftime('%Y-%m'))[0]; first=np.array([ft[e] for e in allev])
CATS_={'all':None,'geo':{'geo'},'politics':{'politics'},'geo+politics':{'geo','politics'},'no geo':{'politics','culture','tech','other'},'no politics':{'geo','culture','tech','other'},'culture+tech+other':{'culture','tech','other'}}
def fam(same_,cats_):
    F={}
    for (s,a,b,lo,hi),w in C.items():
        if s not in same_: continue
        e=np.array([ix[v] for v in w.ev]); x=(w.pay-w.c).values; d=np.maximum((w.close-w.ft).values/86400,1); r=(w.pay/w.c-1).values
        for k in cats_:
            m=np.ones(len(w),bool) if CATS_[k] is None else w.cat.isin(CATS_[k]).values
            if m.sum()>=60: F[s,a,b,lo,hi,k]=(e[m],x[m],d[m],r[m])
    return F
def crit(F,mask,nmin):
    "for each variant: n, cents a share, t, per year on the money in use, in the half given by mask"
    o=np.full((len(F),4),np.nan)
    for j,(e,x,d,r) in enumerate(F.values()):
        m=mask[e]; n=int(m.sum())
        if n<nmin: continue
        y=x[m]; o[j]=(n,y.mean(),y.mean()/(max(y.std(ddof=1),.03)/math.sqrt(n)),r[m].sum()/d[m].sum()*365)
    return o
def halves_(kind,n):
    E=len(allev)
    for _ in range(n):
        if kind=='questions': yield rng.random(E)<.5
        elif kind=='themes': g=rng.random(thc.max()+1)<.5; yield g[thc]
        elif kind=='months': g=rng.random(mon.max()+1)<.5; yield g[mon]
keys88=None
for name,F in (('88 cells (11 windows x 8 bands)',fam((1,),('all',))),(f'wide family (x lists in/out x 7 category sets)',fam((1,999),tuple(CATS_)))):
    K=list(F); print(f'== {name}: variants {len(K)}'); mine=K.index((1,30,120,.9,.985,'all'))
    full=crit(F,np.ones(len(allev),bool),30); print('   on all practice: best by cents',K[int(np.nanargmax(full[:,1]))],np.round(100*np.nanmax(full[:,1]),2),'| best by t',K[int(np.nanargmax(full[:,2]))],'c',round(100*full[int(np.nanargmax(full[:,2])),1],2),'t',round(np.nanmax(full[:,2]),1),'| best by % a year',K[int(np.nanargmax(full[:,3]))],round(100*np.nanmax(full[:,3]),1),'| the rule: c',round(100*full[mine,1],2),'t',round(full[mine,2],1),'% a year',round(100*full[mine,3],1),'rank by t',int((full[:,2]>full[mine,2]).sum())+1,'by cents',int((full[:,1]>full[mine,1]).sum())+1)
    for kind in ('questions','themes','months'):
        acc={c:[] for c in ('cents','t','% a year')}
        for mask in halves_(kind,300 if len(K)<200 else 120):
            a,b=crit(F,mask,25),crit(F,~mask,15)
            for c,col in (('cents',1),('t',2),('% a year',3)):
                v=np.where(np.isnan(b[:,1]),np.nan,a[:,col]); j=int(np.nanargmax(v)); acc[c].append((a[j,1],b[j,1],a[j,3],b[j,3],K[j][1]>=30))
        print(f'   halves by {kind:9s}',' | '.join(f'picked by {c}: in {100*np.mean([x[0] for x in v]):.2f}c -> other half {100*np.mean([x[1] for x in v]):.2f}c (keeps {np.mean([x[1] for x in v])/np.mean([x[0] for x in v]):.2f}); 10-90% {100*np.quantile([x[1] for x in v],.1):.2f}..{100*np.quantile([x[1] for x in v],.9):.2f}; % a year {100*np.mean([x[2] for x in v]):.0f}->{100*np.mean([x[3] for x in v]):.0f}; picks 30+ days {np.mean([x[4] for x in v]):.0%}' for c,v in acc.items()),flush=True)
    # by time: choose on the first part (settled before the cut), score on entries after the cut
    for cut in ('2025-01-01','2025-07-01','2025-10-01','2026-01-01'):
        t=pd.Timestamp(cut).timestamp(); o=[]
        for c,col in (('cents',1),('t',2),('% a year',3)):
            a=crit(F,np.array([en[e]<t for e in allev]),25); b=crit(F,first>=t,15); v=np.where(np.isnan(b[:,1]),np.nan,a[:,col]); j=int(np.nanargmax(v)); o.append(f'by {c}: {K[j]} in {100*a[j,1]:.2f}c -> later {100*b[j,1]:.2f}c (n {int(b[j,0])})')
        print(f'   chosen on questions that ended before {cut}, scored on later ones:',' | '.join(o),'| the rule itself before/after',f'{100*a[mine,1]:.2f}/{100*b[mine,1]:.2f}')
print(round(time.time()-t0),'s')
# best of many under fair prices: chance that luck alone gives a best cell / the rule as good as seen
print('== fair prices, whole table simulated (one random number per question and theme shock .2)')
from scipy.stats import norm
U=[(k,w) for k,w in C.items()]; mk=np.array(sorted({m for _,w in U for m in w.market})); mx={m:i for i,m in enumerate(mk)}; mth={}
for _,w in U:
    for m,q,e in zip(w.market,w.q,w.ev): mth.setdefault(m,fine(q,e)+str(int(en[e]//(30*86400))))
gt=pd.factorize(pd.Series([mth[m] for m in mk]))[0]; P=[]
for k,w in U:
    P.append((np.array([mx[m] for m in w.market]),norm.ppf(1-w.p.values),w.c.values,(w.pay-w.c).values))
real=np.array([x.mean()/(max(x.std(ddof=1),.03)/math.sqrt(len(x))) for _,_,_,x in P]); q0=np.array([(1-w.p).sum() for _,w in U]); l0=np.array([(w.pay<.5).sum() for _,w in U]); s0=np.array([math.sqrt(((1-w.p)*w.p).sum()) for _,w in U]); zreal=(q0-l0)/s0; i88=[i for i,(k,_) in enumerate(U) if k[0]==1]; me=[i for i,(k,_) in enumerate(U) if k==(1,30,120,.9,.985)][0]
print('   z (implied minus lost, in standard deviations) of the rule',round(zreal[me],2),'best of the 88',round(zreal[i88].max(),2),U[i88[int(np.argmax(zreal[i88]))]][0])
for rt in (0,.2,.4):
    best=[];mez=[]
    for s in range(3000):
        z=math.sqrt(rt)*rng.standard_normal(gt.max()+1)[gt]+math.sqrt(1-rt)*rng.standard_normal(len(mk)); zz=np.array([(q0[i]-(z[P[i][0]]<P[i][1]).sum())/s0[i] for i in i88]); best.append(zz.max()); mez.append(zz[i88.index(me)])
    best=np.array(best); print(f'   theme shock {rt}: best of 88 under fair prices, 50/95/99%: {np.round(np.quantile(best,[.5,.95,.99]),2)}; chance that the best of 88 reaches the rule\'s {zreal[me]:.2f}: {np.mean(best>=zreal[me]):.4f}, that the rule alone does: {np.mean(np.array(mez)>=zreal[me]):.4f}',flush=True)
print(round(time.time()-t0),'s')
