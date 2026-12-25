# python drive.py <stretch A|B> <worker> <workers> : runs sim.so over the 64 buckets, writes sig/<stretch>_<bucket>.parquet
import sys,os,glob,ctypes,time,json,numpy as np,pyarrow as pa,pyarrow.parquet as pq,duckdb
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/copy'; st,k,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); only=[int(x) for x in sys.argv[4].split(',')] if len(sys.argv)>4 else None
plan=json.load(open(S+'/plan.json'))[st]       # [[file, slot from, slot to], ...], start and end time
files=plan['files']; START,END=plan['start'],plan['end']
cs=np.concatenate([np.load(f'{S}/tr/{f}.clock.npz')['slot'] for f,_,_ in files]).astype('f8'); ct=np.concatenate([np.load(f'{S}/tr/{f}.clock.npz')['t'] for f,_,_ in files]); o=np.argsort(cs,kind='stable'); cs,ct=cs[o],np.maximum.accumulate(ct[o]); u,i=np.unique(cs,return_index=True); cs,ct=u,ct[i]
c=duckdb.connect(); c.execute("set threads=1"); m=c.sql(f"select id::int id,t0,hash(creator) dev,hash(payer) payer,mayhem from '{S}/meta/coin.parquet' order by id").fetchnumpy(); t0=np.asarray(m['t0'],'f8'); dev=np.asarray(m['dev'],'u8'); payer=np.asarray(m['payer'],'u8'); may=np.asarray(m['mayhem'],bool); assert (np.asarray(m['id'])==np.arange(len(t0))).all()
L=ctypes.CDLL(S+'/sim.so'); L.run.restype=ctypes.c_size_t; L.rows.restype=ctypes.c_void_p; L.rowsize.restype=ctypes.c_size_t
DT=np.dtype([('id','i4'),('w','u8'),('t','f8')]+[(x,'f4') for x in 'age mc buy buyers n60 vol60 chg60 chg300 dd cost pnl pnlcut hold'.split()]+[('ntr','i4'),('amm','u1'),('flags','u1'),('m','f4',4),('ms','f4',4),('mcut','f4',2),('mscut','f4',2),('xs3','f4'),('xs10','f4'),('peak4h','f4')]); assert DT.itemsize==L.rowsize(),(DT.itemsize,L.rowsize())
os.makedirs(S+'/sig',exist_ok=True); P=lambda a: a.ctypes.data_as(ctypes.c_void_p)
def load(b):
    ts=[]
    for f,a,z in files:
        t=pq.ParquetFile(f'{S}/tr/{f}.parquet').read_row_group(b,use_threads=False); s=t['slot'].to_numpy(); id_=t['id'].to_numpy(); keep=(s>=a)&(s<=z)&(t0[id_]>=START)&~may[id_]; ts.append({x:t[x].to_numpy(zero_copy_only=False)[keep] for x in t.column_names})
    d={x:np.concatenate([q[x] for q in ts]) for x in ts[0]}; o=np.argsort(d['id'],kind='stable'); d={x:v[o] for x,v in d.items()}; d['ts']=np.interp(d['slot'].astype('f8'),cs,ct); return d
if __name__=='__main__':
    for b in (only or range(64))[k::n] if only is None else only[k::n]:
        f=f'{S}/sig/{st}_{b:02d}.parquet'
        if os.path.exists(f): continue
        a=time.time(); d=load(b); N=len(d['id']); A={'id':'i4','ts':'f8','amm':'u1','buy':'u1','w':'u8','sol':'f4','tok':'f4','q':'f4'}; v={x:np.ascontiguousarray(d[x].astype(y)) for x,y in A.items()}; t1=time.time()
        r=L.run(ctypes.c_int64(N),*[P(v[x]) for x in A],P(t0),P(dev),P(payer),ctypes.c_double(END),ctypes.c_double(0.1))
        z=np.frombuffer((ctypes.c_char*(r*DT.itemsize)).from_address(L.rows()),dtype=DT).copy(); cols={x:z[x] for x in DT.names if z[x].ndim==1}
        for x,ds in (('m',(1,3,10,30)),('ms',(1,3,10,30)),('mcut',(3,10)),('mscut',(3,10))):
            for j,q in enumerate(ds): cols[f'{x}{q}']=z[x][:,j]
        pq.write_table(pa.table({x:np.ascontiguousarray(y) for x,y in cols.items()}),f+'.part',compression='zstd',compression_level=1); os.rename(f+'.part',f)
        print(f'{st} {b:2d}: {N/1e6:.2f}M trades, {r/1e6:.3f}M signals, load {t1-a:.0f} s, sim {time.time()-t1:.0f} s, {os.path.getsize(f)/1e6:.0f} MB',flush=True)
