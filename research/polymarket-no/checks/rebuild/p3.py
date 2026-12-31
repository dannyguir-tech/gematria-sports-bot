import sys,json
sys.path.insert(0,'/work/mm/v2_check')
from client import get,GAMMA
base=dict(end_date_min='2026-10-20T00:00:00Z',end_date_max='2026-10-20T23:59:59Z',limit=100,include_tag='true')
for extra in (dict(closed='false'),dict(closed='false',volume_num_min=300),dict(closed='false',start_date_max='2026-09-22T00:00:00Z'),dict(closed='false',volume_num_min=300,start_date_max='2026-09-22T00:00:00Z',version='v1'),dict(closed='false',start_date_max='2026-09-22T00:00:00Z',version='v1')):
    r=get(GAMMA+'/markets/keyset',{**base,**extra}); print(extra,len(r['markets']),any(m['id']=='1302038' for m in r['markets']))
r=get(GAMMA+'/markets',[('id','1302038'),('include_tag','true')])
m=r[0]; print({k:(v if len(str(v))<200 else str(v)[:200]) for k,v in m.items() if k not in('description','events','tags')})
print([t.get('slug') for t in m.get('tags',[])])
