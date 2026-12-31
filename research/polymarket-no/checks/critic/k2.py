# own replay with every entry variant, written new for this check; same bookkeeping of signals as the frozen rule. June set of either checker can be used.
exec(open('/work/mm/v2_check/critic/k0.py').read())
DAY=86400.
def merge(L):
    M={};Z={};T={}
    for m,z,t in L:
        M.update(m); T.update(t)
        for k,v in z.items(): Z[k]=sorted(set(Z.get(k,[]))|set(v))
    return M,Z,T
def finefrom(t,pn):
    "first moment a 0.1 cent step is proven by the orders: a price in tenths of a cent, or a price above 96 / below 4 cents (there the site switches)"
    k=pn*1000; f=(np.abs(k-np.round(k))<1e-6)&(np.abs(pn*100-np.round(pn*100))>1e-6); f|=(pn>.96+1e-9)|(pn<.04-1e-9); z=np.flatnonzero(f); return t[z[0]] if len(z) else np.inf
def signals(M,Z,T,now,a=30,b=120,lo=.90,hi=.985,step='stored',rnd='up',need=1,add=0.,ends=None,start=None,mode='rest'):
    """list of (D, ev, -usd, market, limit, fill time or nan, price paid, last price)
    step: stored (0.1 cent, as claimed) | proof (1 cent until 0.1 is proven) | c96 (1 cent for every last price below 96 cents); rnd: up/down to a price the book accepts
    need: how many later orders must be able to fill us; add: extra cost in dollars a share on top; mode rest = order waits 24 h, once = bought at once at the decision (no later order needed)"""
    O=[]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]
        if ends and not ends(m['end']): continue
        hi_=min(m['end']-a*DAY,m['close'] or now); lo_=max(m['end']-b*DAY,t[0]); D=np.floor((lo_-50400)/DAY)*DAY+50400
        if D<lo_: D+=DAY
        cu=np.cumsum(usd); kb=np.flatnonzero(bn); z=Z[m['ev'],int(m['end']//DAY)]; ff=finefrom(t,pn) if step=='proof' else None
        while D<hi_:
            q=int(np.searchsorted(t,D,side='right'))
            if (start is None or D>=start) and q>=3 and cu[q-1]>=300 and a<=(m['end']-D)/DAY<b and bisect_right(z,D)<=1:
                j=int(np.searchsorted(kb,q))-1
                if j>=0 and D-t[kb[j]]<=48*3600 and lo<=pn[kb[j]]<hi:
                    p=pn[kb[j]]; tk=m['tick'] if step=='stored' else (.001 if (step=='proof' and ff<=D) or (step=='c96' and p>=.96-1e-9) else .01)
                    LM=p+tk if step=='stored' else (math.ceil(round((p+tk)/tk,5))*tk if rnd=='up' else math.floor(round((p+tk)/tk,5))*tk)
                    f=np.nan
                    if LM<1:
                        if mode=='once': f=D
                        else:
                            e=int(np.searchsorted(t,D+DAY,side='right')); g_=np.flatnonzero((bn[q:e]&(pn[q:e]<=LM+1e-9))|(~bn[q:e]&(pn[q:e]<LM-1e-9)))
                            if len(g_)>=need: f=t[q+g_[need-1]]
                        O.append((D,m['ev'],-cu[q-1],i,LM,f,min(LM+add,.9999),p))
            D+=DAY
    O.sort(); return O
def first(O,M,T,now):
    "every qualifying bet, one per event ever, money never a limit"
    done=set(); W=[]; day=None; tried=set()
    for D,ev,_,i,LM,f,pp,p in O:
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if f!=f: continue
        done.add(ev); m=M[i]; c=pp+RATE[m['cat']]*pp*(1-pp); W.append((i,ev,m['cat'],m['q'],D,f,pp,c,m['no'] if m['close'] else T[i][2][-1]-.01,m['end'],m['close'] or now,p,not m['close']))
    return pd.DataFrame(W,columns='market ev cat q D ft p c pay end close last open'.split())
