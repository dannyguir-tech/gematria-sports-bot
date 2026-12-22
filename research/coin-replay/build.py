# Slinky21/Pumpfun_v2_dataset (parquet files in raw/) -> <tag>.duckdb: launches, curve trades, trades in the coin's own pool.
# usage: python build.py <tag> <file time>,<file time>,...   e.g. sep 20260916T031625,20260916T151655,20260917T031705
import duckdb,sys,time
tag,files=sys.argv[1],sys.argv[2].split(',')
t0=time.time(); c=duckdb.connect(f'{tag}.duckdb'); c.execute("set threads=2; set memory_limit='6GB'; set TimeZone='UTC'")
F=lambda k:"["+",".join(f"'raw/{k}_{x}.parquet'" for x in files)+"]"
W="So11111111111111111111111111111111111111112"
c.execute(f"create or replace table launch as select mint, any_value(creator) creator, any_value(tx_signer) payer, any_value(symbol) symbol, any_value(is_mayhem_mode) mayhem, min(epoch(block_time)) created_ts, min(slot) created_slot from read_parquet({F('create')}) group by mint")
c.execute(f"create or replace table grad as select mint, any_value(pool) pool, any_value(mint_amount)/1e6 mt, any_value(sol_amount)/1e9 st, min(epoch(block_time)) ts from read_parquet({F('graduate')}) group by mint")
print('launches',c.sql("select count(*), sum(mayhem::int) from launch").fetchall(),'grad',c.sql("select count(*), quantile_cont(st,[0.02,0.1,0.5,0.9,0.98]), quantile_cont(mt,[0.02,0.5,0.98]) from grad").fetchall(),round(time.time()-t0,1))
c.execute(f"""create or replace table curve as select t.mint, epoch(t.block_time) ts, t.slot, t.tx_index idx, false amm, t.trade_user wallet, coalesce(t.is_buy,false) buy, t.sol_amount/1e9 sol, t.token_amount/1e6 tok, t.virtual_sol_reserves/1e9 q, t.virtual_token_reserves/1e6 b, t.signature sig
 from read_parquet({F('trade')}) t semi join launch l on l.mint=t.mint where t.token_amount>0""")
print('curve',c.sql("select count(*),count(distinct mint) from curve").fetchall(),round(time.time()-t0,1))
c.execute(f"""create or replace table amm as select g.mint, epoch(s.block_time) ts, s.slot, s.tx_index idx, true amm, s.trader wallet, s.input_mint='{W}' buy, (case when s.input_mint='{W}' then s.input_amount else s.output_amount end)/1e9 sol,
 (case when s.input_mint='{W}' then s.output_amount else s.input_amount end)/1e6 tok, s.signature sig from read_parquet({F('swap')}) s join grad g on g.pool=s.pool join launch l on l.mint=g.mint
 where s.dex='pumpswap' and (s.input_mint='{W}' or s.output_mint='{W}') and s.input_amount>0 and s.output_amount>0""")
print('amm',c.sql("select count(*),count(distinct mint) from amm").fetchall(),round(time.time()-t0,1))
