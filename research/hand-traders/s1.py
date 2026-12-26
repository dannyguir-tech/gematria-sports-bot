# every hand-looking wallet with 50+ coins in A: partners (other wallets that buy the same coin within 3 s) and price path, in A and in B. usage: s1.py <scratch> <stretch> <worker> <workers>
import sys,os,numpy as np,pandas as pd,time,duckdb
S=sys.argv[1]; st=sys.argv[2]; kk_,nn_=int(sys.argv[3]),int(sys.argv[4]); O=S+'/people'; t0_=time.time()
sys.argv=['x',st,'0','1']; src=open(S+'/copy/drive.py').read().split("if __name__=='__main__':")[0].replace("os.path.dirname(os.path.dirname(os.path.abspath(__file__)))",repr(S)); exec(compile(src,'drive','exec'))
KC=30.0*1.073e9; K0=206.9e6*84.99; FA=.00625
m_=pd.read_pickle(O+'/m.pkl'); WS=m_[m_.n>=50].w.values.astype('u8'); WS.sort()
def price(d):
    s=d['sol'].astype('f8'); x=d['tok'].astype('f8'); q=d['q'].astype('f8'); a=d['amm'].astype(bool); b=d['buy'].astype(bool); P=np.empty(len(s)); P[~a]=q[~a]*q[~a]/KC
    with np.errstate(all='ignore'): pe=np.where(b,s*(1-FA),s/(1-FA))/x; B=(x+np.sqrt(x*x+4*K0/pe))/2; B=np.where(b,B-x,B); B=np.where(B>0,B,1); P2=K0/B/B
    P[a]=P2[a]; return P
R=[];F=[]
for bk in range(kk_,64,nn_):
    d=load(bk); ID=d['id'].astype('i8'); T=d['ts'].astype('f8'); P=price(d); W=d['w'].astype('u8'); buy=d['buy'].astype(bool); sol=d['sol'].astype('f8'); T0=T.min()-1; key=np.maximum.accumulate(ID*1e8+(T-T0))
    e=pq.ParquetFile(f'{S}/sig/{st}_{bk:02d}.parquet').read(columns=['id','w','t','hold','mc','amm','cost','pnl','flags','age','m3']).to_pandas(); e=e[((e['flags'].values&2)==0)&np.isin(e.w.values,WS)]
    sel=np.flatnonzero(buy&(sol>=.1)); kk=pd.DataFrame({'id':ID[sel],'w':W[sel],'i':sel}).drop_duplicates(['id','w']); e=e.merge(kk[np.isin(kk.w.values,WS)],on=['id','w']); i=e.i.values; idk=e.id.values.astype('f8')*1e8; t=T[i]; first=np.searchsorted(ID,e.id.values)
    at=lambda tt: np.maximum(np.searchsorted(key,idk+(tt-T0),side='right')-1,first)
    pre=np.where(i>first,P[np.maximum(i-1,0)],900/KC); o={'jump':P[at(t+.5)]/P[i]-1,'imp':P[i]/pre-1}
    for x in (3,30,60,300): o[f'a{x}']=P[at(t+x)]/P[i]-1
    o['b10']=pre/P[at(t-10)]-1
    r=pd.concat([e.drop(columns=['i','flags']).reset_index(drop=True),pd.DataFrame(o).astype('f4')],axis=1); R.append(r)
    # partners: first buys of other wallets in the same coin within 3 s before or after
    k2=kk.sort_values('i'); i2=k2.i.values; key2=key[i2]; lo=np.searchsorted(key2,idk+(t-3-T0)); hi=np.searchsorted(key2,idk+(t+3-T0),side='right'); lo=np.maximum(lo,np.searchsorted(key2,idk)); ln=hi-lo; rep=np.repeat(np.arange(len(i)),ln); r2=np.repeat(lo,ln)+np.arange(len(rep))-np.repeat(np.cumsum(ln)-ln,ln)
    f=pd.DataFrame({'w':e.w.values[rep],'f':W[i2[r2]],'after':(i2[r2]>i[rep])}); f=f[f.w!=f.f]; F.append(f.groupby(['w','f']).agg(k=('after','size'),af=('after','sum')).reset_index())
f=pd.concat(F).groupby(['w','f']).sum().reset_index(); f[f.k>=2].to_parquet(f'{O}/s_par_{st}_{kk_}.parquet'); pd.concat(R).to_parquet(f'{O}/s_ent_{st}_{kk_}.parquet'); print(st,kk_,len(WS),'wallets',sum(map(len,R)),'entries',round(time.time()-t0_),'s',flush=True)
