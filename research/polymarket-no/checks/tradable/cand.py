import sys,os,pickle,runpy,json,time,math
from collections import Counter
P='/work/mm/poly/'; sys.argv=['final_1.py']; g=runpy.run_path(P+'final_1.py',run_name='lib'); G=g['orders'].__globals__; ts=g['ts']
now,R=pickle.load(open('raw_list.pkl','rb')); print('read at',time.strftime('%F %T',time.gmtime(now)),'markets',len(R),'open',sum(not m.get('closed') for m in R))
M={};X={};why=Counter()
for m in R:
    try: r=g['row1'](m,now+9e9)
    except Exception as e: why['unreadable']+=1; continue
    if not r: why['no dates']+=1; continue
    if not r[4]:
        c=g['cat'](m); why['neg risk' if m.get('negRisk') else 'category '+c if c not in g['CATS'] else 'listed late / other']+=1; continue
    M[r[0]]=r[4]; X[r[0]]=m
print(why.most_common()); print('usable',len(M),'open',sum(x['close'] is None for x in M.values()),'events',len({x['ev'] for x in M.values()}))
def nop(m):
    a=[float(x) for x in json.loads(m['outcomePrices'])]; return a[1]
import numpy as np
v=np.array([nop(X[i]) for i in M]); print('No price now: share .90-.985',((v>=.9)&(v<.985)).sum(),' .985-.999',((v>=.985)&(v<.999)).sum(),' .8-.9',((v>=.8)&(v<.9)).sum(),' >=.999',(v>=.999).sum(),' <.8',(v<.8).sum())
vol=np.array([M[i]['vol'] for i in M]); print('vol quant',np.quantile(vol,[.1,.25,.5,.75,.9]))
k=[i for i in M if .80<=nop(X[i])<.9995 and M[i]['vol']>=300]; print('to read trades for',len(k),'sum vol',sum(M[i]['vol'] for i in k))
print(Counter((X[i].get('feeType'),str(X[i].get('feeSchedule'))) for i in M).most_common(30)); print('holding rewards',Counter(bool(X[i].get('holdingRewardsEnabled')) for i in M))
print('tick',Counter(X[i].get('orderPriceMinTickSize') for i in M),'min',Counter(X[i].get('orderMinSize') for i in M),'version',Counter(X[i].get('version') for i in M))
pickle.dump((now,M,X,k),open('cand.pkl','wb'))
