# 1 second BTC/ETH/SOL/XRP prices of Binance (public bucket), closing price of every second -> bn/<coin>.npy with the first second in the name
import sys,io,zipfile,urllib.request,time,numpy as np,datetime as dt,concurrent.futures as cf; R=sys.argv[1]
def one(a):
    c,d=a
    for i in range(6):
        try: b=urllib.request.urlopen(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/klines/{c}USDT/1s/{c}USDT-1s-{d}.zip',timeout=60).read(); break
        except Exception as e:
            if i==5: return a,None
            time.sleep(2*(i+1))
    z=zipfile.ZipFile(io.BytesIO(b)); t=z.read(z.namelist()[0]).decode().splitlines(); x=np.array([[int(r[0][:10] if len(r[0])<=13 else r[0][:10]),float(r[4]),float(r[5]),float(r[9])] for r in (l.split(',') for l in t) if r[0].isdigit()]); return a,x
D=lambda a,b:[(dt.date.fromisoformat(a)+dt.timedelta(i)).isoformat() for i in range((dt.date.fromisoformat(b)-dt.date.fromisoformat(a)).days+1)]
J=[('BTC',d) for d in D('2026-08-07','2026-08-22')]+[(c,d) for c in ('BTC','ETH','SOL','XRP') for d in D('2026-11-27','2026-12-21')]
with cf.ThreadPoolExecutor(8) as ex: r=dict(ex.map(one,J))
print('missing',[k for k,v in r.items() if v is None])
for c in ('BTC','ETH','SOL','XRP'):
    x=np.concatenate([v for k,v in sorted(r.items()) if k[0]==c and v is not None]); np.save(f'{R}/bn/{c}.npy',x); print(c,x.shape,x[0],x[-1],'gaps',int((np.diff(x[:,0])!=1).sum()))
