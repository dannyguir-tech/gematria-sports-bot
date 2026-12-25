# coins still on the curve only: which signs, average of 4 seeds, h5 and neighbours. Both looks, sealed stretch closed.
import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import lightgbm as lgb,pickle; T0=time.time(); FO=[('aug',20688,20690,(20693,20700)),('sep',20700,20702,(20705,20717))]; Z={}; S2={}
CN=lambda f:f.startswith('c_'); MO=lambda f:f.startswith('m_'); SETS={'all signs':lambda f:False,'no names':CN,'no mood':MO,'no names, no mood':lambda f:CN(f) or MO(f)}
for nm,last,a,(d0,d1) in FO:
    tr=data(0,last); tr=tr[tr.amm==0]; te=data(a,d1); te=te[te.amm==0].reset_index(drop=True); days=[d for d in range(d0,d1+1) if (te.d==d).any()]; w=weight(tr)
    for g,no in SETS.items():
        F=[f for f in feats(tr.columns,1) if not no(f)]; ds=lgb.Dataset(tr[F].to_numpy('f4'),np.minimum(tr.h53.to_numpy('f4'),3),weight=w,feature_name=F,free_raw_data=False,params=dict(max_bin=63)); ds.construct(); X=te[F].to_numpy('f4'); ss=[]
        for sd in (3,11,12,13):
            m=lgb.train({**P,'seed':sd},ds,TREES); ss.append(m.predict(X,num_threads=4))
        S2[nm,g]=ss; s=np.mean(ss,0)
        for k in (15,25,50): Z[g,k,nm]=te.loc[pick(te,s,k,days)]; Z[g,k,nm,'one']=[100*te.loc[pick(te,x,k,days)].h53.mean() for x in ss]
        print(nm,g,round(time.time()-T0),'s',' '.join(F[i] for i in np.argsort(-m.feature_importance('gain'))[:12]),flush=True)
pickle.dump((Z,S2),open(E+'/var2.pkl','wb'))
for k in (15,25,50):
    print('---',k,'a day')
    for g in SETS:
        z=pd.concat([Z[g,k,'aug'],Z[g,k,'sep']]); dd=[d for d in list(range(20693,20701))+list(range(20705,20718)) if (z.d==d).any()]; rep(g,z,'h5',dd)
        print(' '*31+'aug',round(100*Z[g,k,'aug'].h53.mean(),1),'sep',round(100*Z[g,k,'sep'].h53.mean(),1),'| single seeds aug',np.round(Z[g,k,'aug','one'],1),'sep',np.round(Z[g,k,'sep','one'],1),'| other exits:',' '.join(f"{e} {100*z[e+'3'].mean():.1f}" for e in 'run std qck h1 h2 h10 h30 dbl trl'.split()))
