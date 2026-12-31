# practice markets the project dropped: settled on/after 2026-07-01, or still open today
import sys,glob,pickle,json,calendar,time
R='/work/mm/v2_check/rebuild/'; P='/work/mm/poly/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import get,ts,iso,GAMMA
from a1_list import trim
from c1_reread import markets
from mycat import cat
late=set()
for f in glob.glob(P+'cache/final/list_*_14.pkl'):
    for x in pickle.load(open(f,'rb')):
        if x[-1]==1: late.add(x[0])
print('late ones in the project lists',len(late),sorted(late)[:20])
op=[];cur=None;n=0
while 1:
    p=dict(closed='false',end_date_min='2024-01-01T00:00:00Z',end_date_max='2026-06-15T23:59:59Z',volume_num_min=300,limit=100,include_tag='true')
    if cur: p['after_cursor']=cur
    r=get(GAMMA+'/markets/keyset',p); n+=1; op+=[trim(m) for m in r['markets']]; cur=r.get('next_cursor')
    if not cur or not r['markets']: break
print('still open with a scheduled end up to 2026-06-15:',len(op),'pages',n)
BAD={'sports','esports','crypto','updown','finance','economy','weather','elections','mentions'}
def keep(m):
    a=ts(m['endDate']); l=ts(m.get('acceptingOrdersTimestamp')) or ts(m.get('startDate'))
    return m['outcomes'] and json.loads(m['outcomes'])==['Yes','No'] and not m['negRisk'] and cat(m) not in BAD and a and l and a-l>=14*86400
MK=markets([str(i) for i in late]) if late else {}
K={m['id']:m for m in list(MK.values())+op if keep(m)}
for m in K.values(): print(m['id'],cat(m),m['question'][:90],'end',m['endDate'][:10],'closed',m['closed'],str(m['closedTime'])[:16],m['outcomePrices'],m['umaResolutionStatus'],m['umaResolutionStatuses'],'vol',round(m['volumeNum'] or 0))
pickle.dump(K,open(R+'d1_late.pkl','wb'))
