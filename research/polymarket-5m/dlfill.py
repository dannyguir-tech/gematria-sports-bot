# the public trade list gives 1000 trades per page: load the older pages of every round whose first page does not reach second 200, so that the last minute is complete
import sys,json,time,gzip,urllib.request,urllib.error,threading,concurrent.futures as cf,glob,os; R=sys.argv[1]; coin=sys.argv[2]; MINS=int(sys.argv[3]); import duckdb,pandas as pd
H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}; lock=threading.Lock(); nxt=[0.]; T0=time.time()
def j(u):
    for i in range(10):
        with lock: w=max(0,nxt[0]-time.time()); nxt[0]=max(nxt[0],time.time())+.1
        time.sleep(w)
        try: r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20); b=r.read(); return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504): return {'err':e.code,'body':e.read()[:200].decode('utf8','replace')}
            ra=float(e.headers.get('Retry-After') or 1+i)
            with lock: nxt[0]=max(nxt[0],time.time()+ra)
        except Exception: time.sleep(1+i)
M=json.load(open(f'{R}/k/api/m_{coin}.json')); f=duckdb.connect().execute(f"select st,min(sec) f0,count(*) n from read_parquet('{R}/k/api/t_{coin}_*.parquet') group by 1").fetchdf(); need=f[(f.f0>MINS)&(f.n>=990)]; print('rounds',len(f),'first page not back to second',MINS,':',len(need),'| not back to 235:',int((f.f0>235).sum()),flush=True)
def one(s):
    c,w=M[str(s)]; u=f'https://data-api.polymarket.com/v2/trades?condition={c}&limit=1000&taker_only=true'; cur=None; out=[]; pages=0
    while pages<8:
        x=j(u+(f'&cursor={cur}' if cur else ''))
        if not x or 'data' not in x: return s,out,pages,str(x)[:200]
        out+=x['data']; pages+=1; cur=x.get('next_cursor') or (x.get('pagination') or {}).get('next_cursor') or x.get('cursor')
        if not cur or not x['data'] or x['data'][-1]['timestamp']-s<=MINS: break
    return s,[(s,y['timestamp']-s,int((y['outcome']=='Up')==(y['side']=='BUY')),float(y['price']) if y['side']=='BUY' else 1-float(y['price']),float(y['size']),y['proxy_wallet'],int(y['side']=='BUY'),w) for y in out],pages,''
if len(sys.argv)>4: x=j(f"https://data-api.polymarket.com/v2/trades?condition={M[str(int(need.st.iloc[0]))][0]}&limit=3&taker_only=true"); print({k:(v if k!='data' else [{a:(str(b)[:30]) for a,b in v[0].items()}]) for k,v in x.items()}); sys.exit()
L=[]; bad=[]; pg=0
with cf.ThreadPoolExecutor(6) as ex:
    for s,o,p,e in ex.map(one,[int(s) for s in need.st]): L+=o; pg+=p; bad+=[(s,e)] if e else []
d=pd.DataFrame(L,columns='st sec up q z wal buy upwin'.split()); d.to_parquet(f'{R}/k/api/fill_{coin}.parquet'); g=d.groupby('st').sec.min(); print('loaded',len(g),'rounds',pg,'pages rows',len(d),'still not back to',MINS,':',int((g>MINS).sum()),'| failed',bad[:3],round(time.time()-T0),'s')
