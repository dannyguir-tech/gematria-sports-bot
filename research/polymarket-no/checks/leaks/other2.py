"(c) left-out categories for the whole window Jul 1 - Dec 15, 2026"
exec(open('/work/mm/v2_check/leaks/base.py').read())
sys.path.insert(0,'/work/mm/v2_check'); import client; import collections,json
from concurrent.futures import ThreadPoolExecutor
G['HERE']=OUT[:-1]; g['tapes'].__globals__['HERE']=OUT[:-1]; G['get']=client.get; g['tapes'].__globals__['get']=client.get
src=open(OUT+'other.py').read(); exec(src[src.index("OC={"):src.index("R={}")])
A0=calendar.timegm((2026,7,1,0,0,0)); B0=calendar.timegm((2026,12,15,0,0,0))+86399; f=OUT+'list_T2_all.pkl'
def lst(w):
    a_,b_,c=w; cur=None; o=[]
    while True:
        p=[('closed',c),('end_date_min',client.iso(a_)),('end_date_max',client.iso(b_)),('start_date_max',client.iso(b_-30*86400)),('volume_num_min',300),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
        d=client.get(client.GAMMA+'/markets/keyset',p); o+=d['markets']; cur=d.get('next_cursor')
        if not cur or not d['markets']: return o
if os.path.exists(f): raw=pickle.load(open(f,'rb'))
else:
    W=[];t=A0
    while t<=B0: W+=[(t,min(t+5*86400-1,B0),c) for c in ('true','false')]; t+=5*86400
    raw=[]
    with ThreadPoolExecutor(3) as ex:
        for k,o in enumerate(ex.map(lst,W)):
            raw+=[{q:m.get(q) for q in ('id','conditionId','question','endDate','startDate','acceptingOrdersTimestamp','closed','closedTime','outcomes','outcomePrices','negRisk','volumeNum','orderPriceMinTickSize','feeType','tags','version','createdAt')}|{'events':[{'id':(m.get('events') or [{}])[0].get('id')}]} for m in o]
            if k%8==0: print(time.strftime('%T'),k+1,'of',len(W),len(raw),flush=True)
    pickle.dump(raw,open(f,'wb'))
M,Z=mk(raw,G['SEAL']+1); print('markets of the other five categories',len(M),collections.Counter(m['cat'] for m in M.values()),flush=True)
Z=dict(Z); [Z.setdefault((m['ev'],int(m['end']//86400)),[0]) for m in M.values()]
OP={int(m['id']):client.ts(m.get('acceptingOrdersTimestamp') or m.get('startDate')) for m in raw}
M={i:m for i,m in M.items() if OP[i]<m['end']-30*86400 and bisect_right(Z.get((m['ev'],int(m['end']//86400)),[]),max(OP[i],m['end']-120*86400)+1)<=1}; print('could be stand-alone',len(M),collections.Counter(m['cat'] for m in M.values()),flush=True)
T=g['tapes'](M); pickle.dump((M,Z,T,NOW),open(OUT+'other_T2all.pkl','wb'))
for nm,(a_,b_) in dict(w30_120=(30,120),w30_60=(30,60),w60_120=(60,120)).items():
    W=bets(M,Z,T,.9,.985,a_,b_,now=NOW); print('  ',nm,s(W),{c:s(z) for c,z in W.groupby('cat')},flush=True)
    if nm=='w30_120': print(W[['q','cat','p','pay']].to_string())
