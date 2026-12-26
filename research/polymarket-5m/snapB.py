# best bid / ask of the Up token with sizes at every full second of every recorded round (BTC ETH SOL XRP, Nov 28 - Dec 20)
import sys,time,os,random,json; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb
D='estradax/polymarket-5m-updown'
def hour(h):
    d,hh=h.split('/'); out=f'{R}/b/snap/{d}_{hh}.parquet'
    if os.path.exists(out): return
    t=time.time(); p=f'{R}/b/tmp/s_{d}_{hh}.parquet'; get(D,f'data/book_changes/{h}.parquet',p); t1=time.time(); c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='2GB'; set temp_directory='{R}/b/tmp/ts_{d}_{hh}'")
    c.execute(f"create temp table e as select slug,seq,side='ask' a,price p,size z,round(coalesce(best_bid,0)*1000)::int bb,round(coalesce(best_ask,1)*1000)::int ba,epoch_ms(ts)/1000.0-right(slug,10)::bigint t from read_parquet('{p}') where outcome='up'")
    c.execute("create temp table q as select slug,unnest(range(0,301)) s from (select distinct slug from e)")
    # last row before every full second, then the last size of that best level
    c.execute("create temp table b as select q.slug,q.s,e.bb,e.ba,e.t lt from q asof left join (select slug,t,arg_max(bb,seq) bb,arg_max(ba,seq) ba from e group by 1,2) e on q.slug=e.slug and q.s>=e.t")
    c.execute("create temp table l as select slug,a,round(p*1000)::int k,t,arg_max(z,seq) z from e where p<=1 group by all")
    c.execute(f"copy (select x.slug,x.s::smallint s,x.bb::smallint bb,x.ba::smallint ba,x.sb::float sb,l.z::float sa,(x.s-x.lt)::float age from (select b.*,l.z sb from b asof left join (select * from l where not a) l on b.slug=l.slug and b.bb=l.k and b.s>=l.t) x asof left join (select * from l where a) l on x.slug=l.slug and x.ba=l.k and x.s>=l.t order by 1,2) to '{out}.tmp' (format parquet)")
    os.replace(out+'.tmp',out); c.close(); os.remove(p); os.system(f'rm -rf {R}/b/tmp/ts_{d}_{hh}'); print(h,'load',round(t1-t,1),'work',round(time.time()-t1,1),flush=True)
if __name__=='__main__':
    H=sorted(p.split('data/fills/')[1][:-8] for p,_ in json.load(open(R+'/b_tree.json'))); random.Random(4).shuffle(H); k,n=int(sys.argv[2]),int(sys.argv[3])
    for h in H[k::n]:
        try: hour(h)
        except Exception as e: print(h,'FAILED',repr(e)[:200],flush=True)
