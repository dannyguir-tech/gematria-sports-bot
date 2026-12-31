exec(open('/work/mm/v2_check/leaks/base.py').read())
A=pd.read_pickle(OUT+'allbets3.pkl'); rs=np.random.RandomState(20261231); P15=[]
for t,n in (('practice',7),('seen30-60',2),('T2',2),('T1b',4)):
    W=A[A.set==t]; P15.append(W.iloc[rs.choice(len(W),n,replace=False)])
P15=pd.concat(P15); M={**{k:v for t in SETS for k,v in SETS[t][0].items()}}; T={}
for t in SETS: T.update(SETS[t][2])
P15['vol']=[M[i]['vol'] for i in P15.market]; P15['cid']=[M[i]['cid'] for i in P15.market]; P15['n100']=[len(T[i][0]) for i in P15.market]; P15.to_pickle(OUT+'p15.pkl'); print(P15[['set','market','q','vol','n100','p','pay']].to_string())
