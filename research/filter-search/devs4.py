# per day: every coin's creator wallet, best market cap in the first hour, left the curve or not, creator sold or not
import sys; sys.path.insert(0,'/work/flt'); from core4 import *
def coins(T,s0,dev,gs,wd=None):
    i=T['id']; v=np.maximum(T['v'],279900000000000).astype('f8'); u,st=np.unique(i,return_index=True); mn=np.minimum.reduceat(v,st); n=np.diff(np.r_[st,len(i)]); isd=T['w']==dev[i]; so=np.zeros(len(s0),'i4'); np.add.at(so,i[isd&(T['buy']==0)],1); gr=(gs[u]>0)&(gs[u]-s0[u]<=END)
    return dict(id=u.astype('i4'),n=n.astype('i4'),pk=(32.19e24/mn**2*1e6).astype('f4'),gr=gr,sold=so[u]>0,dev=(dev if wd is None else wd)[u])
if sys.argv[1]=='prac':
    src=open(S+'/flt/prac.py').read().split("if __name__=='__main__':")[0]; exec(src.replace("sys.path.insert(0,'/work/flt'); from core4 import *;",""))
    for d in sys.argv[2:]:
        f=f'{S}/flt/devs/{d}.npz'
        if os.path.exists(f): continue
        T,i0,i1,hole=load(d); dv=np.zeros(N,'u8'); dv[i0:i1+1]=dec(C['creator'].slice(i0,i1-i0+1))[0]; o=np.lexsort((T['slot'],T['id'])); T={k:v[o] for k,v in T.items()}; z=coins(T,s0,dv,gs); np.savez(f,**z); print(d,len(z['id']),'peak 100+',(z['pk']>=100).mean().round(3),'left',z['gr'].mean().round(4),'creator sold',z['sold'].mean().round(2),flush=True)
else:
    for d in sys.argv[2:]:
        B_=rebuilt(d); B_['w']=B_['ac']; co=pq.read_table(f'{S}/T/b/{d}.co.parquet',columns=['id','devw']); wd=np.zeros(len(B_['s0']),'u8'); wd[co['id'].to_numpy()]=co['devw'].to_numpy(); o=np.lexsort((B_['slot'],B_['id'])); T={k:B_[k][o] for k in ('id','slot','buy','w','v')}; z=coins(T,B_['s0'],B_['dev'],B_['gs'],wd); np.savez(f'{S}/flt/devs4/{d}.npz',**z); print(d,len(z['id']),'done',flush=True)
