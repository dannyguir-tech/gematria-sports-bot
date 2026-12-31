import sys,pickle,json,time,numpy as np,pandas as pd
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,CLOB
from concurrent.futures import ThreadPoolExecutor
out=sys.argv[1]
now0,M,X,k=pickle.load(open('cand.pkl','rb')); NOW,DS,S,Z,EV=pickle.load(open('sig.pkl','rb'))
W=[D for D in DS if D>=DS[-1]-7.6*86400]; g=S[S.good&S.D.isin(W)]; qual=list(dict.fromkeys(g.market)); g1=S[S.good&(S.D==NOW)]; nowq=set(g1.market)
n=S[(S.D==NOW)&~S.market.isin(qual)&S.ok_size&(S.p>=.86)&(S.p<.993)&(S.age<=24*14)].copy(); n['dist']=np.maximum(0,.90-n.p)*100+np.maximum(0,n.p-.985)*100+np.maximum(0,n.age-48)/48+(n.same>1)*.5; n=n.sort_values('dist').head(100)
print('decision days',[iso(d) for d in W],'qualify in that time',len(qual),'now',len(nowq),'near misses',len(n),flush=True)
L=[(i,'now' if i in nowq else 'last7') for i in qual]+[(i,'near') for i in n.market]
def one(a):
    i,kind=a; tok=json.loads(X[i]['clobTokenIds'])
    try: return i,kind,time.time(),get(CLOB+'/book',dict(token_id=tok[1]))
    except RuntimeError as e: return i,kind,time.time(),dict(error=str(e))
with ThreadPoolExecutor(3) as ex: B=list(ex.map(one,L))
pickle.dump((time.time(),B),open(out,'wb')); print('books',len(B),'errors',sum('error' in b[3] for b in B)); print(json.dumps(B[0][3])[:700])
i=L[0][0]; y=get(CLOB+'/book',dict(token_id=json.loads(X[i]['clobTokenIds'])[0])); nb=B[0][3]; print('mirror check: best Yes bids',sorted([(float(z['price']),float(z['size'])) for z in y['bids']],reverse=True)[:3],'best No asks',sorted([(float(z['price']),float(z['size'])) for z in nb['asks']])[:3])
