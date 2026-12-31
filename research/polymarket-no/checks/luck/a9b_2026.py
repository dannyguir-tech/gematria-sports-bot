# (B) model year: chance of losing = k x (1-price); shared shocks per theme and month of end; losses of one theme come on one day
import sys; sys.argv=['x']
exec(open('/work/mm/v2_check/luck/common.py').read())
import heapq; from scipy.stats import norm
W=pd.read_pickle(HERE+'all_once.pkl').sort_values(['D','ft']).reset_index(drop=True); rng=np.random.default_rng(9); em=pd.to_datetime(W.ft,unit='s').dt.to_period('M'); months=[m for m in sorted(em.unique()) if str(m)>='2026-01']; byM={m:np.flatnonzero((em==m).values) for m in months}; first={m:m.start_time.timestamp()/86400 for m in months}
ft=W.ft.values/86400; end=W.end.values/86400; p=W.p.values; c=W.c.values; th=pd.factorize(W.fine)[0]; rate=W.cat.map(RATE).values; single=W.fine.str.startswith('single').values
def year(k,stake,rho,worse=0.,K=16,cap=None):
    idx=[];sh=[]
    for j in range(K):
        m=months[rng.integers(len(months))]; i=byM[m]; idx.append(i); sh.append(np.full(len(i),j*30.4375-first[m]))
    idx=np.concatenate(idx); sh=np.concatenate(sh); f=ft[idx]+sh; e=end[idx]+sh; t=th[idx]; em_=(e//30.4375).astype(int); g=pd.factorize(t*1000+em_)[0]; n=len(idx)
    z=math.sqrt(rho)*rng.standard_normal(g.max()+1)[g]+math.sqrt(1-rho)*rng.standard_normal(n); q=np.clip(k*(1-p[idx]),1e-9,.999); lost=z<norm.ppf(q); u=rng.random(g.max()+1)[g]; lo=np.full(g.max()+1,1e9); np.minimum.at(lo,g,f); hi=np.zeros(g.max()+1); np.maximum.at(hi,g,e); day=np.clip(lo[g]+u*(hi-lo)[g],f+.5,np.maximum(e,f+.6)); cl=np.where(lost,day,e+.7)
    cc=c[idx]+worse; o=np.argsort(f,kind='stable'); cash=eq=1.; H=[]; S=np.zeros(520); nb=0; opn={}
    for j in o:
        while H and H[0][0]<=f[j]: x=heapq.heappop(H); cash+=x[1]; eq+=x[2]; opn[x[3]]-=1
        s=stake*eq
        if s>cash+1e-12: continue
        if cap and opn.get(t[j],0)>=cap and not single[idx[j]]: continue
        v=0. if lost[j] else s/cc[j]; cash-=s; heapq.heappush(H,(cl[j]+1,v,v-s,t[j])); opn[t[j]]=opn.get(t[j],0)+1; nb+=1; d=int(cl[j]); 
        if lost[j]:
            if d<520: S[d]-=s
        else:      # the win grows evenly over the days it is held
            a=int(f[j]); b=max(a+1,int(cl[j])); gain=(v-s)/(b-a); S[a:min(b,520)]+=gain
    x=(1+np.cumsum(S))[122:122+366]; x=x/x[0]; mr=x[30::30]/x[:-30:30][:len(x[30::30])]-1; return x[-1]-1,mr.min(),(x/np.maximum.accumulate(x)-1).min(),nb*12/16
def show(nm,o):
    o=np.array(o); y=100*o[:,0]; print(f'{nm}: year mean {y.mean():+.1f}%, 5/25/50/75/95% {np.round(np.quantile(y,[.05,.25,.5,.75,.95]),1)}, below 0: {np.mean(y<0):.0%}, below 4.5%: {np.mean(y<4.5):.0%} | worst month: average {100*o[:,1].mean():.1f}%, 1 year in 20 {100*np.quantile(o[:,1],.05):.1f}% | worst fall: average {100*o[:,2].mean():.1f}%, 1 in 20 {100*np.quantile(o[:,2],.05):.1f}%, 1 in 100 {100*np.quantile(o[:,2],.01):.1f}% | bets a year {o[:,3].mean():.0f}',flush=True); return o
if __name__=='__main__':
    t0=time.time(); N=600
    for k in (.46,.6,.7,.8,1.): show(f'k {k} stake 1% theme shock .2',[year(k,.01,.2) for _ in range(N)])
    for stake in (.02,.03):
        for k in (.46,.6,.8,1.): show(f'k {k} stake {stake:.0%} theme shock .2',[year(k,stake,.2) for _ in range(N)])
    show('k .6 stake 1% theme shock 0',[year(.6,.01,0.) for _ in range(N)]); show('k .6 stake 1% theme shock .5',[year(.6,.01,.5) for _ in range(N)]); show('k .6 stake 3% theme shock .5',[year(.6,.03,.5) for _ in range(N)])
    for w in (.005,.01): show(f'k .6 stake 1% theme shock .2, price {100*w:.1f}c worse',[year(.6,.01,.2,w) for _ in range(N)])
    print(round(time.time()-t0),'s')
