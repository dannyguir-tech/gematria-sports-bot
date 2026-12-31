# step 3: read markets, siblings and trades again from the server for a list of claimed bets
import sys,json,time,pickle
from concurrent.futures import ThreadPoolExecutor
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import get,ts,iso,GAMMA
from a1_list import trim
from a3_trades import fetch
def markets(ids):
    out={}
    for k in range(0,len(ids),40):
        for cl in ('true','false'):
            for m in get(GAMMA+'/markets',[('id',i) for i in ids[k:k+40]]+[('closed',cl),('include_tag','true'),('limit',100)]):
                x=trim(m); x['raw_dates']={z:m.get(z) for z in ('endDate','umaEndDate','closedTime','createdAt','updatedAt','deployingTimestamp','acceptingOrdersTimestamp','startDate')}; x['resolutionSource']=m.get('resolutionSource'); x['desc']=(m.get('description') or '')[:1500]; out[m['id']]=x
    return out
def events(ids):
    out={}
    def job(c):
        return get(GAMMA+'/events',[('id',i) for i in c]+[('limit',100)])
    ch=[ids[i:i+12] for i in range(0,len(ids),12)]
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(job,ch):
            for e in r: out[str(e['id'])]=dict(id=str(e['id']),title=e.get('title'),negRisk=e.get('negRisk'),markets=[trim(m) for m in e.get('markets',[])])
    return out
def trades(cv):
    "cv: list of (condition id, volume)"
    cv=sorted(cv,key=lambda x:-x[1]); big=[[c] for c,v in cv if v>=1e6]; rest=[c for c,v in cv if v<1e6]; ch=big+[rest[i:i+20] for i in range(0,len(rest),20)]; T={}
    with ThreadPoolExecutor(2) as ex:
        for o,n in ex.map(fetch,ch): T.update(o)
    return T
