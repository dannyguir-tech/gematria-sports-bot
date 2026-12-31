import json
d=json.load(open('probe_markets.json'))
ks={}
for m in d['markets']:
    for k,v in m.items():
        if k in('events','tags','description','question','image','icon'): continue
        ks.setdefault(k,[]).append(v)
for k,v in ks.items():
    s=[]
    for x in v:
        x=str(x)[:60]
        if x not in s: s.append(x)
    print(k,len(v),s[:6])
e=d['markets'][0]['events'][0]; print('EVENT',{k:(str(v)[:80]) for k,v in e.items()})
print('TAGS',[t.get('slug') for t in d['markets'][0]['tags']])
