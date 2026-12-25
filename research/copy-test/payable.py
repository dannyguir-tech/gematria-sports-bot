# Could the money really be taken out? For every C7 test trade: SOL that really is in the coin when the copier sells (all buys minus sells so far) against what a normal pool would hold at that price.
import sys,json; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; RK=int(sys.argv[2]); c=duckdb.connect(); c.execute("set threads=2; set memory_limit='3500MB'; set preserve_insertion_order=false"); plan=json.load(open(P+'/plan.json'))
z=pd.read_parquet(P+'/rank.parquet'); z=z[(z.rk<=RK)&(z.mc<50000)].sort_values(['t','w']).drop_duplicates(['d','id']).reset_index(drop=True); z['n0']=np.arange(len(z)); c.register('z0',z[['n0','id','w','d']]); c.execute("create table z as select * from z0")
sg=c.sql(' union all '.join(f"select z.n0, s.xs3, s.t from '{P}/sig/{st}_*.parquet' s join z using(w,id) where z.d {'<' if st=='A' else '>='} {day('2026-09-08')}" for st in ('A','B'))).fetchdf(); z=z.drop(columns=[k for k in ('xs3',) if k in z]).merge(sg[['n0','xs3']],on='n0'); K=206.9e6*84.99; res=[]
for st in ('A','B'):
    q=z[(z.d<day('2026-09-08'))==(st=='A')]
    c.execute("create or replace table tt(id int, ts double, amm boolean, buy boolean, sol float, tok float, q float, o bigint)"); c.register('ids',q[['id']].drop_duplicates())
    for f,lo,hi in plan[st]['files']:
        k=np.load(f'{P}/tr/{f}.clock.npz'); a,b=np.interp([lo,hi],k['slot'],k['t'])
        if b<q.t.min()-86400*4 or a>q.t.max()+86400*2: continue
        c.register('ck',pd.DataFrame(dict(slot=k['slot'].astype('i8'),t=k['t'])))
        c.execute(f"insert into tt select t.id, ck.t, t.amm, t.buy, t.sol, t.tok, t.q, t.slot::bigint*100000+t.idx from (select * from '{P}/tr/{f}.parquet' semi join ids using(id) where slot between {lo} and {hi}) t asof join ck on t.slot>=ck.slot")
    c.execute("create or replace table t2 as select id, ts, amm, buy, sol, tok, q, o, sum(case when buy then sol else -sol end) over w net, count(*) over w n, sum(case when buy then 1 else 0 end) over w nb from tt window w as (partition by id order by o, buy rows unbounded preceding)")
    c.register('q',q[['n0','id','t','xs3']].assign(tx=q.t+q.xs3+1.5)); x=c.sql("select q.n0, t2.net, t2.amm, t2.sol, t2.tok, t2.q, t2.n, t2.ts from q asof join t2 on t2.id=q.id and q.tx>=t2.ts").fetchdf(); res.append(x); print(st,len(q),'found',len(x),flush=True)
x=pd.concat(res); z=z.merge(x,on='n0',how='left',suffixes=('','_x')); p=np.where(z.amm_x if 'amm_x' in z else z.amm,z.sol/z.tok,z.q*z.q/(30*1.073e9)); am=(z.amm_x if 'amm_x' in z else z.amm).astype(bool); z['px']=p; z['need']=np.where(am,np.sqrt(K*p),z.q-30); z['have']=z.net+np.where(am,0,0); z['ratio']=z['have']/z.need.clip(lower=.5); z['took']=.5*(1+z.ms3); z.to_parquet(P+f'/payable_{RK}.parquet')
z['big']=pd.cut(z.ms3,[-2,-.5,0,1,3,10,1e9]); print(z.groupby('big',observed=False).agg(n=('ms3','size'),mean=('ms3','mean'),have=('have','median'),need=('need','median'),r10=('ratio',lambda v:v.quantile(.1)),med=('ratio','median')).round(2).to_string())
q=z[z.rk<=10].nlargest(30,'ms3'); print(q[['d','rk','id','ms1','ms3','ms10','ms30','xs3','mc','n','net','need','ratio']].round(2).to_string())
