import sys,json,time
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
now=time.time()
p=[('closed','false'),('end_date_min',iso(now+29*86400)),('end_date_max',iso(now+31*86400)),('volume_num_min',300),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]
d=get(GAMMA+'/markets/keyset',p); print(d.keys(),len(d['markets']),d.get('next_cursor'))
m=d['markets'][0]; print(json.dumps(m,indent=0)[:6000])
json.dump(d,open('probe_markets.json','w'))
