"(e) 15 random tapes again without any size filter; signal and fill replayed"
exec(open('/work/mm/v2_check/leaks/base.py').read())
sys.path.insert(0,'/work/mm/v2_check'); from client import get,DATA
P15=pd.read_pickle(OUT+'p15.pkl'); F=OUT+'tapes15.pkl'; R=pickle.load(open(F,'rb')) if os.path.exists(F) else {}
for x in P15.sort_values('vol').itertuples():
    if x.market in R and R[x.market][1]: continue
    rows=[];cur=None;n=0;ok=False
    while n<120:
        p=dict(condition=x.cid,limit=1000,taker_only='true')
        if cur: p['cursor']=cur
        d=get(DATA+'/trades',p); n+=1; rows+=d['data']; cur=d['pagination']['next_cursor']
        if not cur: ok=True; break
    R[x.market]=(rows,ok); pickle.dump(R,open(F,'wb')); print(time.strftime('%T'),x.market,x.set,'prints',len(rows),'pages',n,'complete',ok,'stored 100+',x.n100,flush=True)
