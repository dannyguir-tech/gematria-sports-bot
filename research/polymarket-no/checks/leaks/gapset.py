"scheduled end 2026-06-16..06-30: left out of every set of the claim. Same frozen code, my own folder, shared client"
exec(open('/work/mm/v2_check/leaks/base.py').read())
sys.path.insert(0,'/work/mm/v2_check'); import client
src=open(V+'r2.py').read().split('def load(')[1].split('def readout(')[0]
src='def load('+src.replace("get=runpy.run_path(P+'final_1.py',run_name='lib')['get']; G['get']=get; g['tapes'].__globals__['get']=get","get=client.get; G['get']=get; g['tapes'].__globals__['get']=get")
assert 'client.get' in src
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
os.makedirs(OUT+'cache/final',exist_ok=True); G['HERE']=OUT[:-1]; g['tapes'].__globals__['HERE']=OUT[:-1]; V0=V; V=OUT
exec(src); a,b,tag=sys.argv[1:4]; M,Z,T,now=load(a,b,tag); print('READY',tag,len(M),len(T))
W=bets(M,Z,T,.9,.985,30,120,now=now); print(tag,s(W)); W=bets(M,Z,T,.9,.985,30,60,now=now); print(tag,'30-60',s(W)); W=bets(M,Z,T,.9,.985,60,120,now=now); print(tag,'60-120',s(W))
