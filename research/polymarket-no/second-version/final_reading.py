#!/usr/bin/env python3
"""final_reading.py   reads the second version again after its open questions have settled (sensible from Jan 2, 2027 on; disputed ones may need some days more).
The bets are fixed in ../results/; only the payouts of the questions that were open on 2026-12-31 are asked again (Polymarket's public market data, no key, about 20 requests).
"Unseen" = the 318 bets that no earlier table had touched (deadlines June 16-30, Dec 16-31 and Dec 31 midnight New York). Marks as in ../../low-fee-rules/SEALED.md.
Needs pandas, numpy, requests. Writes ../results/final-reading.csv"""
import os,json,math,time,datetime as dt
import numpy as np,pandas as pd,requests
H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','results',''); G='https://gamma-api.polymarket.com/markets'; s=requests.Session(); s.headers['User-Agent']='research-client/1.0'; F={}
U=pd.read_csv(H+'unseen-318-bets.csv'); S=pd.read_csv(H+'unseen-578-signals.csv'); P={k:pd.read_csv(H+f'pot-{k}-bets.csv') for k in ('since-july','since-2024')}
ask=sorted(set(U[U.open].market)|set(S[S.open].market)|{m for p in P.values() for m in p[p.result.str.startswith('open')].market})
for i in range(0,len(ask),50):
    for c in ('true','false'):
        r=s.get(G,params=[('id',int(x)) for x in ask[i:i+50]]+[('closed',c),('limit',100)],timeout=60); r.raise_for_status(); d=r.json(); time.sleep(.4)
        for m in d if isinstance(d,list) else d.get('markets',d.get('data',[])):
            q=[float(x) for x in json.loads(m.get('outcomePrices') or '[]')]
            if len(q)==2: F[int(m['id'])]=dict(done=bool(m.get('closed')) and (min(q)<.01 and abs(sum(q)-1)<.01 or q==[.5,.5]),no=q[1],bid=1-float(m.get('bestAsk') or 1),q=m['question'],state=m.get('umaResolutionStatus'))
done=[x for x in ask if x in F and F[x]['done']]; miss=[x for x in ask if x not in F]
print(dt.datetime.now(dt.timezone.utc).strftime('%F %H:%M UTC'),'| asked again',len(ask),'| settled',len(done),'| still open',len(ask)-len(done)-len(miss),'| not found',miss)
for x in done:
    if F[x]['no']<.97: print('   lost or void:',F[x]['q'],F[x]['no'])
for x in ask:
    if x in F and not F[x]['done'] and F[x]['bid']<.9: print('   open, No bid below 90 cents:',F[x]['q'],round(F[x]['bid'],3),F[x]['state'])
val=lambda m,old: old if m not in F else F[m]['no'] if F[m]['done'] else F[m]['bid']          # settled: the payout; still open: the best bid for No now
def line(tag,W):
    x=(W.pay-W.c).values; e=x.std(ddof=1)/math.sqrt(len(x)); lo,hi=100*(x.mean()-1.96*e),100*(x.mean()+1.96*e); left=[o and not (m in F and F[m]['done']) for m,o in zip(W.market,W.open)]; lost=int(((W.pay<.5)&~np.array(left)).sum()); imp=(1-W.p).sum()
    print(f'{tag}: {len(W)} bets, lost {lost}, still open {sum(left)}, prices implied {imp:.1f}, per share {100*x.mean():+.2f}c (95% {lo:+.2f}..{hi:+.2f}), per bet {100*(W.pay/W.c-1).mean():+.2f}%'); return lo,lost/imp,x.mean()
for W in (U,S): W['pay']=[val(m,p) if o else p for m,p,o in zip(W.market,W.pay,W.open)]
a=line('unseen bets',U); b=line('unseen signals, filled or not',S); t=line('deadlines Dec 16 - 31 only',U[U.set.isin(['T1','T1b'])])
print('(a) whole 95% range above zero:',a[0]>0,'| (b) lost at most two thirds of what the prices implied:',a[1]<=2/3,round(a[1],2),'| (c) December deadlines above zero:',t[2]>0)
for k,p in P.items():
    o=p.result.str.startswith('open'); p.loc[o,'payout']=[val(m,x) for m,x in zip(p[o].market,p[o].payout)]; end=1+(p.stake*(p.payout/p.cost-1)).sum(); d=pd.read_csv(H+f'pot-{k}-daily.csv'); st=d[d.date<'2026-07-01'].pot.iloc[-1]; print(f'(d) pot {k}: July 1 to the end {100*(end/st-1):+.2f}% (dollars +2.25%)',end/st-1>.0225)
U.to_csv(H+'final-reading.csv',index=False)
