exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
S=loadall(); now=S['T1b'][3]; ALLJ=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); M,Z,T=ALLJ
def bidpay(W): W=W.copy(); W['pay']=[bidnow(i) if o and bidnow(i) is not None else p for i,o,p in zip(W.market,W.open,W.pay)]; return W
VAR=[('claimed',{}),
 ('real step (1c until 0.1c is proven), rounded up',dict(step='proof')),
 ('real step, rounded down',dict(step='proof',rnd='down')),
 ('1c step for every price below 96c',dict(step='c96')),
 ('claimed + 0.5c',dict(add=.005)),('claimed + 1c',dict(add=.01)),
 ('real step + 0.3c',dict(step='proof',add=.003)),('real step + 0.5c',dict(step='proof',add=.005)),
 ('two later orders must fit',dict(need=2)),('1c step below 96c and two later orders',dict(step='c96',need=2)),
 ('HARSH: 1c step below 96c, two later orders, +0.5c',dict(step='c96',need=2,add=.005)),
 ('bought at once, real step + 0.5c',dict(step='proof',mode='once',add=.005)),
 ('bought at once, real step + 1c',dict(step='proof',mode='once',add=.01))]
out=[]
for nm,k in VAR:
    r={}; Wn=[]
    for t in ('practice','G0','T1','T1b','seen','T2'):
        m,z,tt,n_=S['T2' if t=='seen' else t]; a,b=WIN[t]; w=first(signals(m,z,tt,n_,a,b,**k),m,tt,n_); r[t]=w
    U=bidpay(pd.concat([r['G0'],r['T1'],r['T1b']]).sort_values('D',kind='stable').drop_duplicates('ev')); f=lambda w:(len(w),int((w.pay<.5).sum()),(1-w.p).sum(),100*(w.pay-w.c).mean(),196*(w.pay-w.c).std(ddof=1)/math.sqrt(len(w)))
    O=signals(M,Z,T,now,**k); P=pot(O,M,T,now,endmark='bid'); s=stats(P); h=stats(P,'2026-07-01','2026-12-31'); Pf=pot(O,M,T,now,start=day('2026-07-01'),endmark='bid',j_from=day('2026-07-01')//86400); hf=stats(Pf,'2026-07-01','2026-12-31')
    s26=stats(P,'2026-01-01','2026-12-31'); p,u=f(r['practice']),f(U)
    print(f"{nm:50s} practice {p[0]:4d}/{p[1]:2d}/{p[2]:.1f} {p[3]:+.2f}c | unseen (318 set, at the bid) {u[0]:3d}/{u[1]:2d}/{u[2]:.1f} {u[3]:+.2f} ({u[3]-u[4]:+.2f}..{u[3]+u[4]:+.2f}) | pot {100*s['year']:.1f}% a year fall {100*s['fall']:.1f}% | Jul-Dec 2026 running {100*h['total']:+.1f}%, fresh on Jul 1 {100*hf['total']:+.1f}% | year 2026 {100*s26['total']:+.1f}%",flush=True); out.append((nm,p,u,s,h,hf,s26))
pickle.dump(out,open(C+'entry.pkl','wb'))
