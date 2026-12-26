import pandas as pd,numpy as np,sys,duckdb
S=sys.argv[1]; O=S+'/people'; Z=pd.read_pickle(O+'/Z.pkl'); W=Z[Z.t>=2]; c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='4GB'; set temp_directory='{O}/tmp3'"); c.register('W',pd.DataFrame({'w':W.index.values.astype('u8')}))
c.execute(f"create table own as select s.w,s.id,s.t from '{S}/copy/sig/A_*.parquet' s join W using(w)")
d=c.sql(f"with nf as (select w f,sum(n) nf from '{S}/copy/wd_A.parquet' group by 1), x as (select s.w f,s.id from '{S}/copy/sig/A_*.parquet' s where id in (select id from own)) select o.w,x.f,count(*) k,any_value(nf.nf) nf from own o join x on o.id=x.id and o.w<>x.f join nf on nf.f=x.f group by 1,2 having count(*)>=8").df(); d['s']=d.k/d.w.map(W.n); d['back']=d.k/d.nf
rng=np.random.default_rng(0)
for s0,b0 in ((.3,.3),(.3,.1),(.15,.1),(.15,.05)):
    g=W[~W.index.isin(d[(d.s>=s0)&(d.back>=b0)].w)]; h=W[~W.index.isin(g.index)]; b=[g.rc_b.values[rng.integers(0,len(g),len(g))].mean() for _ in range(1000)]; print(f'without wallets sharing {s0}/{b0}: {len(g)} left, B per coin {100*g.rc_b.mean():+.1f}% ({100*np.quantile(b,.025):+.1f} to {100*np.quantile(b,.975):+.1f}), in profit {100*(g.pnl_b>0).mean():.0f}% | removed {len(h)}: {100*h.rc_b.mean():+.1f}%')
