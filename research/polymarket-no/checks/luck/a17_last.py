exec(open('/work/mm/v2_check/luck/common.py').read())
rng=np.random.default_rng(5); tt,R_=pickle.load(open(HERE+'refresh.pkl','rb')); A=pd.read_pickle(HERE+'tab.pkl')
def fresh(i,p):
    m=R_.get(int(i)); return p+.01 if m is None or m.get('bestAsk') is None else 1-(float(m.get('bestBid') or 0)+float(m['bestAsk']))/2
Mb,Zb,Tb,nb=pickle.load(open(V+'set_T1b.pkl','rb')); P={'practice':practice()}
print('T1b by window, each window on its own (as in the practice table)')
for a,b in ((14,30),(30,60),(60,120),(30,120)):
    w=bets(Mb,Zb,Tb,.9,.985,a,b,now=nb); op=~w.market.map(lambda i: bool(Mb[i]['close'])); w['now']=[fresh(i,p) if o else p for i,o,p in zip(w.market,op,w.pay)]; y=w.now-w.c; print(f'  {a}-{b} days: n {len(w)} lost {int((w.pay<.5).sum())} + exp {(1-w.now[op]).sum():.1f} implied {(1-w.p).sum():.1f} {100*y.mean():+.2f}c +- {100*y.std()/len(w)**.5:.2f}')
# same year-end question group one year earlier (ends Dec 31 2025 - Jan 1 2026) and two years earlier
Mp,Zp,Tp=P['practice']; w=bets(Mp,Zp,Tp,.9,.985,30,120); d=pd.to_datetime(w.end-6*3600,unit='s')
for y0 in (2024,2025):
    m=(d.dt.year==y0)&(d.dt.month==12)&(d.dt.day>=30); u=w[m]; x=u.pay-u.c; print(f'  year-end group {y0}: n {len(u)} lost {int((u.pay<.5).sum())} implied {(1-u.p).sum():.1f} {100*x.mean():+.2f}c +- {100*x.std()/max(len(u),1)**.5:.2f}')
for nm,ed_a,ed_b in (('posterior',.85*15+.63*28.5+10.2+.85,15+28.5+16.4+3.15),('less sceptical (split-half value .51 for practice)',.85*15+.51*28.5+10.2+.85,15+28.5+16.4+3.15)):
    k=rng.gamma(ed_a,1/ed_b,400000); e=(1-k)*6.02-.05; print(f'{nm}: k {k.mean():.2f} ({np.quantile(k,.05):.2f}-{np.quantile(k,.95):.2f}), gain {e.mean():.2f}c ({np.quantile(e,.05):.2f}..{np.quantile(e,.95):.2f}); chance that the long-run gain is above zero {np.mean(e>0):.3f}, above the time value .76c {np.mean(e>.76):.2f}, above what the whole pot needs for 4.5% a year (1.07c) {np.mean(e>1.07):.2f}; at a price 0.5c worse {np.mean(e-.5>0):.2f}, {np.mean(e-.5>.76):.2f}, {np.mean(e-.5>1.07):.2f}')
new=A[(A.set=='T2')&(A.opened==False)]; un=pd.concat([A[A.set=='T1'],A[A.set=='T1b']]).sort_values('D').drop_duplicates('ev'); un2=pd.concat([un,new]).sort_values('D').drop_duplicates('ev'); un3=pd.concat([un,A[A.set=='T2']]).sort_values('D').drop_duplicates('ev')
for nm,w in (('T1+T1b',un),('T1+T1b+T2new',un2),('their pool',un3)):
    y=np.array([fresh(i,p) if o else p for i,o,p in zip(w.market,w.open,w.pay)])-w.c.values; m=w.x.values; e=y.std(ddof=1)/len(y)**.5; e2=m.std(ddof=1)/len(m)**.5; print(f'{nm}: n {len(w)} fresh {100*y.mean():+.2f} (95% {100*(y.mean()-1.96*e):+.2f}..{100*(y.mean()+1.96*e):+.2f}), last trade less 1c {100*m.mean():+.2f} (95% {100*(m.mean()-1.96*e2):+.2f}..{100*(m.mean()+1.96*e2):+.2f}), excluding the held-money value .88c: {100*y.mean()-.88:+.2f}')
# likelihood of the unseen losses under "practice rate goes on" against "prices are fair" against "two thirds"
from math import lgamma,log,exp
def ll(l,q,k): m=k*q; return l*log(m)-m-lgamma(l+1)
l,q=10.2,16.4; print('unseen losses 10.2 of 16.4 implied: practice rate (.46) against fair prices 1 :',round(exp(ll(l,q,.46)-ll(l,q,1)),1),'| two thirds against fair',round(exp(ll(l,q,.67)-ll(l,q,1)),1),'| two thirds against practice rate',round(exp(ll(l,q,.67)-ll(l,q,.46)),1))
