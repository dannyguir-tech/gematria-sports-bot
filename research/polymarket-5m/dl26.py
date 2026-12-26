# newest real trades: the last 1000 taker fills of every BTC 5 minute round, Dec 21 - Dec 25, from Polymarket's public data API (block time in seconds); winners from the public market list
import sys,json,time,gzip,os,urllib.request,urllib.error,threading,concurrent.futures as cf; R=sys.argv[1]; coin=sys.argv[2]; import pandas as pd; H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}; os.makedirs(R+'/k/api',exist_ok=True)
lock=threading.Lock(); nxt=[0.]; GAP=float(sys.argv[3]) if len(sys.argv)>3 else .12
def j(u):
    for i in range(12):
        with lock: w=max(0,nxt[0]-time.time()); nxt[0]=max(nxt[0],time.time())+GAP
        time.sleep(w)
        try: r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40); b=r.read(); return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e:
            if e.code in (429,500,502,503,504): 
                ra=float(e.headers.get('Retry-After') or 1+i)
                with lock: nxt[0]=max(nxt[0],time.time()+ra)
                continue
            raise
        except Exception: time.sleep(1+i)
    raise SystemExit('gave up '+u[:120])
a,b=1797811200,1798243200     # Dec 21 00:00 - Dec 26 00:00
S=list(range(a,b,300)); mf=f'{R}/k/api/m_{coin}.json'
if os.path.exists(mf): M=json.load(open(mf))
else:
    M={}
    for i in range(0,len(S),40):
        for m in j('https://gamma-api.polymarket.com/markets?limit=100&closed=true&'+'&'.join(f'slug={coin}-updown-5m-{x}' for x in S[i:i+40])):
            p=json.loads(m['outcomePrices']); o=json.loads(m['outcomes']); 
            if sorted(p)==['0','1']: M[m['slug'].rsplit('-',1)[1]]=[m['conditionId'],int(p[o.index('Up')]=='1')]
    json.dump(M,open(mf,'w'))
print('rounds with a winner',len(M),'of',len(S),flush=True)
def one(s):
    c,w=M[s]; x=j(f'https://data-api.polymarket.com/v2/trades?condition={c}&limit=1000&taker_only=true')['data']; st=int(s); return [(st,y['timestamp']-st,int((y['outcome']=='Up')==(y['side']=='BUY')),float(y['price']) if y['side']=='BUY' else 1-float(y['price']),float(y['size']),y['proxy_wallet'],int(y['side']=='BUY'),w) for y in x]
have=set(); L=[]
for f in os.listdir(R+'/k/api'):
    if f.startswith(f't_{coin}_') and f.endswith('.parquet'): have|=set(pd.read_parquet(f'{R}/k/api/{f}',columns=['st']).st.astype(str))
todo=[s for s in sorted(M,key=int) if s not in have]; t=time.time(); lim=float(sys.argv[4]) if len(sys.argv)>4 else 80
with cf.ThreadPoolExecutor(8) as ex:
    for i in range(0,len(todo),40):
        if time.time()-t>lim: break
        for r in ex.map(one,todo[i:i+40]): L+=r
        n=i+40
if L: x=pd.DataFrame(L,columns='st sec up q z wal buy upwin'.split()); x.to_parquet(f'{R}/k/api/t_{coin}_{x.st.min()}_{x.st.max()}.parquet'); g=x.groupby('st').sec.min(); print('rounds loaded',x.st.nunique(),'left',len(todo)-x.st.nunique(),'rows',len(x),'earliest second covered: median',g.median(),'95%',g.quantile(.95),'share of rounds covering second 240:',round((g<=240).mean(),3),round(time.time()-t),'s')
