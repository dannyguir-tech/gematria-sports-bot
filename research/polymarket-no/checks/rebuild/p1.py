# probe: events endpoint, trades endpoint
import sys,json,time
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
t=time.time()
for cl in (None,'true','false'):
    p=[('id','385500'),('limit',100)]
    if cl: p.append(('closed',cl))
    r=get(GAMMA+'/events',p); print(cl,len(r),[ (e['id'],len(e.get('markets',[]))) for e in r],round(time.time()-t,1))
e=get(GAMMA+'/events',[('id','385500')])
if e: 
    m=e[0]['markets'][0]; print({k:(v if len(str(v))<80 else str(v)[:80]) for k,v in m.items()})
r=get(DATA+'/trades',dict(condition='0x35fc6fb38021d969a3e0987a7eb51517acfc3b1a3faf3ebfd31afc3874a876d7',limit=1000,taker_only='true',filter_type='CASH',filter_amount=100))
print(type(r), list(r.keys()) if isinstance(r,dict) else len(r)); 
d=r if isinstance(r,list) else next(v for v in r.values() if isinstance(v,list))
print(len(d)); print(json.dumps(d[:3],indent=0)[:3000]); print({k:v for k,v in r.items() if not isinstance(v,list)} if isinstance(r,dict) else '')
