exec(open('/work/mm/v2_check/luck/common.py').read())
W=pd.read_pickle(HERE+'all_once.pkl'); l=W[W.lost]; print('lost bets',len(l),'days from purchase to loss: within 1 day',int((l.held<1).sum()),'3 days',int((l.held<3).sum()),'7 days',int((l.held<7).sum()),'median',round(l.held.median(),1))
w=W[(~W.lost)&(~W.open)]; print('winners: settled after the scheduled end by days: mean',round((w.held-w.dte).mean(),1),'median',round((w.held-w.dte).median(),2),'95%',round((w.held-w.dte).quantile(.95),1),'max',round((w.held-w.dte).max(),1)); v=W[(W.pay>.4)&(W.pay<.6)&~W.open]; print('settled at 0.5:',len(v))
W['grp']=np.where(W.dte<60,'under 60 days','60 days or more'); 
for k,g in W.groupby('grp'): y=np.where(g.open,g.pay+.01,g.pay)-g.c; print(k,len(g),'lost',int(g.lost.sum()),'implied',round((1-g.p).sum(),1),f'{100*y.mean():+.2f}c +- {100*y.std()/len(g)**.5:.2f}')
e=pd.to_datetime(W.ft,unit='s').dt.year; print('qualifying bets by year of entry',W.groupby(e).size().to_dict())
A=pd.read_pickle(HERE+'tab.pkl'); t=A[A.set=='T2']; s=A[A.set=='seen']; o=t[t.opened==True]; print('T2 opened',len(o),'lost',int(o.lost.sum()),'of these inside the 149-bet table',int(o.market.isin(set(s.market)).sum()),'| new',int((t.opened==False).sum()))
