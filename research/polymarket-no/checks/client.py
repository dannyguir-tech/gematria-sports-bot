"polite client for Polymarket's public read-only data (shared speed limit for all programs: 3.6 requests/s). from client import get, ts, iso, GAMMA, DATA, CLOB"
import os,time,fcntl,threading,datetime as dt,requests
GAMMA='https://gamma-api.polymarket.com'; DATA='https://data-api.polymarket.com/v2'; CLOB='https://clob.polymarket.com'; L='/work/mm/poly/cache/'
_l=threading.local(); _sem=threading.Semaphore(2); _pause=[0.]
def _slot(name,gap):
    with open(L+name,'a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX); f.seek(0); x=f.read().strip(); last=float(x) if x else 0.; now=time.time(); t=max(now,last+gap) if last<now+120 else now; f.seek(0); f.truncate(); f.write(repr(t)); f.flush(); fcntl.flock(f,fcntl.LOCK_UN)
    if t>now: time.sleep(t-now)
def get(url,params=None,tries=14):
    back=2.
    for k in range(tries):
        while _pause[0]>time.time(): time.sleep(min(5,_pause[0]-time.time())+.05)
        d='data-api' in url
        if d: _sem.acquire()
        try:
            _slot('rate.lock',.278)
            if d: _slot('rate_data.lock',.55)
            if not hasattr(_l,'s'): _l.s=requests.Session(); _l.s.headers['User-Agent']='research-client/1.0'
            r=_l.s.get(url,params=params,timeout=60)
        except requests.RequestException: r=None; _l.__dict__.pop('s',None)
        finally:
            if d: _sem.release()
        if r is not None and r.status_code==200:
            try: return r.json()
            except ValueError: pass
        if r is not None and r.status_code not in (200,429,500,502,503,504,520,522,524): raise RuntimeError(f'{r.status_code} {r.text[:200]}')
        ra=r.headers.get('Retry-After','') if r is not None else ''; w=max(back,float(ra) if ra.isdigit() else 0); _pause[0]=max(_pause[0],time.time()+min(w,120)); back=min(60,back*2)
    raise RuntimeError('gave up '+url)
def ts(s):
    if not s: return None
    s=s.strip().replace(' ','T').replace('Z','+00:00')
    if s[-3:-2] in '+-' and len(s)>19 and ':' not in s[-3:]: s+=':00'
    try: d=dt.datetime.fromisoformat(s)
    except ValueError: return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp()
iso=lambda t: dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
