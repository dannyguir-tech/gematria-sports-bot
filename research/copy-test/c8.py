import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; import lightgbm as lgb; from sklearn.linear_model import Ridge; P=S+'/copy'; mode=sys.argv[2]
ds=sorted(int(f.split('_')[-1][:-8]) for f in __import__('glob').glob(P+'/wal_*.parquet')); X=pd.concat([pd.read_parquet(f'{P}/wal_{d}.parquet') for d in ds],ignore_index=True); F=[x for x in X.columns if x not in ('w','yn','yk','d','have','tr')]
for q in ('own3','own7','own14'): X[q]=np.sign(X[q])*np.log1p(X[q].abs())
R=X.groupby('d')[F].rank(pct=True).fillna(.5)-.5; X['c7']=np.where((X.n14>=40)&(X.nd14>=9),X.k14*X.n14/(X.n14+20),-9)
if mode=='dev': FO=[(day('2026-08-17'),day('2026-08-22'),day('2026-08-24'),day('2026-08-28')),(day('2026-08-17'),day('2026-08-27'),day('2026-08-29'),day('2026-09-02'))]
else: FO=[(day('2026-08-17'),day('2026-09-02'),day('2026-09-08'),day('2026-09-15')),(day('2026-08-17'),day('2026-09-14'),day('2026-09-16'),day('2026-09-22')),(day('2026-08-17'),day('2026-09-21'),day('2026-09-23'),day('2026-09-29')),(day('2026-08-17'),day('2026-09-28'),day('2026-09-30'),day('2026-10-06'))]
out=[]
for a,b,t1,t2 in FO:
    tr=((X.d>=a)&(X.d<=b)&(X.yn>0)).to_numpy(); te=((X.d>=t1)&(X.d<=t2)).to_numpy(); y=(X.yk/X.yn)[tr].to_numpy(); W=np.minimum(X.yn[tr],30).to_numpy('f8')
    m=lgb.train(dict(objective='regression',learning_rate=.03,num_leaves=15,min_data_in_leaf=1500,feature_fraction=.5,bagging_fraction=.6,bagging_freq=1,lambda_l2=100,num_threads=2,verbosity=-1,seed=5),lgb.Dataset(X[F][tr].astype('f4'),y,weight=W),250); r=Ridge(alpha=2000.).fit(R[tr],y,sample_weight=W)
    z=X[te][['d','w','c7','n14','nd14']].copy(); z['lgb']=m.predict(X[F][te].astype('f4')); z['ridge']=r.predict(R[te]); z['mix']=z.groupby('d').lgb.rank(pct=True)+z.groupby('d').ridge.rank(pct=True); z['mix7']=z['mix']+z.groupby('d').c7.rank(pct=True); out.append(z)
    if mode=='dev': print('top features',[F[i] for i in np.argsort(-m.feature_importance('gain'))[:10]])
z=pd.concat(out); c=duckdb.connect(); c.execute("set threads=2; set memory_limit='5GB'"); gap=' and '.join(f'not (t>={a} and t<{b})' for a,b in json.load(open(P+'/gaps.json'))); K=[]
for s in ('c7','lgb','ridge','mix','mix7'): q=z.sort_values(['d',s],ascending=[True,False]); q['rk']=q.groupby('d').cumcount()+1; K.append(q[q.rk<=100][['d','w','rk']].assign(s=s))
K=pd.concat(K); c.register('p',K[['d','w']].drop_duplicates()); S_=pd.concat([c.sql(f"select s.*,p.d from (select w,id,t,ms3,ms10,ms30 from '{P}/sig/{st}_*.parquet' where (flags&2)=0 and mc<50000 and {gap}) s join p on p.w=s.w and s.t>=p.d*86400 and s.t<(p.d+1)*86400 and (p.d<{day('2026-09-05')})=({st=='A'})").fetchdf() for st in 'AB']).sort_values(['t','w']); rs=np.random.default_rng(2)
for s in ('c7','lgb','ridge','mix','mix7'):
    for N in (10,20,30,50,100):
        q=S_.merge(K[(K.s==s)&(K.rk<=N)][['d','w']],on=['d','w']).sort_values(['t','w']).drop_duplicates(['d','id']); g=q.groupby('d').ms3.agg(['sum','size']); b=rs.integers(0,len(g),(2000,len(g))); v=np.quantile(g['sum'].to_numpy()[b].sum(1)/g['size'].to_numpy()[b].sum(1),[.025,.975]); r=np.sort(q.ms3); h=[f"{100*q[(q.d>=t1)&(q.d<=t2)].ms3.mean():+.0f}" for _,_,t1,t2 in FO]
        print(f"{s:6s} top {N:3d}: trades {len(q):5d} wallets {q.w.nunique():4d}  3 s {100*q.ms3.mean():+5.1f}% [{100*v[0]:+.0f} to {100*v[1]:+.0f}] 10 s {100*q.ms10.mean():+5.1f}% 30 s {100*q.ms30.mean():+5.1f}% | no best 1% {100*r[:-max(1,round(.01*len(r)))].mean():+.1f}% dumped {100*(q.ms3<=-.5).mean():.0f}% green {100*(g['sum']>0).mean():.0f}% | parts {h}")
