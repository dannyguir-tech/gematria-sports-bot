exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
S=loadall(); now=S['T1b'][3]; M,Z,T=merge([S[t][:3] for t in ('T2','T1','T1b')]); O=signals(M,Z,T,now)
cash=1.;eq=1.;op=[];done=set();day_=None;tried=set();n=0
for D,ev,_,i,LM,f,pp,p in O:
    if D!=day_: day_=D; tried=set()
    if ev in done or ev in tried: continue
    tried.add(ev)
    if f!=f: continue
    while op and min(op)[0]<=f: x=min(op); op.remove(x); cash+=x[1]; eq+=x[2]
    s=.01*eq
    if s>cash:
        if s-cash<1e-9: print('refused by rounding:',M[i]['q'],time.strftime('%F %T',time.gmtime(f)),'stake',repr(s),'cash',repr(cash),'No paid',M[i]['no'],'bets so far',n)
        continue
    m=M[i]; c=pp+RATE[m['cat']]*pp*(1-pp); pay,tc=(m['no'],m['close']) if m['close'] else (T[i][2][-1]-.01,now); done.add(ev); cash-=s; v=s*pay/c; op.append((tc+86400,v,v-s,i)); n+=1
print('bets',n)
O2=O; P=pot(O2,M,T,now); x=stats(P,'2026-07-01','2026-12-31'); print('with that bet: Jul-Dec',round(100*x['total'],2),'%')
Mj,Zj,Tj=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); Oj=signals(Mj,Zj,Tj,now); W=first(Oj,Mj,Tj,now); W['pay']=[bidnow(i) if o and bidnow(i) is not None else p for i,o,p in zip(W.market,W.open,W.pay)]; print('everything since 2024, one bet per event, open at the bid:',L(W)); W.to_csv(C+'all_bets_checked.csv',index=False); F=pd.read_pickle(C+'U_clean.pkl'); F.drop(columns=['no_'],errors='ignore').to_csv(C+'unseen_318_bets.csv',index=False); pd.read_pickle(C+'U_signals_v.pkl').to_csv(C+'unseen_578_signals.csv',index=False)
