# 1 hidden teams among the solo winners (same coins at any time) 2 fees of a trading app 3 money, not per-coin 4 habits without looking at profit
import pandas as pd,numpy as np,sys,glob,duckdb
S=sys.argv[1]; O=S+'/people'; X=pd.read_pickle(O+'/X.pkl'); m=pd.read_pickle(O+'/m.pkl').set_index('w'); Z=X[X.solo].copy(); Z['mdd']=m.mdd.reindex(Z.index); Z['ntr_b']=m.ntr_b.reindex(Z.index); Z['ntr']=m.ntr.reindex(Z.index)
W=Z[Z.t>=2]; c=duckdb.connect(); c.execute(f"set threads=4; set memory_limit='10GB'; set temp_directory='{O}/tmp'"); c.register('W',pd.DataFrame({'w':W.index.values.astype('u8')}))
c.execute(f"create table own as select s.w,s.id,s.t from '{S}/copy/sig/A_*.parquet' s join W using(w)"); c.execute(f"create table oth as select s.w f,s.id,s.t tf from '{S}/copy/sig/A_*.parquet' s where id in (select id from own)")
c.execute(f"create table nf as select w f,sum(n) nf from '{S}/copy/wd_A.parquet' group by 1")
d=c.sql("select o.w,x.f,count(*) k,count(*) filter (where abs(tf-t)<30) k30, any_value(nf.nf) nf from own o join oth x on o.id=x.id and o.w<>x.f join nf on nf.f=x.f group by 1,2 having count(*)>=8").df(); d['n']=d.w.map(W.n); d['s']=d.k/d.n; d['back']=d.k/d.nf
for s0,b0 in ((.15,.05),(.15,.1),(.3,.1),(.3,.3)): print(f'solo winners sharing >={100*s0:.0f}% of their coins (any time) with a wallet for which that is >={100*b0:.0f}% of its own coins:',d[(d.s>=s0)&(d.back>=b0)].w.nunique(),'of',len(W))
bad=set(d[(d.s>=.15)&(d.back>=.05)].w); Z['clean']=~Z.index.isin(bad)
meta=c.sql(f"select o.w,m.creator dev,count(*) k from own o join '{S}/copy/meta/coin.parquet' m on o.id=m.id group by all").df(); td=meta.groupby('w').k.max()/meta.groupby('w').k.sum(); print('coins of one single creator: median',round(td.median(),3),'max',round(td.max(),2),'wallets above 20%',int((td>.2).sum())); bad2=set(td[td>.2].index)
EB=pd.concat([pd.read_parquet(f,columns=['w','own' if False else 'pnl','cost','hold']) for f in sorted(glob.glob(O+'/s_ent_B_*.parquet'))])
EB['ntr']=EB.w.map(Z.ntr_b)
def boot(x,k=1000):
    r=np.random.default_rng(0); return [x[r.integers(0,len(x),len(x))].mean() for _ in range(k)]
def show(t,g):
    e=EB[EB.w.isin(g.index)].copy(); 
    for nm,fe,tx in (('as traded (pump fees only)',0,0),('+ 1% app fee each way, 0.001 SOL per order',.02,.001)):
        p=e.pnl-fe*e.cost-tx*e.ntr; own=np.clip(p/np.maximum(e.cost,.05),-1,3); w=pd.DataFrame({'w':e.w,'own':own,'p':p,'c':e.cost}).groupby('w').agg(own=('own','mean'),p=('p','sum'),c=('c','sum')); b=boot(w.own.values)
        print(f'{t:<46} {nm:<44} wallets {len(w):5d} | per coin {100*w.own.mean():+5.1f}% ({100*np.quantile(b,.025):+.1f} to {100*np.quantile(b,.975):+.1f}) | median {100*w.own.median():+5.1f}% | in profit {100*(w.p>0).mean():3.0f}% | profit per wallet median {w.p.median():+6.1f} mean {w.p.mean():+7.1f} SOL | money: {100*w.p.sum()/w.c.sum():+5.1f}% of {w.c.sum():.0f} SOL')
print('--- B'); show('solo winners t>=2',W); show('… clean (no hidden team, no pet creator)',W[W.index.isin(Z[Z.clean].index)&~W.index.isin(bad2)]); show('solo, everyone',Z)
print('--- habits in A only, profit not looked at'); 
g1=Z.half<=.05; g2=Z.hold<=120; g3=Z.mc<=200; g4=Z.mdd<=.7
for t,g in (('never lets a coin halve (<=5%)',g1),('+ out within 2 min',g1&g2),('+ buys below 200 SOL cap',g1&g2&g3),('+ buys 30%+ under the high',g1&g2&g3&g4),('same four, but LOST money in A',g1&g2&g3&g4&(Z.rc<0)),('opposite: halves 20%+, holds 2+ min, 200+ cap',(Z.half>.2)&(Z.hold>120)&(Z.mc>200)),('halves 20%+, but made money in A',(Z.half>.2)&(Z.rc>0))): show(t,Z[g])
print('active solo hand traders in A with 50+ coins incl. those who stopped: see X; t>=2 share',round(len(W)/len(Z),4)); Z.to_pickle(O+'/Z.pkl')
