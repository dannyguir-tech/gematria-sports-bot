# table: wallet x day -> look-back features (last 3/7/14 days with data) and tomorrow's copier result (k3 sum, n)
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; k,n=int(sys.argv[2]),int(sys.argv[3]); c=duckdb.connect(); c.execute("set threads=1; set memory_limit='3500MB'")
rng_={'A':(day('2026-08-09'),day('2026-09-02')),'B':(day('2026-09-08'),day('2026-10-06'))}
c.execute("create table wd as "+' union all '.join(f"select a.*, b.nb, b.r, b.rb, b.s, b.sb, b.f, b.g from (select * from '{P}/wd_{s}.parquet' where d between {x} and {y}) a join (select w,d,nb,r,rb,s,sb,f,g from '{P}/wd2_{s}.parquet' where d between {x} and {y}) b on a.w=b.w and a.d=b.d" for s,(x,y) in rng_.items()))
D_=[r[0] for r in c.sql("select distinct d from wd order by 1").fetchall()]
for d in [q for q in D_ if D_.index(q)>=8][k::n]:
    i=D_.index(d); prev=D_[i-1]; T=None
    for L in (3,7,14):
        a=D_[max(0,i-L)]; ct=lambda q:f"case when d={prev} and {prev}={d-1} then {q}cut else {q} end"; cb=lambda q,z:f"case when d={prev} and {prev}={d-1} then {z} else {q} end"
        x=c.sql(f"""select w,sum(n)::int n{L},count(*)::int nd{L},sum({ct('k3')})/sum(n) k{L},sum({ct('kk3')})/sum(n) kk{L},sum({ct('own')})/greatest(sum(cost),.1) roi{L},sum({ct('own')}) own{L},sum({ct('win')})/sum(n) wr{L},sum({ct('dump')})/sum(n) du{L},sum(fast)/sum(n) fa{L},sum(nosell)/sum(n) ns{L},sum(lage)/sum(n) age{L},sum(lmc)/sum(n) mc{L},sum(buys)/sum(n) bu{L},sum(trs)/sum(n) ts{L},
          coalesce(sum({cb('r','rb')}),0)/(sum({cb('n','nb')})+5) ru{L},coalesce(sum({cb('s','sb')}),0)/(sum({cb('n','nb')})+5) st{L},sum(g)/sum(n) ga{L},sum(({ct('k3')}>0)::int)/count(*) gr{L},max({ct('k3')})/sum(n) mxd{L}{',sum(ntr)/sum(n) tr' if L==14 else ''} from wd where d>={a} and d<{d} group by w {'having sum(n)>=20 and count(*)>=5 and sum(n)/count(*)<=100' if L==14 else ''}""").fetchdf()
        T=x if T is None else T.merge(x,on='w',how='right' if L==14 else 'outer')
    T=T[T.tr<.2]; y=c.sql(f"select w,n yn,k3 yk from wd where d={d}").fetchdf(); T=T.merge(y,on='w',how='left'); T['d']=d; T['have']=min(i,14); T.to_parquet(f'{P}/wal_{d}.parquet')
print('ok')
