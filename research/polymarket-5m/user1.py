# everything one public wallet traded in BTC/ETH/SOL/XRP 5 minute rounds since Dec 21 (public trade list by wallet), held to the end
import sys,json,time,gzip,urllib.request,urllib.error; R=sys.argv[1]; w=sys.argv[2]; import pandas as pd; H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}; T0=time.time()
def j(u):
    for i in range(6):
        try: r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=15); b=r.read(); return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504): return {'err':e.code,'body':e.read()[:300].decode('utf8','replace')}
            time.sleep(float(e.headers.get('Retry-After') or 1+i))
        except Exception as e: time.sleep(1+i)
par=None
for k in ('user','proxy_wallet','wallet','address'):
    x=j(f'https://data-api.polymarket.com/v2/trades?{k}={w}&limit=5&taker_only=false'); ok=isinstance(x,dict) and x.get('data') and all(y['proxy_wallet'].lower()==w.lower() for y in x['data']); print(k,ok,'' if ok else str(x)[:160],flush=True)
    if ok: par=k; break
if not par: sys.exit()
M={c:json.load(open(f'{R}/k/api/m_{c}.json')) for c in ('btc','eth','sol','xrp')}; L=[]; cur=None; n=0
while time.time()-T0<70:
    x=j(f'https://data-api.polymarket.com/v2/trades?{par}={w}&limit=1000&taker_only=false'+(f'&cursor={cur}' if cur else '')); n+=1
    if not x or not x.get('data'): print('stopped',str(x)[:200]); break
    L+=[(y['slug'],int(y['timestamp']),y['outcome'],y['side'],float(y['price']),float(y['size'])) for y in x['data']]; cur=x['pagination'].get('next_cursor')
    if not cur or int(x['data'][-1]['timestamp'])<1797811200: break
d=pd.DataFrame(L,columns='slug ts outcome side p z'.split()); d.to_parquet(f'{R}/k/user_{w[:10]}.parquet'); print('pages',n,'trades',len(d),'from',pd.to_datetime(d.ts.min(),unit='s'),'to',pd.to_datetime(d.ts.max(),unit='s'),round(time.time()-T0),'s')
d=d[d.slug.str.contains('-updown-5m-')]; d['coin']=d.slug.str.split('-').str[0]; d['st']=d.slug.str.rsplit('-',n=1).str[1].astype(int); d['uw']=[M.get(c,{}).get(str(s),[None,None])[1] for c,s in zip(d.coin,d.st)]; d=d[d.uw.notna()&(d.st>=1797811200)]; s=d.side.map({'BUY':1,'SELL':-1}); win=((d.outcome=='Up')==(d.uw==1)).astype(int); d['pnl_nofee']=s*d.z*(win-d.p); d['fee_if_taker']=.05*d.z*d.p*(1-d.p); d['usd']=d.p*d.z; d['day']=pd.to_datetime(d.st,unit='s').dt.strftime('%m-%d')
print(d.groupby(['coin','day']).agg(n=('z','size'),rounds=('st','nunique'),usd=('usd','sum'),gross=('pnl_nofee','sum'),fee=('fee_if_taker','sum')).round(0).to_string()); r=d.groupby('st').agg(g=('pnl_nofee','sum'),f=('fee_if_taker','sum')); r=(r.g-r.f).sort_values(ascending=False); print('all rounds',len(r),'ahead %',round(100*(r>0).mean(),1),'after fees',round(r.sum()),'| best 2 rounds',round(r.head(2).sum()),'best 5',round(r.head(5).sum()),'best 20',round(r.head(20).sum()))
