import pandas as pd,numpy as np,math
R=pd.read_pickle('cap.pkl'); RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05); R['x']=R.pay-R.L-R.cat.map(RATE)*R.L*(1-R.L); A=R[R.filled].sort_values('D').drop_duplicates('ev'); A['late']=A.set!='practice'
f=lambda z:f'n {len(z)} lost {int((z.pay<.5).sum())} implied {(1-z.L).sum():.1f} {100*z.x.mean():+.2f}c (+-{100*z.x.std()/math.sqrt(max(len(z),1)):.2f})'
for a,b in ((.9,.93),(.93,.95),(.95,.97),(.97,.99)): z=A[(A.L-A.tick>=a)&(A.L-A.tick<b)]; print(a,b,f(z),'| Jul 26+',f(z[z.late]))
for c in ('geo','politics','culture','tech','other'): z=A[A.cat==c]; print(c,f(z),'| Jul 26+',f(z[z.late]))
F=pd.read_pickle('bk.pkl'); n=F[F.kind=='now']; print('now: mean last price',n.p.mean().round(4),'implied losses',(1-n.p).sum().round(2)); l=F[F.kind!='near']; print('61: mean',l.p.mean().round(4))
