# one public wallet address: its pump.fun trades of Aug 10 - Oct 7 2026 against the habits of the solo winners. usage: mine.py <scratch> <address>
import sys,duckdb,pandas as pd,numpy as np
S,addr=sys.argv[1],sys.argv[2].strip(); O=S+'/people'; c=duckdb.connect(); h=c.execute("select hash(?)",[addr]).fetchall()[0][0]
q=pd.concat([c.sql(f"select * from '{S}/copy/sig/{st}_*.parquet' where w={h}::ubigint").df().assign(month=st) for st in 'AB'])
if not len(q): print('no pump.fun buys of 0.1 SOL or more by this wallet in the 60 days (coins it created itself are left out)'); sys.exit()
q['own']=np.clip(q.pnl/np.maximum(q.cost,.05),-1,3); Z=pd.read_pickle(O+'/Z.pkl'); W,L=Z[Z.t>=2],Z[Z.t<=-2]
me=dict(coins=len(q),result=100*q.own.mean(),win=100*(q.own>0).mean(),halved=100*(q.own<=-.5).mean(),hold=q.hold[q.hold>=0].median(),cap=q.mc.median(),under_high=100*(1-q.dd.median()),size=q.cost.median(),sol=q.pnl.sum())
f=lambda X:dict(coins=X.n.median(),result=100*X.rc.median(),win=100*X.win.median(),halved=100*X.half.median(),hold=X.hold.median(),cap=X.mc.median(),under_high=100*(1-X.mdd.median()),size=X.mcost.median(),sol=X.pnl.median())
print(pd.DataFrame({'this wallet':me,'solo winners':f(W),'solo losers':f(L)}).round(1).to_string()); print('hand-trade result by how long the coin was held'); q['h']=pd.cut(q.hold.where(q.hold>=0,1e9),[-1,30,120,300,1800,1e8,1e10],labels=['<30 s','0.5-2 min','2-5 min','5-30 min','>30 min','never sold']); print(q.groupby('h',observed=True).agg(coins=('own','size'),avg=('own','mean'),sol=('pnl','sum')).round(2).to_string())
