import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import pickle,json
D=pickle.load(open(E+'/sealed.pkl','rb')); R=D['R']; days=list(range(20718,20733)); c=duckdb.connect(); c.execute("set threads=2"); meta=c.sql(f"select id::int id,m0 mint,symbol,hash(creator) cr,hash(payer) pa from '{S}/copy/meta/coin.parquet'").fetchdf().set_index('id')
H=json.load(open(E+'/holes.json')); a0=np.array([x[0] for x in H['0']+H['1']]); 
for k in (50,25,15): 
    z=R[k].join(meta,on='id'); z['age_s']=np.expm1(z.x_age); z['mc']=np.exp(z.x_mc); z['trades']=np.expm1(z.x_ntot).round(); z[['id','mint','symbol','t','d','kind','age_s','mc','trades','s','h53','h510','h23','h103','h303','run3','std3','dbl3','peak4h','crash']].to_parquet(f'{E}/check/picks_{k}.parquet',index=False)
    R[k]=z
z=R[50]; y=z.h53.to_numpy(); q=np.sort(y)[::-1]; print('sum',y.sum().round(1),'best 10',q[:10].round(2),'without best 10:',(100*q[10:].mean()).round(1),'% without best 20:',(100*q[20:].mean()).round(1)); print('quantiles',np.quantile(y,[.05,.1,.25,.5,.75,.9,.95]).round(2))
def tab(c,b,l): 
    g=pd.cut(z[c],b,labels=l) if b is not None else z[c]; print(z.groupby(g,observed=False).h53.agg(['size','mean','median',lambda x:(x>0).mean(),lambda x:(x<=-.5).mean(),'sum']).round(2).to_string())
tab('kind',None,None); tab('age_s',[0,15,61,301,1801,7201,1e9],['<15s','<1m','<5m','<30m','<2h','more']); tab('mc',[0,60,100,150,200,300,405,1000],['<60','<100','<150','<200','<300','<405','<1K']); z['wk']=(z.d-20718)//7; tab('wk',None,None); z['hr']=((z.t%86400)//14400).astype(int)*4; tab('hr',None,None)
print('creators',z.cr.nunique(),'payers',z.pa.nunique(),'most coins of one payer',z.pa.value_counts().head(5).tolist(),'sum by top payers',z.groupby('pa').h53.sum().sort_values(ascending=False).head(5).round(1).tolist())
near=np.array([((a0>=t-30)&(a0<=t+330)).any() for t in z.t]); print('a data hole of 15+ s within the trade:',near.sum(),'avg',round(100*y[near].mean(),1),'| no hole:',round(100*y[~near].mean(),1)); 
for e in 'run std qck h30s h1 h2 h5 h10 h30 h120 scp trl dbl let'.split(): print(e,round(100*z[e+'3'].mean(),1),round(100*z[e+'10'].mean(),1),end=' | ')
print(); print('exp by score fifth',z.groupby(pd.qcut(z.s,5,labels=False)).h53.mean().round(3).tolist())
print(z.sort_values('h53',ascending=False)[['d','mint','symbol','kind','age_s','mc','trades','s','h53','h510','h23','h103','peak4h']].head(12).round(2).to_string())
