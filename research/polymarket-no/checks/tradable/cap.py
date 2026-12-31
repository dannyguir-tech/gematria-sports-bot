"dollars that traded at or below the limit in the 24 hours after each signal"
exec(open('/work/mm/v_poly/vb.py').read())
import time
LO,HI,DA,DB=.90,.985,30,120
S={'practice':(*practice(),NOW)}
for t in ('T2','T1','T1b'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
def ord_(M,Z,T,now):
    old={k:G[k] for k in ('PLO','PHI','DMIN','DMAX','MAXSAME')}; G.update(PLO=LO,PHI=HI,DMIN=DA,DMAX=DB,MAXSAME=1)
    try: return g['orders'](M,Z,T,now)
    finally: G.update(old)
rows=[]
for tag,(M,Z,T,now) in S.items():
    O=ord_(M,Z,T,now); done=set(); day=None; first={}
    # same walk as alle(): one order per event and day, one bet per event; also keep the first signal of an event even if not filled
    for D,ev,cu,i,L,ft,fp in O:
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev); m=M[i]; t,bn,pn,shusd,usd=T[i]
        q=np.searchsorted(t,D,side='right'); z=np.searchsorted(t,D+86400,side='right'); s=slice(q,z)
        a=bn[s]&(pn[s]<=L+1e-9); b=(~bn[s])&(pn[s]<L-1e-9); e=(~bn[s])&(np.abs(pn[s]-L)<=1e-9)
        nshare=np.where(bn[s],usd[s]/pn[s],usd[s]/np.maximum(1-pn[s],1e-6))
        buyd=float((nshare[a]*pn[s][a]).sum()); selld=float((nshare[b]*L).sum()); eqd=float((nshare[e]*L).sum())
        best=float(pn[s][a].min()) if a.any() else np.nan
        wav=float((nshare[a]*pn[s][a]).sum()/nshare[a].sum()) if a.any() else np.nan
        filled=ft==ft
        rows.append((tag,i,ev,m['cat'],m['q'],D,L,m['tick'],filled,ft,buyd,selld,eqd,int(a.sum()),int(b.sum()),best,wav,m['end'],m['close'] or 0,m['no'] if m['close'] else T[i][2][-1]-.01,m['vol'],-cu,ev in first))
        first.setdefault(ev,D)
        if filled: done.add(ev)
R=pd.DataFrame(rows,columns='set market ev cat q D L tick filled ft buyd selld eqd nbuy nsell best wav end close pay vol cumusd again'.split())
R.to_pickle('cap.pkl')
for tag,x in R.groupby('set',sort=False):
    f=x[x.filled]; print(tag,'orders',len(x),'events',x.ev.nunique(),'filled',len(f),'first-signal fill share',round(x[~x.again].filled.mean(),3))
    c=f.buyd+f.selld
    print('   dollars at or below limit in 24h (bets): median',round(c.median()),'10%',round(c.quantile(.1)),'25%',round(c.quantile(.25)),'75%',round(c.quantile(.75)))
    for d in (10,50,200,1000,5000,20000): print('    $%d'%d,'share of bets',round((c>=d).mean(),3),' only buys <=limit',round((f.buyd>=d).mean(),3),' all orders incl unfilled',round(((x.buyd+x.selld)>=d).mean(),3))
