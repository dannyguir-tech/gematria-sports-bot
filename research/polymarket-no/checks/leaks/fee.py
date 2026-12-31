exec(open('/work/mm/v2_check/leaks/base.py').read())
import collections,json
RAW=pickle.load(open(OUT+'raw_bets.pkl','rb')); A=pd.read_pickle(OUT+'allbets3.pkl')
for t in SETS:
    c=collections.Counter()
    for r in A[A.set==t].itertuples():
        x=RAW.get(r.market)
        if x is None: c['no raw']+=1; continue
        f=x.get('feeSchedule'); c[(r.cat,x.get('feeType'),bool(x.get('feesEnabled')),json.dumps(f)[:120] if f else None)]+=1
    print(t); [print('   ',k,v) for k,v in c.most_common(14)]
