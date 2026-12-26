# RabbitGo777/polymarket-updown-10s: every 5 / 15 minute round of a coin on a 10 second grid (best prices of both tokens), settlement feed and Binance on the same grid. One small file per coin, kind and day
import sys,os,time,datetime as dt,concurrent.futures as cf; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb
D='RabbitGo777/polymarket-updown-10s'; T=dict(json.load(open(R+'/rd/RabbitGo777__polymarket-updown-10s.json')))
def one(a):
    kind,coin,d=a; x=d.replace('-',''); f={'5m':f'polymarket.{coin}.5m_{x}','15m':f'polymarket.{coin}.15m_{x}','cl':f'chainlink.{coin}_{x}','bn':f'binance.{coin}_{x}'}[kind]; p=f'data/{d}/{f}.v4.10s.parquet'; out=f'{R}/k/d/{kind}_{coin}_{d}.parquet'
    if os.path.exists(out) or p not in T: return 0
    raw=f'{R}/k/raw_{kind}_{coin}_{d}.parquet'; get(D,p,raw,T[p]); c=duckdb.connect(); c.execute("set threads=1; set memory_limit='1GB'")
    if kind in('5m','15m'): q=f"select epoch(market_start_ts)::bigint st,epoch(ts)::bigint-epoch(market_start_ts)::bigint+10 e,outcome='Up' up,(max(winning_outcome)='Up')::int w,max(bid_price) bid,max(bid_size) bs,max(ask_price) ask,max(ask_size) az,max(quote_age_ms) age,bool_and(book_valid) ok,max(tick_size) tick,max(ask_price_01) ask2,max(ask_size_01) az2,sum(trades) tr from '{raw}' group by all order by 1,3,2"
    elif kind=='cl': q=f"select epoch(ts)::bigint ts,price,twap_60s tw,event_lag_ms lag from '{raw}' order by 1"
    else: q=f"select epoch(ts)::bigint ts,max(mid_close) filter(where instrument_class='spot') spot,max(mid_close) filter(where instrument_class='perp') perp from '{raw}' group by 1 order by 1"
    c.execute(f"copy ({q}) to '{out}.tmp' (format parquet)"); os.replace(out+'.tmp',out); os.remove(raw); return 1
if __name__=='__main__':
    d0,d1=dt.date.fromisoformat(sys.argv[2]),dt.date.fromisoformat(sys.argv[3]); days=[(d0+dt.timedelta(i)).isoformat() for i in range((d1-d0).days+1)]; J=[(k,c,d) for c in sys.argv[4].split(',') for k in sys.argv[5].split(',') for d in days]; t=time.time(); n=0
    with cf.ThreadPoolExecutor(6) as ex:
        for i,r in enumerate(ex.map(one,J)):
            n+=r
            if i%100==99: print(i+1,'of',len(J),round(time.time()-t),'s',flush=True)
    print('done',n,round(time.time()-t),'s')
