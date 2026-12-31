exec(open('/work/mm/v2_check/critic/k2.py').read())
S=loadall()
for t in ('practice','G0','seen','T2','T1b'):
    M,Z,T,now=S['T2' if t=='seen' else t]; a,b=WIN[t]; W=first(signals(M,Z,T,now,a,b),M,T,now)
    one=np.array([finefrom(*[T[i][k] for k in (0,2)])>D for i,D in zip(W.market,W.D)]); low=W['last']<.96-1e-9
    # same bets, price raised to the next whole cent (luck's way: the higher order is not allowed to fill more or earlier)
    up=np.where(one,np.floor(W['last']*100+1e-6)/100+.01,W.p); up=np.where(one&(np.abs(W['last']*100-np.round(W['last']*100))>1e-6),np.ceil(W['last']*100-1e-6)/100+.0,up); up=np.maximum(up,W.p); r=W.cat.map(RATE); c2=up+r*up*(1-up)
    w2=first(signals(M,Z,T,now,a,b,step='proof'),M,T,now); w3=first(signals(M,Z,T,now,a,b,step='proof',rnd='down'),M,T,now); w4=first(signals(M,Z,T,now,a,b,step='c96'),M,T,now); f=lambda w:100*(w.pay-w.c).mean()
    print(f'{t:9s} bets {len(W)}: no proof of a 0.1 cent step before the decision in {100*one.mean():.0f}% (last price below 96c: {100*low.mean():.0f}%) | claimed {f(W):+.2f} | next allowed price, order can fill anew {f(w2):+.2f}, rounded down {f(w3):+.2f} | 1c for all below 96c {f(w4):+.2f} | same bets only, price raised {100*(W.pay-c2).mean():+.2f}')
