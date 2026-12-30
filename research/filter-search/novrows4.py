# November rows (same program as practice). Results are only stored, never shown here.
import sys; sys.path.insert(0,'/work/flt'); from big4 import *
FIRST='2026-10-31'
def kwmap(d,T,dev):
    z=np.load(f'{S}/flt/nov/{d}.own.npz'); u,f=np.unique(z['ac'],return_index=True); w=z['w'][f]; g=lambda a:np.where((u[np.minimum(np.searchsorted(u,a),len(u)-1)]==a)&(a>0),w[np.minimum(np.searchsorted(u,a),len(u)-1)],np.uint64(0)); return g(T),g(dev)
def ntab(d):
    f=f'{S}/flt/tab4/{d}.npz'
    if not os.path.exists(f): B_=rebuilt(d); o=np.lexsort((B_['slot'],B_['id'])); w,f_=wtab(*[B_[k][o] for k in ('id','slot','buy','ac','wa','x','sol')],B_['s0'],B_['v'][o],B_['gs']); np.savez(f+f'.{os.getpid()}.npz',w=w,f=f_); os.replace(f+f'.{os.getpid()}.npz',f)
    z=np.load(f); return z['w'],z['f']
for d in sys.argv[1:]:
    t0=time.time(); B_=rebuilt(d); o=np.lexsort((B_['slot'],B_['id'])); T={k:B_[k][o] for k in ('id','slot','t','buy','ac','x','v','sol')}; kw,dw=kwmap(d,T['ac'],B_['dev']); prev=[str(np.datetime64(d)-np.timedelta64(k,'D')) for k in (1,2,3)]; prev=[p for p in prev if p>=FIRST]; tb=[ntab(p) for p in prev]; end=int(T['slot'].max())
    R=run(T['id'],T['slot'],T['t'],T['buy'],T['ac'],kw,T['x'],T['v'],T['sol'],B_['s0'],B_['dev'],B_['gs'],merge(tb))
    # coins whose first hour is cut off by the end of the collected data: their moments near the cut are dropped
    cut=R['slot']>end-1500; R=R[~cut]; F=devfeat(devtab(d),dw[R['id']]); k=X.index('b_kn'); np.savez(f'{S}/flt/nrows4/{d}.npz',r=R,w3=R['x'][:,k:len(X)],dh=F,hole=False,doubt=B_['doubt'][R['id']]); print(d,'coins',int(B_['ok'].sum()),'trades',len(T['id']),'rows',len(R),'cut',int(cut.sum()),'coins with rows',len(np.unique(R['id'])),'known buyers',round(float(np.nanmean(R['x'][:,k])),3),'creator known',round(float((F[:,0]>0).mean()),3),'days before',len(prev),round(time.time()-t0),'s',flush=True)
