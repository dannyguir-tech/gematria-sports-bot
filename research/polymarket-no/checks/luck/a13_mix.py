# honest mixture: loss ratio k from a sceptical posterior, price as in the rule or 0.5c worse (real tick), theme shock .2
import runpy,math,numpy as np
g_=runpy.run_path('/work/mm/v2_check/luck/a9_model.py',run_name='lib'); year=g_['year']; show=g_['show']; rng=np.random.default_rng(33)
# posterior of k = lost / implied. pieces (lost, implied, weight): sceptical start .85 worth 15 implied losses; practice after taking off the selection part (.63) at half weight; new unseen 10.9 of 16.4; already seen part of Jul-Dec 2026 (1.7 of 6.3) at half weight
a=.85*15+.63*28.5+10.9+.5*1.7; b=15+28.5+16.4+.5*6.3; ks=rng.gamma(a,1/b,200000); print('k mean',round(a/b,3),'5-95%',np.round(np.quantile(ks,[.05,.95]),2),'chance k>=1 (no edge)',np.mean(ks>=1).round(4)); im=6.02
for w,nm in ((0,'price as in the rule'),(.5,'price 0.5c worse')):
    ed=(1-ks)*im-.05-w; print(nm,'cents a share: mean',round(ed.mean(),2),'5-95%',np.round(np.quantile(ed,[.05,.95]),2))
N=1500
for stake in (.01,.02,.03):
    al=[]
    for w in (0,.005):
        o=show(f'stake {stake:.0%}, price {100*w:.1f}c worse',[year(ks[rng.integers(len(ks))],stake,.2,w) for _ in range(N)]); al.append(o)
    o=show(f'stake {stake:.0%}, BOTH price readings together',np.concatenate(al)); y=o[:,0]
    for m in (1000,10000): print(f'      {m} dollars: a month on average {m*y.mean()/12:.1f} dollars, middle 50% of years {m*np.quantile(y,.25)/12:.1f}..{m*np.quantile(y,.75)/12:.1f}, 90% of years {m*np.quantile(y,.05)/12:.1f}..{m*np.quantile(y,.95)/12:.1f}; dollars at 4.5% {m*.045/12:.1f}')
# bets needed
for k in (.5,.6,.67,.75):
    q=im/100*k; sd=100*math.sqrt(q*(1-q)); gain=(1-k)*im-.05
    for nm,be in (('beat 4.5% on the money in use (0.76c)',.76),('beat 4.5% on the whole pot, 71% in use (1.07c)',1.07)):
        o=[]
        for w in (0,.5):
            d=gain-w-be; o.append(f'{"rule price" if w==0 else "0.5c worse"}: edge over dollars {d:.2f}c, bets for an even chance {round((1.645*sd/d)**2) if d>0 else "never"}, for 80% chance {round((2.486*sd/d)**2) if d>0 else "never"}')
        print(f'k {k}: loss rate {100*q:.1f}%, spread {sd:.1f}c, gain {gain:.2f}c; {nm}:',' | '.join(o))
