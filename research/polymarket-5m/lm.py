# shared: fair chance of Up from Binance second prices, book snapshots of both periods
import sys,glob,json,numpy as np,pandas as pd,duckdb
from math import erf
Phi=np.vectorize(lambda x:.5*(1+erf(x/1.4142135623730951)),otypes=[float]); L=lambda x:np.log(np.clip(x,.0015,.9985)/(1-np.clip(x,.0015,.9985)))
def feed(R,c):
    x=np.load(f'{R}/bn/{c.upper()}.npy'); o0=int(x[0,0]); n=int(x[-1,0])-o0+2; q=np.full(n+1,np.nan); q[(x[:,0]-o0).astype(int)+1]=x[:,1]; q=pd.Series(q).ffill().bfill().values; r=np.zeros(n+1); r[5:]=np.log(q[5:]/q[:-5])**2/5; return o0,q,np.concatenate([[0],np.cumsum(q)]),np.concatenate([[0],np.cumsum(r)])
def z(R,c,st,W=60,delay=0):   # value at second s uses the price known `delay` seconds earlier
    o0,q,cs,cr=feed(R,c); st=np.asarray(st); T=st+300; sec=np.arange(300); i=(st[:,None]+sec[None,:]-delay-o0).astype(int); a0=(T-W-o0)[:,None].astype(int); k0=(st-o0).astype(int)
    K=(cs[k0+1]-cs[k0+1-W])/W; S=q[i]; kn=np.clip(i-a0,0,W); e=np.where(kn>0,(cs[i+1]-cs[np.minimum(a0+1,i+1)]+S*(W-kn))/W,S); u=np.maximum(W-kn,.5); tau=T[:,None]-(i+o0); V=np.where(kn>0,u**3/(3.*W*W),np.maximum(tau-W,0)+W/3)
    v=lambda n:(cr[i+1]-cr[np.maximum(i+1-n,0)])/n; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-12))*S; E=(cs[(T-o0).astype(int)+1]-cs[(T-o0).astype(int)+1-W])/W
    return (e-K[:,None])/(sg*np.sqrt(V)),E-K
def loadA(R):
    a=np.concatenate([np.fromfile(p,'<f4').reshape(-1,7) for p in sorted(glob.glob(R+'/sim/snap_*.bin'))]); d=pd.DataFrame(a,columns=['m','sec','bb','ba','sb','sa','p']); d['m']=d.m.astype(int); d=d.sort_values(['m','sec']); d=d[d.groupby('m').sec.transform('size')==300]; ms=d.m.unique(); g={x:d[x].values.reshape(-1,300) for x in ('bb','ba','sb','sa','p')}
    k=duckdb.connect().execute(f"select row_number() over(order by start_time)::int m,epoch(start_time)::bigint st,(winning_outcome='yes')::double w from '{R}/a/markets.parquet'").fetchdf().set_index('m').loc[ms]; g['st']=k.st.values; g['w']=k.w.values; g['coin']=np.array(['btc']*len(ms)); return g
def loadB(R):
    d=duckdb.connect().execute(f"select slug,s,bb,ba,sb,sa,age from read_parquet('{R}/b/snap/*.parquet') where s<300 order by slug,s").fetchdf(); d=d[d.groupby('slug').s.transform('size')==300]; sl=d.slug.values[::300]; g={x:np.nan_to_num(d[x].values.reshape(-1,300).astype(float)) for x in ('bb','ba','sb','sa','age')}
    res=json.load(open(R+'/b/res.json')); g['st']=np.array([int(x.rsplit('-',1)[1]) for x in sl]); g['w']=np.array([float(res[x][1][0]) if x in res else np.nan for x in sl]); g['coin']=np.array([x.split('-')[0] for x in sl]); return g
def fit(X,y,it=25):
    b=np.zeros(X.shape[1])
    for _ in range(it): q=1/(1+np.exp(-X@b)); W=q*(1-q)+1e-9; b=b+np.linalg.solve((X*W[:,None]).T@X+1e-6*np.eye(X.shape[1]),X.T@(y-q))
    return b,np.sqrt(np.diag(np.linalg.inv((X*W[:,None]).T@X)))
