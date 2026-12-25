# the fixed systems of SPEC.md. usage: sel.py <scratch> <stretch> <first test day> <last test day>   (days as yyyy-mm-dd)
import duckdb,sys,time,datetime as D,numpy as np,pandas as pd,json,os
S=sys.argv[1]+'/copy'; st=sys.argv[2]; day=lambda x:(D.date.fromisoformat(x)-D.date(1970,1,1)).days; d0,d1=day(sys.argv[3]),day(sys.argv[4]); only=set(sys.argv[5].split(',')) if len(sys.argv)>5 else None
c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='3500MB'; set temp_directory='{S}/tmpselb{sys.argv[5]}'"); wd=f"'{S}/wd_{st}.parquet'"; first=c.sql(f"select min(d) from {wd}").fetchall()[0][0]
MIN={1:(5,1),7:(20,5),14:(40,9)}
def look(d,L):
    n,a=MIN[L]
    return c.sql(f"""select w, sum(n)::int n, count(*)::int as ndays, sum(case when d={d-1} then owncut else own end) as own, sum(case when d={d-1} then wincut else win end)/sum(n) as wr, count(*) filter (where (case when d={d-1} then owncut else own end)>0)::int as ogreen,
      sum(case when d={d-1} then c3cut else c3 end) as cop, count(*) filter (where (case when d={d-1} then c3cut else c3 end)>0)::int as cgreen, sum(case when d={d-1} then dumpcut else dump end)/sum(n) as dumps, sum(fast)/sum(n) as fast, max(n) as mx, sum(ntr)/sum(n) as tr
      from {wd} where d between {d-L} and {d-1} group by w having sum(n)>={n} and count(*)>={a} and sum(n)/count(*)<=100""").fetchdf()
RULES={'D1 yesterday own profit':(1,lambda x:x[x.own>0].sort_values('own',ascending=False)),
 'D2 yesterday own profit, win rate 60%+':(1,lambda x:x[(x.own>0)&(x.wr>=.6)].sort_values('own',ascending=False)),
 'D3 yesterday copier result':(1,lambda x:x[x.cop>0].sort_values('cop',ascending=False)),
 'C1 7d own profit, 6+ of 7 green':(7,lambda x:x[(x.own>0)&(x.ogreen>=6)].sort_values('own',ascending=False)),
 'C2 7d copier result, 5+ of 7 green':(7,lambda x:x[(x.cop>0)&(x.cgreen>=5)].sort_values('cop',ascending=False)),
 'C3 14d own profit, 11+ of 14 green':(14,lambda x:x[(x.own>0)&(x.ogreen>=11)].sort_values('own',ascending=False)),
 'C4 14d copier result, 9+ of 14 green':(14,lambda x:x[(x.cop>0)&(x.cgreen>=9)].sort_values('cop',ascending=False))}
nod=lambda x:x[(x.dumps<=.10)&(x.fast<.5)]
R=[]; rs=np.random.default_rng(1); T={}; GAP=' and '.join(f'not (t>={a} and t<{b})' for a,b in json.load(open(S+'/gaps.json'))); COL='w,id,t,ms1,ms3,ms10,ms30,m3,m10,hold,xs3,mc,amm,age,peak4h'
for d in range(d0,d1+1):
    picks={}
    for L in (int(sys.argv[5]),):
        if d-L<first: continue
        x=look(d,L); x=x[x.tr<.2]
        for name,(l,f) in RULES.items():
            if l!=L: continue
            for v,y in (('',x),(' / no dumpers',nod(x))):
                o=f(y).w.to_numpy()
                for N in (10,30,100): picks[(name+v,N)]=o[:N]
        a=x.w.to_numpy(); b=nod(x).w.to_numpy(); picks[(f'any wallet active {L}d',0)]=a
        for k in range(5): picks[(f'random active {L}d #{k}',100)]=rs.choice(a,min(100,len(a)),False)
        if len(b): picks[(f'any no-dumper active {L}d',0)]=b
    U=np.unique(np.concatenate(list(picks.values()))); u=pd.DataFrame({'w':U}); c.register('u',u)
    s=c.sql(f"select {COL} from '{S}/sig/{st}_*.parquet' semi join u using(w) where t>={d*86400} and t<{(d+1)*86400} and (flags&2)=0 and {GAP} order by t").fetchdf()
    for key,ws in picks.items():
        q=s[s.w.isin(ws)].drop_duplicates('id'); T.setdefault(key,[]).append((d,len(ws),q[['ms1','ms3','ms10','ms30','m3','m10','hold','peak4h','mc']].to_numpy('f4')))
def rep(key,rows):
    A=[x for _,_,x in rows if len(x)]; 
    if not A: return
    x=np.concatenate(A); n=len(x); dm=np.array([a[:,1].mean() for a in A]); sm=np.array([a[:,1].sum() for a in A]); cn=np.array([len(a) for a in A]); b=rs.integers(0,len(A),(2000,len(A))); ci=np.quantile(sm[b].sum(1)/cn[b].sum(1),[.025,.975]); k=max(1,round(n*.01)); r=np.sort(x[:,1])
    R.append(dict(system=key[0],N=key[1],days=len(rows),wallets=np.mean([w for _,w,_ in rows]),trades=n,s3=x[:,1].mean(),lo=ci[0],hi=ci[1],s1=x[:,0].mean(),s10=x[:,2].mean(),s30=x[:,3].mean(),M3=x[:,4].mean(),median=np.median(x[:,1]),win=(x[:,1]>0).mean(),dumped=(x[:,1]<=-.5).mean(),no_top1=r[:n-k].mean(),s3x=x[x[:,8]<50000,1].mean(),green=(sm>0).sum()/len(rows),worst=dm.min()))
for k,v in T.items(): rep(k,v)
r=pd.DataFrame(R); 
z=r[r.system.str.startswith('random')].copy(); z['system']=z.system.str.replace(r' #\d','',regex=True); r=pd.concat([r[~r.system.str.startswith('random')],z.groupby('system',as_index=False).mean(numeric_only=True)]).sort_values(['system','N'])
r.to_csv(f'{S}/selb_{st}_{sys.argv[5]}.csv',index=False); pd.set_option('display.width',250); f=lambda v:f'{100*v:+.1f}%'
for q in ('s3','lo','hi','s1','s10','s30','M3','median','no_top1','worst','s3x'): r[q]=r[q].map(f)
for q in ('win','dumped','green'): r[q]=r[q].map(lambda v:f'{100*v:.0f}%')
r.wallets=r.wallets.round(0).astype(int); r.trades=r.trades.round(0).astype(int); r.N=r.N.round(0).astype(int); print(r.to_string(index=False))
