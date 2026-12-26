import sys,os,ctypes,numpy as np,pandas as pd,time
S=sys.argv[1]; k_,n_=int(sys.argv[2]),int(sys.argv[3]); O=S+'/people'; tt=time.time(); sys.argv=['x','B','0','1']; src=open(S+'/copy/drive.py').read().split("if __name__=='__main__':")[0].replace("os.path.dirname(os.path.dirname(os.path.abspath(__file__)))",repr(S)); exec(compile(src,'drive','exec'))
WS=np.sort(pd.read_pickle(O+'/X.pkl').query('solo').index.values.astype('u8')); NV=12
L=ctypes.CDLL(O+'/wi.so'); L.run.restype=ctypes.c_size_t; L.rows.restype=ctypes.c_void_p; L.rowsize.restype=ctypes.c_size_t; DT=np.dtype([('id','i4'),('w','u8'),('v','f4',NV),('mc','f4'),('dd','f4'),('age','f4'),('hold','f4'),('amm','u1')]); assert DT.itemsize==L.rowsize()
R=[]
for b in range(k_,64,n_):
    d=load(b); A={'id':'i4','ts':'f8','amm':'u1','buy':'u1','w':'u8','sol':'f4','tok':'f4','q':'f4'}; v={x:np.ascontiguousarray(d[x].astype(y)) for x,y in A.items()}
    r=L.run(ctypes.c_int64(len(v['id'])),*[P(v[x]) for x in A],P(t0),P(WS),ctypes.c_int64(len(WS)),ctypes.c_double(END),ctypes.c_double(3.0)); z=np.frombuffer((ctypes.c_char*(r*DT.itemsize)).from_address(L.rows()),dtype=DT).copy(); q=pd.DataFrame({x:z[x] for x in ('id','w','mc','dd','age','hold','amm')}); 
    for j in range(NV): q[f'v{j}']=z['v'][:,j]
    R.append(q)
pd.concat(R).to_parquet(f'{O}/wi_{k_}.parquet'); print(k_,sum(map(len,R)),round(time.time()-tt),'s')
