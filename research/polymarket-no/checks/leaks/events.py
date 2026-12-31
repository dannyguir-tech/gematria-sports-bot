"events (with all their markets) of the practice bets, closed and open copies"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import json,gzip
sys.path.insert(0,'/work/mm/v2_check'); from client import get,GAMMA
from concurrent.futures import ThreadPoolExecutor
A=pd.read_pickle(OUT+'allbets.pkl'); ev=sorted({int(e) for e in A[A.set=='practice'].ev if e>0}); print('events',len(ev),flush=True)
keep=('id','question','slug','conditionId','endDate','startDate','createdAt','updatedAt','closedTime','acceptingOrdersTimestamp','closed','archived','active','negRisk','outcomes','outcomePrices','volumeNum','groupItemTitle','umaEndDate','umaResolutionStatus','umaResolutionStatuses','description')
def two(x):
    o=[]
    for c in ('true','false'):
        d=get(GAMMA+'/events',[('id',i) for i in x]+[('closed',c),('limit',100)]); d=d if isinstance(d,list) else d.get('events',d.get('data',[]))
        for e in d: o.append(dict({k:e.get(k) for k in ('id','slug','title','endDate','startDate','createdAt','updatedAt','closed','archived','negRisk','closedTime','creationDate')},tags=[t.get('slug') for t in e.get('tags') or []],markets=[{k:m.get(k) for k in keep} for m in e.get('markets') or []]))
    return o
R={}
with ThreadPoolExecutor(2) as ex:
    for k,o in enumerate(ex.map(two,[ev[i:i+20] for i in range(0,len(ev),20)])):
        for e in o: R[int(e['id'])]=e
        if k%5==0: print(time.strftime('%T'),k,len(R),flush=True); pickle.dump(R,open(OUT+'events_practice.pkl','wb'))
pickle.dump(R,open(OUT+'events_practice.pkl','wb')); print('done',len(R),flush=True)
