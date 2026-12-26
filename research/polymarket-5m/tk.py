# who presses buy in the last minute (seconds 235-302 of the round), and what did it earn? on-chain fills Nov 28 - Dec 20, every taker order's own row
import sys,json; R=sys.argv[1]; import duckdb,pandas as pd,numpy as np; pd.set_option('display.width',220); pd.set_option('display.max_columns',40)
c=duckdb.connect(); c.execute("set threads=2; set memory_limit='5GB'"); r=json.load(open(R+'/b/res.json')); c.register('res',pd.DataFrame([(k,int(v[1][0])) for k,v in r.items()],columns=['slug','w']))
c.execute(f"""create table t as select f.maker wal,f.coin,f.slug,f.sec,f.block_ts,case when side='buy' then price else 1-price end q,size z,case when side='buy' then price*size else (1-price)*size end usd,fee,
  (case when side='buy' then ((outcome='up')::int=w)::int*size-price*size else price*size-((outcome='up')::int=w)::int*size end)-fee pnl,right(f.slug,10)::bigint st,side from read_parquet('{R}/b/data/fills/**/*.parquet') f join res using(slug)
  where f.sec between 235 and 303 and lower(f.taker) in ('0xe111180000d2663c0091e4f400237545b87b996b','0xe3333700ca9d93003f00f0f71f8515005f6c00aa')""")
print(c.execute("select count(*) n,count(distinct wal) wallets,round(sum(usd)) usd,round(sum(pnl)) pnl,round(sum(fee)) fee from t").fetchdf().to_string())
print(c.execute("select coin,floor(sec/10)*10 s,count(*) n,round(sum(usd)) usd,round(sum(pnl)) pnl,round(100*sum(pnl)/sum(usd),2) ret,round(sum(fee)) fee from t group by 1,2 order by 1,2").fetchdf().pivot(index='s',columns='coin',values=['usd','ret']).to_string())
c.execute(f"create table w as select wal,count(*) n,count(distinct slug) rounds,count(distinct st//86400) nd,avg(q) q,sum(usd) usd,sum(pnl) pnl,sum(pnl) filter(where st<1796774400) p1,sum(pnl) filter(where st>=1796774400) p2,sum(usd) filter(where st<1796774400) u1,sum(usd) filter(where st>=1796774400) u2,max(day_pnl) best from (select *,sum(pnl) over(partition by wal,st//86400) day_pnl from t where q between .02 and .98) group by 1")
print('wallets with 200+ rounds bought in the last minute (price 2-98c), 8+ days'); print(c.execute("select count(*) n,round(100*avg((pnl>0)::int),1) ahead,round(median(pnl)) med,round(sum(pnl)) pnl,round(100*sum(pnl)/sum(usd),2) ret from w where rounds>=200 and nd>=8").fetchdf().to_string())
for cc in ('btc',):
  pass
print(c.execute("select left(wal,10) wal,n,rounds,nd,round(q,2) q,round(usd) usd,round(pnl) pnl,round(100*pnl/usd,1) ret,round(p1) p1,round(p2) p2,round(best) best from w where rounds>=200 and nd>=8 order by pnl desc limit 25").fetchdf().to_string())
print('first half ahead -> second half',c.execute("select (p1>0) up1,count(*) n,round(100*avg((p2>0)::int),1) up2,round(median(p2)) med2,round(100*sum(p2)/sum(u2),2) ret2 from w where rounds>=200 and nd>=8 and p2 is not null and p1 is not null group by 1").fetchdf().to_string())
c.execute(f"copy t to '{R}/k/tk.parquet' (format parquet)")
