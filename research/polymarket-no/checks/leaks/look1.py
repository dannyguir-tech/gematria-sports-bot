exec(open('/work/mm/v2_check/leaks/base.py').read())
import gzip,json
A=pd.read_pickle(OUT+'allbets.pkl')
o=pickle.load(open(V+'open_dec31.pkl','rb')); print('open_dec31',len(o)); print(json.dumps({k:v for k,v in o[5].items() if k not in('events','tags')})[:3500]); print('EVENT',json.dumps(o[5]['events'])[:1500])
ids={int(m['id']) for m in o}; X=A[A.open]; print('open bets',len(X),'covered',X.market.isin(ids).sum())
MK,EV=pickle.load(open(V+'side_markets.pkl','rb')); print('side',len(MK),list(next(iter(MK.values())).keys()))
have=set()
for f in ('meta_census','meta_old','meta_new','meta_long'):
    n=0
    for l in gzip.open(P+f'data/{f}.jsonl.gz','rt'):
        i=int(json.loads(l)['id']); have.add(i)
print('local metas',len(have)); 
for k,z in A.groupby('set'): print(k,'covered by local metas',z.market.isin(have).sum(),'side',z.market.isin(MK).sum(),'of',len(z))
