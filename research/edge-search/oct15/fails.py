import sys,duckdb,numpy as np,pandas as pd,pickle
S=sys.argv[1]; O=S+'/oct15'; c=duckdb.connect(); c.execute("set threads=1; set memory_limit='1500MB'"); X=pd.read_parquet(O+'/scored.parquet'); pool=pickle.load(open(O+'/fresh.pkl','rb'))['pool']
for nm,z in (('top (400 a day limit)',X[X.s>=pool[1199]].drop_duplicates('id')),('random moments',X.sample(2000,random_state=1).drop_duplicates('id'))):
    c.register('m',z[['id','t']]); 
    f=c.sql(f"select amm,buy,error,count(*) n,count(distinct (m.id,w)) ws from '{O}/fail.parquet' f join m using(id) where f.ts between m.t-1 and m.t+10 group by all order by n desc").fetchdf()
    l=c.sql(f"select amm,buy,count(*) n,count(distinct (m.id,w)) ws from '{O}/tr.parquet' f join m using(id) join '{O}/clock.parquet' k using(slot) where k.t between m.t-1 and m.t+10 group by all").fetchdf()
    b=f[f.buy&~f.amm]; lb=l[l.buy&~l.amm]; print(nm,len(z),'| curve buys landed',int(lb.n.sum()),'by wallets',int(lb.ws.sum()),'| failed',int(b.n.sum()),'by wallets',int(b.ws.sum()))
    print(f.head(12).to_string())
    # of the wallets that tried to buy in these seconds: share that got in
    q=c.sql(f"""with a as (select m.id,w,0 ok from '{O}/fail.parquet' f join m using(id) where buy and not amm and f.ts between m.t-1 and m.t+10 union all select m.id,w,1 from '{O}/tr.parquet' f join m using(id) join '{O}/clock.parquet' k using(slot) where buy and not amm and k.t between m.t-1 and m.t+10),
      g as (select id,w,max(ok) ok,count(*) n from a group by 1,2) select count(*),avg(ok),avg((n=1)::int) filter (where ok=1) from g""").fetchall(); print('wallet-coin pairs that tried, share that got in, first try',q)
