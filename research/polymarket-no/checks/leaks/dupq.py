exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,collections
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120)
nz=lambda q: re.sub(r'[^a-z0-9]+',' ',q.lower()).strip()
allW=[]
for t in SETS:
    M=SETS[t][0]; W=run(t); W['nq']=W.q.map(nz); W['set']=t; allW.append(W); c=collections.Counter((nz(m['q']),int(m['end']//86400)) for m in M.values()); d=W[W.duplicated('nq',keep=False)]; print(t,'questions listed twice in the lists (same text, same end day)',sum(v>1 for v in c.values()),'| bets on the same text in two events',len(d),s(W.drop_duplicates('nq')))
    if len(d): print(d.sort_values('nq')[['q','D','p','pay','ev']].head(10).to_string())
A=pd.concat(allW); x=A[A.set.isin(['seen30-60','T2','T1','T1b','G0'])]; print('same text in two different sets',x.drop_duplicates(['set','nq']).duplicated('nq').sum())
RAW=pickle.load(open(OUT+'raw_bets.pkl','rb')); 
for t in ('seen30-60','T2','T1','T1b'):
    W=[RAW.get(i) for i in run(t).market]; W=[r for r in W if r]; e=[(r.get('events') or [{}])[0] for r in W]; print(t,'market negRisk',sum(bool(r.get('negRisk')) for r in W),'event negRisk',sum(bool(x.get('negRisk')) for x in e),'enableNegRisk',sum(bool(x.get('enableNegRisk')) for x in e),'archived',sum(bool(r.get('archived')) for r in W),'versions',collections.Counter(r.get('version') for r in W),'hasReviewedDates',collections.Counter(r.get('hasReviewedDates') for r in W))
