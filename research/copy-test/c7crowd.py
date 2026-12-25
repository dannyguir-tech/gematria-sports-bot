# Copy system C7 with "who is buying": skip a coin when few of its recent buyers are known wallets. Lists are always older than the test day.
import sys,json; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2500MB'")
z=pd.read_parquet(P+'/rank.parquet'); z=z[z.rk<=100].reset_index(drop=True); z['n0']=np.arange(len(z)); out=[]
for st,tag,a,b in (('A','augbegin','2026-08-20','2026-09-04'),('B','augend','2026-09-08','2026-09-17'),('B','sepearly','2026-09-18','2026-09-21'),('B','n2','2026-09-22','2026-09-27'),('B','n3','2026-09-28','2026-10-02'),('B','octfresh','2026-10-03','2026-10-07')):
    q=z[(z.d>=day(a))&(z.d<=day(b))]; 
    if not len(q): continue
    c.register('q0',q[['n0','id','t']]); c.execute("create or replace temp table q as select * from q0"); c.execute(f"create or replace temp table l as select w from '{P}/lists_{tag}.parquet' where l='seen15'")
    out.append(c.sql(f"select q.n0, count(*) nb, count(l.w) k from q join '{P}/sig/{st}_*.parquet' s on s.id=q.id and s.t<=q.t and s.t>q.t-900 left join l on l.w=s.w group by 1").fetchdf()); print(tag,len(q),flush=True)
o=pd.concat(out); z=z.merge(o,on='n0',how='left').sort_values(['t','w']); z['sh']=np.where(z.nb>=10,z.k/z.nb.clip(lower=1),np.nan); z['us']=z.sh.rolling(300,min_periods=50).median().shift(1); z['r']=z.sh/z.us; z.to_parquet(P+'/c7crowd.parquet'); f=lambda q:f"n {len(q):4d} 3 s {100*q.ms3.mean():+6.1f}% 10 s {100*q.ms10.mean():+6.1f}% capped at +300% {100*q.ms3.clip(upper=3).mean():+5.1f}% dumped {100*(q.ms3<=-.5).mean():3.0f}% won {100*(q.ms3>0).mean():3.0f}%"
z=z[z.mc<50000]
for lab,p in (('first stretch (to Sep 2)',z.d<day('2026-09-08')),('unseen days (Sep 8 - Oct 6)',z.d>=day('2026-09-08'))):
    for N in (10,30,100):
        q=z[p&(z.rk<=N)].drop_duplicates(['d','id']); print(lab,'top',N,'| all',f(q))
        for nm,m in (('under 10 recent buyers (no reading)',q.sh.isna()),('strangers (below 0.6x usual)',q.r<.6),('usual or more known wallets',q.r>=.6)): print(f'      {nm:38s}',f(q[m]))
