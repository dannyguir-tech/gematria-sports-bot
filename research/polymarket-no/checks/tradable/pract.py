"practical limits: one hour late, other hour of the day, only once a week, and how the bets and losses bunch"
exec(open('/work/mm/v2_check/tradable/sim.py').read().split("\nif __name__=='__main__':")[0])
import time as _t
def ord2(M,Z,T,now,hour=14,late=0.,wd=None):
    "real price step, rounded up; late = seconds between decision and order"
    O=[]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]; hi=min(m['end']-DA*86400,m['close'] or now); lo=max(m['end']-DB*86400,t[0]); D=np.floor((lo-hour*3600)/86400)*86400+hour*3600; ff=finefrom(t,pn)
        if D<lo: D+=86400
        cu=np.cumsum(usd)
        while D<hi:
            if wd is not None and int(D//86400+3)%7!=wd: D+=86400; continue     # 1970-01-01 = Thursday; 0 = Monday
            q=np.searchsorted(t,D,side='right'); tl=(m['end']-D)/86400
            if q>=3 and cu[q-1]>=300 and DA<=tl<DB and bisect_right(Z[m['ev'],int(m['end']//86400)],D)<=1:
                k=np.flatnonzero(bn[:q])
                if len(k) and D-t[k[-1]]<=48*3600 and LO<=pn[k[-1]]<HI:
                    p=pn[k[-1]]; tk=.001 if ff<=D else .01; L=math.ceil((p+tk)/tk-1e-6)*tk; q0=np.searchsorted(t,D+late,side='right'); z=np.searchsorted(t,D+late+86400,side='right'); f=None
                    if L<1:
                        for r in range(q0,z):
                            if bn[r] and pn[r]<=L+1e-9 or not bn[r] and pn[r]<L-1e-9: f=t[r]; break
                        O.append((D,m['ev'],-cu[q-1],i,L,f or np.nan,None))
            D+=86400
    return O
day=lambda s: calendar.timegm(tuple(int(x) for x in s.split('-'))+(0,0,0)); E=day('2026-12-31')
for nm,kw in (('every day 14:00 UTC',{}),('order placed 1 hour later',dict(late=3600.)),('order placed 6 hours later',dict(late=6*3600.)),('decision 20:00 UTC',dict(hour=20)),('decision 08:00 UTC',dict(hour=8)),('only Sundays',dict(wd=6)),('only Wednesdays',dict(wd=2))):
    A=sorted([(*o[:6],tag) for tag,(M,Z,T,now) in S.items() for o in ord2(M,Z,T,now,**kw)]); done=set(); x=[];u=[]; day_=None
    for D,ev,cu,i,L,ft,tag in A:
        if D!=day_: day_=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if ft!=ft: continue
        done.add(ev); M,Z,T,now=S[tag]; m=M[i]; c=L+RATE[m['cat']]*L*(1-L); y=(m['no'] if m['close'] else T[i][2][-1]-.01)-c; x.append(y); (u.append(y) if tag!='practice' else None)
    s=stat(run(A,2000,day('2025-01-01'),E),2000); print(f'{nm:26s} bets {len(x):4d} per share {100*np.mean(x):+.2f}c, ends Jul 26+ {len(u)}: {100*np.mean(u):+.2f}c | pot 2025-26 {100*((1+s[0])**.5-1):+.1f}% a year, worst fall {100*s[1]:.1f}%, in use {s[2]:.0%}, bets {s[4]}',flush=True)
