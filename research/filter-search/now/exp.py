# rebuilt day -> folder in the format of the coin replay: every normal coin with 30+ trades, first hour. python exp.py <day> <out dir>
import sys,json,os; import numpy as np,pyarrow.parquet as pq
S='/work'; d,out=sys.argv[1:3]
I=json.load(open(S+'/mm/full/spotc/info.json')); sy=[x['sym'] for x in I['coins']]; j=sy.index('SOLUSDT'); cl=np.load(S+'/mm/full/spotc/c.npy',mmap_mode='r'); h0=int((np.datetime64(d,'h')-np.datetime64('2020-01-01T00','h')).astype(int)); ax=0 if cl.shape[0]>cl.shape[1] else 1; usd=float(np.nanmedian(cl[h0:h0+24,j] if ax==0 else cl[j,h0:h0+24]))
co=pq.read_table(f'{S}/T/b4/{d}.co.parquet').to_pandas(); t=pq.read_table(f'{S}/T/b4/{d}.tr.parquet',columns=['id','slot','t','amm','buy','fake','ac','x','v','sol']).to_pandas(); ok=co[(co.bad==0)&(co.mints==1)]
t=t[(t.fake==0)&(t.v>0)&t.id.isin(set(ok.id))]; 
# coins with an impossible state left are taken out; after the curve is empty nothing can be traded there; a coin that left without pool trades gets one marker row
cu=t[t.amm==0]; g=cu.groupby('id').v; mn,mx=g.min(),g.max(); drop=set(mn[mn<225e12].index); t=t[~t.id.isin(drop)]; cu=t[t.amm==0]; ls=cu[cu.buy==0].groupby('id').slot.max(); e=cu[(cu.v<=279950000000000)&(cu.slot>=cu.id.map(ls).fillna(-1))].groupby('id').slot.min(); es=t.id.map(e); t=t[~((t.amm==0)&(es.notna())&(t.slot>es.fillna(0)))]; haspool=set(t.id[t.amm==1]); mk=e[~e.index.isin(haspool)]
import pandas as pd
if len(mk): m_=pd.DataFrame({'id':mk.index,'slot':mk.values.astype('i4')+1,'t':0,'amm':1,'buy':1,'fake':0,'ac':0,'x':0,'v':206900000000000,'sol':0.0}); t=pd.concat([t,m_[t.columns]],ignore_index=True)
print('left out',len(drop),'coins with an impossible price path, markers added',len(mk),end=' | '); n=t.groupby('id').size(); keep=set(n[n>=30].index); t=t[t.id.isin(keep)]; ok=ok[ok.id.isin(keep)].sort_values(['t0','id']).reset_index(drop=True); ci=dict(zip(ok.id,range(len(ok)))); t['ci']=t.id.map(ci).astype('i4'); t=t.sort_values(['ci','slot','amm'],kind='stable'); s0=ok.s0.to_numpy(); t0=ok.t0.to_numpy()
c=t.ci.to_numpy(); amm=t.amm.to_numpy().astype(bool); buy=t.buy.to_numpy().astype(bool); tok=t.x.to_numpy()/1e6; v=t.v.to_numpy()/1e6; K=206.9e6*84.99; b=v; q=np.where(amm,K/v,30*1.073e9/v); bef=np.where(buy,v+tok,np.maximum(v-tok,1.)); sol=np.where(amm,np.abs(K/v-K/bef)/(1-.0125*0),t.sol.to_numpy().astype('f8')); sol=np.where(np.isfinite(sol),sol,0)
ts=t0[c]+(t.slot.to_numpy()-s0[c])/2.37; st=np.searchsorted(c,np.arange(len(ok)+1)); 
for i in range(len(ok)): ts[st[i]:st[i+1]]=np.maximum.accumulate(ts[st[i]:st[i+1]])
u,inv=np.unique(np.concatenate([t.ac.to_numpy(),ok.dev.to_numpy()]),return_inverse=True); m=len(t); os.makedirs(out,exist_ok=True)
for name,a,dt in (('ci',c,'i4'),('ts',ts,'f8'),('dslot',t.slot.to_numpy()-s0[c],'i4'),('idx',np.arange(m)-st[c],'i4'),('amm',amm,'u1'),('buy',buy,'u1'),('wi',inv[:m],'i4'),('sol',sol,'f8'),('tok',tok,'f8'),('q',q,'f8'),('b',b,'f8'),('fee',np.zeros(m),'f8')): np.asarray(a).astype(dt).tofile(f'{out}/{name}.bin')
json.dump({'n':m,'starts':st.tolist(),'end':float(ts.max()),'solusd':usd,'hasFee':False,'coins':[{'mint':str(a),'sym':'','t0':float(z),'mayhem':False,'dev':int(e),'payer':int(e)} for a,z,e in zip(ok.mint,t0,inv[m:])]},open(out+'/meta.json','w')); print(d,'coins',len(ok),'trades',m,'SOL $',round(usd,1),'pool',round(float(amm.mean()),3))
