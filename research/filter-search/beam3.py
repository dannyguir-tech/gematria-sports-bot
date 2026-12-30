# best filter lists. python beam.py prep | run <vis|all> <lam> <held-out block or -1> [nmin per day] [W] [D]
import sys; sys.path.insert(0,'/work/flt'); from lib3 import *
BL=ctypes.CDLL(S+'/flt/cbeam.so'); BL.hits.restype=ctypes.c_int64
XS=['h120','h300','h600','run','tp50']; NB=12
def vis(n): return not n.startswith(('b_','t_','f_','h_','d_','dh_','mk_')) and n not in ('top1','top5','same','hour','hhi','bounce','tath','vola','worst','hprof','in2','ret20','rsh60','rsh300','rn60','rn300','burst','kind')
def allok(n): return n not in ('top1','top5','same','hour','dh_sold') and not n.startswith('mk_')
def bins(A,Q): 
    B=np.empty((A.shape[1],len(A)),'u1')
    for j in range(A.shape[1]): x=np.asarray(A[:,j]); B[j]=np.where(np.isfinite(x),np.searchsorted(Q[j],x,'right'),255)
    return B
if __name__=='__main__':
    if sys.argv[1]=='prep':
        A=np.load(S+'/flt/allp2.npy',mmap_mode='r'); Z=dict(np.load(S+'/flt/allp2_meta.npz',allow_pickle=False)); nm=list(Z['names']); old=np.asarray(A[:,0])>=np.log1p(24/2.37)-1e-4; A=np.asarray(A)[old]; Z={k:(v[old] if len(v)==len(old) else v) for k,v in Z.items()}; np.savez(S+'/flt/rules3/meta.npz',**{k:Z[k] for k in ('id','k','slot','t','pk','gin','y3','y10','days','names')}); rg=np.random.default_rng(2); sub=np.sort(rg.choice(len(A),300000,replace=False)); X_=np.asarray(A[sub]); qs=np.r_[.01,np.arange(.025,.99,.025),.99]; Q=[np.unique(np.nanquantile(X_[:,j],qs)) if np.isfinite(X_[:,j]).any() else np.array([0.]) for j in range(len(nm))]
        np.savez(S+'/flt/rules3/q.npz',**{str(j):q for j,q in enumerate(Q)}); B=bins(A,Q); np.save(S+'/flt/rules3/B.npy',B); y=np.nan_to_num(Z['y3'][:,[EX.index(e) for e in XS]]).astype('f4'); np.save(S+'/flt/rules3/y.npy',y); np.save(S+'/flt/rules3/y10.npy',np.nan_to_num(Z['y10'][:,[EX.index(e) for e in XS]]).astype('f4')); k=Z['k']; np.save(S+'/flt/rules3/blk.npy',(k*NB//(k.max()+1)).astype('u1')); np.save(S+'/flt/rules3/coin.npy',Z['id'].astype('i4')); print('ready',B.shape,[len(q) for q in Q][:20]); sys.exit()
    what,lam,h=sys.argv[2],float(sys.argv[3]),int(sys.argv[4]); per=float(sys.argv[5]) if len(sys.argv)>5 else 6; W=int(sys.argv[6]) if len(sys.argv)>6 else 60; DD=int(sys.argv[7]) if len(sys.argv)>7 else 6
    B=np.load(S+'/flt/rules3/B.npy',mmap_mode='r'); y=np.ascontiguousarray(np.load(S+'/flt/rules3/y.npy')); y10=np.ascontiguousarray(np.load(S+'/flt/rules3/y10.npy')); blk=np.load(S+'/flt/rules3/blk.npy'); coin=np.load(S+'/flt/rules3/coin.npy'); Z=np.load(S+'/flt/rules3/meta.npz',allow_pickle=False); nm=list(Z['names']); k=Z['k']; q=np.load(S+'/flt/rules3/q.npz'); Bc=np.ascontiguousarray(B)
    use=np.ones(NB,'u1'); 
    if h>=0: use[h]=0
    dn=np.array([len(np.unique(k[blk==b])) for b in range(NB)]); nmin=per*dn[use==1].sum(); ok=np.array([(vis if what=='vis' else allok)(n) for n in nm],'u1'); mx=2000; oc=np.empty((mx,DD*3),'i4'); os_=np.empty((mx,3)); t0=time.time()
    r=BL.beam(len(nm),I(len(coin)),len(XS),NB,P(Bc),P(coin),P(blk),P(y),P(use),P(ok),DD,W,ctypes.c_double(nmin),ctypes.c_double(lam),mx,P(oc),P(os_)); tag=f'{what}_{lam:g}_{h}_{per:g}'; np.savez(f'{S}/flt/rules3/r_{tag}.npz',c=oc[:r],s=os_[:r])
    def ev(c,e,m):
        o=np.empty(3000000,'i8'); K=int((c[::3]>=0).sum()); n=BL.hits(I(len(coin)),P(Bc),P(coin),K,P(np.ascontiguousarray(c)),P(o)); o=o[:n]; o=o[np.isin(blk[o],np.flatnonzero(m))]; return o
    def txt(c): return ' & '.join(f"{nm[c[j]]}{'<' if c[j+1] else '>='}{q[str(c[j])][min(c[j+2]-(0 if c[j+1] else 1),len(q[str(c[j])])-1)]:.4g}" if not (c[j+1]==0 and c[j+2]==0) else nm[c[j]]+' known' for j in range(0,len(c),3) if c[j]>=0)
    print(tag,'rules',r,round(time.time()-t0),'s',flush=True); H=[]
    for i in range(min(r,100)):
        e=int(os_[i,1]); o=ev(oc[i],e,use==1); a=y[o,e].mean(); 
        if h>=0: z=ev(oc[i],e,use==0); H.append((a,len(o)/dn[use==1].sum(),y[z,e].mean() if len(z) else np.nan,len(z)/dn[h],y10[z,e].mean() if len(z) else np.nan))
        if i<3: print(f"  #{i+1} {XS[e]} chosen on: {100*a:+.1f}% ({len(o)/dn[use==1].sum():.0f}/day) score {100*os_[i,0]:.1f}"+(f" | held out {100*H[-1][2]:+.1f}% ({H[-1][3]:.0f}/day)" if h>=0 else '')+' | '+txt(oc[i]),flush=True)
    if h>=0: H=np.array(H); print(f"  held-out block {h}: best rule {100*H[0,2]:+.1f}% (chosen on {100*H[0,0]:+.1f}%), best 10 {100*np.nanmean(H[:10,2]):+.1f}% ({100*H[:10,0].mean():+.1f}%), best 100 {100*np.nanmean(H[:,2]):+.1f}% ({100*H[:,0].mean():+.1f}%), above zero {np.mean(H[:,2]>0):.0%}",flush=True)
