"was the 0.1 cent step really in force when the test placed its order?"
import pandas as pd,numpy as np
exec(open('/work/mm/v_poly/vb.py').read())
R=pd.read_pickle('/work/mm/v2_check/tradable/cap.pkl'); f=R[R.filled].copy(); print('tick used by the test, bets:',f.groupby(['set','tick']).size().unstack(fill_value=0).to_string())
S={'practice':practice()}
for t in ('T2','T1','T1b'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))[:3]
g1=[];off=[]
for x in f.itertuples():
    t,bn,pn,sh,us=S[x.set][2][x.market]; q=np.searchsorted(t,x.D,side='right'); p=x.L-x.tick; off.append(abs(p*1000-round(p*1000))>1e-6)
    # share of the last orders before the decision whose price is on a whole cent; grid = .01 when all recent orders near this price are on whole cents
    a=max(0,q-12); z=pn[a:q]; g1.append(np.mean(np.abs(z*100-np.round(z*100))<1e-6))
f['cent']=g1; f['off']=off; f['p']=f.L-f.tick; print('price p not on a 0.1 cent step (average of several fills):',round(f.off.mean(),3)); f['pcent']=np.abs(f.p*100-np.round(f.p*100))<1e-6
f['b']=pd.cut(f.p,[.9,.93,.95,.96,.97,.985],right=False); print(f.groupby(['set','b'],observed=True).agg(n=('p','size'),allcent=('cent',lambda x:(x>=.999).mean()),p_on_cent=('pcent','mean')).round(2).to_string())
