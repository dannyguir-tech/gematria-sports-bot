# SOL price of the sample day, from coins traded against both USDC and SOL.
import duckdb
c=duckdb.connect(); c.execute("set threads=4; set memory_limit='10GB'")
# SOL price that day: the same coin traded against USDC and against SOL in the same minute
r=c.sql("""with p as (select mint, ts//600 m, quote_mint, median((r2+coalesce(r3,0))/nullif(r1,0)) px, count(*) n from 'raw/data/*.parquet'
 where not failed and venue='pumpswap' and quote_mint in ('So11111111111111111111111111111111111111112','EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v') group by all having n>=5)
 select a.m//6 as hr, median((b.px/1e6)/(a.px/1e9)) as solusd, count(*) n from p a join p b on a.mint=b.mint and a.m=b.m and a.quote_mint like 'So1%' and b.quote_mint like 'EPj%' group by 1 order by 1""").fetchall()
print([ (round(x[1],1),x[2]) for x in r][:24])
