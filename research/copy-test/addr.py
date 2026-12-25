# look up the addresses of all files still to load in one go, right after the site's 5-minute limit resets
import sys,os,json,re,time,urllib.request,urllib.error,urllib.parse
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/copy'; sys.path.insert(0,S); import rng
from concurrent.futures import ThreadPoolExecutor
have={re.sub(r'\.parquet$','',x) for x in os.listdir(S+'/tr') if x.endswith('.parquet')}
paths=[x['path'] for x in json.load(open(S+'/tree.json')) if re.search(r'/(trade|swap)_\d',x['path']) and re.search(r'_(\d{8}T\d{6})\.',x['path'])[1] not in have]
cache=json.load(open(S+'/addr.json')) if os.path.exists(S+'/addr.json') else {}
def one(p):
    try: rng._no.open(urllib.request.Request(rng.BASE+urllib.parse.quote(p),headers=rng.UA,method='HEAD'),timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301,302,303,307,308): return p,(e.headers['Location'],int(e.headers['X-Linked-Size']),time.time())
        m=re.search(r't=(\d+)',e.headers.get('RateLimit') or ''); return p,('wait',int(m[1]) if m else 60)
    except OSError: return p,('wait',5)
t0=time.time(); calls=0
while time.time()-t0<900:
    todo=[p for p in paths if p not in cache or time.time()-cache[p][2]>1800]
    if not todo: break
    with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,todo[:1])); calls+=1
    if r[0][1][0]!='wait':
        cache[r[0][0]]=r[0][1]
        with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,todo[1:])); calls+=len(todo)-1
        for p,v in r:
            if v[0]!='wait': cache[p]=v
        json.dump(cache,open(S+'/addr.json','w'))
    w=[v[1] for _,v in r if v[0]=='wait']
    if w: print('limit reached, reset in',max(w),'s; have',len(cache),'of',len(paths),flush=True); time.sleep(max(w)+0.5)
print('addresses',len(cache),'of',len(paths),'calls',calls,round(time.time()-t0),'s'); u=next(iter(cache.values()))[0]; print(re.findall(r'(?:Expires|X-Amz-Expires)=(\d+)',u),time.time())
