# rows for the older unseen days (no wallet history): same program as practice. Results are only stored, never shown here.
import sys; sys.path.insert(0,'/work/flt'); from big4 import *
os.makedirs(S+'/flt/orows4',exist_ok=True)
for d in sys.argv[1:]:
    if os.path.exists(f'{S}/flt/orows4/{d}.npz'): continue
    t0=time.time(); B_=rebuilt(d); o=np.lexsort((B_['slot'],B_['id'])); T={k:B_[k][o] for k in ('id','slot','t','buy','ac','x','v','sol')}; end=int(T['slot'].max()); z=np.zeros(len(o),'u8')
    R=run(T['id'],T['slot'],T['t'],T['buy'],T['ac'],z,T['x'],T['v'],T['sol'],B_['s0'],B_['dev'],B_['gs'],None,th=1); cut=R['slot']>end-1500; R=R[~cut]
    h=np.bincount((T['t']//3600)%24,minlength=24); s=np.unique(T['slot']); gap=np.diff(s); np.savez(f'{S}/flt/orows4/{d}.npz',r=R,hole=False,doubt=B_['doubt'][R['id']])
    print(d,'coins',int(B_['ok'].sum()),'trades',len(T['id']),'rows',len(R),'coins with rows',len(np.unique(R['id'])),'trades per hour min/max',int(h.min()),int(h.max()),'longest gap',int(gap.max()),'slots','| typical age',round(float(np.expm1(np.median(R['x'][:,0])))),'MC',round(float(np.exp(np.median(R['x'][:,1]))),1),round(time.time()-t0),'s',flush=True)
