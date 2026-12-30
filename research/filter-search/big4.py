# one big practice matrix: 94 signs (3-day wallet table) + market mood + creator's earlier coins (3 days before)
import sys; sys.path.insert(0,'/work/flt'); from lib4 import *
def known(w,id_):
    a=(w*np.uint64(0x9E3779B97F4A7C15))>>np.uint64(40); b=((w^(id_.astype('u8')*np.uint64(0xD6E8FEB86659FD93)))*np.uint64(0xBF58476D1CE4E5B9))>>np.uint64(40); M=float(1<<24); return np.where((a/M<.07)|(b/M<.06),np.uint64(0),w)
DH=['dh_n','dh_gr','dh_pk','dh_mx']
def devtab(d,back=3):
    L_=[]
    for k in range(1,back+1):
        f=f"{S}/flt/devs4/{np.datetime64(d)-np.timedelta64(k,'D')}.npz"
        if os.path.exists(f): z=np.load(f); L_.append({q:z[q] for q in ('pk','gr','sold','dev','n')})
    if not L_: return None
    w=np.concatenate([a['dev'] for a in L_]); m=(w>0)&np.concatenate([a['sold'] for a in L_]); w=w[m]; u,i=np.unique(w,return_inverse=True); n=np.bincount(i); lp=np.log2(np.maximum(np.concatenate([a['pk'] for a in L_])[m],20)/28); mx=np.full(len(u),-9.); np.maximum.at(mx,i,lp)
    return u,np.stack([np.log1p(n),np.bincount(i,np.concatenate([a['gr'] for a in L_])[m])/n,np.bincount(i,lp)/n,mx],1).astype('f4')
def devfeat(tab,wid):
    out=np.full((len(wid),4),np.nan,'f4'); out[:,0]=0
    if tab is None: return out
    u,f=tab; p=np.searchsorted(u,wid); p[p==len(u)]=0; h=(u[p]==wid)&(wid>0); out[h]=f[p[h]]; return out
if __name__=='__main__':
    C=pq.read_table(S+'/old/coin.parquet',columns=['id','creator']); exec(open(S+'/flt/ata_t.py').read().split("if __name__")[0].replace("S=sys.argv[1]; ",""))
    ds=[]; t0=time.time(); parts=[]
    for d in days('2026-08-13','2026-10-07'):
        z=np.load(f'{S}/flt/rows2/{d}.npz')
        if bool(z['hole']): continue
        D=load([d],0); M=mood(D); u,i=np.unique(D['id'],return_inverse=True); lo,hi=u[0],u[-1]; dv=np.zeros(hi-lo+1,'u8'); dv[:]=dec(C['creator'].slice(lo,hi-lo+1))[0]; w=known(dv[u-lo],u); F=devfeat(devtab(d),w)[i]; D['XX']=np.concatenate([D['XX'],M,F],1).astype('f4'); D['k'][:]=len(ds); ds.append(d); parts.append(D); print(d,len(D['id']),'creator known',round(float((F[:,0]>0).mean()),3),round(time.time()-t0),'s',flush=True)
    n=sum(len(p['id']) for p in parts); A=np.lib.format.open_memmap(S+'/flt/allp2.npy','w+','f4',(n,parts[0]['XX'].shape[1])); a=0
    for p in parts: A[a:a+len(p['id'])]=p['XX']; a+=len(p['id']); p['XX']=None
    A.flush(); np.savez(S+'/flt/allp2_meta.npz',**{q:np.concatenate([p[q] for p in parts]) for q in ('id','k','slot','t','y3','y10','pk','gin','kind')},days=np.array(ds),names=np.array(list(X)+MOOD+DH)); print('rows',n,'days',len(ds),round(time.time()-t0),'s')
