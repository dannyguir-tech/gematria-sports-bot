# is the public trade API the same as the chain? the same BTC rounds of Dec 16-20 from both sources: rows, dollars, profit of the takers, per part of the round
import sys,json,time,gzip,urllib.request,urllib.error,threading,concurrent.futures as cf,random; R=sys.argv[1]; N=int(sys.argv[2]); import duckdb,pandas as pd,numpy as np; pd.set_option('display.width',220)
H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}; lock=threading.Lock(); nxt=[0.]
def j(u):
    for i in range(8):
        with lock: w=max(0,nxt[0]-time.time()); nxt[0]=max(nxt[0],time.time())+.12
        time.sleep(w)
        try: r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20); b=r.read(); return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e:
            ra=float(e.headers.get('Retry-After') or 1+i)
            with lock: nxt[0]=max(nxt[0],time.time()+ra)
        except Exception: time.sleep(1+i)
res=json.load(open(R+'/b/res.json')); S=sorted(int(k.rsplit('-',1)[1]) for k in res if k.startswith('btc') and 1797379200<=int(k.rsplit('-',1)[1])<1797811200); random.Random(5).shuffle(S); S=S[:N]; M={}
for i in range(0,N,40):
    for m in j('https://gamma-api.polymarket.com/markets?limit=100&closed=true&'+'&'.join(f'slug=btc-updown-5m-{x}' for x in S[i:i+40])): p=json.loads(m['outcomePrices']); o=json.loads(m['outcomes']); M[int(m['slug'].rsplit('-',1)[1])]=(m['conditionId'],int(p[o.index('Up')]=='1'))
print('rounds',len(M),'winner same as before',sum(M[s][1]==int(res[f'btc-updown-5m-{s}'][1][0]) for s in M))
def one(s): c,w=M[s]; x=j(f'https://data-api.polymarket.com/v2/trades?condition={c}&limit=1000&taker_only=true')['data']; return [(s,y['timestamp']-s,int((y['outcome']=='Up')==(y['side']=='BUY')),float(y['price']) if y['side']=='BUY' else 1-float(y['price']),float(y['size']),y['proxy_wallet'].lower(),int(y['side']=='BUY'),w) for y in x]
with cf.ThreadPoolExecutor(6) as ex: L=[r for x in ex.map(one,list(M)) for r in x]
a=pd.DataFrame(L,columns='st sec up q z wal buy upwin'.split()); a.to_parquet(R+'/k/apichk.parquet'); first=a.groupby('st').sec.min(); print('rows',len(a),'earliest second: median',first.median())
c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2500MB'"); c.register('m',pd.DataFrame([(f'btc-updown-5m-{s}',s,M[s][1],int(first.get(s,999))) for s in M],columns=['slug','st','uw','f0'])); X=('0xe111180000d2663c0091e4f400237545b87b996b','0xe3333700ca9d93003f00f0f71f8515005f6c00aa')
f=c.execute(f"select m.st,sec::int sec,lower(maker) wal,side,price,size z,outcome,uw,f0 from read_parquet('{R}/b/data/fills/2026-12-*/*.parquet',union_by_name=true) f join m using(slug) where lower(taker) in {X}").fetchdf() if 'outcome' in c.execute(f"describe select * from read_parquet('{R}/b/data/fills/2026-12-19/*.parquet')").fetchdf().column_name.values else None
if f is None: print(c.execute(f"describe select * from read_parquet('{R}/b/data/fills/2026-12-19/*.parquet')").fetchdf()[['column_name','column_type']].to_string()); sys.exit()
f['up']=((f.outcome.str.lower()=='up')==(f.side.str.lower()=='buy')).astype(int); f['q']=np.where(f.side.str.lower()=='buy',f.price,1-f.price); f=f[f.sec>f.f0]; a=a.merge(first.rename('f0'),left_on='st',right_index=True); a=a[a.sec>a.f0]; f['upwin']=f.uw
def s(x): u=x.q*x.z; g=x.z*((x.up==x.upwin).astype(int)-x.q-.05*x.q*(1-x.q)); return dict(rows=len(x),usd=round(u.sum()),pnl=round(g.sum()),ret=round(100*g.sum()/u.sum(),2),wallets=x.wal.nunique(),avgq=round(u.sum()/x.z.sum(),4))
print(pd.DataFrame([dict(part=l,src=n,**s(x[(x.sec>=lo)&(x.sec<=hi)])) for l,lo,hi in (('all covered',-400,303),('before 235',-400,234),('235-303',235,303),('after 303',304,9999)) for n,x in (('api',a),('chain',f))]).to_string(index=False))
ka=a.assign(r=a.q.round(3),v=a.z.round(3)).groupby(['st','wal','up','r','v']).size(); kf=f.assign(r=f.q.round(3),v=f.z.round(3)).groupby(['st','wal','up','r','v']).size(); both=pd.concat([ka.rename('a'),kf.rename('f')],axis=1).fillna(0); print('same wallet, side, price and size: in both',int(np.minimum(both.a,both.f).sum()),'only api',int((both.a-both.f).clip(lower=0).sum()),'only chain',int((both.f-both.a).clip(lower=0).sum()))
