import pandas as pd,numpy as np,sys,glob
O=sys.argv[1]+'/people'; q=pd.concat([pd.read_parquet(f) for f in glob.glob(O+'/wi_*.parquet')]); Z=pd.read_pickle(O+'/Z.pkl'); q['t']=q.w.map(Z.t); q['half']=q.w.map(Z.half)
N=['own exit','own exit, stop -30%','own exit, stop -20%','own exit, stop -15%','own exit, out after 2 min','own, stop -20%, out 2 min','own, stop -20%, out 5 min','own, stop -30%, out 5 min','only stop -20% / 2 min','only stop -20% / 5 min','only stop -20% / +50% / 10 min','only 5 min clock']
G={'all solo hand traders':q.t>-99,'losers (t<=-2 in A)':q.t<=-2,'halve 20%+ of coins':q.half>.2,'winners (t>=2 in A)':q.t>=2}
V=[f'v{j}' for j in range(12)]; q[V]=q[V].clip(-1,3); print('entries',len(q)); print('per wallet average, result per coin in % (0.5 SOL, stop sells 3 s after the price got there)')
print(pd.DataFrame({k:q[g].groupby('w')[V].mean().mean().mul(100).round(1).values for k,g in G.items()},index=N).to_string())
print('share of coins that lose half or more'); print(pd.DataFrame({k:[round(100*(q[g][v]<=-.5).mean(),1) for v in V] for k,g in G.items()},index=N).to_string())
# where the buys happen: all solo hand traders, own exit and with stop
q['cap']=pd.cut(q.mc,[0,60,100,200,400,1000,5000,1e12]); q['dip']=pd.cut(q.dd,[0,.4,.6,.8,.95,1.01]); q['ageb']=pd.cut(q.age,[-1,60,300,1800,21600,1e9]); s=q[q.t<2]
for c in ('cap','dip','ageb'):
    print(s.groupby(c,observed=True).agg(n=('v0','size'),own=('v0','mean'),stop20=('v2','mean'),stop20_5min=('v6','mean')).mul([1,100,100,100]).round(1).T.to_string())
p=s.groupby(['cap','dip','ageb'],observed=True).agg(n=('v0','size'),wal=('w','nunique'),own=('v0','mean'),stop20=('v2','mean'),s5=('v6','mean')); p=p[p.n>=2000]; print('best corners of 175 (cap x dip x age), non-winners'); print(p.sort_values('stop20',ascending=False).head(8).round(3).to_string())
