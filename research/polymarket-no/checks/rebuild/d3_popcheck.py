# is the practice population complete? own listing of sample days against the project's market set
import sys,random,datetime as dt,pickle,time,json
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from a1_list import day
from a2_events import cand,cat
from concurrent.futures import ThreadPoolExecutor
M=pickle.load(open('/work/mm/v_poly/practice.pkl','rb'))
M,Z,T=M; rnd=random.Random(7); D0=dt.date(2024,1,1); days=[dt.date(2024,12,31),dt.date(2025,6,30),dt.date(2025,12,31),dt.date(2026,3,31),dt.date(2026,1,31)]+sorted(D0+dt.timedelta(days=rnd.randrange(0,896)) for _ in range(25))
tot=mis=0; miss=[]; t=time.time()
with ThreadPoolExecutor(3) as ex: res=list(ex.map(day,[(d,cl,v,28,300) for d in days for cl,v in (('true','v1'),('false','v1'),('true','v2'))]))
for (d,cl,v,_,_),out,n in res:
    for m in out:
        if not cand(m): continue
        tot+=1
        if int(m['id']) not in M: mis+=1; miss.append((str(d),cl,m))
print('sample days',len(days),'my candidates',tot,'missing in the project set',mis,round(time.time()-t),'s')
for d,cl,m in miss: print('  ',d,'closed',m['closed'],m['id'],cat(m),m['question'][:80],'vol',round(m['volumeNum'] or 0),'settled',str(m['closedTime'])[:16],m['outcomePrices'])
pickle.dump(miss,open(R+'d3_miss.pkl','wb'))
mine={int(m['id']) for (a,out,n) in res for m in out if cand(m)}; ds={d.toordinal()-719163 for d in days}; pj={i for i,m in M.items() if int(m['end']//86400) in ds and m['end']-28*86400>=0}
extra=[i for i in pj-mine if T.get(i) is not None and m is not None]; print('project markets on these days',len(pj),'not in my list',len(pj-mine)); 
import collections; lst=[(M[i]['end']-min(Z[M[i]['ev'],int(M[i]['end']//86400)]))/86400 for i in pj-mine]; print('   listed less than 28 days ahead (cannot be bet):',sum(x<28.01 for x in lst),'other',[(i,M[i]['q'][:60],round(x,1)) for i,x in zip(pj-mine,lst) if x>=28.01][:10])
