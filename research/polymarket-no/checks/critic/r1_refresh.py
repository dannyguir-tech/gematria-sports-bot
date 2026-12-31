# newest public state of every question that was still open in the claim
exec(open('/work/mm/v2_check/critic/k0.py').read())
sys.path.insert(0,CH); from client import get,GAMMA,iso,ts as ts_
W=pd.concat([pd.read_pickle(C+f'w_{t}.pkl') for t in ('seen','T2','T1','T1b')]); ids=sorted(set(W[W.open].market)); R={}; t0=time.time()
for c in ('false','true'):
    for i in range(0,len(ids),50):
        d=get(GAMMA+'/markets',[('id',x) for x in ids[i:i+50]]+[('closed',c),('limit',100)])
        for m in d if isinstance(d,list) else d.get('markets',[]): R[int(m['id'])]={k:m.get(k) for k in ('closed','outcomePrices','bestBid','bestAsk','lastTradePrice','closedTime','umaResolutionStatus','umaResolutionStatuses','question','endDate','clobTokenIds')}
tag=time.strftime('%H%M',time.gmtime()); pickle.dump((time.time(),R),open(C+f'refresh_{tag}.pkl','wb')); pickle.dump((time.time(),R),open(C+'refresh.pkl','wb')); print(time.strftime('%F %T',time.gmtime()),'asked',len(ids),'got',len(R),'closed now',sum(bool(m['closed']) for m in R.values()),'took',round(time.time()-t0),'s')
for i,m in R.items():
    if m['closed']: print('  closed since:',m['question'],m['outcomePrices'],m['closedTime'])
