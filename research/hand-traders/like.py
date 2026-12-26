# can the winners' buys be told apart by what is visible at the moment? learn on A, test on the buys of the others in B
import pandas as pd,numpy as np,sys,glob,duckdb,lightgbm as lgb,time
S=sys.argv[1]; O=S+'/people'; Z=pd.read_pickle(O+'/Z.pkl'); c=duckdb.connect(); c.execute("set threads=3; set memory_limit='8GB'"); c.register('Z',pd.DataFrame({'w':Z.index.values.astype('u8'),'t':Z.t.values}))
F=['mc','dd','age','amm','chg60','chg300','n60','vol60','buyers']; sel=lambda st:c.sql(f"select s.id,s.w,s.t ts,{','.join('s.'+f for f in F)},Z.t tw from '{S}/copy/sig/{st}_*.parquet' s join Z using(w) where s.flags&2=0").df()
A=sel('A'); B=sel('B'); y=(A.tw>=2).astype(int); print('A',len(A),'winner buys',int(y.sum()),flush=True)
m=lgb.train(dict(objective='binary',num_leaves=31,learning_rate=.05,min_data_in_leaf=500,feature_fraction=.8,bagging_fraction=.8,bagging_freq=1,num_threads=3,verbose=-1,seed=1),lgb.Dataset(A[F],y),200)
B['p']=m.predict(B[F]); from sklearn.metrics import roc_auc_score; print('told apart in B: AUC',round(roc_auc_score(B.tw>=2,B.p),3))
q=pd.concat([pd.read_parquet(f,columns=['id','w','v0','v2','v5','v6']) for f in glob.glob(O+'/wi_*.parquet')]); B=B.merge(q,on=['id','w']); 
for v in ('v0','v2','v5','v6'): B[v]=B[v].clip(-1,3)
o=B[B.tw<2].copy(); o['dec']=pd.qcut(o.p,[0,.2,.4,.6,.8,.9,.95,.99,1],labels=['0-20','20-40','40-60','60-80','80-90','90-95','95-99','top 1%'])
print('buys of the OTHERS in B, by how much they look like a winner buy'); print(o.groupby('dec',observed=True).agg(n=('v0','size'),mc=('mc','median'),dd=('dd','median'),age=('age','median'),own=('v0','mean'),stop20=('v2','mean'),s20_2min=('v5','mean'),s20_5min=('v6','mean')).round(3).to_string())
w=B[B.tw>=2]; print('the winners themselves in B',w[['v0','v2','v5','v6']].mean().round(3).to_dict())
print('importance',dict(sorted(zip(F,m.feature_importance('gain').round()),key=lambda x:-x[1])))
