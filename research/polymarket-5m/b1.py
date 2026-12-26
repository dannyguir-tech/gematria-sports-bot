# newest rounds (Nov 28 - Dec 20): who won, then the same tables as for the ten months before
import sys,glob,os,json; R=sys.argv[1]; sys.path.insert(0,R+'/src'); import duckdb; from ext2 import static
c=duckdb.connect(); c.execute("set threads=3; set memory_limit='5GB'; set preserve_insertion_order=false"); F=f"read_parquet('{R}/b/data/fills/*/*.parquet')"
print(c.execute(f"describe select * from {F}").fetchall()); print(c.execute(f"select * from {F} limit 2").fetchdf().T.to_string())
print(c.execute(f"select exchange,count(*) n,min(block_ts),max(block_ts) from {F} group by 1").fetchall())
c.execute(f"create table r as select coin,slug,try_cast(regexp_extract(slug,'([0-9]+)$',1) as bigint) st,sum(case when outcome='up' then price else 1-price end*size) filter(where sec>303)/nullif(sum(size) filter(where sec>303),0) pa,max(sec) ms,count(*) n from {F} group by all")
print(c.execute("select coin,count(*) n,count(pa) late,sum((pa>.9 or pa<.1)::int) clear,avg((pa>.5)::int) up from r group by 1").fetchdf().to_string())
c.execute(f"copy r to '{R}/b/rounds.parquet' (format parquet)")
