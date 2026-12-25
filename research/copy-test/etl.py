# 60 days of pump.fun -> compact files. python etl.py meta | run <worker> <workers>
import sys,os,json,re,time,datetime as D,collections
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S+'/copy')
import rng,numpy as np,pyarrow as pa,pyarrow.parquet as pq,duckdb
from concurrent.futures import ThreadPoolExecutor
OUT=S+'/copy'; W='So11111111111111111111111111111111111111112'; NB=64
def listing():
    g=collections.defaultdict(list)
    for x in json.load(open(OUT+'/tree.json')):
        m=re.search(r'/(create|graduate|trade|swap)_(\d{8}T\d{6})\.parquet$',x['path'])
        if m: g[m[1]].append((D.datetime.strptime(m[2],'%Y%m%dT%H%M%S'),x['path']))
    for k in g: g[k].sort()
    return g
def table(path,cols,threads=4):
    src=rng.Src(path); ts=[t for t,_,_ in rng.groups(src,cols,per=64,threads=threads)]; return pa.concat_tables(ts) if ts else None
if sys.argv[1]=='meta':
    g=listing(); t0=time.time()
    C=['block_time','slot','tx_index','mint','creator','tx_signer','symbol','is_mayhem_mode','virtual_sol_reserves','virtual_token_reserves','token_total_supply']; G=['block_time','slot','mint','pool','mint_amount','sol_amount']
    with ThreadPoolExecutor(6) as ex:
        cr=list(ex.map(lambda x: table(x[1],C),g['create'])); gr=list(ex.map(lambda x: table(x[1],G),g['graduate']))
    c=duckdb.connect(); c.execute("set threads=4; set memory_limit='8GB'; set TimeZone='UTC'")
    a=pa.concat_tables(cr,promote_options='permissive'); b=pa.concat_tables(gr,promote_options='permissive'); print('creates',a.num_rows,'graduates',b.num_rows,round(time.time()-t0,1),'s')
    c.register('a',a); c.register('b',b)
    c.execute("""create table coin as select row_number() over (order by s0,m0)-1 id, * from (select mint m0, min(slot) s0, epoch(min(block_time)) t0, arg_min(creator,slot) creator, arg_min(tx_signer,slot) payer, arg_min(symbol,slot) symbol,
      bool_or(coalesce(is_mayhem_mode,false)) mayhem, arg_min(virtual_sol_reserves,slot)/1e9 vs, arg_min(virtual_token_reserves,slot)/1e6 vt, arg_min(token_total_supply,slot)/1e6 supply from a group by mint)""")
    print('coins',c.sql("select count(*), count(*) filter (where vs>0), sum(mayhem::int), to_timestamp(min(t0)), to_timestamp(max(t0)) from coin").fetchall()); print('curve starts',c.sql("select round(vs,2),round(vt/1e6,1),mayhem,count(*) from coin group by all order by 4 desc limit 8").fetchall())
    c.execute("create table pool as select p.pool, coin.id, p.mt, p.st, p.gt, p.gs from (select pool, any_value(mint) mint, any_value(mint_amount)/1e6 mt, any_value(sol_amount)/1e9 st, epoch(min(block_time)) gt, min(slot) gs from b group by pool) p join coin on coin.m0=p.mint")
    print('pools',c.sql("select count(*), count(*) filter (where st>80), quantile_cont(st,[.05,.5,.95]), quantile_cont(mt,[.05,.5,.95]) from pool").fetchall())
    c.execute(f"copy coin to '{OUT}/meta/coin.parquet'"); c.execute(f"copy pool to '{OUT}/meta/pool.parquet'"); print('done',round(time.time()-t0,1),'s')
else:
    k,n=int(sys.argv[2]),int(sys.argv[3]); g=listing(); todo=[(i,x) for i,x in enumerate(g['trade'])][k::n]; sw={a:p for a,p in g['swap']}
    c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='1500MB'; set temp_directory='{OUT}/tmp{k}'")
    c.execute(f"create table coin as select id,m0,vs from '{OUT}/meta/coin.parquet'"); c.execute(f"create table pool as select pool,id from '{OUT}/meta/pool.parquet' where st>80")
    for i,(a,path) in todo:
        name=a.strftime('%Y%m%dT%H%M%S'); f=f'{OUT}/tr/{name}.parquet'
        if os.path.exists(f): continue
        t0=time.time(); parts=[]; raw=[0,0]; mb=0; clock=[]
        src=rng.Src(path)
        for tb,_,_ in rng.groups(src,['block_time','slot','tx_index','mint','trade_user','is_buy','sol_amount','token_amount','virtual_sol_reserves'],per=16,threads=6):
            raw[0]+=tb.num_rows; c.register('tb',tb)
            clock.append(c.sql("select slot, min(epoch(block_time)) t from tb group by slot").fetchnumpy())
            parts.append(c.sql("""select coin.id::int id, slot::int slot, tx_index::int idx, false amm, coalesce(is_buy,false) buy, hash(trade_user) w, (sol_amount/1e9)::float sol, (token_amount/1e6)::float tok, (virtual_sol_reserves/1e9)::float q
              from tb join coin on coin.m0=tb.mint where virtual_sol_reserves>0 and token_amount>0 and coin.vs between 29.9 and 30.1""").to_arrow_table())
        mb+=src.bytes
        if a in sw:
            src=rng.Src(sw[a])
            for tb,_,_ in rng.groups(src,['slot','tx_index','dex','trader','pool','direction','input_amount','output_amount'],per=24,threads=8):
                raw[1]+=tb.num_rows; c.register('tb',tb)
                parts.append(c.sql("""select id::int id, slot::int slot, tx_index::int idx, true amm, coalesce(direction,false) buy, hash(trader) w, ((case when direction then input_amount else output_amount end)/1e9)::float sol, ((case when direction then output_amount else input_amount end)/1e6)::float tok, null::float q
                  from tb join pool using(pool) where dex='pumpswap' and input_amount>0 and output_amount>0 and (case when direction then input_amount else output_amount end)>=5000000""").to_arrow_table())
            mb+=src.bytes
        t=pa.concat_tables(parts); del parts; dl=time.time()-t0
        sl=np.concatenate([x['slot'] for x in clock]); tt=np.concatenate([x['t'] for x in clock]).astype('f8'); o=np.argsort(sl,kind='stable'); sl,tt=sl[o],tt[o]
        id_=t['id'].to_numpy(); s_=t['slot'].to_numpy(); ix=t['idx'].to_numpy(); order=np.lexsort((np.arange(len(id_)),ix,s_,id_,id_%NB)); t=t.take(pa.array(order)); b=id_[order]%NB; at=np.searchsorted(b,np.arange(NB+1))
        with pq.ParquetWriter(f+'.part',t.schema,compression='zstd',compression_level=1) as w:
            for j in range(NB): w.write_table(t.slice(at[j],at[j+1]-at[j]),row_group_size=1<<30) if at[j+1]>at[j] else w.write_table(t.slice(0,0))
        # the clock: whole-second block times, one point per second (first slot of that second)
        u,first=np.unique(np.maximum.accumulate(tt),return_index=True); np.savez(f'{OUT}/tr/{name}.clock.npz',slot=sl[first],t=u)
        os.rename(f+'.part',f)
        print(f'{i:3d} {name} curve {raw[0]/1e6:.1f}M swap {raw[1]/1e6:.1f}M kept {t.num_rows/1e6:.2f}M slots {s_.min()}-{s_.max()} {mb/1e6:.0f} MB in {dl:.0f} s, total {time.time()-t0:.0f} s, file {os.path.getsize(f)/1e6:.0f} MB',flush=True)
