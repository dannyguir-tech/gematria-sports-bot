"1) is the guess of the price step right on today's markets? 2) per share results for 'real step' and 'buy at once' 3) unseen part of 2026 as a pot 4) open bets: last price vs final"
import json
exec(open('/work/mm/v2_check/tradable/sim.py').read().split("\nif __name__=='__main__':")[0])
O_='/work/mm/v2_check/tradable/'; now0,MM,X,k=pickle.load(open(O_+'cand.pkl','rb')); t0,t1,TN=pickle.load(open(O_+'tapes_now2.pkl','rb'))
g_=[]; 
for i,v in TN.items():
    if MM[i]['close']: continue
    ff=finefrom(v[0],v[2]); g_.append((MM[i]['tick'],.001 if ff<=t0 else .01,float(json.loads(X[i]['outcomePrices'])[1]) if False else 1-float(X[i].get('lastTradePrice') or 0)))
import collections; d=pd.DataFrame(g_,columns='true guess no'.split()); e=d[(d.no>=.9)&(d.no<.985)]; print('price step, open markets with trades: guess vs true',d.groupby(['true','guess']).size().to_dict(),'| No at .90-.985:',e.groupby(['true','guess']).size().to_dict())
U,Tst=pickle.load(open(O_+'prep.pkl','rb')); day=lambda s: calendar.timegm(tuple(int(x) for x in s.split('-'))+(0,0,0)); E=day('2026-12-31')
def per(A,once,slip):
    done=set(); x=[]; u=[]; dd=None
    for D,ev,cu,i,L,ft,tag in A:
        if D!=dd: dd=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if not once and ft!=ft: continue
        done.add(ev); M,Z,T,now=S[tag]; m=M[i]; p=min(L+slip,.999); c=p+RATE[m['cat']]*p*(1-p); y=(m['no'] if m['close'] else T[i][2][-1]-.01)-c; x.append((y,c)); (u.append((y,c)) if tag!='practice' else None)
    f=lambda z: f'n {len(z)} {100*np.mean([a for a,b in z]):+.2f}c = {100*np.mean([a/b for a,b in z]):+.2f}% a bet'
    return f(x)+' | ends Jul 26+ '+f(u)
print('as claimed          ',per(Tst,False,0)); print('real step, limit    ',per(U,False,0))
for sl,nm in ((.0042,'$50'),(.0053,'$50, 2nd reading'),(.0056,'$200'),(.0064,'$200, 2nd reading'),(.0081,'$1000'),(.0093,'$1000, 2nd'),(.0144,'$5000, 2nd')): print(f'real step, at once +{100*sl:.2f}c ({nm})',per(U,True,sl))
print('pot, only questions ending Jul 2026 or later (unseen part + 30-60 day bets), start -> Dec 30:'); N=[a for a in U if a[6]!='practice']; N0=[a for a in Tst if a[6]!='practice']
for a in ('2026-04-01','2026-07-01','2026-09-01'):
    for nm,A,kw in (('claimed step',N0,{}),('real step',N,{}),('real step, at once +0.5c',N,dict(once=True,slip=.005))):
        s=stat(run(A,2000,day(a),E,**kw),2000); dd=(E-day(a))/86400; print(f'  from {a} {nm:26s} {100*s[0]:+.2f}% in {dd:.0f} days = {100*((1+s[0])**(365/dd)-1):+.1f}% a year, worst fall {100*s[1]:.1f}%, in use {s[2]:.0%}, bets {s[4]}')
s=stat(run(U,2000,day('2026-07-01'),E),2000); print('  running since Jul 1 2026 with every question:',f'{100*s[0]:+.2f}%'); v=run(U,2000,day('2025-01-01'),E)[0]; i=int(day('2026-07-01')//86400-day('2025-01-01')//86400); print('  pot started 2025-01: Jul-Dec 2026 part',f'{100*(v[-1]/v[i-1]-1):+.2f}%','2025',f'{100*(v[364]/v[0]-1):+.2f}%','Jan-Jun 2026',f'{100*(v[i-1]/v[364]-1):+.2f}%')
M,Z,T,now=S['T1b']; L=[(T[i][2][-1]) for D,ev,cu,i,Lm,ft,tag in U if tag=='T1b' and ft==ft and not M[i]['close']]; L=np.array([T[i][2][-1] for i in {a[3] for a in U if a[6]=='T1b' and a[5]==a[5] and not M[a[3]]['close']}]); print('T1b open bets: last price of No: n',len(L),'mean',L.mean().round(4),'below .9:',int((L<.9).sum()),'below .97',int((L<.97).sum()),'lowest',np.round(np.sort(L)[:8],3))
