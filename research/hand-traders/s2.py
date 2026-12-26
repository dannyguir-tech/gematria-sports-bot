# solo hand traders: classify by partners seen in A only, results in B
import pandas as pd,numpy as np,sys,glob,duckdb
S=sys.argv[1]; O=S+'/people'; pd.set_option('display.width',260); c=duckdb.connect(); c.execute("set threads=4; set memory_limit='9GB'")
def ent(st):
    e=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{O}/s_ent_{st}_*.parquet'))]); e['own']=np.clip(e.pnl/np.maximum(e.cost,.05),-1,3); return e
def per(e): return e.groupby('w').agg(n=('own','size'),rc=('own','mean'),sd=('own','std'),med=('own','median'),win=('own',lambda x:(x>0).mean()),half=('own',lambda x:(x<=-.5).mean()),pnl=('pnl','sum'),cost=('cost','sum'),mcost=('cost','median'),jump=('jump','mean'),imp=('imp','mean'),a3=('a3','mean'),a30=('a30','mean'),a60=('a60','mean'),a300=('a300','mean'),b10=('b10','mean'),hold=('hold','median'),mc=('mc','median'),age=('age','median'),pool=('amm','mean'),c3=('m3',lambda x:x.clip(-1,3).mean()))
EA,EB=ent('A'),ent('B')
for e in (EA,EB):
    for x in ('jump','imp','a3','a30','a60','a300','b10'): e[x]=e[x].replace([np.inf,-np.inf],np.nan).clip(-1,3)
A,B=per(EA),per(EB)
par=c.sql(f"with p as (select w,f,sum(k)::int k,sum(af)::int af from '{O}/s_par_A_*.parquet' group by all), n as (select w f,sum(n)::int nf from '{S}/copy/wd_A.parquet' group by 1) select p.*,coalesce(n.nf,0) nf from p left join n using(f)").df()
par['n']=par.w.map(A.n); par['s']=par.k/par.n; par['back']=par.k/np.maximum(par.nf,par.k)
# a partner = buys the same coin within 3 s in >=15% of the wallet's coins AND that is no accident: at least 5% of the partner's own coins
P=par[(par.s>=.15)&(par.back>=.05)&(par.k>=8)]; bots=par[(par.s>=.15)&(par.back<.05)&(par.k>=8)]
A['partners']=P.groupby('w').size().reindex(A.index,fill_value=0); A['topshare']=par[par.back>=.05].groupby('w').s.max().reindex(A.index,fill_value=0); A['botshare']=par[par.back<.05].groupby('w').s.max().reindex(A.index,fill_value=0)
A['t']=A.rc/(A.sd/np.sqrt(A.n)); m=pd.read_pickle(O+'/m.pkl').set_index('w'); 
hr=EA.assign(h=((EA.t//3600)%24).astype(int)).groupby(['w','h']).size().unstack(fill_value=0).reindex(columns=range(24),fill_value=0).values; w2=np.concatenate([np.zeros((len(hr),1)),hr,hr],1).cumsum(1); A['rest6']=np.min([w2[:,i+6]-w2[:,i] for i in range(24)],0)/hr.sum(1)
A['perday']=A.n/m.ndays.reindex(A.index)
X=A.join(B,rsuffix='_b',how='inner'); X=X[X.n_b>=15]; X['solo']=(X.partners==0); X.to_pickle(O+'/X.pkl')
def show(t,g):
    if len(g)<5: print(f'{t:<44} wallets {len(g)}'); return
    rng=np.random.default_rng(0); bs=[g.rc_b.values[rng.integers(0,len(g),len(g))].mean() for _ in range(500)]
    print(f'{t:<44} wallets {len(g):5d} | A {100*g.rc.mean():+6.1f}% | B: per coin {100*g.rc_b.mean():+6.1f}% ({100*np.quantile(bs,.025):+.1f} to {100*np.quantile(bs,.975):+.1f}), median wallet {100*g.rc_b.median():+6.1f}%, in profit {100*(g.pnl_b>0).mean():3.0f}%, median profit {g.pnl_b.median():+6.1f} SOL | jump {100*g.jump_b.mean():+5.1f}% | copier 3 s {100*g.c3_b.mean():+6.1f}%')
print('hand traders with 50+ coins in A and 15+ in B:',len(X),'solo',int(X.solo.sum()),'with partners',int((~X.solo).sum()))
for nm,g in (('ALL',X),('SOLO (no partner wallet in A)',X[X.solo]),('WITH PARTNERS',X[~X.solo])):
    print('==',nm); show('everyone',g); show('A: t<=-2',g[g.t<=-2]); show('A: -2<t<0',g[(g.t>-2)&(g.t<0)]); show('A: 0<t<1',g[(g.t>=0)&(g.t<1)]); show('A: 1<t<2',g[(g.t>=1)&(g.t<2)]); show('A: 2<t<3',g[(g.t>=2)&(g.t<3)]); show('A: t>=3',g[g.t>=3])
z=X[(X.t>=2)&X.solo]; print('solo winners (t>=2) by the jump right after their buy in A'); 
for a,b in ((-1,.005),(.005,.02),(.02,.05),(.05,3)): show(f'   jump {100*a:.1f} to {100*b:.1f}%',z[(z.jump>=a)&(z.jump<b)])
