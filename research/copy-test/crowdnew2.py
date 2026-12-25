import sys,numpy as np,pandas as pd; S=sys.argv[1]; P=S+'/copy'; R=pd.read_pickle(P+'/crowdnew.pkl').sort_values(['per','t']).reset_index(drop=True); rs=np.random.default_rng(1)
f=lambda z:f"n {len(z):4d} lost half+ {100*(z.runner<=-.5).mean():3.0f}% Runner {100*z.runner.mean():+6.1f}% Steady {100*z.steady.mean():+6.1f}% won {100*(z.runner>0).mean():3.0f}% 1-min crash {100*(z.crash>0).mean():3.0f}% doubled first {100*(z.race==1).mean():3.0f}%"
print('all calls by verdict'); 
for k,g in R.groupby('kind'): print(f'  {k:8s}',f(g),'|',' '.join(f"{p} {100*g[g.per==p].runner.mean():+.0f}%" for p in ('n1','n2','n3')))
def usual(sh): return sh.rolling(100,min_periods=20).median().shift(1)
for nm,num,den in (('fresh list, first buys 0.1 SOL+ in 15 min','seen15','nb'),('list from Aug 10-19, same','old_seen15','nb'),('fresh list, all buyers of the last 5.5 min (what the page holds)','p_seen15','nb5'),('list from Aug 10-19, all buyers of the last 5.5 min','p_old_seen15','nb5'),('fresh 40-a-day list, 5.5 min','p_seen40','nb5')):
    q=R[(R[den]>=10)].copy(); q['sh']=q[num]/q[den]; q['us']=q.groupby('per').sh.transform(usual); q=q[q.us.notna()]; q['str']=q.sh<.6*q.us; g=q[q.kind=='clear']; print('\n'+nm,'| calls',len(q),'blue',len(g),'usual share by window',q.groupby('per').us.median().round(3).to_dict())
    for p in ('n1','n2','n3','all'):
        z=g if p=='all' else g[g.per==p]; a,b=z[z.str],z[~z.str]; print(f'  {p:3s} STRANGERS',f(a)); print(f'      the rest ',f(b))
    a,b=g[g.str].runner.to_numpy(),g[~g.str].runner.to_numpy(); d=[a[rs.integers(0,len(a),len(a))].mean()-b[rs.integers(0,len(b),len(b))].mean() for _ in range(4000)]; print(f'  difference of the averages {100*(a.mean()-b.mean()):+.1f} points, 95% range {100*np.quantile(d,.025):+.1f} to {100*np.quantile(d,.975):+.1f}')
    for k in ('crash','team','low','quiet'):
        z=q[q.kind==k]; print(f'  {k:6s} strangers',f(z[z.str]) if z.str.any() else '-','| rest',f(z[~z.str]))
