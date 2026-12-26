# busy buyers by block of days, complete rounds: ahead, more than luck allows, same wallets later? The next block counts every wallet that did anything (no survivors only)
import sys,duckdb,pandas as pd,numpy as np; R=sys.argv[1]; pd.set_option('display.width',240); c=duckdb.connect(); c.execute("set threads=2; set memory_limit='2500MB'"); N={'a':'Nov 28-Dec 3','b':'Dec 4-8','c':'Dec 9-13','d':'Dec 16-20'}
o=[]; GG={}
for src in ('ful','blk'):
    x=pd.concat([c.execute(f"select '{b}' b,wal,st,sum(usd) usd,sum(gross-fee) pnl from '{R}/k/{src}_{b}.parquet' group by all").fetchdf() for b in 'abcd']); g=x.groupby(['b','wal']).agg(rounds=('st','size'),usd=('usd','sum'),pnl=('pnl','sum'),sd=('pnl','std')).reset_index(); g['t']=g.pnl/(g.sd*np.sqrt(g.rounds)); nr=x.groupby('b').st.nunique(); GG[src]=g
    for b in 'abcd': y=g[(g.b==b)&(g.rounds>=.2*nr[b])]; D=nr[b]/288; al=x[x.b==b]; o.append(dict(rounds={'ful':'complete','blk':'last 1000 trades only'}[src],block=N[b],everybody=round(100*al.pnl.sum()/al.usd.sum(),2),busy=len(y),ahead=round(100*(y.pnl>0).mean(),1),mid_per_day=round(y.pnl.median()/D,2),ret=round(100*y.pnl.sum()/y.usd.sum(),2),t_above_2=round(100*(y.t>2).mean(),1),t_below_2=round(100*(y.t<-2).mean(),1),best_per_day=round(y.pnl.max()/D),above100=int((y.pnl/D>100).sum())))
print(pd.DataFrame(o).to_string(index=False))
g=GG['ful']
for a,b in ('ab','bc','cd'):
    p=g[(g.b==a)&(g.rounds>=.2*nr[a])]; m=p.merge(g[g.b==b],on='wal',how='left',suffixes=('1','2')); m=m[m.pnl2.notna()]; D=nr[b]/288
    for lab,k in (('ahead',m.pnl1>0),('behind',m.pnl1<=0),('t above 2',m.t1>2),('20 biggest winners',m.pnl1.rank(ascending=False)<=20)): u=m[k]; print(N[a],'->',N[b],'|',lab,len(u),'| ahead later',round(100*(u.pnl2>0).mean(),1),'% | middle per day',round(u.pnl2.median()/D,2),'| together per day',round(u.pnl2.sum()/D),f'= {100*u.pnl2.sum()/u.usd2.sum():+.2f}%')
