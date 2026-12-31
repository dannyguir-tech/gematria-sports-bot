# contradiction 1: 63, 68 or 70 of the 86 T2 bets already seen? rebuilt from everything the project printed before the rule was fixed (side2.py, 01:29 UTC)
exec(open('/work/mm/v2_check/critic/k2.py').read())
S=loadall(); M,Z,T,now=S['T2']; W={t:pd.read_pickle(C+f'w_{t}.pkl') for t in WIN}; t2=W['T2'].copy(); A=W['seen']; V1=bets(M,Z,T,.97,.995,14,60,now=now)
tm=set();te=set();n=0
for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995),(.97,.995),(.9,.985),(.95,.985)):
    for a,b in ((14,60),(14,30),(30,60)): x=bets(M,Z,T,lo,hi,a,b,now=now); tm|=set(x.market); te|=set(x.ev); n+=1
x=bets(M,Z,T,.97,.995,14,60,same=999,now=now); tm|=set(x.market); te|=set(x.ev); print('tables printed before the rule was fixed',n+1,'questions in them',len(tm),'events',len(te))
d={'same question in the 30-60 day table':t2.market.isin(set(A.market)),'same event in the 30-60 day table (leaks: 68)':t2.ev.isin(set(A.ev)),'same question in that table or in the first version (rebuild: 63)':t2.market.isin(set(A.market)|set(V1.market)),'same question in ANY printed table (luck: 70)':t2.market.isin(tm),'same event in ANY printed table':t2.ev.isin(te)}
for k,v in d.items(): print(f'{k:66s} {int(v.sum())} of 86 | those: {L(t2[v])} | the rest: {L(t2[~v])}')
t2['newq']=~t2.market.isin(tm); t2['newe']=~t2.ev.isin(te); t2.to_pickle(C+'t2_flag.pkl')
print(t2[t2.newq][['q','cat','p','pay','newe']].round(3).to_string())
P0=W['practice']; seen_ev=set(P0.ev)|te
for t in ('G0','T1','T1b'): w=W[t]; print(t,'events',len(w),'| also bet in practice',int(w.ev.isin(set(P0.ev)).sum()),'| in a printed table of Jul-Dec',int(w.ev.isin(te).sum()),'| of the same QUESTION in a printed table',int(w.market.isin(tm).sum()))
