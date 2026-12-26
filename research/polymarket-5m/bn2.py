import sys,io,zipfile,urllib.request,numpy as np; R=sys.argv[1]; X=[]
for d in ('2026-12-20','2026-12-21','2026-12-22','2026-12-23','2026-12-24'):
    try: b=urllib.request.urlopen(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/klines/BTCUSDT/1s/BTCUSDT-1s-{d}.zip',timeout=60).read()
    except Exception as e: print(d,repr(e)); continue
    z=zipfile.ZipFile(io.BytesIO(b)); X.append(np.array([[int(r[0][:10]),float(r[4])] for r in (l.split(',') for l in z.read(z.namelist()[0]).decode().splitlines()) if r[0].isdigit()])); print(d,len(X[-1]))
np.save(R+'/bn/BTC_dec.npy',np.concatenate(X))
