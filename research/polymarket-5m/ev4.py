# final table: every bot, whole round, by period of the exchange
import sys,json,glob; R=sys.argv[1]; import duckdb,numpy as np,pandas as pd; pd.set_option('display.width',230); fee=.05; c=duckdb.connect(); c.execute("set threads=2"); res=json.load(open(R+'/b/res.json')); c.register('w',pd.DataFrame([(int(k.rsplit('-',1)[1]),int(v[1][0])) for k,v in res.items() if k.startswith('btc')],columns=['st','w']))
c.execute(f"create table t as select f.st,bot,lat,edge,side,q,size,tfill,case when side=0 then w else 1-w end win,0 src from read_parquet('{R}/k/mm/*.parquet') f join w using(st) union all select f.st,bot,lat,edge,side,q,size,tfill,case when side=0 then w else 1-w end,1 from read_parquet('{R}/k/mn/*.parquet') f join w using(st) union all select st,bot,lat,edge,side,q,size,tfill,win,2 from read_parquet('{R}/k/nb/*.parquet')")
P={'Nov 28-Dec 13 old engine':'src=0','Dec 14-18':"src=1 and st<1797638400",'Dec 19-23':"(src=1 and st>=1797638400) or src=2"}
for lab,wh in (('whole round','1=1'),('last 60 s','tfill<60000')):
    rows=[]
    for p,w in P.items():
        q=c.execute(f"select bot,edge,lat,st//3600 h,sum(size*q/1000.) u,sum(size*(win-q/1000.)) g,sum(size*{fee}*q/1000.*(1-q/1000.)) f,count(*) n from t where ({w}) and {wh} and (edge in (20,40) or bot='N') group by all").fetchdf(); nd=c.execute(f"select count(distinct st)/288. from t where {w}").fetchone()[0]
        for (b,e,l),x in q.groupby(['bot','edge','lat']): net=x.g-x.f if b=='T' else x.g+.2*x.f; U=x.u.sum(); r=net.sum()/U; se=np.sqrt(((net-r*x.u)**2).sum())/U; rows.append(dict(period=p,bot={'T':'grabs','M':'waits, knows odds','N':'waits, no odds'}[b],edge=e/10 if b!='N' else 0,late=l,cell=f"{100*r:+.1f}% (t {r/se:.1f}, {x.n.sum()/nd:.0f}/day, ${net.sum()/nd:+.0f}/day)"))
    x=pd.DataFrame(rows)
    for b,y in x.groupby('bot'): print('==',lab,'|',b); print(y.pivot(index=['edge','period'],columns='late',values='cell').to_string())
