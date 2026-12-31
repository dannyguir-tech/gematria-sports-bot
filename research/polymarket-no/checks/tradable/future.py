"12-month results of a fresh 2,000 dollar pot when the true share of losses is k times what the prices imply (history 0.46); real flow, real price step, losses added at random, some of them together by theme"
exec(open('/work/mm/v2_check/tradable/sim.py').read().split("\nif __name__=='__main__':")[0])
import re,heapq
O_='/work/mm/v2_check/tradable/'; U,Tst=pickle.load(open(O_+'prep.pkl','rb')); rng=np.random.default_rng(3)
th=[r'iran|israel|houthi|hezbollah|lebanon|gaza|hormuz|khamenei|hamas|netanyahu|aden|ben gurion|kharg|saudi|syria|yemen|qatar',r'cuba|canel|castro|venezuela|maduro|machado',r'russia|ukrain|putin|zelensk|kostyan|crimea|nato|oleksi|donetsk|kyiv',r'china|taiwan|xi jinping|cheng li',r'trump|hegseth|rubio|bondi|impeach|vance|patel|gabbard|us troops|government shutdown|insurrection|supreme court|epstein']
def theme(q):
    q=q.lower(); return next((j for j,p in enumerate(th) if re.search(p,q)),9)
C=[]
for D,ev,cu,i,L,ft,tag in U:
    if ft!=ft: continue
    M,Z,T,now=S[tag]; m=M[i]; op=not m['close']; C.append((D,ev,i,L,ft,L+RATE[m['cat']]*L*(1-L),m['close'] or now+86400*.2,m['no'] if not op else np.nan,T[i][2][-1],theme(m['q']),tag))
print('filled orders',len(C)); from scipy.stats import norm
def year(t0,k,rho=.2,k0=.46,stake=.01,t1=None,worse=0.):
    "k None = as it really was (open questions at last trade less 1 cent)"
    t1=t1 or t0+365*86400; cash=eq=1.; H=[]; done=set(); nb=0; dd=None; Zs={}; path=[]
    for D,ev,i,L,ft,c,tc,pay,last,t,tag in C:
        if D<t0 or D>=t1 or ev in done: continue
        while H and H[0][0]<=ft: x=heapq.heappop(H); cash+=x[1]; eq+=x[2]; path.append((x[0],eq))
        s=stake*eq
        if s>cash: continue
        cc=c+worse
        if k is None: v=(last-.01 if pay!=pay else pay)
        else:
            g=(t,int(tc//(30*86400))) if t<9 else (ev,0); z0=Zs.setdefault(g,rng.standard_normal()); z=math.sqrt(rho)*z0+math.sqrt(1-rho)*rng.standard_normal(); v=0. if z<norm.ppf(min(max(k*(1-L),1e-6),.99)) else 1.
        done.add(ev); cash-=s; heapq.heappush(H,(tc+86400,s/cc*v,s/cc*v-s)); nb+=1
    # positions still open at the end of the year: valued at cost plus nothing
    while H: x=heapq.heappop(H); eq+=x[2] if x[0]<=t1 else 0.; path.append((x[0],eq))
    e=np.array([1.]+[p for _,p in path]); return eq-1,(e/np.maximum.accumulate(e)-1).min(),nb
day=lambda y,m: calendar.timegm((y,m,1,0,0,0)); st=[day(2025,m) for m in range(1,13)]
r=[year(a,None) for a in st]; print('as it was, settled results only:',' '.join(f'{100*x[0]:+.1f}' for x in r),'mean',f'{100*np.mean([x[0] for x in r]):+.1f}%','bets',round(np.mean([x[2] for x in r])))
for k in (.46,.6,.75,.9,1.):
    o=np.array([year(a,k) for a in st for _ in range(40)])*[100,100,1]; y=o[:,0]; print(f'losses = {k:.2f} x implied: year mean {y.mean():+.1f}%, 5/25/50/75/95% {np.round(np.quantile(y,[.05,.25,.5,.75,.95]),1)}, below 0 {np.mean(y<0):.0%}, below 4.5% {np.mean(y<4.5):.0%}; worst fall (settled money) mean {o[:,1].mean():.1f}%, 1 in 20 {np.quantile(o[:,1],.05):.1f}%, 1 in 100 {np.quantile(o[:,1],.01):.1f}%; bets {o[:,2].mean():.0f}',flush=True)
for w in (.003,.005): o=np.array([year(a,.6,worse=w) for a in st for _ in range(30)])*[100,100,1]; print(f'0.60 x implied and {100*w:.1f}c worse price: year mean {o[:,0].mean():+.1f}%')
o=np.array([year(a,.6,rho=.5) for a in st for _ in range(40)])*[100,100,1]; print(f'0.60, themes strongly tied: mean {o[:,0].mean():+.1f}%, 5% case {np.quantile(o[:,0],.05):.1f}%, worst fall 1 in 20 {np.quantile(o[:,1],.05):.1f}%, 1 in 100 {np.quantile(o[:,1],.01):.1f}%')
