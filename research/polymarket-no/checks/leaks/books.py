exec(open('/work/mm/v2_check/leaks/base.py').read())
import json
sys.path.insert(0,'/work/mm/v2_check'); from client import get,GAMMA,DATA,CLOB
from concurrent.futures import ThreadPoolExecutor
A=pd.read_pickle(OUT+'allbets.pkl'); X=A[A.open]
R={int(m['id']):m for m in pickle.load(open(V+'open_dec31.pkl','rb'))}; MK,EV=pickle.load(open(V+'side_markets.pkl','rb')); R.update({k:v for k,v in MK.items() if k not in R})
tok={i:json.loads(R[i]['clobTokenIds'])[1] for i in X.market.unique() if i in R}; print('tokens',len(tok),'of',X.market.nunique(),flush=True)
def one(i):
    try: b=get(CLOB+'/book',dict(token_id=tok[i]),tries=5); return i,time.time(),b
    except Exception as e: return i,time.time(),dict(error=str(e)[:200])
B={}
with ThreadPoolExecutor(3) as ex:
    for k,(i,t,b) in enumerate(ex.map(one,tok)):
        B[i]=(t,b)
        if k<2: print(i,str(b)[:300],flush=True)
        if k%50==0: print(time.strftime('%T'),k,flush=True); pickle.dump(B,open(OUT+'books.pkl','wb'))
pickle.dump(B,open(OUT+'books.pkl','wb')); print('done',len(B),'errors',sum('error' in b for t,b in B.values()))
