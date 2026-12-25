# shared helpers: look-back table per day, signals of a day
import duckdb,datetime as D,numpy as np,pandas as pd,json,time
class Data:
    def __init__(s,S,st,threads=2,mem='5GB'):
        s.S=S+'/copy'; s.st=st; s.c=duckdb.connect(); s.c.execute(f"set threads={threads}; set memory_limit='{mem}'"); s.wd=f"'{s.S}/wd_{st}.parquet'"; s.gap=' and '.join(f'not (t>={a} and t<{b})' for a,b in json.load(open(s.S+'/gaps.json'))); s.first=s.c.sql(f"select min(d) from {s.wd}").fetchall()[0][0]
    MIN={1:(5,1),7:(20,5),14:(40,9)}
    def look(s,d,L,n=None,a=None,mx=100):
        n0,a0=s.MIN.get(L,(1,1)); n=n0 if n is None else n; a=a0 if a is None else a; q=lambda x,y=None: f"case when d={d-1} then {x}cut else {x} end"
        return s.c.sql(f"""select w, sum(n)::int n, count(*)::int as ndays, sum({q('own')}) as own, sum({q('win')})/sum(n) as wr, count(*) filter (where {q('own')}>0)::int as ogreen, sum(cost) as cost,
          sum({q('c3')}) as cop, count(*) filter (where {q('c3')}>0)::int as cgreen, sum({q('k3')}) as k3, sum({q('kk3')}) as kk3, sum({q('m3')}) as m3, sum({q('c10')}) as c10, sum({q('dump')})/sum(n) as dumps, sum(fast)/sum(n) as fast, sum(nosell)/sum(n) as nosell, max(n) as mx, sum(ntr)/sum(n) as tr,
          sum(lage)/sum(n) as lage, sum(lmc)/sum(n) as lmc, sum(buys)/sum(n) as buys, sum(trs)/sum(n) as trs
          from {s.wd} where d between {d-L} and {d-1} group by w having sum(n)>={n} and count(*)>={a} and sum(n)/count(*)<={mx}""").fetchdf()
    def signals(s,d,ws,cols='w,id,t,ms1,ms3,ms10,ms30,m3,m10,hold,xs3,mc,amm,age,peak4h'):
        s.c.register('u',pd.DataFrame({'w':np.asarray(ws,'u8')})); return s.c.sql(f"select {cols} from '{s.S}/sig/{s.st}_*.parquet' semi join u using(w) where t>={d*86400} and t<{(d+1)*86400} and (flags&2)=0 and {s.gap} order by t").fetchdf()
day=lambda x:(D.date.fromisoformat(x)-D.date(1970,1,1)).days; name=lambda d:(D.date(1970,1,1)+D.timedelta(int(d))).strftime('%b %d')
