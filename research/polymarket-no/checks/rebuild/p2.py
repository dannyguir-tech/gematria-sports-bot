import sys
sys.path.insert(0,'/work/mm/v2_check')
from client import get,GAMMA
for v in (None,'v1','v2'):
    p=dict(closed='false',end_date_min='2026-08-15T00:00:00Z',end_date_max='2026-10-31T23:59:59Z',limit=100,include_tag='true')
    if v: p['version']=v
    r=get(GAMMA+'/markets/keyset',p); print(v,len(r['markets']),[(m['id'],m['question'][:60],m['endDate'],m.get('negRisk'),m.get('volumeNum')) for m in r['markets'][:8]])
p=dict(closed='true',version='v2',end_date_min='2026-08-15T00:00:00Z',end_date_max='2026-10-31T23:59:59Z',limit=100,include_tag='true')
r=get(GAMMA+'/markets/keyset',p); print('v2 closed',len(r['markets']),[(m['id'],m['question'][:60],m['startDate'],m['endDate']) for m in r['markets'][:5]])
