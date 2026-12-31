exec(open('/work/mm/v2_check/critic/k0.py').read())
t0=time.time(); S=loadall(); print('loaded',round(time.time()-t0),'s'); 
for t in ('practice','G0','seen','T2','T1','T1b'):
    M,Z,T,now=S['T2' if t=='seen' else t]; a,b=WIN[t]; W=bets(M,Z,T,.9,.985,a,b,now=now); W['set']=t; W['open']=[not M[i]['close'] for i in W.market]; print(f'{t:9s}',L(W),'open',int(W.open.sum()),'held',round(((W.close-W.ft)/86400).mean()),'d',flush=True); W.to_pickle(C+f'w_{t}.pkl')
# two independent downloads of June 16-30: same?
g=pickle.load(open(CH+'rebuild/g4_sets.pkl','rb')); print(type(g), len(g), [type(x) for x in g][:4])
M1,Z1,T1_,_=S['G0']; M2,Z2,T2_=g[:3]; print('June sets: markets',len(M1),len(M2),'common',len(set(M1)&set(M2)),'with trades',len(T1_),len(T2_))
W1=bets(M1,Z1,T1_,.9,.985,30,120); W2=bets(M2,Z2,T2_,.9,.985,30,120); print('leaks  ',L(W1)); print('rebuild',L(W2)); k1=set(zip(W1.market,W1.ft)); k2=set(zip(W2.market,W2.ft)); print('identical bets',len(k1&k2),'only leaks',len(k1-k2),'only rebuild',len(k2-k1))
print(round(time.time()-t0),'s')
