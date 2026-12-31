# step 1a: my own market list. scheduled end 2026-08-15 .. 2026-10-31, closed+open, v1+v2
import sys,json,time,pickle,datetime as dt
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
D0=dt.date(2026,8,15); D1=dt.date(2026,10,31)
KEEP=('id','question','conditionId','slug','endDate','startDate','outcomes','outcomePrices','volumeNum','closed','closedTime','createdAt','acceptingOrdersTimestamp','orderPriceMinTickSize','negRisk','feeType','feesEnabled','feeSchedule','tags','umaResolutionStatus','umaResolutionStatuses','umaEndDate','clobTokenIds','archived','active','groupItemTitle','acceptingOrders','automaticallyResolved')
def trim(m):
    r={k:m.get(k) for k in KEEP}; r['events']=[dict(id=str(e.get('id')),title=e.get('title'),negRisk=e.get('negRisk'),enableNegRisk=e.get('enableNegRisk'),endDate=e.get('endDate'),version=e.get('version')) for e in (m.get('events') or [])]
    r['tags']=[dict(slug=t.get('slug')) for t in (m.get('tags') or [])]; return r
def day(args):
    d,cl,v,smax,vmin=args
    a=dt.datetime(d.year,d.month,d.day,tzinfo=dt.timezone.utc); b=a+dt.timedelta(days=1)-dt.timedelta(seconds=1)
    p=dict(closed=cl,version=v,end_date_min=a.strftime('%Y-%m-%dT%H:%M:%SZ'),end_date_max=b.strftime('%Y-%m-%dT%H:%M:%SZ'),limit=100,include_tag='true')
    if vmin: p['volume_num_min']=vmin
    if smax is not None: p['start_date_max']=(a-dt.timedelta(days=smax)).strftime('%Y-%m-%dT%H:%M:%SZ')
    out=[];n=0
    while 1:
        r=get(GAMMA+'/markets/keyset',p); n+=1; out+=[trim(m) for m in r.get('markets',[])]
        c=r.get('next_cursor')
        if not c or not r.get('markets'): break
        p['after_cursor']=c
    return args,out,n
if __name__=='__main__':
    t=time.time(); days=[D0+dt.timedelta(days=i) for i in range((D1-D0).days+1)]
    jobs=[(d,cl,v,28,300) for d in days for cl in ('true','false') for v in ('v1','v2')]
    M={};stat={};req=0
    with ThreadPoolExecutor(4) as ex:
        for args,out,n in ex.map(day,jobs):
            req+=n; stat[(str(args[0]),args[1],args[2])]=len(out)
            for m in out: m['_list']=(str(args[0]),args[1],args[2]); M[m['id']]=m
            if args[1]=='false' and args[2]=='v2': print(args[0],[stat[(str(args[0]),c,v)] for c in ('true','false') for v in ('v1','v2')],len(M),req,round(time.time()-t),flush=True)
    pickle.dump((M,stat),open('a1_markets.pkl','wb')); print('done',len(M),req,round(time.time()-t))
