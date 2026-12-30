# recipe 1: the saved models on the repaired November rows (scores only)
import sys; sys.path.insert(0,'/work/flt'); from lib3 import *
nd=[f'2026-11-0{i}' for i in range(1,9)]; out={}
for j,d in enumerate(nd):
    N=load([d],0,where=S+'/flt/nrows4',minn=30); M=mood(N); z=np.load(f'{S}/flt/nrows4/{d}.npz'); m=z['r']['x'][:,X.index('ntot')]>=np.log1p(30)-1e-6; A=np.concatenate([N['XX'],M,z['dh'][m]],1).astype('f4')
    for v in ('mood','h600','mix6'): out[f'{v}_{j}']=(sum(lgb.Booster(model_file=f'{S}/flt/cv2/final1_{v}_{s}.txt').predict(A,num_threads=1) for s in (3,11))/2).astype('f4')
np.savez(S+'/flt/cv2/nov4_1.npz',**out); print('scored',{k:len(v) for k,v in out.items() if k.startswith('mood')})
