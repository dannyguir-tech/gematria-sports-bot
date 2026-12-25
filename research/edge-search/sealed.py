# OPENS THE SEALED STRETCH with the two recipes of SPEC.md, once.
import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import lightgbm as lgb,pickle,os
out=E+'/sealed.pkl'; assert not os.path.exists(out),'already opened'
tr=data(0,20714); tr=tr[tr.amm==0]; F=feats(tr.columns,1); ds=lgb.Dataset(tr[F].to_numpy('f4'),np.minimum(tr.h53.to_numpy('f4'),3),weight=weight(tr),feature_name=F,free_raw_data=False,params=dict(max_bin=63)); ds.construct(); M=[]
for sd in (3,11,12,13): m=lgb.train({**P,'seed':sd},ds,TREES); m.save_model(f'{E}/sealed_m{sd}.txt'); M.append(m)
print('learned on',len(tr),'moments of',tr.id.nunique(),'coins, days',tr.d.min(),'-',tr.d.max()); del tr,ds
A=data(20715,SEALED[1]); te=A[A.amm==0].reset_index(drop=True); X=te[F].to_numpy('f4'); s=np.mean([m.predict(X,num_threads=4) for m in M],0); days=[d for d in range(SEALED[0],SEALED[1]+1) if (te.d==d).any()]; print('sealed days with data',len(days))
R={}; b=te[te.d>=SEALED[0]]; print('all curve moments, sold after 5 min',round(100*b.h53.mean(),1),'%; one random moment per coin',round(100*b.sample(frac=1,random_state=1).drop_duplicates('id').h53.mean(),1),'%')
for k in (50,25,15): z=te.loc[pick(te,s,k,days)].copy(); z['s']=s[z.index]; R[k]=z; rep(f'RECIPE 1, about {k} a day',z,'h5',days)
z=R[50]; print(z.groupby('d').h53.agg(['size','mean','sum']).round(2).T.to_string())
q=A[(A.d>=SEALED[0])&(A.kind==1)&(A.amm==0)&(A.x_mc>=np.log(400))]; f=q[(q.x_nb60>=np.log(59)-1e-4)&(q.x_b_ns>=.0854)].drop_duplicates('id'); R['f']=f; print('coins passing 400 SOL on the curve',len(q),'hold 2 min',round(100*q.h23.mean(),1),'%'); rep('RECIPE 2, simple filter',f,'h2',days); print(f.groupby('d').h23.agg(['size','mean','sum']).round(2).T.to_string())
pickle.dump(dict(R=R,s=s.astype('f4'),key=te[['id','t','d','h53','h510']]),open(out,'wb'))
