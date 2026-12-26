# reaction test on the Dec 14-20 recording (same recorder as the old-engine books, new engine)
import sys,glob; sys.argv=[sys.argv[0],sys.argv[1]]; R=sys.argv[1]; sys.path.insert(0,R+'/src'); import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import rx2
from rx2 import *
F=sorted(glob.glob(R+'/k/mn/*.npz')); D={}
for f in F: D.setdefault(f.split('/')[-1][:10],[]).append(f)
for d,L_ in sorted(D.items()): st=np.concatenate([np.load(f)['st'] for f in L_]); s=np.concatenate([np.load(f)['s'] for f in L_]); print('---',d,len(st),'rounds'); go('recorder A, new engine',st,s,1.5)
