import sys; sys.path.insert(0,'/work/flt'); from core2 import *; import pandas as pd, lightgbm as lgb, glob
WC=X[X.index('b_kn'):]; KW=X.index('b_kn'); 
MOOD=['mk_h','mk_n','mk_g','hour']
def days(a,b): return [os.path.basename(f)[:10] for f in sorted(glob.glob(S+'/flt/rows2/2*.npz')) if a<=os.path.basename(f)[:10]<=b]
def load(ds,tab=1,minn=30,drop_hole=True,where=S+'/flt/rows2'):
    "rows of several days: dict with XX (float32 matrix), names, id, day, slot, t, y3, y10, pk, gin"
    A=[]; 
    for k,d in enumerate(ds):
        z=np.load(f'{where}/{d}.npz'); r=z['r']
        if drop_hole and bool(z['hole']): continue
        m=r['x'][:,X.index('ntot')]>=np.log1p(minn)-1e-6; x=r['x'][:,:len(X)][m]
        pass
        A.append((x,r['id'][m],np.full(m.sum(),k),r['slot'][m],r['t'][m],r['y3'][m],r['y10'][m],r['pk'][m],r['gin'][m],r['kind'][m]))
    c=[np.concatenate([a[i] for a in A]) for i in range(10)]; D=dict(zip(['XX','id','k','slot','t','y3','y10','pk','gin','kind'],c)); D['days']=ds; D['names']=list(X); return D
def mood(D):
    "market mood known at that moment: average 5-min result of all moments that were finished in the last hour / 3 hours, share that left the curve, and how many moments there were"
    y=D['y3'][:,EX.index('h300')]; o=np.argsort(D['t'],kind='stable'); t=D['t'][o]; yy=np.clip(np.nan_to_num(y[o]),-1,1.5); g=((D['gin'][o]>=0)&(D['gin'][o]<711)).astype('f8'); c=np.r_[0,np.cumsum(yy)]; cg=np.r_[0,np.cumsum(g)]; hi=np.searchsorted(t,t-320,'right'); out=np.empty((len(t),4),'f4')
    for j,w in enumerate((3600,)): lo=np.searchsorted(t,t-320-w,'left'); n=np.maximum(hi-lo,0); out[:,0]=np.where(n>=100,(c[hi]-c[lo])/np.maximum(n,1),np.nan); out[:,1]=np.where(n>=100,(cg[hi]-cg[lo])/np.maximum(n,1),np.nan)
    lo=np.searchsorted(t,t-320-3*3600,'left'); n=np.maximum(hi-lo,0); out[:,2]=np.where(n>=300,(c[hi]-c[lo])/np.maximum(n,1),np.nan); lo1=np.searchsorted(t,t-600,'left'); out[:,3]=np.log1p(np.arange(len(t))-lo1); r=np.empty_like(out); r[o]=out; return r
PM=dict(objective='regression',learning_rate=.08,num_leaves=31,min_data_in_leaf=1500,feature_fraction=.4,bagging_fraction=.5,bagging_freq=1,lambda_l2=100,num_threads=3,verbosity=-1,max_bin=63,force_col_wise=True)
def w_(D): u,i,n=np.unique(D['id'].astype('i8')*100+D['k'],return_inverse=True,return_counts=True); return (1/np.sqrt(n[i])).astype('f4')
def fit(D,m,cols,ex='h300',cap=3.,trees=150,seed=3,**kw):
    y=np.minimum(D['y3'][m][:,EX.index(ex)],cap); ok=np.isfinite(y); d=lgb.Dataset(D['XX'][m][ok][:,cols],y[ok],weight=w_(D)[m][ok],free_raw_data=True); return lgb.train({**PM,'seed':seed,**kw},d,trees)
def first(D,m,score,lim):
    "each coin once: its first moment with a score at or above the limit"
    i=np.flatnonzero(m&(score>=lim)); i=i[np.lexsort((D['slot'][i],D['id'][i]))]; u,f=np.unique(D['id'][i].astype('i8')*100+D['k'][i],return_index=True); return i[f]
def limit(D,m,score,k):
    "score of the k-th best coin per day"
    a=pd.DataFrame({'d':D['k'][m],'id':D['id'][m],'s':score[m]}).groupby(['d','id']).s.max(); n=a.index.get_level_values(0).nunique(); v=np.sort(a.to_numpy())[::-1]; return v[min(k*n,len(v))-1]
def rep(D,i,lbl,ex='h300',nd=None,off=0.,rs=np.random.default_rng(1)):
    y=D['y3'][i][:,EX.index(ex)]-off; z=D['y10'][i][:,EX.index(ex)]-off; ok=np.isfinite(y); i,y,z=i[ok],y[ok],z[ok]; n=len(y)
    if n<20: print(f'{lbl}: only {n} trades'); return None
    kd=D['k'][i]; al=np.unique(D['k']) if nd is None else nd; s=np.array([y[kd==q].sum() for q in al]); c=np.array([(kd==q).sum() for q in al]); b=rs.integers(0,len(al),(2000,len(al))); ci=np.quantile(s[b].sum(1)/np.maximum(1,c[b].sum(1)),[.025,.975]); bb=rs.integers(0,n,(2000,n)) if n<20000 else None; ci2=np.quantile(y[bb].mean(1),[.025,.975]) if bb is not None else (np.nan,np.nan); r=np.sort(y); h=max(1,round(.01*n))
    print(f"{lbl:34s} {n:5d} trades {n/len(al):5.1f}/day avg {100*y.mean():+6.1f}% days[{100*ci[0]:+5.1f},{100*ci[1]:+5.1f}] trades[{100*ci2[0]:+5.1f},{100*ci2[1]:+5.1f}] 10 s {100*np.nanmean(z):+6.1f}% med {100*np.median(y):+4.0f}% won {100*(y>0).mean():3.0f}% lost half {100*(y<=-.5).mean():3.0f}% no best 1% {100*r[:-h].mean():+6.1f}% green {100*(s>0).mean():3.0f}%",flush=True); return y.mean(),ci[0],n
