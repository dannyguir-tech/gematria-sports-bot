import duckdb,sys,glob,json,pandas as pd,numpy as np; R=sys.argv[1]; tag=sys.argv[2] if len(sys.argv)>2 else 'B'; pd.set_option('display.width',250); c=duckdb.connect(); c.execute("set threads=1")
res=json.load(open(R+'/b/res.json')); r=pd.DataFrame([(k,float(v[1][0])) for k,v in res.items()],columns=['slug','upw']); c.register('r',r)
F=glob.glob(f'{R}/sim/{tag}_2026*.csv'); nd=len(F)/24; print(len(F),'hours =',round(nd,1),'days')
c.execute(f"create table f as select s.*,(r.upw=1)=(s.side=0) won,(right(slug,10)::bigint)//86400 dy,right(slug,10)::bigint st from read_csv('{R}/sim/{tag}_2026*.csv') s join r using(slug)")
def tab(sel,by):
    d=c.execute(f"select {by},dy,sum(fill*won::int-fill*q/1000) p,sum(fill*q/1000) u,count(*) n,sum(won::int) w from f where {sel} group by all").fetchdf(); k=[x.split(' ')[-1] for x in by.split(',')]; g=d.groupby(k); P=g.p.sum(); U=g.u.sum(); r=P/U; d=d.merge(r.rename('r').reset_index(),on=k); d['e']=d.p-d.r*d.u; se=np.sqrt(d.groupby(k).e.apply(lambda x:(x**2).sum()))/U; return pd.DataFrame({'fills_day':(g.n.sum()/nd).round(1),'win':(100*g.w.sum()/g.n.sum()).round(2),'ret':(100*r).round(2),'t':(r/se).round(1),'usd_day':(P/nd).round(1)})
for md in (0,1):
    x=tab(f"size=100 and t0=300 and mode={md}","q,lat").unstack(); print("mode",md); print(x[["fills_day","ret","t"]].to_string())
print(tab("size=100 and q between 910 and 970","lat,mode,t0").to_string()); 
