# own whole-pot bookkeeping
exec(open('/work/mm/v2_check/critic/k2.py').read())
import heapq
def day(s): return calendar.timegm(time.strptime(s,'%Y-%m-%d'))
tq,Rf=pickle.load(open(C+'refresh.pkl','rb'))
def bidnow(i):
    m=Rf.get(int(i))
    if m is None: return None
    if m['closed']: return float(json.loads(m['outcomePrices'])[1])
    return 1-float(m['bestAsk'] if m['bestAsk'] is not None else 1.)
def ends_at(now): return int(now//DAY)
def pot(O,M,T,now,stake=.01,start=None,retry=True,base='settled',endmark='last',interest=0.,drop=None,j_from=None,cap=None,theme=None,lag=1.):
    """walks through the signals in time. stake = share of the money per bet (base settled: start money plus realised results; marked: also open bets at the last trade).
    retry True = a bet that finds no cash may come back on a later day (frozen script); False = it is gone. drop = (rng, share missed). returns daily value from the first day, info"""
    cash=1.; eq=1.; H=[]; done=set(); tried=set(); dday=None; B=[]; nocash=0; lastint=None
    for D,ev,_,i,LM,f,pp,p in O:
        if start is not None and D<start: continue
        if D!=dday: dday=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if f!=f: continue
        while H and H[0][0]<=f: x=heapq.heappop(H); cash+=x[1]; eq+=x[2]
        if drop is not None and drop[0].random()<drop[1]: done.add(ev); continue
        m=M[i]; c=pp+RATE[m['cat']]*pp*(1-pp)
        e_=eq
        if base=='marked':
            e_=cash
            for (tc,v,g_,k,s0,c0) in H: t=T[k][0]; q=T[k][2][max(int(np.searchsorted(t,f,side='right'))-1,0)]; e_+=s0/c0*q
        s=stake*e_
        if s>cash+1e-12:
            nocash+=1
            if not retry: done.add(ev)
            continue
        if m['close']: pay,tc=m['no'],m['close']
        else:
            pay=T[i][2][-1]-.01; tc=now
            if endmark=='bid' and bidnow(i) is not None: pay=bidnow(i)
        done.add(ev); cash-=s; v=s*pay/c; heapq.heappush(H,(tc+lag*DAY,v,v-s,i,s,c)); B.append((i,ev,D,f,c,pay,s,tc,pp,not m['close']))
    if not B: return None
    j0=int(min(b[3] for b in B)//DAY) if j_from is None else j_from; k1=max(int(max(b[7] for b in B)//DAY),int(now//DAY)); n=k1-j0+1; v=np.ones(n); dep=np.zeros(n); e=(np.arange(j0,k1+1)+1)*DAY; op=np.zeros(n)
    for i,ev,D,f,c,pay,s,tc,pp,o in B:
        a=int(f//DAY)-j0; b=max(a,int(tc//DAY)-j0); t,bn,pn=T[i][:3]; q=pn[np.maximum(np.searchsorted(t,e[a:b],side='right')-1,0)]; v[a:b]+=s*(q/c-1); v[b:]+=s*(pay/c-1); dep[a:b]+=s; op[a:b]+=1
    if interest:                                                    # idle cash earns the dollar rate (simple, added on top)
        v=v+np.cumsum(np.maximum(v-dep,0)*interest/365)
    return dict(v=v,dep=dep,op=op,j0=j0,B=B,nocash=nocash)
def stats(P,a=None,b=None):
    v=P['v']; j0=P['j0']; d=np.arange(j0,j0+len(v)); r=v/np.r_[1.,v[:-1]]-1
    if a: k=(d>=day(a)//DAY)&(d<=day(b)//DAY); r=r[k]
    if not len(r): return dict(total=0.,year=0.,fall=0.,n=0)
    e=np.cumprod(1+r); n=len(r); return dict(total=e[-1]-1,year=e[-1]**(365/n)-1 if n else np.nan,fall=(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min(),n=n)
HALF=(('24H1','2024-01-01','2024-06-30'),('24H2','2024-07-01','2024-12-31'),('25H1','2025-01-01','2025-06-30'),('25H2','2025-07-01','2025-12-31'),('26H1','2026-01-01','2026-06-30'),('26H2','2026-07-01','2026-12-31'))
def show(nm,P):
    s=stats(P); B=P['B']; h=' '.join(f"{k}:{100*stats(P,a,b)['total']:+.1f}" for k,a,b in HALF); x=stats(P,'2026-07-01','2026-12-31'); u=(P['dep']/P['v']); print(f"{nm:66s} bets {len(B):4d} lost {sum(b[5]<.5 for b in B):2d} no cash {P['nocash']:3d} | {100*s['year']:.1f}% a year, worst fall {100*s['fall']:.1f}%, in use {100*u.mean():.0f}%, most open {int(P['op'].max())} | Jul-Dec 2026 {100*x['total']:+.2f}% (fall {100*x['fall']:.1f}%) | {h}",flush=True)
