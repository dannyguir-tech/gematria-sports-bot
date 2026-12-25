# Read only the needed columns of a remote parquet file, with HTTP range requests. One lookup per file (the site limits those).
import os,urllib.request,urllib.parse,urllib.error,time,io,bisect,re
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa, pyarrow.parquet as pq
BASE='https://huggingface.co/datasets/Slinky21/Pumpfun_v2_dataset/resolve/main/'
UA={'User-Agent':'python-range-reader'}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
_no=urllib.request.build_opener(NoRedirect)
def locate(path,fresh=False):
    import json
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'addr.json')
    if not fresh and os.path.exists(f):
        a=json.load(open(f)).get(path)
        if a and time.time()-a[2]<3000: return a[0],a[1]
    for k in range(12):
        try: _no.open(urllib.request.Request(BASE+urllib.parse.quote(path),headers=UA,method='HEAD'),timeout=60); raise RuntimeError('no redirect')
        except urllib.error.HTTPError as e:
            if e.code in (301,302,303,307,308): return e.headers['Location'], int(e.headers['X-Linked-Size'])
            if e.code==429:
                m=re.search(r't=(\d+)',e.headers.get('RateLimit') or ''); w=min(300,int(m.group(1))+2 if m else 60); print('  lookup limit reached, waiting',w,'s',flush=True); time.sleep(w); continue
            time.sleep(5*(k+1))
        except (urllib.error.URLError,TimeoutError,OSError): time.sleep(5*(k+1))
    raise RuntimeError('cannot locate '+path)
import http.client,ssl,threading,os
_ctx=ssl.create_default_context(); _tl=threading.local()
def _conn(host,fresh=False):
    d=_tl.__dict__.setdefault('c',{})
    if fresh and host in d:
        try: d.pop(host).close()
        except Exception: pass
    if host not in d:
        px=urllib.parse.urlparse(os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy') or '')
        if px.hostname: c=http.client.HTTPSConnection(px.hostname,px.port,timeout=90,context=_ctx); c.set_tunnel(host,443)
        else: c=http.client.HTTPSConnection(host,443,timeout=90,context=_ctx)
        d[host]=c
    return d[host]
class Src:
    def __init__(s,path): s.path=path; s.url,s.size=locate(path); s.bytes=0; s.lock=threading.Lock()
    def get(s,a,b):
        err=None
        for k in range(9):
            url=s.url; u=urllib.parse.urlsplit(url)
            try:
                c=_conn(u.netloc,fresh=k>0); c.request('GET',u.path+('?'+u.query if u.query else ''),headers={**UA,'Range':f'bytes={a}-{b-1}'}); r=c.getresponse(); d=r.read()
                if r.status==206 and len(d)==b-a: s.bytes+=len(d); return d
                err=f'status {r.status}, {len(d)} bytes'
                if r.status in (401,403):
                    with s.lock:
                        if s.url==url: s.url,_=locate(s.path,True)      # the signed address ran out
                    continue
            except (OSError,TimeoutError,http.client.HTTPException) as e: err=e
            time.sleep(min(20,1.5*(k+1)))
        raise RuntimeError(f'{s.path} {a}-{b}: {err!r}')
import http.client; http_err=http.client.HTTPException
class Sparse(io.RawIOBase):
    """file object that only holds the byte ranges that were fetched"""
    def __init__(s,size,parts): s.size=size; s.parts=sorted(parts); s.at=[p[0] for p in s.parts]; s.pos=0
    def readable(s): return True
    def seekable(s): return True
    def seek(s,o,w=0): s.pos=o if w==0 else (s.pos+o if w==1 else s.size+o); return s.pos
    def tell(s): return s.pos
    def read(s,n=-1):
        if n<0: n=s.size-s.pos
        if n==0: return b''
        n=min(n,s.size-s.pos); i=bisect.bisect_right(s.at,s.pos)-1
        while i>=0 and s.pos+n>s.at[i]+len(s.parts[i][1]): i-=1      # the last ranges can overlap the footer block
        if i<0: raise RuntimeError(f'range {s.pos}+{n} was not fetched')
        a,d=s.parts[i]
        r=d[s.pos-a:s.pos-a+n]; s.pos+=n; return r
def footer(src):
    tail=src.get(max(0,src.size-(4<<20)),src.size); n=int.from_bytes(tail[-8:-4],'little'); a=src.size-8-n
    if a<src.size-len(tail): tail=src.get(a,src.size)
    return (src.size-len(tail),tail)
def groups(src,columns,per=24,threads=8,gap=1<<18):
    """yields pyarrow tables with only these columns, `per` row groups at a time"""
    ft=footer(src); md=pq.ParquetFile(Sparse(src.size,[ft])).metadata; names=[md.schema.column(j).path for j in range(md.num_columns)]; idx=[names.index(c) for c in columns]
    with ThreadPoolExecutor(threads) as ex:
        for g0 in range(0,md.num_row_groups,per):
            gs=list(range(g0,min(md.num_row_groups,g0+per))); rs=[]
            for g in gs:
                for j in sorted(idx):
                    c=md.row_group(g).column(j); a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset; a=min(a,c.data_page_offset); b=a+c.total_compressed_size
                    if rs and a-rs[-1][1]<=gap and b-rs[-1][0]<(24<<20): rs[-1][1]=max(b,rs[-1][1])
                    else: rs.append([a,b])
            parts=list(zip([r[0] for r in rs],ex.map(lambda r: src.get(*r),rs)))
            f=pq.ParquetFile(Sparse(src.size,parts+[ft]),pre_buffer=False); yield f.read_row_groups(gs,columns=columns,use_threads=False), gs[-1]+1, md.num_row_groups
