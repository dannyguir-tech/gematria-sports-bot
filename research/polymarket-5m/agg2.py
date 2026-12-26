# Binance BTC spot trades -> last price at every 0.1 s (f8) and every 0.02 s (f4), one file per day
import sys,io,os,zipfile,urllib.request,time,numpy as np,pandas as pd,datetime as dt; R=sys.argv[1]
def day(d):
    o1,o2=f'{R}/bn/ms/BTC_{d}.npy',f'{R}/bn/ms20/BTC_{d}.npy'
    if os.path.exists(o1) and os.path.exists(o2): return
    t=time.time()
    for i in range(5):
        try: b=urllib.request.urlopen(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/aggTrades/BTCUSDT/BTCUSDT-aggTrades-{d}.zip',timeout=90).read(); break
        except Exception as e:
            if i==4: raise
            time.sleep(3)
    z=zipfile.ZipFile(io.BytesIO(b)); t0=int(dt.datetime.fromisoformat(d+'T00:00:00+00:00').timestamp()); a=np.full(864000,np.nan,'f8'); a2=np.full(4320000,np.nan,'f4')
    with z.open(z.namelist()[0]) as f:
        for x in pd.read_csv(f,header=None,usecols=[1,5],names=['a','p','q','f','l','ts','m','b'],chunksize=2_000_000,dtype={'p':'f8','ts':'i8'}):
            ts=x.ts.values; ts=ts//1000 if ts[0]>10**14 else ts; p=x.p.values
            for arr,ms in ((a,100),(a2,20)): i=((ts-t0*1000)//ms).astype(int); k=(i>=0)&(i<len(arr)); arr[i[k]]=p[k]
    os.makedirs(R+'/bn/ms20',exist_ok=True); np.save(o1,a); np.save(o2,a2); print(d,'filled',round(100*np.isfinite(a).mean(),1),'% of tenths',round(time.time()-t),'s',flush=True)
for d in sys.argv[2:]: day(d)
