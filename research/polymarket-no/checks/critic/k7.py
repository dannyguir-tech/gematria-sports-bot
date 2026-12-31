exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
S=loadall(); now=S['T1b'][3]; ALL=merge([S[t][:3] for t in ('practice','T2','T1','T1b')]); ALLJ=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); NEW=merge([S[t][:3] for t in ('T2','T1','T1b')])
M,Z,T=ALL





M2,Z2,T2_=ALLJ; O2=signals(M2,Z2,T2_,now); print('June 16-30 added:',L(first(O2,M2,T2_,now)))

M3,Z3,T3=NEW; O3=signals(M3,Z3,T3,now); show('claim "fresh start": only questions ending Jul 1 or later',pot(O3,M3,T3,now)); P=pot(O3,M3,T3,now); print('    this pot made its first bet on',time.strftime('%F',time.gmtime(min(b[3] for b in P['B']))),'bets before Jul 1:',sum(b[3]<day('2026-07-01') for b in P['B']))
for em in ('last','bid'): P=pot(O2,M2,T2_,now,start=day('2026-07-01'),endmark=em,j_from=day('2026-07-01')//86400); show(f'real fresh start: all money in dollars on Jul 1, 2026, end at {em}',P)
rng=np.random.default_rng(1)
for sh in (.03,.1):
    y=[];f=[];h=[]
    for k in range(60): P=pot(O2,M2,T2_,now,endmark='bid',drop=(np.random.default_rng(k),sh)); s=stats(P); y.append(100*s['year']); f.append(100*s['fall']); h.append(100*stats(P,'2026-07-01','2026-12-31')['total'])
    print(f'{sh:.0%} of the bets missed at random, 60 runs: a year {np.mean(y):.1f}% ({np.percentile(y,5):.1f}..{np.percentile(y,95):.1f}), worst fall {np.mean(f):.1f}% ({np.percentile(f,5):.1f}), Jul-Dec 2026 {np.mean(h):+.2f}% ({np.percentile(h,5):+.1f}..{np.percentile(h,95):+.1f})')
