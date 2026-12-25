# per wallet and day: what Runner / Steady made behind each wallet (3 s). "b" = buys before 20:00 UTC only (their 4 hours are over at midnight)
import duckdb,sys,time
S=sys.argv[1]+'/copy'; st=sys.argv[2]; c=duckdb.connect(); c.execute(f"set threads=2; set memory_limit='6GB'; set temp_directory='{S}/tmpwd2{st}'; set preserve_insertion_order=false")
c.execute(f"""copy (select w, floor(t/86400)::int as d, count(*)::int n, count(*) filter (where b)::int nb, sum(least(run3,3)) r, sum(least(run3,3)) filter (where b) rb, sum(least(run3,3)^2) rr, sum(least(run3,3)^2) filter (where b) rrb, sum(least(std3,3)) s, sum(least(std3,3)) filter (where b) sb, sum(least(f3,3)) f, sum(least(gap3,1)) g
 from (select *, (t - floor(t/86400)*86400)<72000 as b from '{S}/sig2/{st}_*.parquet') group by 1,2) to '{S}/wd2_{st}.parquet'"""); print(st,c.sql(f"select count(*) from '{S}/wd2_{st}.parquet'").fetchall())
