# per day: every wallet's last 7 days with data before 00:00 UTC (3+ buys) -> wt/<day>.w.npy, wt/<day>.f.npy
import duckdb,numpy as np,os,sys
S=sys.argv[1]; P=S+'/copy'; os.makedirs(S+'/edge/wt',exist_ok=True); c=duckdb.connect(); c.execute("set threads=3; set memory_limit='7GB'")
days=sorted(x[0] for x in c.sql(f"select distinct d from read_parquet(['{P}/wd_A.parquet','{P}/wd_B.parquet'])").fetchall()); print(len(days),days[0],days[-1])
for d in range(days[0]+3,days[-1]+2):
    L=[x for x in days if x<d][-7:]; last=L[-1]; q=lambda x: f"case when d={last} then {x}cut else {x} end"
    past=f'where d<>{last}'          # cost, nosell and fast have no value 'as of midnight': the last day does not count for them
    if L[-1]<d-1: q=lambda x: x; past='where true'   # a hole before this day: the last day's results are in
    z=c.sql(f"""select w, sum(n)::float n, sum({q('own')})::float own, (sum(own) filter ({past})/greatest(sum(cost) filter ({past}),.1))::float roi, (sum({q('win')})/sum(n))::float wr, (sum({q('k3')})/(sum(n)+20))::float sk, (sum({q('dump')})/sum(n))::float dump, (sum(nosell) filter ({past})/sum(n) filter ({past}))::float nosell, (sum(fast) filter ({past})/sum(n) filter ({past}))::float fast
      from read_parquet(['{P}/wd_A.parquet','{P}/wd_B.parquet']) where d in ({','.join(map(str,L))}) group by w having sum(n)>=3 order by w""").fetchnumpy()
    w=np.asarray(z['w'],'u8'); assert (np.diff(w.astype('f8'))>=0).all(); np.save(f'{S}/edge/wt/{d}.w.npy',w); np.save(f'{S}/edge/wt/{d}.f.npy',np.ascontiguousarray(np.stack([np.nan_to_num(np.asarray(z[k],'f4')) for k in 'n own roi wr sk dump nosell fast'.split()],1)))
    if d%7==0: print(d,len(w),flush=True)
print('done')
