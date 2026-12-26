# like ext.py, plus st: for a bid of 100 shares that just sits at one price in a time window, how often is it filled (with D shares ahead in line) and how often does that side win
import sys,time,os; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb
f=dict(json.load(open(R+'/c_tree.json')))
E=[1200,900,600,300,120,60,30,10,0,-30]; W={'5m':[(600,0),(300,0),(120,0),(60,0),(30,0),(10,0),(300,60),(120,30),(60,10),(0,-30)],'15m':[(1200,0),(900,0),(300,0),(120,0),(60,0),(30,0),(10,0),(900,60),(300,60),(120,30),(60,10),(0,-30)]}
def static(c,src,out,day,lag=2.4):
    # src has coin,tf,st,up,left_ (chain time),sh,q,w for resting orders; tick in tenths of a cent
    c.execute(f"create or replace temp table v as select coin,tf,st,up,max(w) w,case when q<0.0395 or q>0.9605 then round(q*1000)::int else round(q*100)::int*10 end tick,"+','.join(f"sum(case when left_+{lag}<={E[i]} and left_+{lag}>{E[i+1]} then sh else 0 end) b{i}" for i in range(9))+f" from {src} where abs(q*1000-round(q*1000))<0.03 and left_<1200 group by all")
    parts=[]
    for tf,ws in W.items():
        for a,b in ws:
            s='+'.join(f'b{i}' for i in range(9) if E[i]<=a and E[i+1]>=b); parts.append(f"select coin,tf,tick,{a} t0,{b} t1,w,{s} v from v where tf='{tf}' and {s}>0")
    c.execute("create or replace temp table vw as "+' union all '.join(parts))
    c.execute(f"copy (select '{day}' d,coin,tf,tick,t0,t1,D,count(*)::int n,sum(w)::float won,sum(v)::float v from vw,(select unnest([0,100,300,1000,3000,10000]) D) where v>=D+100 group by all) to '{out}.tmp' (format parquet,compression zstd)"); os.replace(out+'.tmp',out)
def day(d,th=1,mem='2200MB'):
    if os.path.exists(f'{R}/c/st/{d}.parquet'): return
    t=time.time(); p=f'data/year={d[:4]}/day_{d}.parquet'; loc=f'{R}/c/raw/{d}.parquet'; get('ieshuaganocry/polymarket-onchain-trades',p,loc,f[p]); t1=time.time()
    c=duckdb.connect(); c.execute(f"set threads={th}; set memory_limit='{mem}'; set preserve_insertion_order=false; set temp_directory='{R}/c/tmp_{d}'")
    ep=int(time.mktime(time.strptime(d,'%Y-%m-%d')))
    c.execute(f"create temp table u as select asset_id,coin,tf,st,st+case tf when '5m' then 300 else 900 end en,outcome='Up' up,pay from '{R}/c/up.parquet' where tf in ('5m','15m') and pay is not null and st between {ep}-172800 and {ep}+172800")
    c.execute(f"""create temp table x as select u.coin,u.tf,u.st,(u.up=(t.operation_type='buy')) mup, t.operation_type='buy' mb, u.en-epoch(t.block_timestamp) left_, t.price p,t.size sh,hash(t.wallet_address) mw,hash(t.counterparty) tw,pay
      from read_parquet('{loc}') t join u using(asset_id) where event_type='trade' and wallet_role='maker' and counterparty is not null""")
    c.execute("""create temp view h as select coin,tf,st,left_,sh,1 mk,mb ex,case when mb then p else 1-p end q,case when mb then pay else 1-pay end w,mup up,mw wal from x
      union all select coin,tf,st,left_,sh,0 mk,not mb ex,case when mb then 1-p else p end q,case when mb then 1-pay else pay end w,not mup up,tw wal from x""")
    if not os.path.exists(f'{R}/c/map/{d}.parquet'):
        c.execute(f"copy (select coin,tf,st::int st,up,left_::int left_,q::float q,sh::float sh,mk::utinyint mk,ex,w::float w,wal from h where q<=0.0505 and q>0) to '{R}/c/low/{d}.tmp' (format parquet,compression zstd)"); os.replace(f'{R}/c/low/{d}.tmp',f'{R}/c/low/{d}.parquet')
        c.execute(f"""copy (with a as (select coin,tf,st,up,mk,ex,case when q<0.04 or q>0.96 then round(q*1000)::int else round(q*100)::int*10 end tick,
        case when left_>300 then 7 when left_>120 then 6 when left_>60 then 5 when left_>30 then 4 when left_>10 then 3 when left_>0 then 2 when left_>-10 then 1 else 0 end tb,count(*) n,sum(sh) sh,sum(sh*q) usd,sum(sh*w) paid,max(w) w from h group by all)
        select '{d}' d,coin,tf,mk::utinyint mk,ex,tick,tb,sum(n) n,count(*) toks,sum(w) tokw,sum(sh) sh,sum(usd) usd,sum(paid) paid,sum((paid-usd)*(paid-usd)) sq from a group by all) to '{R}/c/map/{d}.tmp' (format parquet,compression zstd)"""); os.replace(f'{R}/c/map/{d}.tmp',f'{R}/c/map/{d}.parquet')
    static(c,f"(select * from h where mk=1 and st>={ep}+300 and st<{ep}+86400-1000)",f'{R}/c/st/{d}.parquet',d)
    c.close(); os.remove(loc); os.system(f'rm -rf {R}/c/tmp_{d}'); print(d,round(f[p]/1e6),'MB load',round(t1-t,1),'s, work',round(time.time()-t1,1),'s',flush=True)
if __name__=='__main__':
    for d in sys.argv[2:]: day(d)
