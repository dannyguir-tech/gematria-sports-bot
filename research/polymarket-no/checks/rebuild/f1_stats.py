# where the gain comes from, and how sure it is
exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'
import re,collections
A=pd.read_pickle(R+'b4_gap_final.pkl'); B=pd.read_pickle(R+'b4_gap_rule.pkl')
def L(W):
    x=(W.pay-W.c).values; n=len(W); e=x.std(ddof=1)/n**.5 if n>1 else 0; k=(1-W.p); return f'bets {n:4d} lost {int((W.pay<.5).sum()):3d} implied {k.sum():5.1f} (sd {np.sqrt((k*(1-k)).sum()):.1f}) per share {100*x.mean():+.2f}c (95% {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f}), per bet {100*(W.pay/W.c-1).mean():+.2f}%'
for nm,W in (('final step (as claimed), June gap added',A),('real step, June gap added',B)):
    print('==',nm); print('all',L(W)); y=pd.to_datetime(W.ft,unit='s'); h=y.dt.year.astype(str)+np.where(y.dt.month<=6,'H1','H2')
    for k,z in W.groupby(h): print('  bet placed',k,L(z))
    for k,z in W.groupby('cat'): print('  ',k,L(z))
    for a,b in ((.9,.92),(.92,.94),(.94,.96),(.96,.99)): print('   limit',a,b,L(W[(W.p>=a+1e-9)&(W.p<b+1e-9)]))
    # groups of bets that hang together: same week of settlement; and resampling of whole months of settlement
    x=(W.pay-W.c).values; mo=pd.to_datetime(W.close,unit='s').dt.to_period('M').astype(str).values; u=np.unique(mo); rng=np.random.default_rng(1); s=np.array([x[mo==m].sum() for m in u]); c=np.array([(mo==m).sum() for m in u]); bs=[]
    for _ in range(4000): k=rng.integers(0,len(u),len(u)); bs.append(s[k].sum()/c[k].sum())
    print('   whole months redrawn: per share 95%',np.round(100*np.percentile(bs,[2.5,50,97.5]),2),'share below zero',np.mean(np.array(bs)<0))
