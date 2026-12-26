# what a bid at price t (0.1 cent units) earns if D shares are ahead of it in the line: it is filled only when at least D+N shares trade at that price before the end
import duckdb,sys,glob,os,numpy as np; R=sys.argv[1]; c=duckdb.connect(); c.execute("set threads=3; set memory_limit='4GB'"); done=sorted(os.path.basename(p) for p in glob.glob(R+'/c/map/*.parquet')); L="read_parquet(["+','.join(f"'{R}/c/low/{d}'" for d in done)+"])"; print(len(done),'days',done[0],done[-1])
c.execute(f"create table z as select coin,tf,st,up,round(q*1000)::int t,sum(sh) v,sum(case when left_>60 then sh else 0 end) v60,sum(case when left_>-4 then sh else 0 end) v4,max(w) w from {L} where mk=1 and ex and abs(q*1000-round(q*1000))<0.02 and q<0.0505 and left_>0 group by all")
c.execute(f"copy z to '{R}/c/tok.parquet' (format parquet)")
q=lambda s:print(c.execute(s).fetchdf().to_string(),flush=True)
print('1 cent, all short rounds: result by shares ahead in line (order of 100 shares = $1)')
for t in (10,20,30):
    r=[]
    for D in (0,100,300,1000,3000,10000,30000,100000):
        n,w,days=c.execute(f"select count(*),sum(w),{len(done)} from z where t={t} and v>={D+100}").fetchone()
        if not n or n<200: continue
        p=w/n; r.append((D,n,round(n/days),round(100*p,2),round(p/(t/1000)-1,3),round((p-1.96*(p*(1-p)/n)**.5)/(t/1000)-1,3)))
    print(t/10,'cent'); print('   ahead, fills, fills a day, win %, return per bet, low end'); [print('  ',x) for x in r]
print('by month, 1 cent'); q("select strftime(to_timestamp(st),'%Y-%m') mo,count(*) n,100*avg(w) win_all,100*avg(w) filter(where v>=1000) win_1000,count(*) filter(where v>=1000) n1000,100*avg(w) filter(where v>=5000) win_5000,count(*) filter(where v>=5000) n5000,sum(v)*.01 usd,sum(v*w)/sum(v*.01)-1 ret_shares from z where t=10 group by 1 order by 1")
print('by coin, 1 cent'); q("select tf,coin,count(*) n,100*avg(w) win_all,100*avg(w) filter(where v>=1000) win_1000,count(*) filter(where v>=1000) n1000,100*avg(w) filter(where v>=5000) win_5000,count(*) filter(where v>=5000) n5000,median(v) medv,sum(v)*.01 usd,sum(v*w)/sum(v*.01)-1 ret_shares from z where t=10 group by 1,2 order by 1,2")
