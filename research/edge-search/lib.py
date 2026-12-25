import sys,time,numpy as np,pandas as pd,duckdb
S=sys.argv[1]; E=S+'/edge'; sys.path.insert(0,E); from names import *
LEARN=(0,20700); CHOOSE=(20705,20717); SEALED=(20718,20732)
def data(a,b,cols='*'):
    c=duckdb.connect(); c.execute("set threads=4; set memory_limit='6GB'"); return c.sql(f"select {cols} from '{E}/all.parquet' where d between {a} and {b} and x_ntot>=ln(31)-1e-6 order by t,id").fetchdf()
BADF={'c_p150','c_pdead','m_150'}
def feats(cols,mood=True): return [x for x in cols if x not in BADF and ( x.startswith('x_') or x.startswith('c_') or (mood and x.startswith('m_')) or x=='kind')]
P=dict(objective='regression',learning_rate=.08,num_leaves=31,min_data_in_leaf=1500,feature_fraction=.4,bagging_fraction=.5,bagging_freq=1,lambda_l2=100,num_threads=4,verbosity=-1,seed=3,max_bin=63,force_col_wise=True)
TREES=150
def weight(z): return (1/np.sqrt(z.groupby('id').id.transform('size'))).to_numpy('f4')
# real-time rule: the limit is the k-th best coin score per day over the 3 days with data before; every coin once, at its first moment above the limit
def pick(z,score,k,days,lead=3):
    z=z[['d','id','t']].assign(s=score); best=z.groupby(['d','id']).s.max().reset_index(); dd=sorted(z.d.unique()); out=[]
    top={d:np.sort(g.s.to_numpy())[::-1] for d,g in best.groupby('d')}
    for d in days:
        prev=[x for x in dd if x<d][-lead:]
        if not prev or d not in top: continue
        pool=np.sort(np.concatenate([top[x] for x in prev]))[::-1]; lim=pool[min(k*len(prev),len(pool))-1]; q=z[(z.d==d)&(z.s>=lim)]; out.append(q)
    q=pd.concat(out).sort_values(['t','id']).drop_duplicates('id'); return q.index
def rep(lbl,z,e,days,rs=np.random.default_rng(1),show=True):
    y=z[e+'3'].to_numpy('f8'); 
    if len(y)<5: print(lbl,'too few',len(y)); return
    g=z.groupby('d')[e+'3'].agg(['sum','size']).reindex(days,fill_value=0); b=rs.integers(0,len(g),(2000,len(g))); s,c=g['sum'].to_numpy(),g['size'].to_numpy(); ci=np.quantile(s[b].sum(1)/np.maximum(1,c[b].sum(1)),[.025,.975]); r=np.sort(y); k=max(1,round(.01*len(r)))
    if show: print(f"{lbl:30s} {len(y):5d} trades {len(y)/len(days):5.1f}/day avg {100*y.mean():+6.1f}% [{100*ci[0]:+5.1f} to {100*ci[1]:+5.1f}] 10 s {100*z[e+'10'].mean():+6.1f}% | median {100*np.median(y):+4.0f}% won {100*(y>0).mean():3.0f}% half lost {100*(y<=-.5).mean():3.0f}% | no best 1% {100*r[:-k].mean():+6.1f}% | green days {100*(g['sum']>0).mean():3.0f}% | cap300 {100*np.minimum(y,3).mean():+.1f}%",flush=True)
    return y.mean(),ci[0],len(y)
