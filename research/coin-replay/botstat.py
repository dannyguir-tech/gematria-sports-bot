# Results of bot.mjs: the paper bot's rules against any active coin.
import json, glob, numpy as np, pandas as pd
rows=[]
for d,per in (('bin','oct15'),('bin_oct','oct'),('bin_sep','sep')):
    for f in glob.glob(d+'/bot-*.jsonl'):
        for l in open(f):
            z=json.loads(l)
            for k in ('bot','first','rand'):
                if k in z: rows.append(dict(z[k],who=k,per=per,c=z['c'],t0=z['t0']))
D=pd.DataFrame(rows); D['cr']=(D.crash>0)*1.; D['win']=(D.race==1)*1.
def line(n,X):
    f=lambda c:f"{100*X[c].mean():+6.1f}% ±{200*X[c].std()/len(X)**.5:3.1f}"
    by=' '.join(f"{100*v:+.0f}%" for v in X.groupby('per').runner.mean())
    print(f"{n:30s}{len(X):6d}  runner {f('runner')} [{by}] steady {f('steady')}  fast runner {f('runnerF')} steady {f('steadyF')} | won {100*(X.runner>0).mean():.0f}% crash {100*X.cr.mean():.0f}% lost 50%+ {100*(X.runner<=-.5).mean():.0f}% dbl first {100*X.win.mean():.0f}% 10x {100*(X.mx>=10).mean():.1f}% above entry 4h {100*X.above4.mean():.0f}%")
for k,n in (('bot','bot rules'),('first','any active coin, first moment'),('rand','any active coin, random moment')): line(n,D[D.who==k])
B=D[D.who=='bot']; print('\nbot by age');
for a,b in ((0,180),(180,480),(480,1200),(1200,3600),(3600,7201)):
    X=B[(B.s>=a)&(B.s<b)]
    if len(X)>20: line(f'  {a//60}-{b//60} min',X)
print('bot by market cap')
for a,b in ((8e3,2e4),(2e4,5e4),(5e4,1e5),(1e5,3.1e5)):
    X=B[(B.mc>=a)&(B.mc<b)]
    if len(X)>20: line(f'  ${a/1e3:.0f}K-{b/1e3:.0f}K',X)
r=np.random.default_rng(3)
for n,X in (('bot rules',B),('random coin',D[D.who=='rand'])):
    for col in ('runner','runnerF'):
        v=X[col].to_numpy(); g=[];m=[]
        for _ in range(3000):
            bank=1.; gd=0
            for d in range(30):
                s=bank
                for x in v[r.integers(0,len(v),15)]:
                    bank+=0.03*s*x
                    if bank<=0.9*s: break
                gd+=bank>s
            g.append(gd/30); m.append(bank-1)
        print(f"{n:12s} {col:8s} 15 trades a day, 3% each: green days {100*np.mean(g):.0f}%, median month {100*np.median(m):+.0f}%, best 5% of months {100*np.quantile(m,.95):+.0f}%")
print('buys per day of data:', len(B)/3.5)
