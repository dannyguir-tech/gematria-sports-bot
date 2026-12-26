# recorded order book (BTC 5m, Aug 8-21): make the event file of a day, run the replay, delete the big file
import sys,time,os,subprocess; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb,numpy as np,pandas as pd
f=dict(json.load(open(R+'/a_tree.json'))); D='mileswangs/polymarket-btc-updown-5m-orderbook-tick-data'
QS='10,20,30,50,100,850,880,900,910,920,930,940,950,960,970,980'
def day(d):
    out=f'{R}/sim/A_{d}.csv'
    if os.path.exists(out): return
    t=time.time(); p=f'l2/date={d}/part-0.parquet'; get(D,p,R+'/a/'+p,f[p]); q=f'trades/date={d}/part-0.parquet'; get(D,q,R+'/a/'+q,f[q]); t1=time.time()
    c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='3GB'; set temp_directory='{R}/sim/tmp_{d}'"); M=f"read_parquet('{R}/a/markets.parquet')"; c.execute(f"create temp table mk as select row_number() over(order by start_time)::int m,market_slug s,epoch_ms(end_time) en from {M}")
    lv='round(pc_price*1000)::int'
    c.execute(f"""create temp table ev as
      select mk.m,(en-epoch_ms(timestamp))::int t,0::tinyint k,case when pc_side='BUY' then 0 else 1 end::tinyint s,(case when pc_side='BUY' then {lv} else 1000-{lv} end)::smallint p,pc_size::float z,round(coalesce(best_bid,0)*1000)::smallint bb,round(coalesce(best_ask,1)*1000)::smallint ba,epoch_us(timestamp) u,0 o
        from read_parquet('{R}/a/{p}') l join mk on mk.s=l.market_slug where event_type='price_change' and (case when pc_side='BUY' then {lv} else 1000-{lv} end) in ({QS})
      union all select m,t,1::tinyint,0::tinyint,0::smallint,0::float,bb,ba,u,1 from (select mk.m,(en-epoch_ms(timestamp))::int t,round(coalesce(best_bid,0)*1000)::smallint bb,round(coalesce(best_ask,1)*1000)::smallint ba,epoch_us(timestamp) u,lag(best_bid) over w lb,lag(best_ask) over w la,best_bid,best_ask from read_parquet('{R}/a/{p}') l join mk on mk.s=l.market_slug where event_type='price_change' window w as (partition by market_slug order by timestamp)) where lb is distinct from best_bid or la is distinct from best_ask
      union all select mk.m,(en-epoch_ms(timestamp))::int,2::tinyint,case when (outcome='yes')=(side='SELL') then 0 else 1 end::tinyint,(case when side='SELL' then round(price*1000) else 1000-round(price*1000) end)::smallint,size::float,0::smallint,0::smallint,epoch_us(timestamp),-1 from read_parquet('{R}/a/{q}') tr join mk on mk.s=tr.market_slug
      union all select mk.m,(en-epoch_ms(timestamp))::int,0::tinyint,sd::tinyint,tk::smallint,z::float,round(coalesce(bid_prices[1],0)*1000)::smallint,round(coalesce(ask_prices[1],1)*1000)::smallint,epoch_us(timestamp),0 from (select market_slug,timestamp,bid_prices,ask_prices,sd,tk,case when sd=0 then coalesce(list_extract(bid_sizes,list_position(list_transform(bid_prices,lambda x: round(x*1000)::int),tk)),0) else coalesce(list_extract(ask_sizes,list_position(list_transform(ask_prices,lambda x: round(x*1000)::int),1000-tk)),0) end z
         from (select *,row_number() over(partition by market_slug order by timestamp) rn from read_parquet('{R}/a/{p}') where event_type='book') b,unnest([{QS}]) q(tk),unnest([0,1]) x(sd) where rn<=2 or rn%20=0) b join mk on mk.s=b.market_slug""")
    a=c.execute("select m,t,k,s,p,z,bb,ba from ev order by m,u,o").fetchnumpy(); n=len(a['m']); dt=np.dtype([('m','<i4'),('t','<i4'),('k','i1'),('s','i1'),('p','<i2'),('z','<f4'),('bb','<i2'),('ba','<i2')]); r=np.zeros(n,dt)
    for x in dt.names: r[x]=a[x]
    b=f'{R}/sim/A_{d}.bin'; r.tofile(b); c.execute(f"copy mk to '{R}/sim/A_mk.parquet' (format parquet)"); c.close(); t2=time.time(); subprocess.run([R+'/sim/sim',b,out+'.tmp',QS,'200,1000,3000','20,100','300000,120000,60000','0'],check=True); os.replace(out+'.tmp',out); os.remove(b); os.remove(R+'/a/'+p); os.system(f'rm -rf {R}/sim/tmp_{d}'); print(d,n,'events, load',round(t1-t),'prep',round(t2-t1),'sim',round(time.time()-t2),'s',flush=True)
if __name__=='__main__':
    for d in sys.argv[3:]: day(d)
