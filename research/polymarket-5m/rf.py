# read parts of a remote parquet file by byte range (no full download)
import io,sys; from hf import op
class RF(io.RawIOBase):
    def __init__(s,d,p,size): s.u=f'https://huggingface.co/datasets/{d}/resolve/main/{p}'; s.n=size; s.o=0; s.got=0
    def seekable(s): return True
    def readable(s): return True
    def seek(s,o,w=0): s.o=o if w==0 else (s.o+o if w==1 else s.n+o); return s.o
    def tell(s): return s.o
    def read(s,k=-1):
        if k is None or k<0: k=s.n-s.o
        if k<=0: return b''
        a,b=s.o,min(s.o+k,s.n)-1
        for i in range(4):
            try: r=op(s.u,{'Range':f'bytes={a}-{b}'}).read(); break
            except Exception:
                if i==3: raise
        s.o+=len(r); s.got+=len(r); return r
    def readinto(s,b): r=s.read(len(b)); b[:len(r)]=r; return len(r)
