import sys,json,time
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
t=time.time()
for v in ('v1','v2',None):
  for cl in ('true','false'):
    p=dict(closed=cl,end_date_min='2026-08-15T00:00:00Z',end_date_max='2026-08-16T00:00:00Z',volume_num_min=300,limit=100,include_tag='true')
    if v: p['version']=v
    r=get(GAMMA+'/markets/keyset',p)
    print(v,cl,type(r),list(r.keys()) if isinstance(r,dict) else len(r), len(r.get('markets',[])) if isinstance(r,dict) else '', r.get('next_cursor') if isinstance(r,dict) else '', round(time.time()-t,2))
    ms=r.get('markets',[])
    if ms and v=='v1' and cl=='true':
        print(json.dumps(ms[0],indent=0)[:6000])
