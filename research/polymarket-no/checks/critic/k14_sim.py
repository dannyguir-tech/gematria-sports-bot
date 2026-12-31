# one year for a new starter: real signals of 2025-26, outcomes drawn anew with loss chance k x (1 - last price); k unknown; losses tied together by theme
exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
sys.path.insert(0,CH+'luck'); from themes import fine,broad
from scipy.stats import norm
S=loadall(); now=S['T1b'][3]; M,Z,T=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); OS=pickle.load(open(C+'osets.pkl','rb'))
class Flow:
    def __init__(s,O):
        s.O=[o for o in O if o[5]==o[5]]; n=len(s.O); s.D=np.array([o[0] for o in s.O]); s.ev=[o[1] for o in s.O]; s.i=[o[3] for o in s.O]; s.f=np.array([o[5] for o in s.O]); s.p=np.array([o[6] for o in s.O]); s.last=np.array([o[7] for o in s.O]); s.c=np.array([p+RATE[M[i]['cat']]*p*(1-p) for p,i in zip(s.p,s.i)])
        s.tc=np.array([M[i]['close'] or M[i]['end']+DAY*.4 for i in s.i]); s.end=np.array([M[i]['end'] for i in s.i]); th={}; s.th=np.array([th.setdefault(broad(fine(M[i]['q'],e)) if broad(fine(M[i]['q'],e)) else fine(M[i]['q'],e),len(th)) for i,e in zip(s.i,s.ev)]); s.names=list(th); s.real=np.array([M[i]['no'] if M[i]['close'] else 1. for i in s.i]); s.path={}
        for i in set(s.i): t,bn,pn=T[i][:3]; a=int(t[0]//DAY); b=int((M[i]['close'] or now)//DAY); e=(np.arange(a,b+1)+1)*DAY; s.path[i]=(a,pn[np.maximum(np.searchsorted(t,e,side='right')-1,0)])
def year(F,t0,k,rng,rt=.25,rm=.05,stake=.01,days=365,worse=0.,forced=None):
    "daily value of one new pot; k None = as it really went"
    a=int(np.searchsorted(F.D,t0)); b=int(np.searchsorted(F.D,t0+days*DAY)); j0=int(t0//DAY); v=np.ones(days+1); cash=eq=1.; H=[]; done=set(); zt={}; zm={}; dep=np.zeros(days+1); nb=nl=0
    for x in range(a,b):
        e=F.ev[x]
        if e in done: continue
        f=F.f[x]
        while H and H[0][0]<=f: h=heapq.heappop(H); cash+=h[1]; eq+=h[2]
        s=stake*eq
        if s>cash+1e-12: continue
        done.add(e); i=F.i[x]; c=F.c[x]+worse; tc=F.tc[x]
        if k is None: pay=F.real[x]; tl=tc
        else:
            m=int(tc//(91*DAY)); g=(F.th[x],m); z=math.sqrt(rt)*zt.setdefault(g,rng.standard_normal())+math.sqrt(rm)*zm.setdefault(m,rng.standard_normal())+math.sqrt(1-rt-rm)*rng.standard_normal(); lost=z<norm.ppf(min(max(k*(1-F.last[x]),1e-7),.99)); pay=0. if lost else 1.
            tl=f+rng.random()*(tc-f) if lost else tc                        # a lost question is decided at some moment on the way
        nb+=1; nl+=pay<.5; cash-=s; heapq.heappush(H,(tl+DAY,s*pay/c,s*pay/c-s)); A=int(f//DAY)-j0; B=max(A,int(tl//DAY)-j0); B2=min(B,days+1)
        if B2>A:
            p0,pa=F.path[i]; q=pa[np.clip(np.arange(A,B2)+j0-p0,0,len(pa)-1)]
            if k is not None: q=np.maximum(q,.5) if F.real[x]<.5 else q     # price path of a question that really was lost is not used for a simulated win
            v[A:B2]+=s*(q/c-1); dep[A:B2]+=s
        if B<days+1: v[B:]+=s*(pay/c-1)
    return v,nb,nl,dep
def fall(v): return (v/np.maximum.accumulate(v)-1).min()
if __name__=='__main__':
    t0_=time.time(); starts=[calendar.timegm((2025,m,1,0,0,0)) for m in range(1,13)]+[calendar.timegm((2026,1,1,0,0,0))]
    print('themes',len(Flow(OS['claimed entry']).names))
    for nm,worse in (('real step, resting order',0.),('real step, resting order',.003),('bought at once at the careful price',0.),('HARSH (1c step, two later orders, +0.5c)',0.)):
        F=Flow(OS[nm]); r=[year(F,a,None,None) for a in starts]; print(f"== {nm}{' and 0.3c worse' if worse else ''} | as it went: 12 months middle {100*np.median([x[0][-1]-1 for x in r]):+.1f}% bets {np.mean([x[1] for x in r]):.0f} lost {np.mean([x[2] for x in r]):.1f} in use {100*np.mean([ (x[3]/x[0]).mean() for x in r]):.0f}%")
        for lab,kf in (('k .45 (practice goes on)',lambda g:.45),('k .60',lambda g:.6),('k .75',lambda g:.75),('k 1 (prices fair)',lambda g:1.),('k unknown: middle .57, 90% range .36-.87',lambda g:float(np.exp(g.normal(math.log(.57),.27))))):
            g=np.random.default_rng(11); o=np.array([(lambda z:(z[0][-1]-1,fall(z[0]),z[1],z[2]))(year(F,starts[j%13],kf(g),g,worse=worse)) for j in range(390 if lab[:9]!='k unknown' else 1300)]); y=100*o[:,0]; d=100*o[:,1]; print(f"   {lab:42s} year mean {y.mean():+.1f}% (5/25/50/75/95%: {' '.join(f'{q:+.1f}' for q in np.percentile(y,[5,25,50,75,95]))}) below 0 {np.mean(y<0):.0%}, below 4.5% {np.mean(y<4.5):.0%} | worst fall middle {np.median(d):.1f}%, 1 in 20 {np.percentile(d,5):.1f}%, 1 in 100 {np.percentile(d,1):.1f}% | bets {o[:,2].mean():.0f} lost {o[:,3].mean():.1f}",flush=True)
    print(round(time.time()-t0_),'s')
