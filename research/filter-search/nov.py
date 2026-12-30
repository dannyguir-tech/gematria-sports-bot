# owners of token accounts for one rebuilt day: only wallets seen selling on the (up to 3) days before are looked for. python nov.py <day> <first complete day>
import sys; sys.path.insert(0,'/work/flt'); from core import *
exec(open(S+'/flt/ata_t.py').read().split("if __name__")[0].replace("S=sys.argv[1]; ","")); D1=lambda d,k:str(np.datetime64(d)-np.timedelta64(k,'D'))
def keys(d):
    f=f'{S}/flt/key/{d}.npz'
    if not os.path.exists(f):
        import pyarrow.compute as pc; p=pq.ParquetFile(f'{S}/dl/big/raw/tr_{d}.parquet'); u=pa.chunked_array([pc.unique(p.read_row_group(g,columns=['authority'])['authority']).cast(pa.large_string()) for g in range(p.metadata.num_row_groups)]); u=pc.unique(u); i,r=dec(u); o=np.argsort(i,kind='stable'); np.savez(f,i=i[o],r=r[o])
    z=np.load(f); return z['i'],z['r']
def tabday(d):
    f=f'{S}/flt/tab/{d}.npz'
    if not os.path.exists(f): B_=rebuilt(d); o=np.lexsort((B_['slot'],B_['id'])); w,f_=wtab(*[B_[k][o] for k in ('id','slot','buy','ac','wa','x','sol')],B_['s0']); np.savez(f,w=w,f=f_)
    z=np.load(f); return z['w'],z['f']
def owners(d,first,th=2,nb=4,log=True):
    t0=time.time(); prev=[D1(d,k) for k in (1,2,3) if D1(d,k)>=first]; tabs=[tabday(x) for x in prev]; W=np.unique(np.concatenate([a for a,_ in tabs])); W=W[W>0]; raw=np.zeros((len(W),32),'u1'); have=np.zeros(len(W),bool)
    for x in prev: i,r=keys(x); j=np.searchsorted(i,W); j=np.minimum(j,len(i)-1); h=i[j]==W; raw[h]=r[j[h]]; have|=h
    W,raw=W[have],raw[have]; B_=rebuilt(d); n=np.bincount(B_['id'],minlength=len(B_['s0'])); use=n>=20; m=use[B_['id']]&(B_['ac']>0); pr=np.unique(np.stack([B_['id'][m].astype('u8'),B_['ac'][m]],1),axis=0); cid,st=np.unique(pr[:,0],return_index=True); co=np.r_[st,len(pr)].astype('i8'); ac=np.ascontiguousarray(pr[:,1]); mm=B_['mint'].to_pylist(); pos=dict(zip(B_['cid'].tolist(),range(len(mm)))); mr=dec([mm[pos[int(k)]] for k in cid])[1]
    # token program of each coin (fixed at launch): try both on accounts whose wallet is known
    ki,kr=keys(d); s=m&(B_['wa']>0); q=np.unique(np.stack([B_['id'][s].astype('u8'),B_['ac'][s],B_['wa'][s]],1),axis=0); j=np.minimum(np.searchsorted(ki,q[:,2]),len(ki)-1); h=ki[j]==q[:,2]; q,j=q[h],j[h]; c2=np.searchsorted(cid,q[:,0]); o=np.empty(len(q),'i1'); A.pairs(I(len(q)),P(np.ascontiguousarray(kr[j])),P(PR),P(AT),P(np.ascontiguousarray(mr[c2])),P(np.ascontiguousarray(q[:,1])),P(o),ctypes.c_int(th)); v1=np.bincount(c2[o==1],minlength=len(cid)); v0=np.bincount(c2[o==0],minlength=len(cid)); prg=np.where(v0>v1,0,1).astype('u1'); t1=time.time()
    ow=np.full(len(ac),-1,'i4'); hit=A.match(I(len(W)),P(np.ascontiguousarray(raw)),P(PR),P(AT),I(len(cid)),P(np.ascontiguousarray(mr)),P(prg),P(co),P(ac),P(ow),ctypes.c_int(nb),ctypes.c_int(th)); t2=time.time()
    f=ow>=0; np.savez(f'{S}/flt/nov/{d}.own.npz',id=pr[f,0].astype('i4'),ac=ac[f],w=W[ow[f]]); own=dict(zip(ac[f].tolist(),W[ow[f]].tolist())); kn=np.isin(q[:,2],W); got=np.array([own.get(int(a),0)==int(w) for a,w in zip(q[kn][:50000,1],q[kn][:50000,2])])
    if log: print(d,'days before',len(prev),'wallets',len(W),'coins',len(cid),'accounts',len(ac),'found',hit,f'{100*hit/len(ac):.0f}%','| of accounts that surely belong to a known wallet, found',round(got.mean(),3),'legacy coins',int((prg==0).sum()),f'{t1-t0:.0f}+{t2-t1:.0f} s',flush=True)
if __name__=='__main__':
    for d in sys.argv[2:]: owners(d,sys.argv[1])
