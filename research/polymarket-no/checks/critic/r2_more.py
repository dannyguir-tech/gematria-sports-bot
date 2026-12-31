exec(open('/work/mm/v2_check/critic/k0.py').read())
sys.path.insert(0,CH); from client import get,GAMMA
U=pd.read_pickle(C+'U_signals.pkl'); tq,R=pickle.load(open(C+'refresh.pkl','rb')); ids=sorted(set(U[U.open].market)|set(R)); t0=time.time()
for c in ('false','true'):
    for i in range(0,len(ids),50):
        d=get(GAMMA+'/markets',[('id',int(x)) for x in ids[i:i+50]]+[('closed',c),('limit',100)])
        for m in d if isinstance(d,list) else d.get('markets',[]): R[int(m['id'])]={k:m.get(k) for k in ('closed','outcomePrices','bestBid','bestAsk','lastTradePrice','closedTime','umaResolutionStatus','umaResolutionStatuses','question','endDate','clobTokenIds','acceptingOrders')}
pickle.dump((time.time(),R),open(C+'refresh.pkl','wb')); print(time.strftime('%F %T',time.gmtime()),'asked',len(ids),'got',len(R),'closed',sum(bool(m['closed']) for m in R.values()),round(time.time()-t0),'s')
