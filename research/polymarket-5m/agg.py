# Binance BTC spot trades -> last price at every 0.1 second (public bucket), one file per day
import sys,io,os,zipfile,urllib.request,time,numpy as np,pandas as pd,datetime as dt; R=sys.argv[1]; coin=sys.argv[2]
def day(d):
    out=f'{R}/bn/ms/{coin}_{d}.npy'
    if os.path.exists(out): return
    t=time.time()
    for i in range(5):
        try: b=urllib.request.urlopen(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/aggTrades/{coin}USDT/{coin}USDT-aggTrades-{d}.zip',timeout=90).read(); break
        except Exception as e:
            if i==4: raise
            time.sleep(3)
    z=zipfile.ZipFile(io.BytesIO(b)); t0=int(dt.datetime.fromisoformat(d+'T00:00:00+00:00').timestamp()); a=np.full(864000,np.nan,'f8')
    with z.open(z.namelist()[0]) as f:
        for x in pd.read_csv(f,header=None,usecols=[1,5],names=['a','p','q','f','l','ts','m','b'],chunksize=2_000_000,dtype={'p':'f8','ts':'i8'}):
            ts=x.ts.values; ts=ts//1000 if ts[0]>10**14 else ts; i=((ts-t0*1000)//100).astype(int); k=(i>=0)&(i<864000); a[i[k]]=x.p.values[k]      # a[i]: last trade inside [i,i+1)*0.1 s
    np.save(out,a); print(d,'filled',round(100*np.isfinite(a).mean(),1),'% of tenths',round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    k,n=int(sys.argv[3]),int(sys.argv[4]); D=[(dt.date(2026,11,28)+dt.timedelta(i)).isoformat() for i in range(16)]
    for d in D[k::n]: day(d)
