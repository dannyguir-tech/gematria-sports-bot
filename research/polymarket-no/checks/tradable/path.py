"value path after the purchase in history: last trade of No k days after the fill minus the price paid"
exec(open('/work/mm/v_poly/vb.py').read())
S={'practice':practice()}
for t in ('T2','T1','T1b'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))[:3]
R=pd.read_pickle('cap.pkl'); A=R[R.filled].sort_values('D').drop_duplicates('ev'); B=R.sort_values('D').drop_duplicates('ev'); now=1798681372.95
def mk(f,ks,col):
    o=[]
    for x in f.itertuples():
        t,bn,pn,sh,us=S[x.set][2][x.market]; t0=getattr(x,col); r=[]
        for k in ks:
            T0=t0+k*86400
            if x.close and T0>=x.close: r.append(x.pay-x.L); continue
            if T0>now: r.append(np.nan); continue
            q=np.searchsorted(t,T0,side='right')-1; r.append(pn[q]-x.L)
        o.append(r)
    return np.array(o)*100
ks=(.25,1,3,7,14,30,60)
for nm,f,col in (('test fills, all',A,'ft'),('test fills, ends Jul 26+',A[A.set!='practice'],'ft'),('fills made in the last 12 months',A[A.D>now-365*86400],'ft'),('first signals bought at once, all',B,'D')):
    m=mk(f,ks,col); print(f'{nm:36s} n {len(f)}: '+' '.join(f'{k}d {np.nanmean(m[:,j]):+.2f}' for j,k in enumerate(ks))+f' | final {100*(f.pay-f.L).mean():+.2f}')
f=A[A.D>'0' if False else A.D>0].copy(); m=mk(f,(3,),'ft')[:,0]; w=pd.to_datetime(f.D,unit='s').dt.to_period('W'); g=pd.Series(m,index=f.index).groupby(w).agg(['mean','size']); g=g[g['size']>=5]; print('weeks with 5+ bets: average value 3 days after purchase, cents: 5/25/50/75%',np.round(np.quantile(g['mean'],[.05,.25,.5,.75]),2),'share of weeks at -2.3 or worse',round((g['mean']<=-2.28).mean(),3))
