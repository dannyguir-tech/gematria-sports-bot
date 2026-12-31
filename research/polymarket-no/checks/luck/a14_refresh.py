# today's state of the T1 and T1b questions (public lists, few requests)
import sys; sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA
import pandas as pd,json,time,pickle
A=pd.read_pickle('/work/mm/v2_check/luck/tab.pkl'); b=A[A.set.isin(['T1','T1b'])]; ids=sorted(set(b.market)); R={}
for c in ('false','true'):
    for i in range(0,len(ids),50):
        d=get(GAMMA+'/markets',[('id',x) for x in ids[i:i+50]]+[('closed',c),('limit',100)])
        for m in d if isinstance(d,list) else d.get('markets',[]): R[int(m['id'])]={k:m.get(k) for k in ('closed','outcomePrices','bestBid','bestAsk','lastTradePrice','closedTime','umaResolutionStatus','orderPriceMinTickSize','question','endDate')}
print(time.strftime('%F %T',time.gmtime()),'asked',len(ids),'got',len(R)); pickle.dump((time.time(),R),open('/work/mm/v2_check/luck/refresh.pkl','wb'))
r=b.drop_duplicates('market').copy(); r['closed_now']=r.market.map(lambda i:bool(R.get(i,{}).get('closed'))); r['yes_bid']=r.market.map(lambda i:R.get(i,{}).get('bestBid')); r['yes_ask']=r.market.map(lambda i:R.get(i,{}).get('bestAsk')); r['uma']=r.market.map(lambda i:R.get(i,{}).get('umaResolutionStatus')); r['op']=r.market.map(lambda i:R.get(i,{}).get('outcomePrices'))
print(pd.crosstab(r.open,r.closed_now)); n=r[r.open&r.closed_now]; print(n[['set','q','p','pay','op']].to_string()); o=r[r.open&~r.closed_now].copy(); o['noask']=1-o.yes_bid.astype(float); o['nobid']=1-o.yes_ask.astype(float); o['mid']=(o.noask+o.nobid)/2; print('still open',len(o),'mid price of No mean',round(o.mid.mean(),4),'sum of (1-mid)',round((1-o.mid).sum(),2),'last trade said',round((1-(o.pay+.01)).sum(),2)); print(o.uma.value_counts(dropna=False).to_dict()); print(o.sort_values('mid')[['set','q','p','pay','nobid','noask','uma']].head(22).round(3).to_string())
