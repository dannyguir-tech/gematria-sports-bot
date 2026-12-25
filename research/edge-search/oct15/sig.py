import sys,os,ctypes,time,numpy as np,pandas as pd,duckdb
R=sys.argv[1]; E=R+'/edge'; O=R+'/oct15'; sys.path.insert(0,E); from names import *
c=duckdb.connect(); c.execute("set threads=2; set TimeZone='UTC'"); D0=20741; START=D0*86400.; END=START+86400
ck=c.sql(f"select slot,t from '{O}/clock.parquet' order by slot").fetchnumpy(); cs=ck['slot'].astype('f8'); ct=np.maximum.accumulate(ck['t']); u,i=np.unique(ct,return_index=True); cs1,ct1=cs[i],u
m=c.sql(f"select id,t0,hash(creator) dev,hash(payer) payer,mayhem or quote_mint<>'So11111111111111111111111111111111111111112' bad from '{O}/coin.parquet' order by id").fetchnumpy(); bad=np.asarray(m['bad'],bool)
FA=.00625; v=c.sql(f"select id,slot,amm,buy,w,pre,tok,q from '{O}/tr.parquet' order by id,slot,idx,seq").fetchnumpy(); keep=~bad[np.asarray(v['id'])]; v={k:np.ma.filled(x,np.nan)[keep] if np.ma.isMaskedArray(x) else np.asarray(x)[keep] for k,x in v.items()}
amm=v['amm'].astype('u1'); buy=v['buy'].astype('u1'); sol=np.where(amm==1,np.where(buy==1,v['pre']/(1-FA),v['pre']*(1-FA)),v['pre']); q=np.where(amm==1,0,v['q']); ts=np.interp(v['slot'].astype('f8'),cs1,ct1); ts=np.minimum(ts,END-1e-3)
print('trades',len(ts),'coins',len(np.unique(v['id'])),'bad price rows',np.sum((amm==0)&~(q>0)))
L=ctypes.CDLL(E+'/coin.so'); L.run.restype=ctypes.c_size_t
for x in ('rows','coins'): getattr(L,x).restype=ctypes.c_void_p
for x in ('rowsize','coinsize','ncoins'): getattr(L,x).restype=ctypes.c_size_t
DT=np.dtype([('id','i4'),('t','f8'),('amm','u1'),('kind','u1'),('x','f4',88),('y3','f4',14),('y10','f4',14),('peak4h','f4'),('crash','f4')]); assert DT.itemsize==L.rowsize()
w=np.load(f'{E}/wt/20735.w.npy'); f=np.load(f'{E}/wt/20735.f.npy'); uw=np.unique(v['w']); print('wallets of the day',len(uw),'known from Oct 1-8:',round(np.isin(uw,w).mean(),3),'| share of trades',round(np.isin(v['w'],w).mean(),3))
P=lambda a: a.ctypes.data_as(ctypes.c_void_p); PT=ctypes.c_void_p*2; ww=PT(w.ctypes.data,None); wf=PT(f.ctypes.data,None); wn=np.array([len(w),0],'i8')
A={'id':(v['id'],'i4'),'ts':(ts,'f8'),'amm':(amm,'u1'),'buy':(buy,'u1'),'w':(v['w'],'u8'),'sol':(sol,'f4'),'tok':(v['tok'],'f4'),'q':(q,'f4')}; a={k:np.ascontiguousarray(x.astype(y)) for k,(x,y) in A.items()}
t0=np.asarray(m['t0'],'f8'); dev=np.asarray(m['dev'],'u8'); pay=np.asarray(m['payer'],'u8')
r=L.run(ctypes.c_int64(len(ts)),*[P(a[x]) for x in A],P(t0),P(dev),P(pay),ctypes.c_double(END),ctypes.c_int(2),ctypes.c_int(D0),P(wn),ww,wf,ctypes.c_double(START))
z=np.frombuffer((ctypes.c_char*(r*DT.itemsize)).from_address(L.rows()),dtype=DT).copy(); X=pd.DataFrame({x:z[x] for x in ('id','t','amm','kind','peak4h','crash')})
X=pd.concat([X,pd.DataFrame(z['x'][:,:87],columns=['x_'+n for n in NAMES]),pd.DataFrame(z['y3'],columns=[e+'3' for e in EX]),pd.DataFrame(z['y10'],columns=[e+'10' for e in EX])],axis=1); X['d']=D0
X=X[(X.x_age>=np.log(11)-1e-6)&(X.x_ntot>=np.log(31)-1e-6)&(X.t<END-320)].reset_index(drop=True); X.to_parquet(O+'/mom.parquet'); g=X[X.amm==0]
print('moments',len(X),'on the curve',len(g),'coins',g.id.nunique(),'| all curve moments sold after 5 min',round(100*g.h53.mean(),1),'%, one per coin',round(100*g.sample(frac=1,random_state=1).drop_duplicates('id').h53.mean(),1),'%')
