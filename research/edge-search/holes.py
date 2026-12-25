# minutes without any trade of any coin (curve or pool) in the raw files, 15 s and longer -> edge/holes.json
import sys,json,numpy as np,pyarrow.parquet as pq; S=sys.argv[1]; P=S+'/copy'; plan=json.load(open(P+'/plan.json')); H={'0':[],'1':[]}
for st in 'AB':
    files=plan[st]['files']; START,END=plan[st]['start'],plan[st]['end']; cs=np.concatenate([np.load(f'{P}/tr/{f}.clock.npz')['slot'] for f,_,_ in files]).astype('f8'); ct=np.concatenate([np.load(f'{P}/tr/{f}.clock.npz')['t'] for f,_,_ in files]); o=np.argsort(cs,kind='stable'); cs,ct=cs[o],np.maximum.accumulate(ct[o]); u,i=np.unique(cs,return_index=True); cs,ct=u,ct[i]
    lo,hi=int(cs[0]),int(cs[-1]); seen={0:np.zeros(hi-lo+2,bool),1:np.zeros(hi-lo+2,bool)}
    for f,a,z in files:
        pf=pq.ParquetFile(f'{P}/tr/{f}.parquet')
        for b in range(pf.num_row_groups):
            t=pf.read_row_group(b,columns=['slot','amm']); s=t['slot'].to_numpy(); m=t['amm'].to_numpy(zero_copy_only=False).astype(bool); k=(s>=max(a,lo))&(s<=min(z,hi)); seen[0][s[k&~m]-lo]=True; seen[1][s[k&m]-lo]=True
    for m in (0,1):
        s=np.flatnonzero(seen[m])+lo; t=np.interp(s.astype('f8'),cs,ct); d=np.diff(t); w=np.flatnonzero(d>=15); H[str(m)]+= [[float(t[j]),float(t[j+1])] for j in w]
    print(st,[(m,len(H[str(m)]),round(sum(b-a for a,b in H[str(m)])/60)) for m in (0,1)],flush=True)
json.dump(H,open(S+'/edge/holes.json','w'))
