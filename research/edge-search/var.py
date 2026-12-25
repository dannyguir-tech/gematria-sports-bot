# what carries the 5-minute result? leave groups of signs out, average several models, both looks. The sealed stretch stays closed.
import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import lightgbm as lgb,pickle; T0=time.time(); e='h5'
WHO=lambda f: f[:4] in('x_b_','x_t_','x_f_','x_h_') and f not in('x_t_none',); GR={'all':lambda f:False,'no wallet history':WHO,'no creator/name history':lambda f:f.startswith('c_'),'only price and flow':lambda f: WHO(f) or f.startswith('c_') or f.startswith('m_') or f[2:] in 'nh top1 top5 top10 circ hhi devnow devsold devb bunL bunN snpL snpN ret20 hprof in2 hg60 hg300 sellr bigsell'.split()}
FO=[('aug',20688,20690,(20693,20700)),('sep',20700,20702,(20705,20717))]; Z={}; S2={}
for nm,last,a,(d0,d1) in FO:
    tr=data(0,last); te=data(a,d1); days=[d for d in range(d0,d1+1) if (te.d==d).any()]; y=np.minimum(tr[e+'3'].to_numpy('f4'),3); w=weight(tr)
    def fit(F,seed=3,yy=None,mask=None,**kw):
        X=tr[F].to_numpy('f4'); m=lgb.train({**P,'seed':seed,**kw},lgb.Dataset(X if mask is None else X[mask],(y if yy is None else yy) if mask is None else (y if yy is None else yy)[mask],weight=w if mask is None else w[mask],params=dict(max_bin=63)),TREES); return m.predict(te[F].to_numpy('f4'),num_threads=4)
    A=feats(tr.columns,1); out={}
    for g,no in GR.items(): out[g]=fit([f for f in A if not no(f)])
    out['no market mood']=fit(feats(tr.columns,0)); s4=[out['all'],out['no market mood'],fit(A,11),fit(feats(tr.columns,0),12)]; out['average of 4 models']=np.mean(s4,0)
    out['result capped at +100%']=fit(A,yy=np.minimum(tr[e+'3'].to_numpy('f4'),1)); out['learned on curve moments only']=np.where(te.amm==0,fit(A,mask=(tr.amm==0).to_numpy()),-9)
    for g,s in out.items():
        for k in (15,25,50): Z[g,k,nm]=te.loc[pick(te,s,k,days),['d','id','t',e+'3',e+'10','amm']]
    S2[nm]={g:s.astype('f4') for g,s in out.items()}; print(nm,round(time.time()-T0),'s',flush=True)
pickle.dump((Z,S2),open(E+'/var.pkl','wb'))
for k in (15,25,50):
    print('---',k,'a day')
    for g in dict.fromkeys(x[0] for x in Z): 
        z=pd.concat([Z[g,k,'aug'],Z[g,k,'sep']]); dd=[d for d in list(range(20693,20701))+list(range(20705,20718)) if (z.d==d).any()]; rep(g,z,e,dd); 
        print(' '*31+'aug',round(100*Z[g,k,'aug'][e+'3'].mean(),1),'sep',round(100*Z[g,k,'sep'][e+'3'].mean(),1),'| curve only',round(100*z[z.amm==0][e+'3'].mean(),1),'of',(z.amm==0).sum(),'pool',round(100*z[z.amm==1][e+'3'].mean(),1))
