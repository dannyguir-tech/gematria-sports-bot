exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,gzip,json,datetime as dt,collections
src=open(V+'clean.py').read(); a=src.index('MO={'); b=src.index('opn={}'); exec(src[a:b])
A=pd.read_pickle(OUT+'allbets.pkl')
RAW={}
if os.path.exists(OUT+'raw_bets.pkl'): RAW=pickle.load(open(OUT+'raw_bets.pkl','rb'))
else:
    need=set(A.market)
    for f in ('meta_census','meta_old','meta_new','meta_long'):
        for l in gzip.open(P+f'data/{f}.jsonl.gz','rt'):
            r=json.loads(l); i=int(r['id'])
            if i in need and i not in RAW: r['src']=f; RAW[i]=r
    MK,EV=pickle.load(open(V+'side_markets.pkl','rb'))
    for i,m in MK.items():
        if i in need: m=dict(m); m['ev']=(m.get('events') or [{}])[0]; m['src']='side'; RAW[i]=m
    for m in pickle.load(open(V+'open_dec31.pkl','rb')):
        i=int(m['id'])
        if i in need and i not in RAW: m=dict(m); m['ev']=(m.get('events') or [{}])[0]; m['src']='open'; RAW[i]=m
    pickle.dump(RAW,open(OUT+'raw_bets.pkl','wb'))
print('raw for',len(RAW),'of',A.market.nunique()); 
A['raw']=A.market.map(RAW); A['opn']=[ts((r or {}).get('acceptingOrdersTimestamp') or (r or {}).get('startDate')) if isinstance(r,dict) else np.nan for r in A.raw]
A['qd']=[qdate(q,o if o==o else D) for q,o,D in zip(A.q,A.opn,A.D)]; A['gap']=(A.end-A.qd.astype(float))/86400
for t in SETS:
    W=A[A.set==t]; print('==',t,s(W)); print('   end = date in the text (within 2 days)',s(W[W.gap.abs()<=2])); print('   end 3+ days after the text date      ',s(W[W.gap>2])); print('   end 3+ days before the text date     ',s(W[W.gap<-2])); print('   no date in the text                  ',s(W[W.gap.isna()]))
A.drop(columns='raw').to_pickle(OUT+'allbets2.pkl')
