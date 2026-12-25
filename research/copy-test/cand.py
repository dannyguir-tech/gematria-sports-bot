# one table per test day: every signal of an active wallet + what was known at that moment (look-back until 00:00, coin state at the buy) + the copier's result (label)
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *
st,a,b,k,n=sys.argv[2],day(sys.argv[3]),day(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]); X=Data(S,st,threads=1,mem='3500MB'); c=X.c
def tab(d,L,mn):
    x=X.look(d,L,n=mn,a=1 if L==1 else None); x=x[x.tr<.2].copy(); m=x.n
    y=pd.DataFrame({'w':x.w,f'n{L}':m,f'days{L}':x.ndays,f'own{L}':x.own,f'roi{L}':x.own/x.cost.clip(lower=.1),f'wr{L}':x.wr,f'og{L}':x.ogreen,f'cop{L}':x.cop/m,f'cg{L}':x.cgreen,f'k{L}':x.k3/m,f'sk{L}':x.k3/(m+20),f'sd{L}':((x.kk3/m-(x.k3/m)**2).clip(lower=0))**.5,f'c10_{L}':x.c10/m,f'dump{L}':x.dumps,f'fast{L}':x.fast,f'nos{L}':x.nosell})
    if L==7: y['age_u'],y['mc_u'],y['buy_u'],y['trs_u']=x.lage/m,x.lmc/m,x.buys/m,x.trs/m
    return y
for d in range(a,b+1)[k::n] if False else list(range(a,b+1))[k::n]:
    f=f'{S}/copy/cand/{st}_{d}.parquet'
    x=tab(d,7,20).merge(tab(d,1,3),on='w',how='left')
    if d-14>=X.first: z=tab(d,14,40); x=x.merge(z[['w','n14','own14','roi14','og14','k14','sk14','cg14','dump14']],on='w',how='left')
    else:
        for q in ('n14','own14','roi14','og14','k14','sk14','cg14','dump14'): x[q]=np.nan
    c.register('u',x)
    c.execute(f"""copy (select {d} as d, s.id, s.t, s.age, s.mc, s.buy, s.buyers, s.n60, s.vol60, s.chg60, s.chg300, s.dd, s.amm, extract(hour from to_timestamp(s.t))::int as hr, s.buy/u.buy_u as rel, u.*,
      (row_number() over w1 -1)::int nprev, coalesce(sum((u.sk7>0)::int) over (w1 rows between unbounded preceding and 1 preceding),0)::int ngood, coalesce(sum(u.sk7) over (w1 rows between unbounded preceding and 1 preceding),0) sgood,
      count(*) over (partition by s.id order by s.t range between 60 preceding and current row)::int -1 as n60c,
      s.ms1, s.ms3, s.ms10, s.ms30, s.m3, s.hold, s.xs3, s.peak4h
      from (select * from '{X.S}/sig/{st}_*.parquet' where t>={d*86400} and t<{(d+1)*86400} and (flags&2)=0 and {X.gap}) s join u using(w) window w1 as (partition by s.id order by s.t, s.w)) to '{f}' (compression zstd)""")
    print(name(d),c.sql(f"select count(*), count(distinct id), count(distinct w), round(avg(ms3),3) from '{f}'").fetchall() if st=='A' else 'done',flush=True)
