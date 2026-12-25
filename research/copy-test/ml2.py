# walk-forward version. usage: ml2.py <scratch> <tag> <label> <train ranges> <calibration ranges> <test range>   range = stretch:first:last[,...]
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; import lightgbm as lgb,time
tag,lab=sys.argv[2:4]; cap=3.; R=lambda z:[(q.split(':')[0],d) for q in z.split(',') for d in range(day(q.split(':')[1]),day(q.split(':')[2])+1)]; TR,CA,TE=R(sys.argv[4]),R(sys.argv[5]),R(sys.argv[6]); T0=time.time()
NO={'d','id','t','w','ms1','ms3','ms10','ms30','m3','hold','xs3','peak4h','gap3','gap10','gap30','run3','run10','run30','std3','std30','quick3','let3','f3','f10'}
rd=lambda q,frac=1.: pd.read_parquet(f'{S}/copy/cand/{q[0]}_{q[1]}.parquet').pipe(lambda x:x if frac>=1 else x.sample(frac=frac,random_state=1))
tr=pd.concat([rd(q,min(.6,1.75e6/(2.8e5*len(TR)))) for q in TR],ignore_index=True); F=[x for x in tr.columns if x not in NO]; n=tr.groupby(['d','id']).w.transform('size'); y=tr[lab].clip(upper=cap).to_numpy('f4'); W=(1/np.sqrt(n)).to_numpy('f4')
P=dict(objective='regression',learning_rate=.05,num_leaves=63,min_data_in_leaf=2000,feature_fraction=.6,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,num_threads=1,verbosity=-1,seed=3,max_bin=127)
m=lgb.train(P,lgb.Dataset(tr[F].astype('f4'),y,weight=W,free_raw_data=True),250); print(tag,'trained on',len(tr),'rows',round(time.time()-T0),'s'); del tr
g=[]
for q in CA:
    z=rd(q); z['p']=m.predict(z[F].astype('f4'),num_threads=1); g.append(z.groupby('id').p.max().to_numpy())
g=np.sort(np.concatenate(g))[::-1]; H={k:float(g[min(k*len(CA),len(g))-1]) for k in (15,50,200,1000)}; out=[]
for q in TE:
    x=rd(q); x['p']=m.predict(x[F].astype('f4'),num_threads=1); out.append(x[['d','id','w','t','p','ms1','ms3','ms10','ms30','m3','hold','mc','age','amm','buyers','peak4h','gap3','run3','run10','run30','std3','std30','quick3','f3']][x.p>=H[1000]])
pd.concat(out).to_parquet(f'{S}/copy/pred_{tag}.parquet'); json.dump({str(k):v for k,v in H.items()},open(f'{S}/copy/thr_{tag}.json','w')); print('done',round(time.time()-T0),'s')
