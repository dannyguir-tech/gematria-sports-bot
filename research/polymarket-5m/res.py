# official winners of the newest rounds from Polymarket itself
import sys,json,time,concurrent.futures as cf; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import urllib.parse
out=R+'/b/res.json'; got=json.load(open(out)) if os.path.exists(out) else {}
a=1795892400; b=1797811200+0; want=[f'{c}-updown-5m-{s}' for c in ('btc','eth','sol','xrp') for s in range(1795888800,1797811200,300)]; want=[w for w in want if w not in got]; print(len(want),'to ask',flush=True); t=time.time()
def ask(L):
    u='https://gamma-api.polymarket.com/markets?closed=true&limit=100&'+'&'.join('slug='+x for x in L)
    with op(u,to=30) as r: J=json.load(r)
    return {m['slug']:(json.loads(m['outcomes']),json.loads(m['outcomePrices']),m.get('orderPriceMinTickSize'),m.get('description','')[:0]) for m in J}
B=[want[i:i+50] for i in range(0,len(want),50)]
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(ask,B[:int(sys.argv[2])]): got.update(r)
json.dump(got,open(out,'w')); print(len(got),'known',round(time.time()-t),'s'); print(list(got.items())[:2]); import collections; print(collections.Counter(tuple(v[1]) for v in got.values()).most_common(5))
