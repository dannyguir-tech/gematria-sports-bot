# one day of all Polymarket trades -> short crypto rounds only. low: every position that cost at most 5 cents a share, with wallet; map: sums by price and time left. The day file is deleted afterwards.
import sys,time,os; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb
f=dict(json.load(open(R+'/c_tree.json')))
def day(d,th=1,mem='2500MB'):
    if os.path.exists(f'{R}/c/map/{d}.parquet'): return
    t=time.time(); p=f'data/year={d[:4]}/day_{d}.parquet'; loc=f'{R}/c/raw/{d}.parquet'; get('ieshuaganocry/polymarket-onchain-trades',p,loc,f[p]); t1=time.time()
    c=duckdb.connect(); c.execute(f"set threads={th}; set memory_limit='{mem}'; set preserve_insertion_order=false; set temp_directory='{R}/c/tmp_{d}'")
    ep=int(time.mktime(time.strptime(d,'%Y-%m-%d')))
    c.execute(f"create temp table u as select asset_id,row_number() over(order by st,coin,tf,outcome)::int k,coin,tf,st,st+case tf when '5m' then 300 else 900 end en,outcome='Up' up,pay from '{R}/c/up.parquet' where tf in ('5m','15m') and pay is not null and st between {ep}-172800 and {ep}+172800")
    # q = what one share of the held side costs; mk = the holder's order was resting; ex = the holder really bought that token (else sold the other side, same bet)
    c.execute(f"""create temp table x as select u.coin,u.tf,u.st,(u.up=(t.operation_type='buy')) mup, t.operation_type='buy' mb, u.en-epoch(t.block_timestamp) left_, t.price p,t.size sh,hash(t.wallet_address) mw,hash(t.counterparty) tw,pay
      from read_parquet('{loc}') t join u using(asset_id) where event_type='trade' and wallet_role='maker' and counterparty is not null""")
    # maker holds: buy T at p -> T at p ; sell T at p -> other side at 1-p. pay = payout of T
    c.execute("""create temp view h as select coin,tf,st,left_,sh,1 mk,mb ex,case when mb then p else 1-p end q,case when mb then pay else 1-pay end w,mup up,mw wal from x
      union all select coin,tf,st,left_,sh,0 mk,not mb ex,case when mb then 1-p else p end q,case when mb then 1-pay else pay end w,not mup up,tw wal from x""")
    c.execute(f"copy (select coin,tf,st::int st,up,left_::int left_,q::float q,sh::float sh,mk::utinyint mk,ex,w::float w,wal from h where q<=0.0505 and q>0) to '{R}/c/low/{d}.tmp' (format parquet,compression zstd)"); os.replace(f'{R}/c/low/{d}.tmp',f'{R}/c/low/{d}.parquet')
    c.execute(f"""copy (with a as (select coin,tf,st,up,mk,ex,case when q<0.04 or q>0.96 then round(q*1000)::int else round(q*100)::int*10 end tick,
        case when left_>300 then 7 when left_>120 then 6 when left_>60 then 5 when left_>30 then 4 when left_>10 then 3 when left_>0 then 2 when left_>-10 then 1 else 0 end tb,count(*) n,sum(sh) sh,sum(sh*q) usd,sum(sh*w) paid,max(w) w from h group by all)
        select '{d}' d,coin,tf,mk::utinyint mk,ex,tick,tb,sum(n) n,count(*) toks,sum(w) tokw,sum(sh) sh,sum(usd) usd,sum(paid) paid,sum((paid-usd)*(paid-usd)) sq from a group by all) to '{R}/c/map/{d}.parquet' (format parquet,compression zstd)""")
    n=c.execute("select count(*),count(distinct (coin,tf,st)) from x").fetchone(); c.close(); os.remove(loc); print(d,round(f[p]/1e6),'MB load',round(t1-t,1),'s, work',round(time.time()-t1,1),'s',n,os.path.getsize(f'{R}/c/low/{d}.parquet')>>20,'MB low',flush=True)
if __name__=='__main__':
    for d in sys.argv[2:]: day(d)
