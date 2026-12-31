exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
S=loadall(); now=S['T1b'][3]; ALLJ=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); M,Z,T=ALLJ
# where do the results of Jul-Dec 2026 come from
O=signals(M,Z,T,now)
for tag,P in (('running since 2024',pot(O,M,T,now,endmark='bid')),('fresh on Jul 1',pot(O,M,T,now,start=day('2026-07-01'),endmark='bid',j_from=day('2026-07-01')//86400))):
    g_=collections.defaultdict(lambda:[0,0,0.]); a=day('2026-07-01')
    for i,ev,D,f,c,pay,s,tc,pp,o in P['B']:
        if tc<a: continue
        t,bn,pn=T[i][:3]; q0=c if f>=a else pn[max(int(np.searchsorted(t,a,side='right'))-1,0)]; e=M[i]['end']; k='practice' if i in S['practice'][0] else 'June 16-30' if i in S['G0'][0] else 'Jul 1-Dec 15 (T2 + 30-60 day bets; mostly seen)' if i in S['T2'][0] else 'T1 + T1b (never seen)'; g_[k][0]+=1; g_[k][1]+=pay<.5; g_[k][2]+=s*(pay-q0)/c
    v=P['v'][day('2026-07-01')//86400-P['j0']-1] if P['j0']<day('2026-07-01')//86400 else 1.; print(tag,'| Jul-Dec 2026 result by group, points of the pot:'); 
    for k,x in g_.items(): print(f'     {k:50s} bets {x[0]:3d} lost {x[1]} {100*x[2]/v:+.2f}')
# all signals, no later fill needed: does the price itself mislead? valued at the last price, and at last price + real step
def allsig(t,**k):
    m,z,tt,n_=S['T2' if t=='seen' else t]; a,b=WIN[t]; w=first(signals(m,z,tt,n_,a,b,mode='once',**k),m,tt,n_); w['pay']=[(x if (x:=bidnow(i)) is not None else p) if o else p for i,o,p in zip(w.market,w.open,w.pay)]; return w
print('every first signal, whether or not a later order would have filled it (open ones: bid of today where read, else last - 1c)')
R={}
for t in ('practice','G0','T1','T1b','T2'):
    w=allsig(t,step='proof'); R[t]=w; imp=(1-w['last']); o=w.open; e=(1-w.pay[o]).clip(0,1).sum(); print(f"   {t:9s} signals {len(w):4d} lost {int((w.pay<.5).sum()):2d} + {e:.1f} still expected at the bid | implied by the last price {imp.sum():.1f} | per share at last price {100*(w.pay-w['last']).mean():+.2f}c, at last price + real step + fee {100*(w.pay-w.c).mean():+.2f}c | open {int(o.sum())}, of these without a price read today {int(sum(bidnow(i) is None for i in w.market[o]))}")
U=pd.concat([R['G0'],R['T1'],R['T1b']]).sort_values('D',kind='stable').drop_duplicates('ev'); U.to_pickle(C+'U_signals.pkl'); x=(U.pay-U['last']); print('   unseen together',len(U),'lost',int((U.pay<.5).sum()),'implied',round((1-U['last']).sum(),1),f'at last price {100*x.mean():+.2f}c +-{196*x.std()/len(U)**.5:.2f}; with real step and fee {100*(U.pay-U.c).mean():+.2f}c +-{196*(U.pay-U.c).std()/len(U)**.5:.2f}')
F=pd.read_pickle(C+'U_clean.pkl'); nf=U[~U.ev.isin(set(F.ev))]; print('   of these never filled in the test',len(nf),'lost',int((nf.pay<.5).sum()),'implied',round((1-nf['last']).sum(),1),f"{100*(nf.pay-nf['last']).mean():+.2f}c at last price",'open',int(nf.open.sum()))
nf[nf.open&nf.market.map(lambda i:bidnow(i) is None)].market.to_csv(C+'need_quotes.csv',index=False); print('open signals without a quote',int((nf.open&nf.market.map(lambda i:bidnow(i) is None)).sum()))
