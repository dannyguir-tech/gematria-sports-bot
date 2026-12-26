# one table for both replays (old engine Nov 28 - Dec 13 = mm, new engine Dec 21-23 = nb): return per dollar after fees, spread between hours as the error, profit per day
import sys,glob,json; R=sys.argv[1]; import duckdb,numpy as np,pandas as pd; pd.set_option('display.width',250); fee=.05
c=duckdb.connect(); c.execute("set threads=2"); res=json.load(open(R+'/b/res.json')); c.register('w',pd.DataFrame([(int(k.rsplit('-',1)[1]),int(v[1][0])) for k,v in res.items() if k.startswith('btc')],columns=['st','w']))
def load(src):
    if src=='old': F=glob.glob(R+'/k/mm/*.parquet'); c.execute(f"create or replace table t as select f.st,bot,lat,edge,side,q,size,tfill,odds,odds5,case when side=0 then w else 1-w end win from read_parquet('{R}/k/mm/*.parquet') f join w using(st)"); nd=len(F)/24
    else: F=glob.glob(R+'/k/nb/*.parquet'); c.execute(f"create or replace table t as select st,bot,lat,edge,side,q,size,tfill,odds,odds5,win from read_parquet('{R}/k/nb/*.parquet')"); nd=len(F)/288
    return nd,len(F)
def tab(nd,where):
    q=c.execute(f"""with a as (select bot,lat,edge,st//3600 hr,count(*) n,sum(size*q/1000.) u,sum(size*(win-q/1000.)) g,sum(size*{fee}*q/1000.*(1-q/1000.)) f,sum(size*(odds5-q)/1000.) m5,sum(size) z,sum(size*win) wz from t where {where} group by all) select * from a""").fetchdf(); rows=[]
    for (b,l,e),x in q.groupby(['bot','lat','edge']):
        ng=x.g-x.f if b=='T' else x.g+.2*x.f; U=x.u.sum(); r=ng.sum()/U; se=np.sqrt(((ng-r*x.u)**2).sum())/U; d=ng.groupby(x.hr//24).sum(); du=x.u.groupby(x.hr//24).sum(); de=ng.groupby(x.hr//24).sum()-r*du; sd=np.sqrt((de**2).sum())/U; rows.append(dict(bot=b,late=l,edge=e/10,n_day=round(x.n.sum()/nd),price=round(U/x.z.sum(),3),win=round(100*x.wz.sum()/x.z.sum(),1),ret=round(100*r,1),t_h=round(r/se,1) if se else 0,t_d=round(r/sd,1) if sd else 0,after5=round(100*x.m5.sum()/U,1),usd_day=round(ng.sum()/nd),green=f'{(d>0).sum()}/{len(d)}'))
    return pd.DataFrame(rows)
if __name__=='__main__':
    for src in sys.argv[2].split(','):
        nd,nf=load(src); print('#####',{'old':'OLD engine Nov 28 - Dec 13','new':'NEW engine Dec 21-23'}[src],'files',nf,'days',round(nd,1),'rounds',c.execute('select count(distinct st) from t').fetchone()[0])
        for lab,wh in (('whole round','1=1'),('last 60 s','tfill<60000')):
            x=tab(nd,wh); x=x[x.n_day>=5]; x['cell']=x.ret.astype(str)+'% (t '+x.t_h.astype(str)+'; $'+x.usd_day.astype(str)+'/d; '+x.n_day.astype(str)+'; '+x.green+')'
            for b in 'TMN':
                y=x[x.bot==b]
                if len(y): print('==',lab,{'T':'grabs the shown price','M':'leaves orders waiting, with odds','N':'always waits at the best price, no odds'}[b]); print(y.pivot(index='edge',columns='late',values='cell').to_string())
