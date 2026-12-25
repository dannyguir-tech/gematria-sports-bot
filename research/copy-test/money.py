# the agreed money rules on the copied trades: 3% of the bankroll per trade, at most 15 a day, 4 open at once, no new trades after -10% on the day; copy-bot fee 1% per side
import sys,pickle; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; c=duckdb.connect(); c.execute("set threads=4; set memory_limit='8GB'"); gap=' and '.join(f'not (t>={a} and t<{b})' for a,b in json.load(open(P+'/gaps.json')))
def picks(N,mn=40,ma=9,K=20,L=14):
    wd=c.sql(f"select w,d,n,ntr,k3,k3cut from '{P}/wd_A.parquet' where d between {day('2026-08-09')} and {day('2026-09-02')} union all select w,d,n,ntr,k3,k3cut from '{P}/wd_B.parquet' where d between {day('2026-09-08')} and {day('2026-10-06')}"); c.execute("create or replace table w0 as select * from wd"); D_=[r[0] for r in c.sql("select distinct d from w0 order by 1").fetchall()]; o=[]
    for i,d in enumerate(D_):
        if i<L: continue
        x=c.sql(f"select w,sum(n) n,sum(case when d={D_[i-1]} and {D_[i-1]}={d-1} then k3cut else k3 end) k from w0 where d>={D_[i-L]} and d<{d} group by w having sum(n)>={mn} and count(*)>={ma} and sum(n)/count(*)<=100 and sum(ntr)/sum(n)<.2").fetchdf(); x['s']=x.k/(x.n+K); x=x.sort_values('s',ascending=False).head(N); x['d']=d; o.append(x[['d','w','s']])
    return pd.concat(o)
def trades(p):
    c.register('p',p); z=[]
    for st in 'AB': z.append(c.sql(f"select s.*, p.d from (select w,id,t,ms1,ms3,ms10,ms30,xs3,xs10,hold,mc from '{P}/sig/{st}_*.parquet' where (flags&2)=0 and mc<50000 and {gap}) s join p on p.w=s.w and s.t>=p.d*86400 and s.t<(p.d+1)*86400 and (p.d<{day('2026-09-05')})=({st=='A'})").fetchdf())
    return pd.concat(z).sort_values(['t','w']).drop_duplicates(['d','id'])
def money(q,ret,dl,ex,bot=.01,frac=.03,mx=15,op=4,stop=-.10):
    B=1.; day0=None; O=[]; out={}; n=0; took=0; r=[]
    for t,d,v,x in zip(q.t.to_numpy(),q.d.to_numpy(),q[ret].to_numpy('f8'),q[ex].to_numpy('f8')):
        a=t+dl
        for e in sorted([z for z in O if z[0]<=a]): B+=e[1]*e[2]; O.remove(e); out[e[3]]=out.get(e[3],0)+e[1]*e[2]
        if d!=day0: day0=d; n=0; start=B; 
        if n>=mx or len(O)>=op or B/start-1<=stop: continue
        y=(1+v)*(1-bot)/(1+bot)-1; O.append((a+x,frac*B,y,d)); n+=1; took+=1; r.append(y)
    for e in sorted(O): B+=e[1]*e[2]; out[e[3]]=out.get(e[3],0)+e[1]*e[2]
    v=np.array([out.get(d,0.) for d in sorted(q.d.unique())]); cum=np.cumsum(v)+1; dd=(cum/np.maximum.accumulate(np.r_[1,cum])[1:]-1).min(); return B-1,took,np.mean(r),(v>0).mean(),v.min(),dd
for N in (10,20,30):
    q=trades(picks(N)); 
    for ret,dl,ex in (('ms3',3,'xs3'),('ms10',10,'xs10')):
        for bot in (0,.01):
            for lbl,a,b in (('all 40 days','2026-08-23','2026-10-06'),('Aug 23-Sep 2','2026-08-23','2026-09-02'),('Sep 8-21','2026-09-08','2026-09-21'),('Sep 22-Oct 6','2026-09-22','2026-10-06')):
                m=money(q[(q.d>=day(a))&(q.d<=day(b))],ret,dl,ex,bot); 
                if lbl=='all 40 days' or (N==10 and bot): print(f'{N} wallets, {dl:2d} s, bot fee {100*bot:.0f}%/side, {lbl:12s}: bankroll {100*m[0]:+6.1f}%  trades {m[1]:4d}  per trade {100*m[2]:+5.1f}%  green days {100*m[3]:.0f}%  worst day {100*m[4]:.1f}%  deepest fall {100*m[5]:.0f}%')
