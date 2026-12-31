"whole pot in dollars: real price step, minimum order of 5 shares, room in the market, optional worse price; starts every month"
src=open('/work/mm/v2_check/tradable/ticktest.py').read().split("if __name__=='__main__':")[0]; exec(src)
import heapq
def room(T,i,D,L):
    t,bn,pn,sh,usd=T[i]; q=np.searchsorted(t,D,side='right'); z=np.searchsorted(t,D+86400,side='right'); s=slice(q,z); ns=np.where(bn[s],usd[s]/pn[s],usd[s]/np.maximum(1-pn[s],1e-6)); a=(bn[s]&(pn[s]<=L+1e-9))|((~bn[s])&(pn[s]<L-1e-9)); return float((ns[a]*L).sum())
def prep(mode):
    A=[]
    for tag,(M,Z,T,now) in S.items():
        for D,ev,cu,i,L,ft,fp,tk in ordr(M,Z,T,now,mode): A.append((D,ev,cu,i,L,ft,tag))
    return sorted(A)
def run(A,usd,t0,t1,stake=.01,slip=0.,once=False,minsh=5.,share=1.,close_at=None):
    "once: every first signal is bought at once at limit + slip; otherwise only test fills. Returns value path per day and counts"
    cash=eq=float(usd); H=[]; done=set(); day=None; B=[]; skip=0; small=0; nb=0
    for D,ev,cu,i,L,ft,tag in A:
        if D<t0 or D>=t1: continue
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev); M,Z,T,now=S[tag]; m=M[i]
        f=D if once else ft
        if f!=f: continue
        while H and H[0][0]<=f: x=heapq.heappop(H); cash+=x[1]; eq+=x[2]
        p=min(L+slip,.999); c=p+RATE[m['cat']]*p*(1-p); s=stake*eq; r=room(T,i,D,L)*share if not once else 1e12
        s=min(s,max(r,0)); need=minsh*c
        if s<need: small+=1; s=need
        if s>cash: skip+=1; continue
        pay=m['no'] if m['close'] else T[i][2][-1]-.01; tc=m['close'] or now; done.add(ev); cash-=s; sh=s/c; heapq.heappush(H,(tc+86400,sh*pay,sh*pay-s)); nb+=1; B.append((f,tc,s,sh,c,pay,i,tag,m['cat'],m['q'],ev))
    d0=int(t0//86400); d1=int(t1//86400); n=d1-d0+1; val=np.full(n,float(usd)); use=np.zeros(n); cnt=np.zeros(n); ends=(np.arange(d0,d1+1)+1)*86400.
    for f,tc,s,sh,c,pay,i,tag,*_ in B:
        a=int(f//86400)-d0; b=min(max(a+1,int(tc//86400)-d0+1),n); T=S[tag][2]; t,bn,pn=T[i][:3]; q=pn[np.maximum(np.searchsorted(t,ends[a:b],side='right')-1,0)]; val[a:b]+=sh*q-s; val[b:]+=sh*pay-s; use[a:b]+=s; cnt[a:b]+=1
    return val,use,cnt,B,skip,small
def stat(o,usd):
    v,u,c,B,sk,sm=o; y=v[-1]/v[0]-1 if len(v) else 0; dd=(v/np.maximum.accumulate(v)-1).min(); return v[-1]/usd-1,dd,(u/v).mean(),c.mean(),len(B),sk,sm
if __name__=='__main__':
    U,Tst=prep('up'),prep('test'); pickle.dump((U,Tst),open('prep.pkl','wb')); day=lambda s: calendar.timegm(tuple(int(x) for x in s.split('-'))+(0,0,0))
    E=day('2026-12-31')
    print('one long run 2025-01-01 .. 2026-12-30 (2 years), a year:')
    for nm,A,kw in (('as claimed (test price step)',Tst,{}),('real price step',U,{}),('real step, buy at once +0.4c',U,dict(once=True,slip=.004)),('real step, buy at once +0.8c',U,dict(once=True,slip=.008))):
        for usd in (500,2000,10000,20000):
            o=run(A,usd,day('2025-01-01'),E,**kw); s=stat(o,usd); print(f'  {nm:32s} ${usd:6d}: {100*((1+s[0])**.5-1):+.1f}% a year, worst fall {100*s[1]:.1f}%, in use {s[2]:.0%}, open at once {s[3]:.0f}, bets {s[4]}, skipped for lack of cash {s[5]}, at the 5-share minimum {s[6]}')
    print('12-month results by start month (real step, fills as in the test):')
    st=[f'{y}-{m:02d}-01' for y in (2024,2025) for m in range(1,13)]+['2026-01-01']
    for usd in (500,2000,10000,20000):
        r=[]
        for a in st:
            t0=day(a); s=stat(run(U,usd,t0,min(t0+365*86400,E)),usd); r.append((a[:7],s))
        x=np.array([z[1][0] for z in r])*100; dd=np.array([z[1][1] for z in r])*100; us=np.array([z[1][2] for z in r])*100; print(f'  ${usd}: '+' '.join(f'{a[2:]}:{v:+.1f}' for (a,_),v in zip(r,x))); print(f'     starts 2025 and later: mean {x[12:].mean():+.1f}%, min {x[12:].min():+.1f}, max {x[12:].max():+.1f}; worst fall {dd[12:].min():.1f}%; in use {us[12:].mean():.0f}%',flush=True)
