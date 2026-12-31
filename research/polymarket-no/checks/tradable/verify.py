"fresh look at 6 random questions of today's list, straight from the public servers"
import sys,json,time,numpy as np,pandas as pd
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
F=pd.read_pickle('bk.pkl'); n=F[F.kind=='now'].sample(6,random_state=4); now=time.time()
d=get(GAMMA+'/markets',[('id',i) for i in n.market]+[('include_tag','true')]); D={int(m['id']):m for m in d}
ev=get(GAMMA+'/events',[('id',int(e)) for e in n.ev]+[('closed','false')]); E={int(e['id']):e for e in ev}
for r in n.itertuples():
    m=D[r.market]; e=E.get(r.ev,{}); same=[x['question'][:50] for x in e.get('markets',[]) if ts(x.get('endDate')) and int(ts(x['endDate'])//86400)==int(r.end//86400)]
    t=get(DATA+'/trades',dict(condition=m['conditionId'],limit=50,taker_only='true',filter_type='CASH',filter_amount=100))['data']; no=[x for x in t if (x['outcome_index']==1)==(x['side']=='BUY')]; x=no[0] if no else None
    b=get(CLOB+'/book',dict(token_id=json.loads(m['clobTokenIds'])[1])); a=min((float(z['price']) for z in b['asks']),default=None)
    print(m['question'][:70],'| end',m['endDate'],'| negRisk',m['negRisk'],'| outcomes',m['outcomes'],'| open',not m['closed'],'accepting',m['acceptingOrders'],'| same event same day',len(same),'| fee',m.get('feeType'),(m.get('feeSchedule') or {}).get('rate'),'| tick',m['orderPriceMinTickSize'],b.get('tick_size'),'min',m['orderMinSize'],b.get('min_order_size'),'| last No purchase',round(x['price'] if x['outcome_index']==1 else 1-x['price'],4) if x else None,'my p',round(r.p,4),'age h',round((now-x['timestamp'])/3600,1) if x else None,'| ask now',a,'mine',r.ask)
