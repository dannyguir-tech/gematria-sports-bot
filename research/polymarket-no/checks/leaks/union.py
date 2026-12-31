"(c) no category filter among non-sports, non-crypto: every set and the pot"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
RATE.update(finance=.05,economy=.05,elections=.01,mentions=.05,weather=.05)
X={'practice':pickle.load(open(OUT+'other_practice.pkl','rb')),'seen30-60':pickle.load(open(OUT+'other_T2all.pkl','rb')),'T2':pickle.load(open(OUT+'other_T2all.pkl','rb')),'T1b':pickle.load(open(OUT+'other_T1b.pkl','rb'))}; L=[]
for t,(M2,Z2,T2,now2) in X.items():
    a,b=SETS[t][4:]; W=run(t); x=bets(M2,Z2,T2,.9,.985,a,b,now=now2); U=pd.concat([W,x]).sort_values('ft').drop_duplicates('ev'); print(f'{t:10s} five claimed',s(W),'| five left out',s(x),'| all ten',s(U)); L.append(x.assign(set=t))
y=pd.concat([l for l in L if l.set.iloc[0]!='seen30-60' or True]); y=y.sort_values('ft').drop_duplicates('market'); print('left-out categories, all sets together (30-120 days, one per question)',s(y)); print(y.groupby('cat').apply(s).to_dict())
exec(open(V+'bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
M={};Z={};T={}
for m,z,t in [(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]+[X[k][:3] for k in ('practice','T2','T1b')]+[pickle.load(open(OUT+'set_G0.pkl','rb'))[:3]]: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
A=calendar.timegm((2024,1,1,0,0,0)); B1=calendar.timegm((2027,1,1,0,0,0))+86399; now=S['T1b'][3]; R,r,d,o,dep=bank(orders2(M,Z,T,now),M,T,A,B1,.01,now=now); print(f"pot with all ten categories (and Jun 16-30): bets {len(R)} lost {int((R.payout<.5).sum())}, {100*o['cagr']:.1f}% a year, worst fall {100*o['maxdd']:.1f}%")
