import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; st=sys.argv[2]; a,b=day(sys.argv[3]),day(sys.argv[4]); N=int(sys.argv[5]); X=Data(S,st,threads=3,mem='8GB'); c=X.c; Q=[]; W=[]
for d in range(a,b+1):
    x=X.look(d,14); x=x[x.tr<.2].copy(); x['sk']=x.k3/(x.n+20); y=x.sort_values('sk',ascending=False).head(N); W.append(y.assign(d=d,rank=range(1,len(y)+1)))
    s=X.signals(d,y.w,'w,id,t,ms1,ms3,ms10,ms30,m3,m10,hold,xs3,mc,amm,age,buy,buyers,n60,peak4h,pnl,cost'); s['d']=d; Q.append(s)
q=pd.concat(Q); w=pd.concat(W); u=q.sort_values('t').drop_duplicates(['d','id'])
print('trades',len(u),'mean 3 s %.3f 10 s %.3f'%(u.ms3.mean(),u.ms10.mean()),'coins',u.id.nunique(),'wallets picked',w.w.nunique(),'wallets with trades',u.w.nunique())
g=u.groupby('w').agg(n=('ms3','size'),days=('d','nunique'),sum3=('ms3','sum'),avg3=('ms3','mean'),med3=('ms3','median'),avg10=('ms10','mean'),avg30=('ms30','mean'),dumped=('ms3',lambda v:(v<=-.5).mean()),hold=('hold','median'),mc=('mc','median'),age=('age','median'),pool=('amm','mean'),buy=('buy','median'),buyers=('buyers','median'),own=('pnl','sum'),cost=('cost','sum')).sort_values('sum3',ascending=False)
h=w.groupby('w').agg(daysin=('d','nunique'),lb_n=('n','mean'),lb_avg=('sk','mean')); print(g.join(h).round(2).head(40).to_string())
k=g.sum3.sort_values(ascending=False); print('all wallets: mean',round(u.ms3.mean(),3),'without the best wallet',round(u[u.w!=k.index[0]].ms3.mean(),3),'without the best two',round(u[~u.w.isin(k.index[:2])].ms3.mean(),3))
print('by day:',[(name(d),len(v),round(v.ms3.mean(),2),round(v.ms10.mean(),2)) for d,v in u.groupby('d')])
m=c.sql(f"select id,m0,symbol,creator,payer from '{X.S}/meta/coin.parquet'").fetchdf().set_index('id'); t=u.sort_values('ms3',ascending=False).head(14); t['sym']=t.id.map(m.symbol); t['mint']=t.id.map(m.m0).str[:8]; t['wal']=t.w.astype(str).str[-5:]; print(t[['d','sym','mint','wal','ms1','ms3','ms10','ms30','hold','mc','age','buyers','buy','peak4h']].round(2).to_string(index=False))
u.to_parquet(f'{S}/copy/c7_{st}_{N}.parquet')
