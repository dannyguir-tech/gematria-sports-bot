"trades of 100 dollars or more for the candidate markets, same packing and same reading as final_1.tapes, nothing written outside this folder"
import sys,pickle,time,numpy as np
sys.path.insert(0,'/work/mm/v2_check')
from client import get,DATA
from concurrent.futures import ThreadPoolExecutor
def tapes(L,tag=''):
    L=sorted(L,key=lambda m:m['vol']); P=[]; cur=[]; w=0
    for m in L:
        e=m['vol']/400+2
        if cur and (len(cur)>=20 or w+e>4000): P.append(cur); cur=[]; w=0
        cur.append(m); w+=e
    if cur: P.append(cur)
    def load(b):
        c={x['cid']:x['id'] for x in b}; R=[]; cur=None
        for k in range(400):
            p=dict(condition=','.join(c),limit=1000,taker_only='true',filter_type='CASH',filter_amount=100)
            if cur: p['cursor']=cur
            d=get(DATA+'/trades',p); R+=[(c.get(r['condition_id'],-1),r['timestamp'],r['outcome_index'],1 if r['side']=='BUY' else -1,r['price'],r['size']) for r in d['data']]; cur=d['pagination']['next_cursor']
            if not cur: break
        return np.array(R,float).reshape(-1,6)
    T={}
    with ThreadPoolExecutor(2) as ex:
        for i,a in enumerate(ex.map(load,P)):
            a=a[(a[:,0]>=0)&(a[:,2]<=1)&(a[:,4]>0)&(a[:,4]<1)][::-1]; a=a[np.lexsort((a[:,1],a[:,0]))]
            for k in np.unique(a[:,0]):
                z=a[a[:,0]==k]; bn=((z[:,3]>0)&(z[:,2]==1))|((z[:,3]<0)&(z[:,2]==0)); pn=np.where(z[:,2]==1,z[:,4],1-z[:,4]); T[int(k)]=(z[:,1],bn,pn,z[:,4]*z[:,5],np.where(bn,pn,1-pn)*z[:,5])
            print(time.strftime('%H:%M:%S'),tag,'batch',i+1,'of',len(P),flush=True)
    return T
if __name__=='__main__':
    now,M,X,k=pickle.load(open('cand.pkl','rb')); t0=time.time(); T=tapes([M[i] for i in k]); pickle.dump((t0,time.time(),T),open('tapes_now.pkl','wb')); print('done',len(T),'markets with trades, orders',sum(len(v[0]) for v in T.values()),flush=True)
