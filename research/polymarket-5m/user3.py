# one public wallet, day by day, also today: every BTC 5 minute round since Dec 20 18:00, held to the end, after the taker fee
import sys,json,time,gzip,urllib.request,urllib.error; R=sys.argv[1]; w=sys.argv[2]; import pandas as pd,numpy as np; H={'User-Agent':'Mozilla/5.0','Accept-Encoding':'gzip'}
def j(u):
    for i in range(6):
        try: r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=15); b=r.read(); return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e: time.sleep(float(e.headers.get('Retry-After') or 1+i))
        except Exception: time.sleep(1+i)
d=pd.read_parquet(f'{R}/k/user_{w[:10]}.parquet'); d=d[d.slug.str.startswith('btc-updown-5m-')].copy(); d['st']=d.slug.str.rsplit('-',n=1).str[1].astype(int); M={int(k):v[1] for k,v in json.load(open(R+'/k/api/m_btc.json')).items()}
S=sorted(s for s in d.st.unique() if s not in M)
for i in range(0,len(S),40):
    for m in j('https://gamma-api.polymarket.com/markets?limit=100&closed=true&'+'&'.join(f'slug=btc-updown-5m-{x}' for x in S[i:i+40])) or []:
        p=json.loads(m['outcomePrices']); o=json.loads(m['outcomes'])
        if sorted(p)==['0','1']: M[int(m['slug'].rsplit('-',1)[1])]=int(p[o.index('Up')]=='1')
print('rounds without a winner yet',sum(s not in M for s in d.st.unique())); d=d[d.st.isin(M)]; d['uw']=d.st.map(M); s=np.where(d.side=='BUY',1,-1); win=((d.outcome=='Up')==(d.uw==1)).astype(int); d['pnl']=s*d.z*(win-d.p)-.05*d.z*d.p*(1-d.p); d['usd']=d.p*d.z; d['day']=pd.to_datetime(d.st,unit='s').dt.strftime('%m-%d')
r=d.groupby(['day','st']).agg(usd=('usd','sum'),pnl=('pnl','sum')).reset_index(); print(r.groupby('day').agg(rounds=('st','size'),usd=('usd','sum'),pnl=('pnl','sum'),ahead=('pnl',lambda x:round(100*(x>0).mean())),best=('pnl','max'),worst=('pnl','min'),without_best2=('pnl',lambda x:x.sum()-x.nlargest(2).sum())).round(0).to_string())
x=d[d.p>=.05].groupby('st').pnl.sum(); y=d[d.p<.05].groupby('st').pnl.sum(); print('shares under 5 cents:',round(y.sum()),'in',len(y),'rounds, won in',int((y>0).sum()),'| the rest:',round(x.sum()),'t by round',round(x.mean()/x.std()*np.sqrt(len(x)),1))
