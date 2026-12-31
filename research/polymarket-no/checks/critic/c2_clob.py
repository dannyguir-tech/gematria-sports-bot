# second copy of the end date and tags: the order-book server's own record
exec(open('/work/mm/v2_check/critic/k0.py').read())
sys.path.insert(0,CH); from client import get,CLOB
from concurrent.futures import ThreadPoolExecutor
X=pd.read_pickle(C+'cand.pkl'); r=np.random.default_rng(5); a=X[X.yes]; b=X[~X.yes&(X.gapq.abs()>2)]; bets_=pd.concat([pd.read_pickle(C+f'w_{t}.pkl') for t in ('practice','G0','seen','T2','T1','T1b')]); 
n=X[~X.yes&~(X.gapq.abs()>2)]; w=n[n.market.isin(set(bets_.market))]; c=pd.concat([w.sample(min(200,len(w)),random_state=1),n[~n.market.isin(set(bets_.market))].sample(100,random_state=2)])
Q=pd.concat([a.assign(why='yes'),b.assign(why='off'),c.assign(why='random')]).drop_duplicates('market'); print(Q.why.value_counts().to_dict(),flush=True); f=C+'clob.pkl'; R=pickle.load(open(f,'rb')) if os.path.exists(f) else {}
def one(q):
    i,cid=q
    if i in R: return
    try: d=get(CLOB+'/markets/'+cid,tries=8); R[i]={k:d.get(k) for k in ('end_date_iso','accepting_order_timestamp','tags','minimum_tick_size','market_slug','question','closed','neg_risk','taker_base_fee')}
    except Exception as e: R[i]={'error':str(e)[:150]}
t0=time.time()
with ThreadPoolExecutor(3) as ex:
    for k,_ in enumerate(ex.map(one,list(zip(Q.market,Q.cid)))):
        if k%100==0: print(k,round(time.time()-t0),flush=True); pickle.dump(dict(R),open(f,'wb'))
pickle.dump(R,open(f,'wb')); Q.to_pickle(C+'clob_q.pkl'); print('done',len(R),'errors',sum('error' in v for v in R.values()),round(time.time()-t0))
