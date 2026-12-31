# step 2: compare my bets with the claimed set (set_T2.pkl through vb.py bets), scheduled ends 2026-08-15..2026-10-31
exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'
mine=pickle.load(open(R+'a5_mine.pkl','rb')); W0=mine['W']; X=mine['X']; TM=mine['T']; SB=mine['sibl']
M,Z,T,now=pickle.load(open(V+'set_T2.pkl','rb')); a=ts('2026-08-15T00:00:00Z'); b=ts('2026-10-31T23:59:59Z')
full=bets(M,Z,T,.90,.985,30,120,now=now); print('claimed, whole Jul 1 - Dec 15:',line(full))
sub=full[(full.end>=a)&(full.end<=b)]; print('claimed, whole set then only my ends:',line(sub))
Mr={i:m for i,m in M.items() if a<=m['end']<=b}; r=bets(Mr,Z,{i:T[i] for i in Mr if i in T},.90,.985,30,120,now=now); print('claimed code on markets with my ends only:',line(r))
print('claimed 30-60:',line(bets(M,Z,T,.90,.985,30,60,now=now))); print('claimed 60-120:',line(bets(M,Z,T,.90,.985,60,120,now=now)))
print('population: claimed',len(Mr),'mine',len(X),'only claimed',len(set(Mr)-{int(i) for i in X}),'only mine',len({int(i) for i in X}-set(Mr)))
iso=g['iso']
mw={int(w['id']):w for w in W0}; cw={int(x.market):x for x in r.itertuples()}
print('bets mine',len(mw),'claimed(restricted)',len(cw),'both',len(set(mw)&set(cw)))
same=dif=0
for i in sorted(set(mw)&set(cw)):
    w,x=mw[i],cw[i]
    d=dict(t=w['t']-x.D,tf=w['tf']-x.ft,limit=round(w['c']-x.p,5),pay=w['val']-x.pay,cost=round(w['c']+w['fee']-x.c,6))
    if any(abs(v)>1e-4 for v in d.values()): dif+=1; print('  differs',i,w['q'][:70],d)
    else: same+=1
print('identical',same,'different',dif)
for i in sorted(set(mw)-set(cw)): w=mw[i]; print('  only mine   ',i,w['cat'],w['q'][:80],iso(w['end']),iso(w['t']),w['p'],w['no'],'in claimed M',i in M,'in claimed full',i in set(full.market),'ev bet by claimed:',[int(x.market) for x in r.itertuples() if str(x.ev)==w['ev']])
for i in sorted(set(cw)-set(mw)): x=cw[i]; print('  only claimed',i,x.cat,x.q[:80],iso(x.end),iso(x.D),x.p,x.pay,'in my X',str(i) in X,'my bet of the event',[(w['id'],iso(w['t'])) for w in W0 if w['ev']==str(x.ev)])
print('---- only mine in population')
om=[i for i in X if int(i) not in Mr]; oc=[i for i in Mr if str(i) not in X]
import collections
C_,E_=pickle.load(open(R+'a2_events.pkl','rb'))
print(collections.Counter((X[i]['cat'],bool(TM[i])) for i in om)); print([(i,X[i]['q'][:60],X[i]['cat'],C_[i]['feeType'],round(C_[i]['volumeNum']),iso(X[i]['listed']),iso(X[i]['end'])) for i in om[:12]])
print('only claimed: days between listing and end',np.percentile([(m['end']-min(Z[m['ev'],int(m['end']//86400)]))/86400 for m in (Mr[i] for i in oc)],[0,50,100]),collections.Counter(Mr[i]['cat'] for i in oc))
