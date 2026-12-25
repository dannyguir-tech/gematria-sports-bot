# python drive_coin.py <scratch> <stretch A|B> <worker> <workers>
import sys,os,ctypes,time,json,numpy as np,pyarrow as pa,pyarrow.parquet as pq,duckdb
R=sys.argv[1]; S=R+'/copy'; E=R+'/edge'; st,k,n=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); sys.path.insert(0,E); from names import *
plan=json.load(open(S+'/plan.json'))[st]; files=plan['files']; START,END=plan['start'],plan['end']
cs=np.concatenate([np.load(f'{S}/tr/{f}.clock.npz')['slot'] for f,_,_ in files]).astype('f8'); ct=np.concatenate([np.load(f'{S}/tr/{f}.clock.npz')['t'] for f,_,_ in files]); o=np.argsort(cs,kind='stable'); cs,ct=cs[o],np.maximum.accumulate(ct[o]); u,i=np.unique(cs,return_index=True); cs,ct=u,ct[i]
c=duckdb.connect(); c.execute("set threads=1"); m=c.sql(f"select id::int id,t0,hash(creator) dev,hash(payer) payer,mayhem from '{S}/meta/coin.parquet' order by id").fetchnumpy(); t0=np.asarray(m['t0'],'f8'); dev=np.asarray(m['dev'],'u8'); payer=np.asarray(m['payer'],'u8'); may=np.asarray(m['mayhem'],bool)
L=ctypes.CDLL(E+'/coin.so'); L.run.restype=ctypes.c_size_t
for q in ('rows','coins'): getattr(L,q).restype=ctypes.c_void_p
for q in ('rowsize','coinsize','ncoins'): getattr(L,q).restype=ctypes.c_size_t
DT=np.dtype([('id','i4'),('t','f8'),('amm','u1'),('kind','u1'),('x','f4',88),('y3','f4',14),('y10','f4',14),('peak4h','f4'),('crash','f4')]); assert DT.itemsize==L.rowsize(),(DT.itemsize,L.rowsize())
DC=np.dtype([('id','i4'),('m','i4')]+[(x,'f4') for x in 'peak1h peak24h vol grad last dev bun'.split()]); assert DC.itemsize==L.coinsize()
d0,d1=int(START//86400),int(END//86400); W=[];F=[];N=[]
for d in range(d0,d1+1):
    f=f'{E}/wt/{d}.w.npy'
    if os.path.exists(f): w=np.load(f,mmap_mode='r'); x=np.load(f'{E}/wt/{d}.f.npy',mmap_mode='r'); W.append(w);F.append(x);N.append(len(w))
    else: W.append(None);F.append(None);N.append(0)
nd=len(N); PT=ctypes.c_void_p*nd; ww=PT(*[None if w is None else w.ctypes.data for w in W]); wf=PT(*[None if w is None else w.ctypes.data for w in F]); wn=np.array(N,'i8')
first=max(START,86400*min(d0+i for i in range(nd) if N[i])); P=lambda a: a.ctypes.data_as(ctypes.c_void_p); os.makedirs(E+'/mom',exist_ok=True); os.makedirs(E+'/co',exist_ok=True)
def load(b):
    ts=[]
    for f,a,z in files:
        t=pq.ParquetFile(f'{S}/tr/{f}.parquet').read_row_group(b,use_threads=False); s=t['slot'].to_numpy(); id_=t['id'].to_numpy(); keep=(s>=a)&(s<=z)&(t0[id_]>=START)&~may[id_]; ts.append({x:t[x].to_numpy(zero_copy_only=False)[keep] for x in t.column_names})
    d={x:np.concatenate([q[x] for q in ts]) for x in ts[0]}; o=np.argsort(d['id'],kind='stable'); d={x:v[o] for x,v in d.items()}; d['ts']=np.interp(d['slot'].astype('f8'),cs,ct); return d
for b in range(64)[k::n]:
    f=f'{E}/mom/{st}_{b:02d}.parquet'
    if os.path.exists(f): continue
    a=time.time(); d=load(b); NN=len(d['id']); A={'id':'i4','ts':'f8','amm':'u1','buy':'u1','w':'u8','sol':'f4','tok':'f4','q':'f4'}; v={x:np.ascontiguousarray(d[x].astype(y)) for x,y in A.items()}; t1=time.time()
    r=L.run(ctypes.c_int64(NN),*[P(v[x]) for x in A],P(t0),P(dev),P(payer),ctypes.c_double(END),ctypes.c_int(nd),ctypes.c_int(d0),P(wn),ww,wf,ctypes.c_double(first)); assert r<1<<40,'too many features'
    z=np.frombuffer((ctypes.c_char*(r*DT.itemsize)).from_address(L.rows()),dtype=DT).copy(); cols={x:np.ascontiguousarray(z[x]) for x in ('id','t','amm','kind','peak4h','crash')}; assert np.isnan(z['x'][:,87]).all()
    for j,q in enumerate(NAMES): cols['x_'+q]=np.ascontiguousarray(z['x'][:,j])
    for j,q in enumerate(EX): cols[q+'3']=np.ascontiguousarray(z['y3'][:,j]); cols[q+'10']=np.ascontiguousarray(z['y10'][:,j])
    q=np.frombuffer((ctypes.c_char*(L.ncoins()*DC.itemsize)).from_address(L.coins()),dtype=DC).copy(); pq.write_table(pa.table({x:np.ascontiguousarray(q[x]) for x in DC.names}),f'{E}/co/{st}_{b:02d}.parquet',compression='zstd')
    pq.write_table(pa.table(cols),f+'.part',compression='zstd',compression_level=1,use_byte_stream_split=False); os.rename(f+'.part',f)
    print(f'{st} {b:2d}: {NN/1e6:.2f}M trades, {len(q)/1e3:.0f}K coins, {r/1e3:.0f}K moments, load {t1-a:.0f} s, run {time.time()-t1:.0f} s, {os.path.getsize(f)/1e6:.0f} MB',flush=True)
