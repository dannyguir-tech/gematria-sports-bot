# one row per wallet and stretch: results and habits. A = Aug 10 - Sep 4, B = Sep 8 - Oct 7
import duckdb,sys,time
S=sys.argv[1]; P=S+'/copy'; O=S+'/people'; t0=time.time(); c=duckdb.connect(); c.execute(f"set threads=4; set memory_limit='11GB'; set temp_directory='{O}/tmp'; set preserve_insertion_order=false")
for st in 'AB':
    c.execute(f"""copy (with q as (select w,id,t,age,mc,buy,chg60,chg300,dd,cost,pnl,hold,ntr,amm,flags,n60,vol60,buyers,peak4h, floor(t/86400)::int d, floor(t/3600)::int%24 hr, greatest(pnl/greatest(cost,.05),-1) r from '{P}/sig/{st}_*.parquet' where flags&2=0),
      h as (select w, bit_or(1<<hr) hm, count(distinct hr) nh from q group by w having count(*)>=15)
      select q.w, count(*)::int as n, count(distinct d)::int as ndays, sum(cost)::float as cost, sum(pnl)::float as pnl, avg(r)::float as r, avg(least(r,3))::float as rc, avg(least(r,1))::float as r1, median(r)::float as rmed, stddev(least(r,3))::float as rsd, avg((r>0)::int)::float as win, avg((r<=-.5)::int)::float as half,
        max(pnl)::float as best, median(cost)::float as mcost, median(age)::float as mage, median(mc)::float as mmc, median(case when hold>=0 then hold end)::float as mhold, avg((hold<0)::int)::float as nosell, avg((hold>=0 and hold<10)::int)::float as fast, avg((age<10)::int)::float as early, avg((age<2)::int)::float as ins,
        avg((flags&1)::int)::float as transf, avg(amm::int)::float as pool, avg(ntr)::float as ntr, median(dd)::float as mdd, median(chg300)::float as mchg, median(chg60)::float as mchg60, median(vol60)::float as mvol, any_value(nh)::int as nh, any_value(hm)::bigint as hm, count(distinct id)::int as ids
      from q join h using(w) group by q.w) to '{O}/w_{st}.parquet'"""); print(st,round(time.time()-t0),'s',c.sql(f"select count(*),sum(n),sum(pnl),sum(cost),avg((pnl>0)::int) from '{O}/w_{st}.parquet'").fetchall(),flush=True)
    print('  all wallets of the stretch',c.sql(f"select count(*),sum(n),round(sum(own)),round(sum(cost)),avg((own>0)::int) from (select w,sum(n) n,sum(own) own,sum(cost) as cost from '{P}/wd_{st}.parquet' group by w)").fetchall(),flush=True)
