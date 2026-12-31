exec(open('/work/mm/v2_check/leaks/base.py').read())
G0=pickle.load(open(OUT+'set_G0.pkl','rb')); M,Z,T,now=G0; W=bets(M,Z,T,.9,.985,30,120,now=now); print(s(W)); print('end days',W.end.map(lambda e:time.strftime('%m-%d %H:%M',time.gmtime(e))).value_counts().head(6).to_dict(),'open',int((W.market.map(lambda i:not M[i]['close'])).sum())); print(W[W.pay<.9][['q','cat','p','pay']].to_string()); print(W.groupby('cat').apply(lambda w:s(w)).to_dict())
P0=run('practice'); A=run('seen30-60'); B=run('T2'); print('same event as a practice bet',W.ev.isin(P0.ev).sum(),s(W[W.ev.isin(P0.ev)]),'| new event',s(W[~W.ev.isin(P0.ev)])); print('same event as T2/seen',W.ev.isin(set(A.ev)|set(B.ev)).sum())
for t,(x,y) in dict(a=(14,30)).items(): print('14-30 d',s(bets(M,Z,T,.9,.985,x,y,now=now)))
print('settled after 1 July',int((W.close>=1782864000).sum()),s(W[W.close>=1782864000]),'| before',s(W[W.close<1782864000]))
W.to_pickle(OUT+'g0_bets.pkl')
# all evidence that nobody had seen when the rule was fixed, one bet per event, events already seen left out
seen=set(P0.ev)|set(A.ev)
C=run('T1b'); D=run('T1'); Bk=pd.read_pickle(OUT+'allbets3.pkl'); bid=dict(zip(Bk.market,Bk.bid)); op=dict(zip(Bk.market,Bk.open))
def atbid(w): w=w.copy(); w['pay']=[bid[i] if op.get(i) and bid.get(i)==bid.get(i) else p for i,p in zip(w.market,w.pay)]; return w
U=pd.concat([W.assign(set='G0'),B.assign(set='T2'),D.assign(set='T1'),C.assign(set='T1b')]).sort_values('D').drop_duplicates('ev'); print('G0+T2+T1+T1b one per event: last - 1c',s(U),'| at the bid',s(atbid(U)))
u=U[~U.ev.isin(seen)]; print('   without events already bet in practice or in the seen 30-60 table: last - 1c',s(u),'| at the bid',s(atbid(u))); print('   by set',{k:s(atbid(v)) for k,v in u.groupby('set')})
U3=pd.concat([D.assign(set='T1'),C.assign(set='T1b'),W.assign(set='G0')]).sort_values('D').drop_duplicates('ev'); print('G0+T1+T1b (T2 left out): last - 1c',s(U3),'| at the bid',s(atbid(U3))); print('T1+T1b at the bid',s(atbid(pd.concat([D,C]).sort_values('D').drop_duplicates('ev'))))
