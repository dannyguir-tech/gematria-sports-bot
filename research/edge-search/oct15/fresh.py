# lean version of part B: no names, no mood, wallet table a week old
import sys,gc; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import lightgbm as lgb,pickle,pyarrow.parquet as pq
O=S+'/oct15'; X=pd.read_parquet(O+'/mom.parquet'); X=X[X.amm==0].reset_index(drop=True)
cc=duckdb.connect(); cc.execute("set threads=1; set memory_limit='1200MB'"); cols=[x[0] for x in cc.sql(f"describe select * from '{E}/all.parquet'").fetchall()]; F=[x for x in feats(cols,False) if not x.startswith('c_')]
def get(a,b):
    w=f"from '{E}/all.parquet' where amm=0 and x_ntot>=ln(31)-1e-6 and d between {a} and {b}"; n=cc.sql(f"select count(*) {w}").fetchall()[0][0]; m=np.empty((n,len(F)),'f4'); k=0; meta=[]
    r=cc.sql(f"select id,t,d,h53,h510,{','.join(F)} {w}").to_arrow_reader(100000)
    for bt in r:
        q=bt.num_rows; meta.append(np.stack([bt.column(j).to_numpy(zero_copy_only=False).astype('f8') for j in range(5)],1))
        for j in range(len(F)): m[k:k+q,j]=bt.column(5+j).to_numpy(zero_copy_only=False)
        k+=q
    z=pd.DataFrame(np.concatenate(meta),columns=['id','t','d','h53','h510']); z['id']=z.id.astype('i4'); z['d']=z.d.astype('i4'); return z,m
tr,m=get(0,20729); ds=lgb.Dataset(m,np.minimum(tr.h53.to_numpy('f4'),3),weight=weight(tr),feature_name=F,params=dict(max_bin=63),free_raw_data=True); ds.construct(); print('learned on',len(tr),'moments',flush=True); del m,tr; gc.collect()
M=[lgb.train({**P,'seed':s,'num_threads':2},ds,TREES) for s in (3,11,12,13)]; del ds; gc.collect()
for i,q in enumerate(M): q.save_model(f'{O}/fresh_{i}.txt')
score=lambda x: np.mean([q.predict(x,num_threads=2) for q in M],0)
def line(l,z): y=z.h53.to_numpy('f8'); print(f"{l:42s} {len(y):5d} coins  avg {100*y.mean():+6.1f}%  +-{100*y.std()/max(1,len(y))**.5:4.1f}  10 s {100*z.h510.mean():+6.1f}%  median {100*np.median(y):+4.0f}%  won {100*(y>0).mean():3.0f}%  half lost {100*(y<=-.5).mean():3.0f}%  cap300 {100*np.minimum(y,3).mean():+6.1f}%",flush=True)
pre,mp=get(20730,20732); sp=score(mp); sx=score(X[F].to_numpy('f4')); print('B. learned until Oct 3, limit from Oct 4-6, tested on Oct 15')
top=[np.sort(pre.assign(s=sp)[pre.d==d].groupby('id').s.max().to_numpy())[::-1] for d in (20730,20731,20732)]; pool=np.sort(np.concatenate(top))[::-1]
for k in (15,25,50,100,200,400,800): lim=pool[3*k-1]; z=X[sx>=lim].drop_duplicates('id'); line(f'  limit for {k} a day',z)
X['s']=sx; edges=np.quantile(sp,[0,.1,.3,.5,.7,.9,.97,.99,1]); dec=lambda s,y: [(int(((s>edges[i])&(s<=edges[i+1])).sum()),round(100*y[(s>edges[i])&(s<=edges[i+1])].mean(),1)) for i in range(8)]
print('  by score, all moments: Oct 4-6',dec(sp,pre.h53.to_numpy()),'\n                         Oct 15 ',dec(sx,X.h53.to_numpy()))
X[['id','t','kind','s','h53','h510','x_mc','x_age']].to_parquet(O+'/scored.parquet'); pickle.dump(dict(pool=pool,F=F),open(O+'/fresh.pkl','wb'))
