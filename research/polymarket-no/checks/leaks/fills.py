exec(open('/work/mm/v2_check/leaks/base.py').read())
FR=48*3600.
def orders2(M,Z,T,now,lo=.9,hi_=.985,a=30,b=120,same=1,tickf=None,need=1,strict=False,delay=0.,firstD=False,late=None,roundup=False,wait=86400.,minother=1):
    """my own replay. need = how many later prints must be able to fill; strict = the print must be strictly better than the limit; delay = seconds after the decision before the order is sent
    late=h: no resting order: enter h hours after the decision at the then last No purchase + 1 tick, rest 24 h from there (still requires signal at D)."""
    O=[]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]; H=min(m['end']-a*86400,m['close'] or now); L0=max(m['end']-b*86400,t[0]); D=np.floor((L0-14*3600)/86400)*86400+14*3600
        if D<L0: D+=86400
        cu=np.cumsum(usd); z_=Z.get((m['ev'],int(m['end']//86400)),[0]); kb=np.flatnonzero(bn)
        while D<H:
            q=np.searchsorted(t,D,side='right'); tl=(m['end']-D)/86400
            if q>=3 and cu[q-1]>=300 and a<=tl<b and bisect_right(z_,D)<=same:
                j=np.searchsorted(kb,q)-1
                if j>=0 and D-t[kb[j]]<=FR and lo<=pn[kb[j]]<hi_:
                    p0=pn[kb[j]]; S0=D
                    if late:
                        S0=D+late*3600.; q=np.searchsorted(t,S0,side='right'); j=np.searchsorted(kb,q)-1; p0=pn[kb[j]]
                        if S0>=(m['close'] or now): D+=86400; continue
                    tk=tickf(i,m,p0,q,pn) if tickf else m['tick']
                    L=p0+tk
                    if roundup: L=math.ceil(round(L/tk,6))*tk
                    f=None
                    if L<1:
                        z=np.searchsorted(t,S0+delay+wait,side='right'); q2=np.searchsorted(t,S0+delay,side='right') if delay else q; n=0
                        for r in range(q2,z):
                            ok=(bn[r] and pn[r]<=L+1e-9) or (not bn[r] and pn[r]<L-1e-9)
                            if strict: ok=pn[r]<L-1e-9
                            if ok:
                                n+=1
                                if n>=need: f=(t[r],L); break
                        O.append((D,m['ev'],-cu[q-1],i,L,*(f or (np.nan,np.nan))))
            D+=86400
    return sorted(O)
def w2(tag,add=0.,**k):
    M,Z,T,now,a,b=SETS[tag]; Z=k.pop('Z',Z); return alle(orders2(M,Z,T,now,a=a,b=b,**k),M,T,now,add)
def row(name,**k):
    print(f'{name:62s}'); 
    for t in SETS: print('      ',f'{t:10s}',s(w2(t,**k)),flush=True)
if __name__=='__main__':
    row('base (my own replay)')
    row('0.5 cent worse',add=.005); row('1 cent worse',add=.01)
    row('two later prints needed',need=2); row('three later prints needed',need=3)
    row('print strictly below the limit',strict=True); row('two prints strictly below the limit',strict=True,need=2)
    row('order sent 1 h later at the old limit',delay=3600.); row('enter 1 h later at the then last price + 1 tick',late=1.); row('enter 24 h later at the then last price + 1 tick',late=24.)
