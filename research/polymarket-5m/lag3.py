# how many seconds after the match does a trade carry its block time, on the new engine? exchange-time trades of millibook (Dec 21-23) matched one to one with the public data API (block time)
import sys; R=sys.argv[1]; import duckdb; c=duckdb.connect(); c.execute("set threads=2; set memory_limit='2500MB'")
c.execute(f"""create table t as select (exchange_ts_ms/1000)::bigint/300*300 st0, exchange_ts_ms/1000. ts, condition_or_series_id cid, (upper(outcome_label)='UP')::int o,(taker_side='BUY')::int buy,price p,round(size,4) z from read_parquet('{R}/k/mb/trades/*.parquet') where coin='BTC' and period='5m' and size<>round(size)""")
import json; M=json.load(open(R+'/k/api/m_btc.json')); import pandas as pd; m=pd.DataFrame([(int(s),v[0]) for s,v in M.items()],columns=['st','cid']); c.register('m',m)
c.execute("create table u as select m.st,t.ts,o,buy,p,z,count(*) over(partition by m.st,o,buy,p,z) k from t join m using(cid)")
c.execute(f"create table a as select st,st+sec bt,sec,case when buy=1 then up else 1-up end o,buy,round(case when buy=1 then q else 1-q end,3) p,round(z,4) z,count(*) over(partition by st,case when buy=1 then up else 1-up end,buy,round(case when buy=1 then q else 1-q end,3),round(z,4)) k from read_parquet('{R}/k/api/t_btc_*.parquet') where z<>round(z)")
print('trades with an odd size: exchange',c.execute("select count(*) from u where k=1").fetchone(),'api',c.execute("select count(*) from a where k=1 and st<1798070400").fetchone())
c.execute("create table j as select a.st,a.sec,bt-u.ts lag,a.p,a.z from a join u on a.st=u.st and a.o=u.o and a.buy=u.buy and abs(a.p-u.p)<1e-6 and a.z=u.z where a.k=1 and u.k=1 and bt-u.ts between -30 and 120")
for lab,w in (('all','1=1'),('last minute','sec between 238 and 302'),('Dec 21','st<1797897600 and sec between 238 and 302'),('Dec 22','st between 1797897600 and 1797983999 and sec between 238 and 302'),('Dec 23','st>=1797984000 and sec between 238 and 302')):
    print(lab,c.execute(f"select count(*),quantile_cont(lag,[.001,.01,.05,.25,.5,.75,.9,.95,.99,.999]),avg((lag>3)::int),avg((lag>4)::int),avg((lag>6)::int) from j where {w}").fetchall())

