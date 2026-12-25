# share of known wallets among all buyers of the last 5.5 minutes at the calls of the 5.3 test (old windows)
import sys,json; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2500MB'"); c.execute(f"attach '{S}/realday/day.duckdb' as d15 (read_only)"); R=[]
for per,dn in (('sep','bin_sep'),('oct','bin_oct'),('oct15','bin')):
    for z in json.load(open(f'{S}/realday/{dn}/calls-60.json')): R.append((per+str(z['c']),per,z['mint'],float(z['t'])))
K=pd.DataFrame(R,columns=['c','per','mint','t']).drop_duplicates('c'); c.register('K0',K); c.execute(f"create table K as select K0.*, m.id from K0 left join '{P}/meta/coin.parquet' m on m.m0=K0.mint"); c.execute("create table b(c varchar, w ubigint)"); plan=json.load(open(P+'/plan.json'))
for f,lo,hi in plan['B']['files']:
    k=np.load(f'{P}/tr/{f}.clock.npz'); a,b=np.interp([lo,hi],k['slot'],k['t']); q=K[(K.per!='oct15')&(K.t>=a)&(K.t-330<=b)]
    if not len(q): continue
    c.register('q',pd.DataFrame(dict(c=q.c,s1=np.interp(q.t,k['t'],k['slot']),s0=np.interp(q.t-330,k['t'],k['slot'])))); c.execute(f"insert into b select distinct q.c, t.w from '{P}/tr/{f}.parquet' t join K using(id) join q on q.c=K.c where t.buy and t.slot>q.s0 and t.slot<=q.s1+1 and t.slot between {lo} and {hi}"); print(f,len(q),flush=True)
c.execute("insert into b select distinct K.c, hash(x.wallet) from d15.tr x join K using(mint) where K.per='oct15' and x.buy and x.ts<=K.t and x.ts>K.t-330"); c.execute("create table bb as select distinct c,w from b")
c.execute(f"create table l as select 'sep' per, 'new' g, w from '{P}/lists_sepfresh.parquet' where l='seen15' union all select 'oct','new',w from '{P}/lists_octfresh.parquet' where l='seen15' union all select 'oct15','new',w from '{P}/lists_octlate.parquet' where l='seen15' union all select p,'old',w from '{P}/lists_augbegin.parquet', (select unnest(['sep','oct','oct15']) p) where l='seen15'")
o=c.sql("select K.c, K.per, K.t, count(*) nb5, count(a.w) kn, count(o.w) ko from K join bb using(c) left join (select * from l where g='new') a on a.per=K.per and a.w=bb.w left join (select * from l where g='old') o on o.per=K.per and o.w=bb.w group by all").fetchdf(); o.to_parquet(P+'/crowdold.parquet'); print(o.groupby('per')[['nb5','kn','ko']].agg(['median','mean']).round(1).to_string())
