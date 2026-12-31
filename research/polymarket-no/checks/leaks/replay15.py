exec(open('/work/mm/v2_check/leaks/base.py').read())
P15=pd.read_pickle(OUT+'p15.pkl'); R=pickle.load(open(OUT+'tapes15.pkl','rb')); allT={}
for t in SETS: allT.update({(t,i):v for i,v in SETS[t][2].items()})
def arr(rows):
    a=np.array([(r['timestamp'],r['outcome_index'],1 if r['side']=='BUY' else -1,r['price'],r['size']) for r in rows],float)[::-1]; a=a[np.argsort(a[:,0],kind='stable')]; a=a[(a[:,3]>0)&(a[:,3]<1)]
    bn=((a[:,2]>0)&(a[:,1]==1))|((a[:,2]<0)&(a[:,1]==0)); pn=np.where(a[:,1]==1,a[:,3],1-a[:,3]); us=a[:,3]*a[:,4]; return a[:,0],bn,pn,us,np.where(bn,pn,1-pn)*a[:,4]
same=0
for x in P15.itertuples():
    rows,ok=R[x.market]; M,Z,T,now,a,b=SETS[x.set]; m=M[x.market]; f=arr(rows); k=f[3]>=100; F1=tuple(v[k] for v in f); o=T[x.market]
    order=all(np.diff([r['timestamp'] for r in rows])<=0); txs=[(r.get('transaction_hash'),r['price'],r['size'],r['side'],r['outcome_index']) for r in rows]; dup=len(txs)-len(set(txs))
    # stored tape against the new one up to the last stored print
    e=o[0][-1]; n1=(F1[0]<=e).sum(); eq=n1==len(o[0]) and np.allclose(np.sort(F1[2][F1[0]<=e]),np.sort(o[2])) 
    Wa=bets({x.market:m},Z,{x.market:F1},.9,.985,a,b,now=now); same+=len(Wa)==1 and abs(Wa.ft[0]-x.ft)<1 and abs(Wa.p[0]-x.p)<1e-6
    # all sizes: what a person sees at D and when a resting limit really would have been filled
    q=np.searchsorted(f[0],x.D,side='right'); kb=np.flatnonzero(f[1][:q]); lastp=f[2][kb[-1]] if len(kb) else np.nan; ks=np.flatnonzero(~f[1][:q]); lastb=f[2][ks[-1]] if len(ks) else np.nan
    z=np.searchsorted(f[0],x.D+86400,side='right'); L=x.p; okp=(f[1][q:z]&(f[2][q:z]<=L+1e-9))|(~f[1][q:z]&(f[2][q:z]<L-1e-9)); j=np.flatnonzero(okp); ft=f[0][q+j[0]] if len(j) else np.nan; sh=(f[4][q:z][okp]).sum() if len(j) else 0
    print(f"{x.set:9s} {x.q[:46]:46s} prints {len(rows):6d} complete {ok} newest-first {order} same tx+price+size {dup} | stored 100+ {len(o[0])} new {n1} same {eq} | replay with 100+ from the new tape: fill {'same' if len(Wa) and abs(Wa.ft[0]-x.ft)<1 and abs(Wa.p[0]-x.p)<1e-6 else 'DIFFERENT '+str(Wa[['D','p']].values.tolist())} | limit {L:.4f}; all sizes: last bought No {lastp:.4f}, last sold No {lastb:.4f}; first fill {(ft-x.D)/3600:.1f} h (100+: {(x.ft-x.D)/3600:.1f} h), prints that fill in 24 h {len(j)}")
print('same bet from the new tapes',same,'of',len(P15)); print(rows[0].keys())
