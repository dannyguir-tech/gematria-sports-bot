import pickle
R='/work/mm/v2_check/rebuild/'; V='/work/mm/v_poly/'
d=pickle.load(open(R+'c2_pick.pkl','rb')); P=d['P']; need=d['need']
S={'practice':pickle.load(open(V+'practice.pkl','rb'))}
for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
own={(p['src'],p['id']) for p in P}
L=sorted(((len(S[s][2][i][0]) if i in S[s][2] else 0),s,i,(s,i) in own,S[s][0][i]['q'][:60]) for s,i in need)[::-1]
print('orders >=100 dollars: all',sum(x[0] for x in L),'own',sum(x[0] for x in L if x[3]),'siblings',sum(x[0] for x in L if not x[3]),'pages all',sum(x[0]//1000+1 for x in L if x[0]>1000))
for x in L[:16]: print(x)
print('own markets',len(own),'siblings',len(L)-len(own))
