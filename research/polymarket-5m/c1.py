# the post's bet, everything together: resting bids at 0.1 cent in all short crypto rounds
import duckdb,sys; R=sys.argv[1]; c=duckdb.connect(); c.execute("set threads=2; set memory_limit='3GB'"); q=lambda s:print(c.execute(s).fetchdf().round(3).to_string(),flush=True)
L=f"(select 'c' src,* from read_parquet('{R}/c/low/*.parquet') union all select 'b',* from read_parquet('{R}/b/low/*.parquet'))"
c.execute(f"create table a as select src,wal,coin,tf,st,up,max(w) w,sum(sh) sh,sum(case when left_>-2.4 then sh else 0 end) shb from {L} where mk=1 and ex and abs(q*1000-1)<0.02 group by all")
q("select src,count(distinct wal) wallets,count(*) bets,sum(w) won,1000*avg(w) per1000,count(distinct (coin,tf,st)) rounds,sum(sh)/1000 usd,sum(sh*w)-sum(sh)/1000 profit,min(to_timestamp(st)),max(to_timestamp(st)) from a group by rollup(src)")
c.execute("create table g as select wal,count(*) bets,sum(w) won,sum(sh)/1000 usd,sum(sh*w)-sum(sh)/1000 pnl,count(distinct st//86400) nd from a group by 1")
q("select case when bets<100 then 'a <100' when bets<1000 then 'b 100-999' when bets<10000 then 'c 1000-9999' else 'd 10000+' end grp,count(*) wallets,sum((pnl>0)::int) up,sum(bets) bets,sum(won) won,sum(usd) usd,sum(pnl) pnl from g group by 1 order by 1")
q("select sum((pnl>0)::int) up,count(*) n,sum((won=0)::int) never_won from g"); q("select sum((pnl>0)::int) up,count(*) n from g where bets>=300"); q("select bets,won,usd,pnl,nd from g order by bets desc limit 8")
q("select strftime(to_timestamp(st),'%Y-%m') mo,count(*) bets,sum(w) won,1000*avg(w) per1000,sum(sh)/1000 usd,sum(sh*w)-sum(sh)/1000 profit from a group by 1 order by 1")
# one bet per round and side (many people share a win), before the end only
q("with s as (select src,coin,tf,st,up,max(w) w,sum(shb) sh from a where shb>0 group by all) select src,count(*) sides,sum(w) won,1000*avg(w) per1000,1000*avg(w) filter(where sh>=280) per1000_280,count(*) filter(where sh>=280) n280,sum(w) filter(where sh>=280) w280 from s group by rollup(src)")
