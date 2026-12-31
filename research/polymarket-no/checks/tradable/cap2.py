"room for money: results of the bets that had room for each size; and what a person gets who buys at once at the first signal"
import numpy as np,pandas as pd,math
R=pd.read_pickle('cap.pkl'); RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05); R['c']=R.L+R.cat.map(RATE)*R.L*(1-R.L); R['room']=R.buyd+R.selld; R['late']=R.set!='practice'
A=R[R.filled].sort_values('D').drop_duplicates('ev'); A['x']=A.pay-A.c
def ln(f): return f'n {len(f):4d} lost {int((f.pay<.5).sum()):3d} implied {(1-f.L).sum():5.1f} per share {100*f.x.mean():+.2f}c (+-{100*f.x.std()/math.sqrt(max(len(f),1)):.2f})'
print('one bet per event ever, all sets'); print(' all            ',ln(A)); print(' ends Jul 26+   ',ln(A[A.late]))
for a,b in ((0,200),(200,1000),(1000,5000),(5000,1e12)): z=A[(A.room>=a)&(A.room<b)]; print(f' room {a:5.0f}-{b:<8.0f}',ln(z),'| ends Jul 26+',ln(z[z.late]))
print('how much of the wanted money could be placed (24 h, only what really traded at or below the limit):')
for s in (5,20,50,100,200,500,1000,2000,5000,10000):
    r=lambda f: (f.room>=s).mean(); w=lambda f: np.minimum(f.room,s).mean()/s; wx=lambda f: (np.minimum(f.room,s)*f.x/f.c).sum()/np.minimum(f.room,s).sum(); l=A[A.late]
    print(f'  ${s:6d} a bet = pot ${100*s:8,d}: bets with full room {r(A):.0%} (Jul 26+ {r(l):.0%}), money placed {w(A):.0%} ({w(l):.0%}), half of that room: {np.minimum(A.room/2,s).mean()/s:.0%}; gain per dollar placed {100*wx(A):+.2f}% ({100*wx(l):+.2f}%)')
for nm,f in (('bought by takers at/below limit',A[A.buyd>0]),('only filled because somebody sold No below the limit',A[(A.buyd==0)])): print(' fill kind:',nm,ln(f),'| ends Jul 26+',ln(f[f.late]))
# first signal of every event, filled at once whatever happened later
B=R.sort_values('D').drop_duplicates('ev').copy()
for sl in (0,.002,.004,.006,.008,.0135):
    B['x']=B.pay-(B.c+sl); print(f'buy at once at the first signal, {100*sl:.2f}c above the limit:',ln(B),'| ends Jul 26+',ln(B[B.late]))
f1=B[B.filled]; f0=B[~B.filled]; B['x']=B.pay-B.c; print(' first signal filled in the test:',ln(B[B.filled]),' not filled within 24 h:',ln(B[~B.filled]))
