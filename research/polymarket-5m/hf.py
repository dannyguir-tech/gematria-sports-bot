import json,urllib.request,urllib.error,time,sys,os,concurrent.futures as cf
H={'User-Agent':'Mozilla/5.0'}
def op(u,h={},tries=12,to=60):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={**H,**h}),timeout=to)
        except urllib.error.HTTPError as e:
            if e.code in (429,500,502,503,504) and i<tries-1: time.sleep(float(e.headers.get('Retry-After') or 5*(i+1))+2+i); continue
            raise
        except Exception:
            if i<tries-1: time.sleep(2*(i+1)); continue
            raise
def tree(d,p=''):
    out=[]; u=f'https://huggingface.co/api/datasets/{d}/tree/main{p}?recursive=true&limit=1000'
    while u:
        r=op(u); out+=json.load(r); l=r.headers.get('Link') or ''; u=l.split('<')[1].split('>')[0] if 'rel="next"' in l else None
        if u: time.sleep(.5)
    return [(x['path'],x['size']) for x in out if x['type']=='file']
def get(d,p,to,size=None):
    if os.path.exists(to) and (size is None or os.path.getsize(to)==size): return os.path.getsize(to)
    os.makedirs(os.path.dirname(to),exist_ok=True)
    for i in range(5):
        try:
            with op(f'https://huggingface.co/datasets/{d}/resolve/main/{p}') as r, open(to+'.part','wb') as f:
                while True:
                    b=r.read(1<<20)
                    if not b: break
                    f.write(b)
            if size is None or os.path.getsize(to+'.part')==size: os.replace(to+'.part',to); return os.path.getsize(to)
        except Exception as e:
            if i==4: raise
        time.sleep(3*(i+1))
    raise SystemExit('bad size '+p)
def many(d,L,root,n=6):
    with cf.ThreadPoolExecutor(n) as ex: return sum(ex.map(lambda x:get(d,x[0],root+'/'+x[0],x[1]),L))
