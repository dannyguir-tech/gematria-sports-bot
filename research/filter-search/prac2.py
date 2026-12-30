# one practice day: rows with the 1-day and the 3-day wallet table. python prac.py <yyyy-mm-dd> [...]
import sys; sys.path.insert(0,'/work/flt'); from core2 import *; import glob
C=pq.read_table(S+'/old/coin.parquet',columns=['id','s0','t0','creator','mayhem','vs']); s0=C['s0'].to_numpy(); t0c=C['t0'].to_numpy(); ok=(~C['mayhem'].to_numpy(zero_copy_only=False))&(C['vs'].to_numpy()>29.9)&(C['vs'].to_numpy()<30.1); N=len(s0)
g=pq.read_table(S+'/old/gr.parquet'); gs=np.full(N,-1,'i4'); gs[g['id'].to_numpy()]=g['gs'].to_numpy()
exec(open(S+'/flt/ata_t.py').read().split("if __name__")[0].replace("S=sys.argv[1]; ","")); 
def plan():
    f=S+'/flt/plan.json'; F=sorted(glob.glob(S+'/old/tr/*.parquet')); R=json.load(open(f)) if os.path.exists(f) else {}
    for x in F:
        b=os.path.basename(x)
        if b not in R: m=pq.ParquetFile(x).metadata; i=[m.row_group(0).column(j).path_in_schema for j in range(m.num_columns)].index('slot'); R[b]=[int(min(m.row_group(k).column(i).statistics.min for k in range(m.num_row_groups))),int(max(m.row_group(k).column(i).statistics.max for k in range(m.num_row_groups)))]
    json.dump(R,open(f+f'.{os.getpid()}','w')); os.replace(f+f'.{os.getpid()}',f); P_=[]; last=0
    for b,(lo,hi) in sorted(R.items(),key=lambda z:(z[1][1],-z[1][0])):
        if hi<=last: continue
        P_.append((b,max(lo,last+1),hi)); last=hi
    return P_
def day0(d): return int(np.datetime64(d,'s').astype('i8'))
def load(d):
    a=day0(d); q=np.flatnonzero((t0c>=a)&(t0c<a+86400)&ok); i0,i1=q[0],q[-1]; sa,sb=s0[i0],s0[i1]+END; L_=[]; cov=[]
    for b,lo,hi in plan():
        if hi<sa or lo>sb: continue
        t=pq.read_table(f'{S}/old/tr/{b}'); i=t['id'].to_numpy(); sl=t['slot'].to_numpy(); m=(i>=i0)&(i<=i1)&(sl>=lo)&(sl<=hi)&(sl<=s0[i]+END); L_.append({k:t[k].to_numpy(zero_copy_only=False)[m] for k in ('id','slot','t','buy','w','x','v','sol')}); cov.append((lo,hi))
    T={k:np.concatenate([y[k] for y in L_]) for k in L_[0]}; hole=sa<cov[0][0]-300 or sb>cov[-1][1]+300 or any(y[0]-x[1]>300 for x,y in zip(cov,cov[1:]))
    return T,i0,i1,hole
def tabday(d):
    f=f'{S}/flt/tab2/{d}.npz'
    if os.path.exists(f): z=np.load(f); return z['w'],z['f']
    T,i0,i1,hole=load(d); T=real(T,s0,np.zeros(1,'u8'),gs); T['vg']=T['v']; o=np.arange(len(T['id'])); w,f_=wtab(T['id'][o],T['slot'][o],T['buy'][o],T['w'][o],T['w'][o],T['x'][o],T['sol'][o],s0,T['vg'][o],gs); np.savez(f+f'.{os.getpid()}.npz',w=w,f=f_); os.replace(f+f'.{os.getpid()}.npz',f); return w,f_
def known(w,id_):
    "in the rebuilt days about 13% of the accounts of known wallets cannot be matched: drop the same share here (7% of the wallets, 6% of the wallet-coin pairs)"
    a=(w*np.uint64(0x9E3779B97F4A7C15))>>np.uint64(40); b=((w^(id_.astype('u8')*np.uint64(0xD6E8FEB86659FD93)))*np.uint64(0xBF58476D1CE4E5B9))>>np.uint64(40); M=float(1<<24); return np.where((a/M<.07)|(b/M<.06),np.uint64(0),w)
def ready(d):
    n=[re.sub('.*trade_','',x['path']) for x in json.load(open(S+'/old/tree.json')) if '/trade_' in x['path']]; a,b=d.replace('-',''),str(np.datetime64(d)+np.timedelta64(1,'D')).replace('-',''); L_=[x for x in n if a+'T000000'<=x[:15]<=b+'T160000']; return all(os.path.exists(S+'/old/tr/'+x) for x in L_)
if __name__=='__main__':
    import re
    for d in sys.argv[1:]:
        if os.path.exists(f'{S}/flt/rows2/{d}.npz') or not ready(d): continue
        t1=time.time(); T,i0,i1,hole=load(d); dv=np.zeros(N,'u8'); dv[i0:i1+1]=dec(C['creator'].slice(i0,i1-i0+1))[0]; A=real(T,s0,dv,gs); prev=[str(np.datetime64(d)-np.timedelta64(k,'D')) for k in (1,2,3)]; kw=known(A['w'],A['id']); tabs=[tabday(x) for x in prev]; t2=time.time()
        R=run(A['id'],A['slot'],A['t'],A['buy'],A['w'],kw,A['x'],A['v'],A['sol'],s0,dv,gs,merge(tabs),th=1); f=f'{S}/flt/rows2/{d}.npz'; np.savez(f+'.tmp.npz',r=R,hole=hole); os.replace(f+'.tmp.npz',f); k=X.index('b_kn'); print(d,'rows',len(R),'hole' if hole else '','known buyers',round(float(np.nanmean(R['x'][:,k])),3),'skill of buyers',round(float(np.nanmean(R['x'][:,X.index('b_sk')])),4),f"h300 {100*np.nanmean(R['y3'][:,EX.index('h300')]):.1f}%",f'{t2-t1:.0f}+{time.time()-t2:.0f} s',flush=True)
