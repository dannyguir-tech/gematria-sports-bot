# step 1b: candidates -> all siblings of their events from /events
import sys,json,time,pickle
from concurrent.futures import ThreadPoolExecutor
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import get,ts,iso,GAMMA,DATA,CLOB
from mycat import cat
from a1_list import trim
DAY=86400
def yn(m):
    try: return json.loads(m['outcomes'])==['Yes','No']
    except Exception: return False
def listed(m): return ts(m.get('acceptingOrdersTimestamp')) or ts(m.get('startDate'))
BAD={'sports','esports','crypto','updown','finance','economy','weather','elections','mentions'}
def cand(m):
    if not yn(m) or m.get('negRisk'): return False
    if cat(m) in BAD: return False
    e=ts(m['endDate']); l=listed(m)
    return e is not None and l is not None and e-l>=14*DAY
if __name__=='__main__':
    M,stat=pickle.load(open(R+'g1_markets.pkl','rb')); print('listed',len(M))
    import collections
    print('yes/no',sum(yn(m) for m in M.values()),'not negRisk',sum(yn(m) and not m.get('negRisk') for m in M.values()))
    print('cats of yes/no & not negRisk',collections.Counter(cat(m) for m in M.values() if yn(m) and not m.get('negRisk')))
    C={i:m for i,m in M.items() if cand(m)}; print('candidates',len(C),collections.Counter(cat(m) for m in C.values()))
    ev=sorted({e['id'] for m in C.values() for e in m['events']}); print('events',len(ev),'markets with several events',sum(len(m['events'])!=1 for m in C.values()))
    E={}; t=time.time()
    def job(ids):
        out={}
        r=get(GAMMA+'/events',[('id',i) for i in ids]+[('limit',100)])
        for e in r: out[str(e['id'])]=dict(id=str(e['id']),title=e.get('title'),negRisk=e.get('negRisk'),enableNegRisk=e.get('enableNegRisk'),closed=e.get('closed'),markets=[trim(m) for m in e.get('markets',[])],tags=[x.get('slug') for x in (e.get('tags') or [])])
        return out
    ch=[ev[i:i+15] for i in range(0,len(ev),15)]
    with ThreadPoolExecutor(3) as ex:
        for k,o in enumerate(ex.map(job,ch)):
            E.update(o)
            if k%10==0: print(k,len(ch),len(E),round(time.time()-t),flush=True)
    miss=[i for i in ev if i not in E]; print('missing events',len(miss),miss[:10])
    pickle.dump((C,E),open(R+'g2_events.pkl','wb')); print('done',round(time.time()-t),sum(len(e['markets']) for e in E.values()))
