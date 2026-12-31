exec(open('/work/mm/v2_check/critic/k2.py').read())
t0=time.time(); S=loadall()
for t in ('practice','G0','seen','T2','T1','T1b'):
    M,Z,T,now=S['T2' if t=='seen' else t]; a,b=WIN[t]; W=first(signals(M,Z,T,now,a,b),M,T,now); R=pd.read_pickle(C+f'w_{t}.pkl'); same=len(W)==len(R) and bool((W.market.values==R.market.values).all() and np.allclose(W.ft,R.ft) and np.allclose(W.c,R.c) and np.allclose(W.pay,R.pay)); print(f'{t:9s}',L(W),'| own replay equals the frozen code bet by bet:',same,flush=True)
# June: the other checker's own download
g=pickle.load(open(CH+'rebuild/g4_sets.pkl','rb')); M2,Z2,T2_=g; Z2={(int(k[0]),int(k[1])):v for k,v in Z2.items()}; M1,Z1,T1_,n1=S['G0']; print('June: markets',len(M1),len(M2),'only first list',len(set(M1)-set(M2)),'of these with orders of 100+',len((set(M1)-set(M2))&set(T1_)))
x=[M1[i] for i in set(M1)-set(M2)]; print('   why missing in the second list: categories',collections.Counter(m['cat'] for m in x).most_common(),'volume median',np.median([m['vol'] for m in x]),'largest',max(m['vol'] for m in x),'open',sum(not m['close'] for m in x))
W1=first(signals(M1,Z1,T1_,n1),M1,T1_,n1); 
for i in M2: M2[i]['ev']=int(M2[i]['ev'])
W2=first(signals(M2,Z2,T2_,NOW),M2,T2_,NOW); print('   first list ',L(W1)); print('   second list',L(W2)); k1=set(zip(W1.market,W1.ft)); k2=set(zip(W2.market,W2.ft)); print('   identical bets',len(k1&k2),'only first',len(k1-k2),'only second',len(k2-k1)); print(round(time.time()-t0),'s')
