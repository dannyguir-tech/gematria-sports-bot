# two honest looks before the sealed stretch: learn to Aug 23 -> test Aug 27 - Sep 4, learn to Sep 4 -> test Sep 9 - 21. Every exit, with and without market mood.
import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import lightgbm as lgb,pickle; T0=time.time(); ex=sys.argv[2].split(','); FOLDS=[('aug',20688,20690,(20693,20700)),('sep',20700,20702,(20705,20717))]
mk={'std':(10,25,50,100),'run':(10,25,50,100)}; R=[]; OUTS={}
for nm,last,a,(d0,d1) in FOLDS:
    tr=data(0,last); te=data(a,d1); days=[d for d in range(d0,d1+1) if (te.d==d).any()]
    for mood in (0,1):
        F=feats(tr.columns,mood); ds=lgb.Dataset(tr[F].to_numpy('f4'),np.zeros(len(tr),'f4'),weight=weight(tr),feature_name=F,free_raw_data=False,params=dict(max_bin=63)); ds.construct(); X=te[F].to_numpy('f4')
        for e in ex:
            ds.set_label(np.minimum(tr[e+'3'].to_numpy('f4'),3)); s=lgb.train(P,ds,TREES).predict(X,num_threads=4); OUTS[nm,mood,e]=s.astype('f4')
            for k in (10,25,50,100):
                z=te.loc[pick(te,s,k,days)]; r=rep('',z,e,days,show=False); y=z[e+'3']; R.append((nm,mood,e,k,len(z),100*y.mean(),100*r[1],100*z[e+'10'].mean(),100*np.minimum(y,3).mean(),100*(z.groupby('d')[e+'3'].sum()>0).mean()))
        print(nm,'mood',mood,round(time.time()-T0),'s',flush=True)
R=pd.DataFrame(R,columns='fold mood exit k n avg lo avg10 cap green'.split()); R.to_pickle(E+'/cv.pkl'); pickle.dump(OUTS,open(E+'/cv_s.pkl','wb'))
q=R.pivot_table(index=['exit','k'],columns=['mood','fold'],values=['avg','avg10','n']); pd.set_option('display.width',250); print(q.round(1).to_string())
g=R.assign(w=R.n*R.avg,w10=R.n*R.avg10,wc=R.n*R.cap).groupby(['exit','mood','k'])[['n','w','w10','wc']].sum(); g['avg']=g.w/g.n; g['avg10']=g.w10/g.n; g['cap']=g.wc/g.n; print(g[['n','avg','avg10','cap']].sort_values('avg',ascending=False).head(30).round(1).to_string())
