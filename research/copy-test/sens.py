# how much does the result depend on my own choices? same idea, other settings. look-back = the last L days WITH data, across the outage (Sep 3-7) -> test days Aug 17 - Sep 2 and Sep 8 - Oct 6
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; import pickle; P=S+'/copy'; k,n=int(sys.argv[2]),int(sys.argv[3]); c=duckdb.connect(); c.execute("set threads=1; set memory_limit='3500MB'"); gap=' and '.join(f'not (t>={a} and t<{b})' for a,b in json.load(open(P+'/gaps.json')))
cols='w,d,n,ntr,k3,k3cut,kk3,kk3cut,own,owncut,dump,dumpcut,fast,c10,c10cut'; c.execute(f"create table wd as select {cols} from '{P}/wd_A.parquet' where d between {day('2026-08-09')} and {day('2026-09-02')} union all select {cols} from '{P}/wd_B.parquet' where d between {day('2026-09-08')} and {day('2026-10-06')}")
D_=[r[0] for r in c.sql("select distinct d from wd order by 1").fetchall()]; res=[]
SET=[(L,mn,ma,K) for L in (7,10,14,21) for mn,ma in ((20,5),(40,9),(60,9)) for K in (10,20,40) if not (L==7 and ma>7)]
for d in D_[k::n]:
    i=D_.index(d); L0=[x for x in (7,10,14,21) if i-x>=0]
    if not L0: continue
    pk={}
    for L in L0:
        a=D_[i-L]; prev=D_[i-1]; cut=lambda q:f"case when d={prev} and {prev}={d-1} then {q}cut else {q} end"
        x=c.sql(f"select w,sum(n) n,count(*) nd,sum(ntr)/sum(n) tr,sum({cut('k3')}) k3,sum({cut('kk3')}) kk3,sum({cut('dump')})/sum(n) dumps,sum(fast)/sum(n) fast from wd where d>={a} and d<{d} group by w having sum(n)>=20 and count(*)>=5 and sum(n)/count(*)<=100").fetchdf(); x=x[x.tr<.2]
        for (L_,mn,ma,K) in SET:
            if L_!=L: continue
            y=x[(x.n>=mn)&(x.nd>=ma)]; pk[(L,mn,ma,K)]=y.w.to_numpy()[np.argsort(-(y.k3/(y.n+K)).to_numpy())[:100]]
        y=x[(x.n>=40)&(x.nd>=9)]; m=y.k3/y.n; sd=(y.kk3/y.n-m*m).clip(lower=.01)**.5; pk[(L,40,9,'t')]=y.w.to_numpy()[np.argsort(-(m/(sd/y.n**.5)).to_numpy())[:100]]   # most certain instead of highest
    U=np.unique(np.concatenate(list(pk.values()))); c.register('u',pd.DataFrame({'w':U})); st='A' if d<day('2026-09-05') else 'B'
    s=c.sql(f"select w,id,t,ms1,ms3,ms10,ms30,m3,mc,amm,hold from '{P}/sig/{st}_*.parquet' semi join u using(w) where t>={d*86400} and t<{(d+1)*86400} and (flags&2)=0 and mc<50000 and {gap} order by t,w").fetchdf()
    for key,o in pk.items():
        for N in (5,10,20,30,50,100):
            q=s[s.w.isin(o[:N])].drop_duplicates('id'); res.append((d,key,N,q[['ms1','ms3','ms10','ms30','m3']].to_numpy('f4'),q.w.to_numpy()))
pickle.dump(res,open(f'{P}/sens_{k}.pkl','wb')); print('ok',len(res))
