# the same replay on the newest rounds (Nov 28 - Dec 20), one hour of recorded order book at a time
import sys,time,os,subprocess,json; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb,numpy as np
D='estradax/polymarket-5m-updown'; QS='10,20,30,50,100,850,880,900,910,920,930,940,950,960,970,980'
def hour(h,coins="('btc')",tag='B'):
    d,hh=h.split('/'); out=f'{R}/sim/{tag}_{d}_{hh}.csv'
    if os.path.exists(out): return
    t=time.time(); P={}
    for k in ('book_changes','book_snapshots','trades'):
        P[k]=f'{R}/b/tmp/{k}_{d}_{hh}.parquet'; get(D,f'data/{k}/{h}.parquet',P[k])
    t1=time.time(); c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='2500MB'; set temp_directory='{R}/b/tmp/t_{d}_{hh}'")
    c.execute(f"create temp table mk as select row_number() over(order by coin,slug)::int m,slug s,(right(slug,10)::bigint+300)*1000 en from (select distinct coin,slug from read_parquet('{P['book_changes']}') where coin in {coins})")
    lv='round(price*1000)::int'
    c.execute(f"""create temp table ev as
      select mk.m,(en-epoch_ms(ts))::int t,0::tinyint k,case when side='bid' then 0 else 1 end::tinyint s,(case when side='bid' then {lv} else 1000-{lv} end)::smallint p,size::float z,round(coalesce(best_bid,0)*1000)::smallint bb,round(coalesce(best_ask,1)*1000)::smallint ba,seq u,0 o
        from read_parquet('{P['book_changes']}') l join mk on mk.s=l.slug where outcome='up' and (case when side='bid' then {lv} else 1000-{lv} end) in ({QS})
      union all select m,t,1::tinyint,0::tinyint,0::smallint,0::float,bb,ba,u,1 from (select mk.m,(en-epoch_ms(ts))::int t,round(coalesce(best_bid,0)*1000)::smallint bb,round(coalesce(best_ask,1)*1000)::smallint ba,seq u,lag(best_bid) over w lb,lag(best_ask) over w la,best_bid,best_ask from read_parquet('{P['book_changes']}') l join mk on mk.s=l.slug where outcome='up' window w as (partition by slug order by seq)) where lb is distinct from best_bid or la is distinct from best_ask
      union all select mk.m,(en-epoch_ms(ts))::int,2::tinyint,case when (outcome='up')=(taker_side='sell') then 0 else 1 end::tinyint,(case when taker_side='sell' then round(price*1000) else 1000-round(price*1000) end)::smallint,size::float,0::smallint,0::smallint,seq,-1 from read_parquet('{P['trades']}') tr join mk on mk.s=tr.slug
      union all select mk.m,(en-epoch_ms(ts))::int,0::tinyint,sd::tinyint,tk::smallint,z::float,round(coalesce(bid_price[1],0)*1000)::smallint,round(coalesce(ask_price[1],1)*1000)::smallint,seq,0 from (select slug,ts,seq,bid_price,ask_price,sd,tk,case when sd=0 then coalesce(list_extract(bid_size,list_position(list_transform(bid_price,lambda x: round(x*1000)::int),tk)),0) else coalesce(list_extract(ask_size,list_position(list_transform(ask_price,lambda x: round(x*1000)::int),1000-tk)),0) end z
         from (select *,row_number() over(partition by slug order by seq) rn from read_parquet('{P['book_snapshots']}') where outcome='up' and coin in {coins}) b,unnest([{QS}]) q(tk),unnest([0,1]) x(sd) where rn<=2 or rn%20=0) b join mk on mk.s=b.slug""")
    a=c.execute("select m,t,k,s,p,z,bb,ba from ev order by m,u,o").fetchnumpy(); n=len(a['m']); dt=np.dtype([('m','<i4'),('t','<i4'),('k','i1'),('s','i1'),('p','<i2'),('z','<f4'),('bb','<i2'),('ba','<i2')]); r=np.zeros(n,dt)
    for x in dt.names: r[x]=a[x]
    b=f'{R}/b/tmp/{tag}_{d}_{hh}.bin'; r.tofile(b); mk=dict(c.execute('select m,s from mk').fetchall()); c.close(); t2=time.time(); subprocess.run([R+'/sim/sim',b,b+'.csv',QS,'200,1000,3000','20,100','300000,120000,60000','0'],check=True)
    with open(b+'.csv') as f, open(out+'.tmp','w') as g:
        g.write(f.readline().replace('m,side','slug,side',1))
        for l in f: i=l.index(','); g.write(mk[int(l[:i])]+l[i:])
    os.replace(out+'.tmp',out)
    for x in list(P.values())+[b,b+'.csv']: os.remove(x)
    os.system(f'rm -rf {R}/b/tmp/t_{d}_{hh}'); print(h,len(mk),'rounds',n,'events, load',round(t1-t,1),'prep',round(t2-t1,1),'sim',round(time.time()-t2,1),'s',flush=True)
if __name__=='__main__':
    H=sorted(p.split('data/fills/')[1][:-8] for p,_ in json.load(open(R+'/b_tree.json'))); k,n=int(sys.argv[2]),int(sys.argv[3]); lim=int(sys.argv[4]) if len(sys.argv)>4 else 10**9
    import random; random.Random(4).shuffle(H)
    for h in H[k::n][:lim]:
        try: hour(h)
        except Exception as e: print(h,'FAILED',repr(e)[:200],flush=True)
