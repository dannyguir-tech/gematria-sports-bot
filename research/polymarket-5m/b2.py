# the newest rounds in the same tables: st, low, map (one day at a time)
import sys,glob,os,json,time,pandas as pd; R=sys.argv[1]; sys.path.insert(0,R+'/src'); import duckdb; from ext2 import static
res=json.load(open(R+'/b/res.json')); r=pd.DataFrame([(k,float(v[1][0])) for k,v in res.items() if set(v[1])=={'0','1'}],columns=['slug','upw']); r['st']=r.slug.str.split('-').str[-1].astype('int64'); X=('0xe111180000d2663c0091e4f400237545b87b996b','0xe3333700ca9d93003f00f0f71f8515005f6c00aa')
for d in sorted(os.path.basename(p) for p in glob.glob(R+'/b/data/fills/*')):
    if os.path.exists(f'{R}/b/st/{d}.parquet'): continue
    t=time.time(); c=duckdb.connect(); c.execute("set threads=2; set memory_limit='3GB'; set preserve_insertion_order=false"); c.register('r',r); ep=int(time.mktime(time.strptime(d,'%Y-%m-%d')))
    c.execute(f"""create temp table x as select f.coin,'5m' tf,r.st,((f.outcome='up')=(f.side='buy')) mup,f.side='buy' mb,r.st+300-epoch(f.block_ts) left_,f.price p,f.size sh,hash(f.maker) mw,hash(f.taker) tw,case when f.outcome='up' then r.upw else 1-r.upw end pay
      from read_parquet('{R}/b/data/fills/{d}/*.parquet') f join r using(slug) where f.taker not in {X}""")
    c.execute("""create temp view h as select coin,tf,st,left_,sh,1 mk,mb ex,case when mb then p else 1-p end q,case when mb then pay else 1-pay end w,mup up,mw wal from x
      union all select coin,tf,st,left_,sh,0 mk,not mb ex,case when mb then 1-p else p end q,case when mb then 1-pay else pay end w,not mup up,tw wal from x""")
    c.execute(f"copy (select coin,tf,st::int st,up,left_::int left_,q::float q,sh::float sh,mk::utinyint mk,ex,w::float w,wal from h where q<=0.0505 and q>0) to '{R}/b/low/{d}.parquet' (format parquet,compression zstd)")
    c.execute(f"""copy (with a as (select coin,tf,st,up,mk,ex,case when q<0.04 or q>0.96 then round(q*1000)::int else round(q*100)::int*10 end tick,
        case when left_>300 then 7 when left_>120 then 6 when left_>60 then 5 when left_>30 then 4 when left_>10 then 3 when left_>0 then 2 when left_>-10 then 1 else 0 end tb,count(*) n,sum(sh) sh,sum(sh*q) usd,sum(sh*w) paid,max(w) w from h group by all)
        select '{d}' d,coin,tf,mk::utinyint mk,ex,tick,tb,sum(n) n,count(*) toks,sum(w) tokw,sum(sh) sh,sum(usd) usd,sum(paid) paid,sum((paid-usd)*(paid-usd)) sq from a group by all) to '{R}/b/map/{d}.parquet' (format parquet,compression zstd)""")
    n=c.execute("select count(*),count(distinct (coin,st)),min(left_),max(left_) from x").fetchone(); static(c,"(select * from h where mk=1)",f'{R}/b/st/{d}.parquet',d); c.close(); print(d,n,round(time.time()-t,1),'s',flush=True)
