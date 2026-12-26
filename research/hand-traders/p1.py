import pandas as pd,numpy as np,sys
O=sys.argv[1]+'/people'; A=pd.read_parquet(O+'/w_A.parquet'); B=pd.read_parquet(O+'/w_B.parquet')
def human(x): return (x.early<.25)&(x.mhold>=30)&(x.fast<.2)&(x.transf<.1)&(x.nosell<.5)&(x.n/x.ndays<=60)&(x.nh<=20)&(x.mcost>=.1)
for k,x in (('A',A),('B',B)):
    h=human(x); print(k,'wallets with 15+ coins',len(x),'human-looking',int(h.sum()),'| in profit: all',round(100*(x.pnl>0).mean(),1),'human',round(100*(x[h].pnl>0).mean(),1),'| r per trade human mean',round(100*x[h].r.mean(),1),'| total pnl human',round(x[h].pnl.sum()),'of cost',round(x[h].cost.sum()), '| >10 SOL/month',round(100*(x[h].pnl>10).mean(),2),'% >100 SOL',round(100*(x[h].pnl>100).mean(),2),'%')
A['h']=human(A); m=A[A.h].merge(B,on='w',suffixes=('','_b')); print('human in A',int(A.h.sum()),'still trading 15+ in B',len(m))
def show(t,g):
    if len(g)<5: print(f'{t:<58} n {len(g)}'); return
    print(f'{t:<58} n {len(g):5d} | B in profit {100*(g.pnl_b>0).mean():4.1f}% | per trade: avg of wallets {100*g.r_b.mean():+6.1f}% (capped {100*g.rc_b.mean():+5.1f}%), median wallet {100*g.r_b.median():+6.1f}% | money in B: sum {g.pnl_b.sum():+8.0f} SOL on {g.cost_b.sum():8.0f} = {100*g.pnl_b.sum()/g.cost_b.sum():+5.1f}%, median {g.pnl_b.median():+6.1f} SOL')
show('all human-looking',m)
print('--- by return per coin in A (avg, capped at +300%)'); 
for a,b in ((-9,-.3),(-.3,-.2),(-.2,-.1),(-.1,0),(0,.1),(.1,.2),(.2,.4),(.4,9)): show(f'A per coin {100*a:.0f} to {100*b:.0f}%',m[(m.rc>=a)&(m.rc<b)])
print('--- by profit in A, SOL'); 
for a,b in ((-1e9,-100),(-100,-10),(-10,0),(0,10),(10,50),(50,200),(200,1e9)): show(f'A profit {a:.0f} to {b:.0f} SOL',m[(m.pnl>=a)&(m.pnl<b)])
print('--- winners with many coins'); 
m['t']=m.rc/(m.rsd/np.sqrt(m.n))
for lo in (15,50,100,200): 
    for t in (2,3,4): show(f'A n>={lo}, t>={t}',m[(m.n>=lo)&(m.t>=t)])
print('corr of rc A->B (rank)',round(m[['rc','rc_b']].corr('spearman').iloc[0,1],3),'n>=50',round(m[(m.n>=50)&(m.n_b>=50)][['rc','rc_b']].corr('spearman').iloc[0,1],3), 'n>=150',round(m[(m.n>=150)&(m.n_b>=150)][['rc','rc_b']].corr('spearman').iloc[0,1],3))
m.to_pickle(O+'/m.pkl')
