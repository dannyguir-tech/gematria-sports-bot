# builds the bet tables of the rule for each set with the project's own functions; writes them with and WITHOUT results (the theme rule is written from the one without results)
exec(open('/work/mm/v_poly/r2.py').read())
import time
HERE='/work/mm/v2_check/luck/'
t0=time.time()
Mp,Zp,Tp=practice(); print('practice loaded',round(time.time()-t0),'s',len(Mp),flush=True)
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; print('sets loaded',round(time.time()-t0),'s',flush=True)
W={}
W['practice']=bets(Mp,Zp,Tp,.90,.985,30,120); print('practice',line(W['practice']),round(time.time()-t0),'s',flush=True)
M2,Z2,T2_,n2=S['T2']; W['seen']=bets(M2,Z2,T2_,.90,.985,30,60,now=n2); W['T2']=bets(M2,Z2,T2_,.90,.985,60,120,now=n2); W['R2']=bets(M2,Z2,T2_,.90,.985,30,120,now=n2)
M1,Z1,T1_,n1=S['T1']; W['T1']=bets(M1,Z1,T1_,.90,.985,30,120,now=n1); Mb,Zb,Tb,nb=S['T1b']; W['T1b']=bets(Mb,Zb,Tb,.90,.985,30,120,now=nb)
print('now',n2,n1,nb)
for k,M in (('practice',Mp),('seen',M2),('T2',M2),('R2',M2),('T1',M1),('T1b',Mb)):
    w=W[k]; w['open']=~w.market.map(lambda i: bool(M[i]['close'])); w['vol']=w.market.map(lambda i:M[i]['vol']); w['set']=k; w['tick']=w.market.map(lambda i:M[i]['tick'])
    print(k,line(w),flush=True)
A=pd.concat(W.values(),ignore_index=True); A.to_pickle(HERE+'bets_all.pkl')
B=A[['set','market','ev','cat','q','D','ft','end']].copy(); B['end']=pd.to_datetime(B.end,unit='s').dt.date; B['ft']=pd.to_datetime(B.ft,unit='s').dt.date; B.drop(columns='D').to_csv(HERE+'questions_no_results.csv',index=False)
print('done',round(time.time()-t0),'s')
