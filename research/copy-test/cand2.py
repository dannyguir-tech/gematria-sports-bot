import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; import os
st,a,b,k,n=sys.argv[2],day(sys.argv[3]),day(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]); P=S+'/copy'; c=duckdb.connect(); c.execute("set threads=1; set memory_limit='3GB'")
for d in list(range(a,b+1))[k::n]:
    f=f'{P}/cand/{st}_{d}.parquet'
    c.execute(f"""copy (with u as (select w, sum(case when d={d-1} then nb else n end) rn, sum(case when d={d-1} then rb else r end) rs, sum(case when d={d-1} then sb else s end) ss, sum(g)/sum(n) gg from '{P}/wd2_{st}.parquet' where d between {d-7} and {d-1} group by w)
      select x.*, u.rs/(u.rn+20) rk7, u.ss/(u.rn+20) st7, u.gg gap7, y.gap3,y.gap10,y.gap30,y.run3,y.run10,y.run30,y.std3,y.std30,y.quick3,y.let3,y.f3,y.f10 from '{f}' x join (select * from '{P}/sig2/{st}_*.parquet' where t>={d*86400} and t<{(d+1)*86400}) y on x.id=y.id and x.w=y.w left join u on u.w=x.w) to '{f}.new' (format parquet, compression zstd)""")
    a_,b_=[c.sql(f"select count(*) from read_parquet('{q}')").fetchall()[0][0] for q in (f,f+'.new')]; assert a_==b_,(d,a_,b_); os.rename(f+'.new',f)
print('ok')
