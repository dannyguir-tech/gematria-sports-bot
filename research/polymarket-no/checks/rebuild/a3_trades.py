# step 1c: taker orders of 100 dollars or more for every market that can ever qualify
import sys,json,time,pickle
from concurrent.futures import ThreadPoolExecutor
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import get,ts,iso,GAMMA,DATA,CLOB
def fetch(cids,filt=True):
    "all taker trades (>=100 dollars) of a list of condition ids -> {cid:[raw rows]}"
    out={c:[] for c in cids}; p=dict(condition=','.join(cids),limit=1000,taker_only='true')
    if filt: p.update(filter_type='CASH',filter_amount=100)
    n=0
    while 1:
        r=get(DATA+'/trades',p); n+=1
        for x in r['data']: out[x['condition_id']].append((int(x['timestamp']),int(x['outcome_index']),x['side'],float(x['price']),float(x['size']),x.get('transaction_hash')))
        g=r['pagination']; c=g.get('next_cursor')
        if not g.get('has_more') or not c: break
        p['cursor']=c
    return out,n
def conv(rows):
    "-> (time, taker_got_No, price of No, dollars of the taker, shares), oldest first"
    o=[]
    for t,oi,side,px,sz,h in rows[::-1]:   # server sends newest first; reversed so that orders of the same second keep their true order
        got_no=(oi==1 and side=='BUY') or (oi==0 and side=='SELL'); pn=px if oi==1 else 1-px
        o.append((t,got_no,pn,px*sz,sz))
    o.sort(key=lambda x:x[0]); return o
if __name__=='__main__':
    import a2_events as A
    C,E=pickle.load(open(R+'a2_events.pkl','rb')); need=[]
    for i,m in C.items(): need.append((m['conditionId'],m['volumeNum'] or 0,i))
    need.sort(key=lambda x:-x[1]); print('markets',len(need)); t=time.time(); T={}; req=0
    big=[x for x in need if x[1]>=1e6]; rest=[x for x in need if x[1]<1e6]
    ch=[[x[0]] for x in big]+[[y[0] for y in rest[i:i+20]] for i in range(0,len(rest),20)]
    with ThreadPoolExecutor(2) as ex:
        for k,(o,n) in enumerate(ex.map(fetch,ch)):
            T.update(o); req+=n
            if k%10==0: print(k,len(ch),len(T),req,round(time.time()-t),flush=True)
    pickle.dump(T,open(R+'a3_trades.pkl','wb')); print('done',len(T),sum(map(len,T.values())),req,round(time.time()-t))
