"how unseen is T2: same questions / events as the 30-60 day bets whose results were seen before the rule was fixed"
exec(open('/work/mm/v2_check/leaks/base.py').read())
A=run('seen30-60'); B=run('T2'); print('T2 bets',len(B),'same event as a seen 30-60 bet',B.ev.isin(A.ev).sum(),'same question',B.market.isin(A.market).sum()); print('  T2 with a seen event   ',s(B[B.ev.isin(A.ev)])); print('  T2 with a new event    ',s(B[~B.ev.isin(A.ev)]))
# first version, opened run: 97-99.5, 14-60
V1=bets(*S['T2'][:3],.97,.995,14,60,now=S['T2'][3]); k=set(V1.ev)|set(A.ev)
# everything side2.py printed: .8-.995 14-60 days
X=set()
for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995),(.97,.995),(.9,.985),(.95,.985)):
    for a,b in ((14,60),(14,30),(30,60)): X|=set(bets(*S['T2'][:3],lo,hi,a,b,now=S['T2'][3]).ev)
print('  T2 bets whose event result was inside a table printed before the rule was fixed',B.ev.isin(X).sum(),'of',len(B)); print('     those',s(B[B.ev.isin(X)])); print('     never in a table',s(B[~B.ev.isin(X)]))
C=run('T1b'); D=run('T1'); P0=run('practice'); 
for n,w in (('T1b',C),('T1',D),('T2',B)): print(n,'events also bet in practice',w.ev.isin(P0.ev).sum(),'in seen 30-60',w.ev.isin(A.ev).sum())
R=bets(*S['T2'][:3],.9,.985,30,120,now=S['T2'][3]); print('whole rule Jul 1-Dec 15, one per event',s(R))
