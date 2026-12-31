# price a person really gets when buying at once: the next real purchase of No after the decision (order of 100 dollars or more) stands in for the offer at that moment
exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
sys.path.insert(0,CH+'luck'); from themes import fine
S=loadall(); now=S['T1b'][3]
def val(i,o,p):
    if not o: return p,p
    m=Rf.get(int(i))
    if m is None: return p,p
    if m['closed']: x=float(json.loads(m['outcomePrices'])[1]); return x,x
    yb=float(m['bestBid'] or 0); ya=float(m['bestAsk'] if m['bestAsk'] is not None else 1.); return 1-ya,1-(ya+yb)/2
res={}
for t in ('practice','G0','T1','T1b','T2'):
    M,Z,T,n_=S[t]; a,b=WIN[t]; w=first(signals(M,Z,T,n_,a,b,mode='once',step='proof'),M,T,n_); nx=[];wait=[]
    for i,D in zip(w.market,w.D):
        tt,bn,pn=T[i][:3]; q=int(np.searchsorted(tt,D,side='right')); k=np.flatnonzero(bn[q:]); 
        if len(k): nx.append(pn[q+k[0]]); wait.append((tt[q+k[0]]-D)/DAY)
        else: nx.append(np.nan); wait.append(np.nan)
    w['nx']=nx; w['wait']=wait; z=[val(i,o,p) for i,o,p in zip(w.market,w.open,w.pay)]; w['bid']=[x for x,_ in z]; w['mid']=[x for _,x in z]; w['set']=t; res[t]=w
def rep(nm,w):
    n=len(w); im=(1-w['last']).sum(); r=w.cat.map(RATE); o=[]
    has=w.nx.notna(); lim=w.p; A=np.where(has,w.nx,lim+.01); Bp=np.minimum(np.maximum(A,lim),.999)      # A: next purchase (none ever: limit + 1c); Bp: never cheaper than the limit
    for lab,px in (('next real purchase price',A),('the same, never below the limit',Bp)):
        c=px+r*px*(1-px); x=(w.bid-c).values; e=x.std(ddof=1)/n**.5; y=(w.mid-c).mean(); o.append(f'{lab}: {100*(px-w["last"]).mean():+.2f}c over the last price (middle case {100*np.median(px-w["last"]):+.2f}), gain at bid {100*x.mean():+.2f} +-{196*e:.2f}, at middle {100*y:+.2f}')
    print(f"{nm:34s} n {n} lost {int((w.pay<.5).sum())} implied by last price {im:.1f}; a later purchase exists for {int(has.sum())}, wait middle case {w.wait.median():.1f} days, within 1 day {100*(w.wait<=1).mean():.0f}%\n      "+'\n      '.join(o),flush=True)
P=res['practice']; rep('practice',P); U=pd.concat([res['G0'],res['T1'],res['T1b']]).sort_values('D',kind='stable').drop_duplicates('ev'); rep('unseen: June 16-30 + T1 + T1b',U); rep('T2',res['T2'])
A=pd.concat(list(res.values())).sort_values('D',kind='stable').drop_duplicates('ev'); rep('all since 2024',A)
for nm,w in (('practice',P),('unseen',U)):
    v=w[w.wait<=1]; rep(f'   {nm}, next purchase within a day',v); v=w[~(w.wait<=1)]; rep(f'   {nm}, later or never',v)
pickle.dump(res,open(C+'ask.pkl','wb'))
