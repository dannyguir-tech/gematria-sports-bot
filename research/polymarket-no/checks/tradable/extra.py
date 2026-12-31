import sys; sys.path.insert(0,"/work/mm/v2_check/tradable")
import pickle,json,sys,time,numpy as np
from tap import tapes
now,M,X,k=pickle.load(open('cand.pkl','rb')); t0,t1,T=pickle.load(open('tapes_now.pkl','rb')); k=set(k); D17=1797516000
E=[]
for i,m in M.items():
    if i in k: continue
    x=X[i]; no=float(json.loads(x['outcomePrices'])[1])
    if m['close']:
        if m['close']>D17: E.append(i)
    else:
        w=float(x.get('oneWeekPriceChange') or 0); mo=float(x.get('oneMonthPriceChange') or 0)     # change of Yes
        if no>=.9995 or no+max(w,mo,0)>=.86: E.append(i)
print('extra markets',len(E),'closed among them',sum(M[i]['close'] is not None for i in E),flush=True)
T2=tapes([M[i] for i in E],'extra'); T.update(T2); pickle.dump((t0,t1,T),open('tapes_now2.pkl','wb')); print('added',len(T2))
