# does start_date_max hide markets that were listed >=30 days ahead? list sample days without it
import sys,datetime as dt,time
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts
from a1_list import day
for d in (dt.date(2026,8,27),dt.date(2026,9,16),dt.date(2026,10,14)):
    a=dt.datetime(d.year,d.month,d.day,tzinfo=dt.timezone.utc).timestamp(); t=time.time()
    for cl in ('true','false'):
        for v in ('v1','v2'):
            _,full,n=day((d,cl,v,None,300)); _,flt,_=day((d,cl,v,28,300)); ids={m['id'] for m in flt}
            x=[m for m in full if m['id'] not in ids]
            early=[m for m in x if (ts(m.get('acceptingOrdersTimestamp')) or ts(m.get('startDate')) or 9e18)<=a-28*86400]
            nos=[m for m in x if not m.get('startDate')]
            print(d,cl,v,'all',len(full),'with start_date_max',len(flt),'left out but listed 28d+ ahead',len(early),'no startDate',len(nos),n,round(time.time()-t),flush=True)
            for m in early[:5]: print('   ',m['id'],m['question'][:80],m['startDate'],m['acceptingOrdersTimestamp'],m['endDate'])
