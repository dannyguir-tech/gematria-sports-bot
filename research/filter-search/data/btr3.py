# token movements of one day (BigData3 archive) -> trades. python btr.py <scratch> <raw.parquet> <out prefix>
import sys,ctypes,time,numpy as np,pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
S=sys.argv[1]; sys.path.insert(0,S+'/hist'); sys.argv=[sys.argv[0],S]+sys.argv[2:]
B=ctypes.CDLL(S+'/hist/b58.so'); L=ctypes.CDLL(S+'/hist/btr3.so'); P=lambda a:a.ctypes.data_as(ctypes.c_void_p)
for x in ('run','tsz','csz','cn'): getattr(L,x).restype=ctypes.c_size_t
for x in ('tp','cp'): getattr(L,x).restype=ctypes.c_void_p
def big(a): a=pa.concat_arrays(a.chunks).cast(pa.large_string()) if isinstance(a,pa.ChunkedArray) else a.cast(pa.large_string()); n=len(a); return a,np.frombuffer(a.buffers()[1],'i8')[a.offset:a.offset+n+1],a.buffers()[2].address,n
def ids(a): a,off,d,n=big(a); o=np.empty(n,'u8'); B.b58ids(ctypes.c_void_p(d),P(off),ctypes.c_int64(n),P(o),None,ctypes.c_int(4)); return o
def hsh(a): a,off,d,n=big(a); o=np.empty(n,'u8'); L.hashes(ctypes.c_void_p(d),P(off),ctypes.c_int64(n),P(o),ctypes.c_int(4)); return o
DT=np.dtype([('id','i4'),('slot','i4'),('t','i4'),('amm','u1'),('buy','u1'),('fake','u1'),('anch','u1'),('ac','u8'),('wa','u8'),('x','i8'),('v','i8'),('pf','f4'),('sol','f4')]); DC=np.dtype([('id','i4'),('s0','i4'),('t0','i4'),('curve','u8'),('pda','u8'),('pool','u8'),('dev','u8'),('devw','u8')]+[(k,'i4') for k in 'mints nt ng tg bad nbuy nround nfake'.split()]+[('devx','i8'),('hop','i4')]); assert DT.itemsize==L.tsz() and DC.itemsize==L.csz()
MODE=1
def convert(f,out,log=True):
    t0=time.time(); p=pq.ParquetFile(f); d={}
    m=p.read(columns=['mint'])['mint'].combine_chunks().dictionary_encode() if False else pc.dictionary_encode(p.read(columns=['mint'])['mint']).combine_chunks()
    m=m.chunk(0) if isinstance(m,pa.ChunkedArray) else m; mints=m.dictionary; code=m.indices.to_numpy(zero_copy_only=False).astype('i4')
    sl=p.read(columns=['block_slot'])['block_slot'].to_numpy(); ts=pc.cast(pc.strptime(p.read(columns=['block_ts'])['block_ts'],format='%Y-%m-%dT%H:%M:%SZ',unit='s'),pa.int64()).to_numpy()
    ty=pc.index_in(p.read(columns=['transfer_type'])['transfer_type'],value_set=pa.array(['mintTo','burn','spl-transfer'])).to_numpy(zero_copy_only=False); ty=np.where(np.isnan(ty.astype('f8')),3,ty).astype('u1')
    a_=p.read(columns=['amount'])['amount']; a_=pc.if_else(pc.equal(a_,''),pa.scalar('0'),a_); amt=np.minimum(np.nan_to_num(pc.cast(a_,pa.float64()).to_numpy(zero_copy_only=False)),9e18).astype('i8'); seq=p.read(columns=['transfer_seq'])['transfer_seq'].to_numpy().astype('i4')
    tx=hsh(p.read(columns=['tx_signature'])['tx_signature']); src=ids(p.read(columns=['source'])['source']); dst=ids(p.read(columns=['destination'])['destination']); au=ids(p.read(columns=['authority'])['authority']); t1=time.time()
    o=np.lexsort((seq,tx,sl,code)); t2=time.time(); n=len(o)
    r=L.run(ctypes.c_int64(n),*[P(np.ascontiguousarray(x[o])) for x in (code,sl.astype('i8'),ts,tx,src,dst,au,amt,ty)],ctypes.c_int(4),ctypes.c_int(MODE)); t3=time.time()
    T=np.frombuffer((ctypes.c_char*(r*DT.itemsize)).from_address(L.tp()),dtype=DT).copy(); C=np.frombuffer((ctypes.c_char*(L.cn()*DC.itemsize)).from_address(L.cp()),dtype=DC).copy()
    pq.write_table(pa.table({k:np.ascontiguousarray(T[k]) for k in DT.names}),out+'.tr.parquet',compression='zstd',compression_level=1); ct=pa.table({k:np.ascontiguousarray(C[k]) for k in DC.names}).append_column('mint',mints.take(pa.array(C['id']))); pq.write_table(ct,out+'.co.parquet',compression='zstd')
    if log: g=C['bad']==0; print(f"{f.split('/')[-1]}: {n/1e6:.1f}M moves, {len(C)} coins, usable {g.sum()}, one mint {(g&(C['mints']==1)).sum()}, two {(g&(C['mints']==2)).sum()}, trades curve {C['nt'].sum()/1e6:.2f}M pool {C['ng'].sum()/1e6:.2f}M, graduated {(C['tg']>0).sum()}, failed marked {C['nfake'].sum()} ({100*C['nfake'].sum()/max(1,C['nt'].sum()+C['ng'].sum()):.2f}%), round buys {C['nround'][C['mints']==1].sum()/max(1,C['nbuy'][C['mints']==1].sum()):.2f}, 30+ trades {((C['nt']+C['ng'])>=30).sum()} | read {t1-t0:.0f} s sort {t2-t1:.0f} s decode {t3-t2:.0f} s all {time.time()-t0:.0f} s",flush=True)
    return T,C,mints
if __name__=='__main__': convert(sys.argv[2],sys.argv[3])
