import json
d=json.load(open('/work/mm/poly/raw/openapi_v2.json'))
p=d['paths']; print([k for k in p][:40])
for k in p:
    if k.endswith('/trades'):
        o=p[k]['get']; print(k,o.get('description','')[:3000]); 
        for q in o.get('parameters',[]): 
            if '$ref' in q: q=d['components']['parameters'][q['$ref'].split('/')[-1]]
            print('  ',q['name'],json.dumps(q.get('schema'))[:160],(q.get('description') or '')[:500])
