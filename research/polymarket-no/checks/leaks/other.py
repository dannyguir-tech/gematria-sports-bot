"(c) same rule on the categories that were left out (finance, economy, weather, elections, mentions): practice, T2 part (ends 2026-08-15..10-31, list of the rebuild check), T1b"
exec(open('/work/mm/v2_check/leaks/base.py').read())
sys.path.insert(0,'/work/mm/v2_check'); import client; import collections,json
os.makedirs(OUT+'cache/final',exist_ok=True); G['HERE']=OUT[:-1]; g['tapes'].__globals__['HERE']=OUT[:-1]; G['get']=client.get; g['tapes'].__globals__['get']=client.get
OC={'finance','economy','elections','mentions','weather'}; RATE.update(finance=.05,economy=.05,elections=.01,mentions=.05,weather=.05)
def mk(raw,B):
    M={};Z=collections.defaultdict(dict)
    old=set(G['CATS']); G['CATS']=OC
    try:
        for m in raw:
            try: r=g['row1'](m,B)
            except (KeyError,ValueError,TypeError,IndexError): continue
            if not r: continue
            Z[r[1],r[2]][r[0]]=r[3]
            if r[4]: M[r[0]]=r[4]
    finally: G['CATS']=old
    return M,{k:sorted(v.values()) for k,v in Z.items()}
R={}
X=pd.read_pickle(OUT+'cand_other.pkl'); M={int(r.id):dict(id=int(r.id),cid=r.cid,q=r.q,cat=r.cat,end=r.end,close=r.close,no=r.p1,tick=r.tick if r.tick==r.tick else .01,vol=r.vol,ev=int(r.ev)) for r in X.itertuples() if r.close==r.close and r.close<G['SEAL']}
R['practice']=(M,Zp,NOW,30,120)
A1,_=pickle.load(open('/work/mm/v2_check/rebuild/a1_markets.pkl','rb')); M2,Z2=mk(A1.values(),G['SEAL']+1); R['T2part']=(M2,Z2,NOW,30,120)
raw=pickle.load(open(V+'open_dec31.pkl','rb')); f=OUT+'closed_jan1.pkl'
if os.path.exists(f): cl=pickle.load(open(f,'rb'))
else:
    cl=[];cur=None
    while True:
        p=[('closed','true'),('end_date_min','2027-01-01T00:00:00Z'),('end_date_max','2027-01-01T23:59:59Z'),('start_date_max','2026-12-02T00:00:00Z'),('volume_num_min',300),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
        d=client.get(client.GAMMA+'/markets/keyset',p); cl+=d['markets']; cur=d.get('next_cursor')
        if not cur or not d['markets']: break
    pickle.dump(cl,open(f,'wb'))
print('closed with end Jan 1',len(cl),flush=True); d1=calendar.timegm((2027,1,1,0,0,0))
M3,Z3=mk([m for m in raw+cl if d1<=(ts(m.get('endDate')) or 0)<d1+86400],G['SEAL']+1); R['T1b']=(M3,Z3,S['T1b'][3],30,120)
for k,(M,Z,now,a,b) in R.items():
    M={i:m for i,m in M.items() if bisect_right(Z.get((m['ev'],int(m['end']//86400)),[]),m['end']-120*86400)<=1}
    Z=dict(Z); [Z.setdefault((m['ev'],int(m['end']//86400)),[0]) for m in M.values()]
    print(k,'markets',len(M),collections.Counter(m['cat'] for m in M.values()),flush=True); T=g['tapes'](M); pickle.dump((M,Z,T,now),open(OUT+f'other_{k}.pkl','wb'))
    for nm,(a_,b_) in dict(w30_120=(30,120),w30_60=(30,60),w60_120=(60,120)).items():
        W=bets(M,Z,T,.9,.985,a_,b_,now=now); print('  ',k,nm,s(W),flush=True)
        if nm=='w30_120' and len(W): print(W.groupby('cat').apply(s).to_string(),flush=True)
