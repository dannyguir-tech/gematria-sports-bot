# Binance 1-second closes for the newest days and all four coins
import sys,io,zipfile,urllib.request,numpy as np,concurrent.futures as cf; R=sys.argv[1]
def one(a):
    co,d=a
    try: b=urllib.request.urlopen(f'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/daily/klines/{co}USDT/1s/{co}USDT-1s-{d}.zip',timeout=60).read()
    except Exception as e: return a,None,repr(e)[:80]
    z=zipfile.ZipFile(io.BytesIO(b)); return a,np.array([[int(r[0][:10]),float(r[4])] for r in (l.split(',') for l in z.read(z.namelist()[0]).decode().splitlines()) if r[0].isdigit()]),''
J=[(c,f'2026-12-{d}') for c in ('BTC','ETH','SOL','XRP') for d in (22,23,24,25)]; out={}
with cf.ThreadPoolExecutor(4) as ex:
    for (c,d),x,e in ex.map(one,J): print(c,d,None if x is None else len(x),e); out.setdefault(c,[]).append(x)
for c,L in out.items(): a=np.load(f'{R}/bn/{c}.npy',mmap_mode='r'); a=np.asarray(a[a[:,0]>=1795800000][:,:2]); np.save(f'{R}/bn/{c}_all.npy',np.concatenate([a]+[x for x in L if x is not None]))
