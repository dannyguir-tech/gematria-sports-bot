exec(open('/work/mm/v2_check/leaks/base.py').read())
import collections
AL=[]
for t in SETS:
    t0=time.time(); W=run(t); W['set']=t; M=SETS[t][0]; W['open']=~W.market.map(lambda i: bool(M[i]['close'])); W['tick']=W.market.map(lambda i:M[i]['tick']); W['vol']=W.market.map(lambda i:M[i]['vol']); print(t,s(W),'open',int(W.open.sum()),round(time.time()-t0,1),'s | markets',len(M),'tapes',len(SETS[t][2])); AL.append(W)
A=pd.concat(AL); A.to_pickle(OUT+'allbets.pkl')
print(A.groupby('set').cat.value_counts().unstack().to_string())
