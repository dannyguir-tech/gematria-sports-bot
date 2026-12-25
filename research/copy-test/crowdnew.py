# Rule K on the three new windows. usage: crowdnew.py <scratch>
import sys,json,glob; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; out=[]
c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2GB'")
for tag,st in (('n1','A'),('n2','B'),('n3','B')):
    d=f'{P}/win/{tag}'; m=json.load(open(d+'/meta.json')); u=np.fromfile(d+'/wallets.u64','u8'); L={l:set(g.w) for l,g in c.sql(f"select l,w from '{P}/lists_{tag}.parquet'").fetchdf().groupby('l')}; old=c.sql(f"select l,w from '{P}/lists_augbegin.parquet'").fetchdf(); L.update({'old_'+l:set(g.w) for l,g in old.groupby('l')})
    F={k:np.isin(u,np.fromiter(v,'u8')) for k,v in L.items()}; A={n:np.fromfile(f'{d}/{n}.bin',t) for n,t in (('ts','f8'),('buy','u1'),('wi','i4'),('sol','f8'))}; st_=m['starts']
    rows=[]
    for f in glob.glob(d+'/r2-531-*.jsonl'):
        for l in open(f):
            z=json.loads(l); r=[x for x in z['rows'] if x['s']==0]
            if not r: continue
            r=r[0]; rows.append((z['c'],z['mint'],r['mode'],r['kind'],r['odds'],r['runner'],r['steady'],r['crash'],r['race'],r['mx'],r['mc'],r['share'],r['holders'],z['age']))
    R=pd.DataFrame(rows,columns=['ci','mint','mode','kind','odds','runner','steady','crash','race','mx','mc','teamshare','holders','age']); t0=np.array([x['t0'] for x in m['coins']]); R['t']=t0[R.ci]+R.age*60
    for i,(ci,t) in enumerate(zip(R.ci,R.t)):
        a,b=st_[ci],st_[ci+1]; ts=A['ts'][a:b]; k=np.searchsorted(ts,t+1e-6,'right'); s=slice(a,a+k); by=(A['buy'][s]==1)&(A['sol'][s]>=.1); w=A['wi'][s][by]; tt=ts[:k][by]; uw,first=np.unique(w,return_index=True); rec=uw[tt[first]>t-900]; R.loc[i,'nb']=len(rec)
        # as the page shows it: everyone who bought in the last 5.5 minutes (all sizes)
        r5=np.unique(A['wi'][s][(A['buy'][s]==1)&(ts[:k]>t-330)]); R.loc[i,'nb5']=len(r5)
        for k_ in F: R.loc[i,k_]=F[k_][rec].sum(); R.loc[i,'p_'+k_]=F[k_][r5].sum()
    R['per']=tag; out.append(R); print(tag,'calls',len(R),R.kind.fillna('-').value_counts().to_dict(),flush=True)
pd.concat(out,ignore_index=True).to_pickle(P+'/crowdnew.pkl')
