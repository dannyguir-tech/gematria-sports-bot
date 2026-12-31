# one-year results of the whole pot: (A) real entry months drawn at random with their real results and price paths, (B) model: loss chance = k x (1-price), theme shocks, for several k and stakes
exec(open('/work/mm/v2_check/luck/pot.py').read())
from scipy.stats import norm
rng=np.random.default_rng(5); t0=time.time(); em=pd.to_datetime(W.ft,unit='s').dt.to_period('M'); months=sorted(em.unique()); byM={m:np.flatnonzero((em==m).values) for m in months}; first={m:int(m.start_time.timestamp()//86400) for m in months}
print('bets entered per month',{str(m):len(v) for m,v in byM.items()})
def dd(e): return (e/np.maximum.accumulate(e)-1).min()
def draw(pool,K=16):
    idx=[];sh=[]
    for k in range(K):
        m=pool[rng.integers(len(pool))]; i=byM[m]; idx.append(i); sh.append(np.full(len(i),int(round(k*30.4375))-first[m]))
    return np.concatenate(idx),np.concatenate(sh)
def yearstats(e):
    # e = equity by day from day 0; warm-up 4 months; then 365 days
    a=122; x=e[a:a+366]; x=x/x[0]; mr=x[30::30]/x[:-30:30][:len(x[30::30])]-1; return x[-1]-1,mr.min(),dd(x)
print('== A: real months drawn at random (16 months, first 4 = start-up), results and daily values as they really were')
last24=[m for m in months if str(m)>='2025-01']; 
for nm,pool in (('all 36 months',months),('last 24 months',last24)):
    for stake in (.01,.02,.03):
        o=[]
        for _ in range(500):
            idx,sh=draw(pool); e,A_,T0=run(idx,sh,stake,T0=0,T1=500); o.append(yearstats(e))
        o=np.array(o)*100; print(f'{nm}, stake {stake:.0%}: year mean {o[:,0].mean():+.1f}%, 5/50/95% {np.round(np.quantile(o[:,0],[.05,.5,.95]),1)}, below 0: {np.mean(o[:,0]<0):.0%}, below 4.5%: {np.mean(o[:,0]<4.5):.0%} | worst month of the year, average {o[:,1].mean():.1f}%, 5% case {np.quantile(o[:,1],.05):.1f}% | worst fall average {o[:,2].mean():.1f}%, 5% case {np.quantile(o[:,2],.05):.1f}%, 1% case {np.quantile(o[:,2],.01):.1f}%',flush=True)
print(round(time.time()-t0),'s')
