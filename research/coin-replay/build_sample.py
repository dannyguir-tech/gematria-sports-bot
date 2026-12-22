# pumpdatafun/pump-fun-trades-sample (raw/data, raw/launches) -> day.duckdb.
# One row per landed trade of coins launched that day (SOL-quoted curve + own migration pool), with the state AFTER the trade.
import duckdb,time
t0=time.time()
c=duckdb.connect('day.duckdb'); c.execute("set threads=4; set memory_limit='11GB'; set preserve_insertion_order=false")
W="'So11111111111111111111111111111111111111112'"
c.execute(f"create or replace table launch as select mint, creator, payer, name, symbol, ts as created_ts, slot as created_slot, idx as created_idx from 'raw/launches/*.parquet' where quote_mint={W}")
c.execute(f"""create or replace table t0 as
select d.mint, d.ts, d.slot, d.idx, d.seq, (d.venue='pumpswap') as amm, d.wallet, (d.side='buy') as buy, d.sol_lamports/1e9 as sol, d.token_amount/1e6 as tok,
  d.r1, d.r2, d.r3, d.fee_lamports, d.tip_lamports, d.mayhem, d.pool
from 'raw/data/*.parquet' d join launch l using (mint)
where not d.failed and d.quote_mint={W} and (d.venue='curve' or d.migration_pool)""")
print('t0',c.sql("select count(*), count(distinct mint) from t0").fetchall(), round(time.time()-t0,1),'s')
# state after: curve rows carry it; PumpSwap rows carry the state BEFORE, so use the next row's (same pool)
c.execute("""create or replace table tr as
with x as (select *, lead(r1) over w as nr1, lead(r2) over w as nr2, lead(r3) over w as nr3 from t0 window w as (partition by mint, amm order by ts, slot, idx, seq))
select mint, ts, slot, idx, seq, amm, wallet, buy, sol, tok, fee_lamports, tip_lamports, mayhem,
  case when not amm then r1/1e9 when nr1 is not null then (nr2+coalesce(nr3,0))/1e9
       when buy then (r2+coalesce(r3,0))/1e9 + sol*0.99 else (r2+coalesce(r3,0))/1e9 - sol end as q,
  case when not amm then r2/1e6 when nr1 is not null then nr1/1e6 when buy then r1/1e6 - tok else r1/1e6 + tok end as b
from x""")
c.execute("create or replace table coin as select l.*, n.n, n.mayhem, n.last_ts, n.maxp, n.firstp, n.grad from launch l join (select mint, count(*) n, bool_or(mayhem) mayhem, max(ts) last_ts, max(q/b) maxp, arg_min(q/b,(ts,slot,idx,seq)) firstp, bool_or(amm) grad from tr group by 1) n using (mint)")
print('coins',c.sql("select mayhem, count(*), sum(n), sum(grad::int), count(*) filter (where n>=300), count(*) filter (where maxp/firstp>=10), count(*) filter (where maxp/firstp>=50) from coin group by 1").fetchall())
print(c.sql("select * from tr limit 3").fetchall())
c.execute("drop table t0"); print(round(time.time()-t0,1),'s')
