# what matters for the test: is the price change over the next 5 minutes the same in the rebuilt data as in the real data?
import duckdb,sys,numpy as np,pandas as pd,time
pd.set_option('display.width',250,'display.max_columns',40); t0=time.time()
S=sys.argv[1]; f=sys.argv[2]; FO=sys.argv[3]; V=S+'/dl/slink'; c=duckdb.connect(); c.execute("set threads=3; set memory_limit='8GB'; set TimeZone='UTC'"); lo,hi=c.execute(f"select min(slot)+500,max(slot)-9500 from '{V}/tr.parquet'").fetchone()
c.execute(f"create table co as select * from '{S}/T/{FO}/{f}.co.parquet'"); c.execute(f"create table cr as select mint,min(slot) s0,bool_or(coalesce(is_mayhem_mode,false)) may,min(virtual_sol_reserves)/1e9 vs from '{V}/cr.parquet' group by 1")
c.execute(f"create table g as select cr.mint,co.id,cr.s0 from cr join co using(mint) where cr.s0 between {lo} and {hi} and vs between 29 and 31 and not may and bad=0")
# real state after each slot: curve price in SOL per token; pool price = last swap price
c.execute(f"""create table ra as select g.id,x.slot,p,0 amm from (select mint,slot,arg_max(virtual_sol_reserves::double/virtual_token_reserves::double,tx_index)*1e6 p from '{V}/tr.parquet' group by 1,2) x join g using(mint)
 union all select g.id,s.slot,arg_max(case when direction then input_amount::double/greatest(output_amount,1) else output_amount::double/greatest(input_amount,1) end,tx_index)*1e6 p,1 amm from '{V}/sw.parquet' s join '{V}/gr.parquet' gr on gr.pool=s.pool join g on g.mint=gr.mint where dex='pumpswap' and least(input_amount,output_amount)>1000 group by 1,2""")
K=32.19e24; c.execute(f"create table rb as select id,slot,last(case when amm=0 then {K}/(v::double*v::double)*1e6 else 206.9e12*84.99e9/(v::double*v::double)*1e6 end order by rid) p,max(amm) amm,sum((anch&1)::int) an,sum(((buy=1) and fake=0)::int) nb,count(*) n from (select *,row_number() over () rid from '{S}/T/{FO}/{f}.tr.parquet') t join g using(id) group by 1,2")
# entry moments: every 60 s between 1 and 15 min of age, coin with 20+ trades so far and a trade in the last 25 slots
c.execute("create table e as select g.id,g.s0,g.s0+150*k s1 from g, range(1,16) r(k)")
q=f"""with a as (select e.id,e.s1,ra.p p0,ra.slot sl from e asof join ra on ra.id=e.id and ra.slot<=e.s1), b as (select a.*,ra.p p1,ra.amm am1 from a asof join ra on ra.id=a.id and ra.slot<=a.s1+750)
 , c1 as (select b.*,rb.p q0 from b asof join rb on rb.id=b.id and rb.slot<=b.s1), d as (select c1.*,rb.p q1 from c1 asof join rb on rb.id=c1.id and rb.slot<=c1.s1+750)
 select d.*,(select sum(nb) from rb where rb.id=d.id and rb.slot between d.s1-375 and d.s1) nb,(select sum(an) from rb where rb.id=d.id and rb.slot between d.s1-375 and d.s1) an from d where sl>=s1-25"""
x=c.execute(q).df(); x=x[x.nb>=10].copy(); x['r']=x.p1/x.p0-1; x['s']=x.q1/x.q0-1; x['e0']=x.q0/x.p0-1; x['sh']=x.an/x.nb; print('moments',len(x),'coins',x.id.nunique(),round(time.time()-t0),'s')
def L(d,n): 
    e=d.s-d.r; print(f"{n:26s} n {len(d):6d} | entry price off >1%: {100*np.mean(abs(d.e0)>.01):5.2f}% | 5-min change real {100*d.r.mean():7.2f}% rebuilt {100*d.s.mean():7.2f}% | difference mean {100*e.mean():6.2f}% , off by >2 points: {100*np.mean(abs(e)>.02):5.2f}% , corr {np.corrcoef(d.r,d.s)[0,1]:.3f}")
L(x,'all'); 
for a,b in ((0,.1),(.1,.2),(.2,.3),(.3,.5),(.5,1.01)): L(x[(x.sh>=a)&(x.sh<b)],f'round share {a}-{b}')
g=x[x.am1==1]; L(g,'ended in the pool'); L(x[x.am1==0],'still on the curve')
h=duckdb.connect().execute(f"select id from '{S}/T/b4/{f}.co.parquet' where how>0").fetchnumpy()['id']; z=x[x.id.isin(set(h.tolist()))]; print('--- only coins that the repair touches:',z.id.nunique()); L(z,'touched coins')
