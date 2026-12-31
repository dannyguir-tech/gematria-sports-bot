import json
d=json.load(open('/work/mm/poly/raw/openapi_v2.json'))
print(list(d['paths'])[:80])
for p in d['paths']:
    if p.endswith('/trades'):
        for x in d['paths'][p]['get'].get('parameters',[]): print(p,x.get('name'),x.get('schema',{}).get('type'),str(x.get('description'))[:220])
g=json.load(open('/work/mm/poly/raw/openapi_gamma.json')); print([p for p in g['paths']][:120])
s=json.dumps(g); import re
for w in ('holdingReward','feeSchedule','FeeSchedule','orderMinSize','rebateRate'):
    for m in list(re.finditer(w,s))[:3]: print(w,'...',s[max(0,m.start()-150):m.start()+400].replace('\n',' ')); print()
