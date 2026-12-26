# the post's bet on the newest rounds: resting bids at 0.1 cent (and 1 cent), everybody who did it
import duckdb,sys; R=sys.argv[1]; c=duckdb.connect(); c.execute("set threads=2; set memory_limit='2GB'"); q=lambda s:print(c.execute(s).fetchdf().round(3).to_string(),flush=True)
for nm,L in (('Nov 28 - Dec 20',f"read_parquet('{R}/b/low/*.parquet')"),('Jan 1 - Oct 26',f"read_parquet('{R}/c/low/*.parquet')")):
    for t in (1,10):
        q(f"""with a as (select wal,coin,tf,st,up,max(w) w,sum(sh) sh from {L} where mk=1 and ex and abs(q*1000-{t})<0.02 group by all), g as (select wal,count(*) bets,sum(w) won,sum(sh)*{t}/1000 usd,sum(sh*w) paid from a group by 1)
         select '{nm}' per,{t}/10 cents,count(*) wallets,sum(bets) bets,sum(won) won,1000*sum(won)/sum(bets) per1000,sum(usd) usd,sum(paid-usd) profit,count(*) filter(where bets>=300) heavy,count(*) filter(where bets>=300 and paid>usd) heavy_up from g""")
        q(f"""with a as (select coin,tf,st,up,max(w) w,sum(sh) sh from {L} where mk=1 and ex and abs(q*1000-{t})<0.02 group by all) select '{nm}' per,{t}/10 cents,count(*) sides,sum(w) won,1000*avg(w) per1000,1000*avg(w) filter(where sh>=300) per1000_300sh,sum(sh)*{t}/1000 usd,sum(sh*w)-sum(sh)*{t}/1000 profit from a""")
