# every claimed bet of every set (not only the sample): payout, settlement time, scheduled end, rule filters, read again from the server
import sys,json,pickle,time,collections,numpy as np
from concurrent.futures import ThreadPoolExecutor
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import get,ts,iso,GAMMA
from a1_list import trim
from mycat import cat
rows=pickle.load(open(R+'c2_pick.pkl','rb'))['rows']; ids=sorted({r['id'] for r in rows}); F={}; t=time.time()
def job(a):
    c,cl=a; return get(GAMMA+'/markets',[('id',i) for i in c]+[('closed',cl),('include_tag','true'),('limit',100)])
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(job,[(ids[k:k+50],cl) for k in range(0,len(ids),50) for cl in ('true','false')]):
        for m in r:
            x=trim(m); x['bid']=m.get('bestBid'); x['ask']=m.get('bestAsk'); x['lastp']=m.get('lastTradePrice'); F[int(m['id'])]=x
print('bets',len(rows),'markets',len(ids),'read',len(F),round(time.time()-t),'s'); pickle.dump(F,open(R+'c5_facts.pkl','wb'))
bad=collections.Counter(); ex_=collections.defaultdict(list)
for r in rows:
    m=F.get(r['id'])
    if m is None: bad['not found']+=1; continue
    def no(k,v): bad[k]+=1; ex_[k].append((r['set'],r['id'],r['q'][:60],v))
    if json.loads(m['outcomes'])!=['Yes','No'] or m['negRisk']: no('not Yes/No or negRisk',m['outcomes'])
    if cat(m)!=r['cat']: no('category differs',(r['cat'],cat(m)))
    if abs(ts(m['endDate'])-r['end'])>1: no('scheduled end differs',(iso(r['end']),m['endDate']))
    if r['close']:
        p=[float(x) for x in json.loads(m['outcomePrices'])]
        if not m['closed']: no('claimed settled, server says open',p)
        elif p[1]!=r['pay'] or sum(p)!=1 or m['umaResolutionStatus']!='resolved': no('payout differs',(p,r['pay'],m['umaResolutionStatus']))
        elif abs(ts(m['closedTime'])-r['close'])>1: no('settlement time differs',(m['closedTime'],iso(r['close'])))
    elif m['closed']: no('settled since',(m['outcomePrices'],m['closedTime'],round(r['pay'],3)))
print('differences',dict(bad)); [print('  ',k,v[:12]) for k,v in ex_.items()]
disp=[(r['set'],r['pay']) for r in rows if r['close'] and 'disputed' in str(F[r['id']]['umaResolutionStatuses'])]; print('settled bets that were disputed on the way:',collections.Counter(disp))
o=[r for r in rows if not r['close']]; print('open bets',len(o))
v=[]
for r in o:
    m=F[r['id']]
    if m['closed']: v.append((float(json.loads(m['outcomePrices'])[1]),)*2+(r['pay'],r)); continue
    bidno=1-float(m['ask']) if m['ask'] is not None else np.nan; askno=1-float(m['bid']) if m['bid'] is not None else np.nan; v.append((bidno,(bidno+askno)/2,r['pay'],r))
a=np.array([x[:3] for x in v],float); print('open bets: average value claimed (last trade -1c)',a[:,2].mean().round(4),'best bid for No now',np.nanmean(a[:,0]).round(4),'middle of the book',np.nanmean(a[:,1]).round(4),'missing',int(np.isnan(a[:,0]).sum()))
for s in ('T1','T1b'):
    w=[r for r in rows if r['set']==s]; q={x[3]['id']:x for x in v}
    for nm,k in (('claimed',2),('best bid now',0),('middle now',1)):
        g=np.array([(r['pay'] if r['close'] else q[r['id']][k])-r['cost'] for r in w]); print('  ',s,nm,'per share',round(100*np.nanmean(g),2),'c')
print('lowest open ones by best bid:'); [print('   %.3f %.3f %.3f'%x[:3],x[3]['set'],x[3]['id'],x[3]['q'][:90],'limit',x[3]['limit'],'end',iso(x[3]['end'])) for x in sorted(v,key=lambda z:z[0])[:14]]
