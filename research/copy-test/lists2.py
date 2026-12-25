import sys,json; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; c=duckdb.connect(); c.execute("set threads=2; set memory_limit='3GB'"); c.execute(f"attach '{S}/realday/day.duckdb' as d15 (read_only)")
R=[]
for per,dn in (('sep','bin_sep'),('oct','bin_oct'),('oct15','bin')):
    for z in json.load(open(f'{S}/realday/{dn}/calls-60.json')): R.append((per+str(z['c']),per,z['mint'],float(z['t'])))
K=pd.DataFrame(R,columns=['c','per','mint','t']).drop_duplicates('c'); c.register('K0',K); c.execute(f"create table K as select K0.*, m.id from K0 left join '{P}/meta/coin.parquet' m on m.m0=K0.mint")
c.execute(f"create table b as select K.c, K.per, s.w, s.t from '{P}/sig/B_*.parquet' s join K on K.id=s.id and s.t<=K.t and s.t>K.t-900 where K.per<>'oct15'")
c.execute("insert into b select c, per, w, t from (select K.c, K.per, K.t kt, hash(x.wallet) w, min(x.ts) t from d15.tr x join K using(mint) where K.per='oct15' and x.buy and x.sol>=.1 group by 1,2,3,4) where t<=kt and t>kt-900")
D=pd.read_pickle(S+'/realday/r2-530f.pkl'); D=D[D.s==0].drop(columns='per').set_index('c'); nb=c.sql('select c,per,count(*) nb from b group by all').fetchdf().set_index('c').join(D[['kind','runner','steady','crash','odds','race']]); nb=nb[nb.nb>=10]
def auc(x,y): r=x.rank(); n1=y.sum(); n0=len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0) if n1 and n0 else np.nan
for tag,pers in (('sepfresh',('sep',)),('octfresh',('oct','oct15')),('sepearly',('oct','oct15')),('augend',('sep','oct','oct15')),('augbegin',('sep','oct','oct15'))):
    c.execute(f"create or replace temp table l as select l, w from '{P}/lists_{tag}.parquet'"); h=c.sql("select b.c, l.l, count(*) k from b join l using(w) group by all").fetchdf().pivot(index='c',columns='l',values='k'); q=nb[nb.per.isin(pers)].join(h).fillna({k:0 for k in h.columns}); g=q[q.kind=='clear']
    for l in h.columns:
        sh=g[l]/g.nb; y=g.runner<=-.5; r=sh.rank(pct=True,method='first'); lo,hi=g[r<=.2],g[r>.2]; print(f"{tag:9s} {l:9s} blue calls {len(g):4d} median share {100*sh.median():4.0f}% | separation {1-auc(sh,y):.2f} ("+' '.join(f"{p} {1-auc(sh[g.per==p],y[g.per==p]):.2f}" for p in pers)+f") | lowest fifth (share under {100*sh[r<=.2].max():.0f}%): lost half+ {100*(lo.runner<=-.5).mean():.0f}% Runner {100*lo.runner.mean():+.0f}% | rest: {100*(hi.runner<=-.5).mean():.0f}% {100*hi.runner.mean():+.0f}%")
