# Scan alerts (20,754, five windows): same alert, other exits. Buy 0.5 SOL 10 s after the alert (hand), exits react 3 s late
import sys,json,numpy as np,pandas as pd,time; S=sys.argv[1]; P=S+'/copy/win'; T0=time.time()
TIER=np.array([[420,.0125],[1470,.012],[2460,.0115],[3440,.011],[4420,.0105],[9820,.01],[14740,.0095],[19650,.009],[24560,.0085],[29470,.008],[34380,.0075],[39300,.007],[44210,.0065],[49120,.006],[54030,.0055],[98240,.005],[1e18,.003]])
fee=lambda q,b,a: TIER[np.searchsorted(TIER[:,0],q/b*1e9,side='right'),1] if a else .0125
LIM=(30,60,120,300,600,1800,3600,14400); rows=[]
for p in ('o1','o2','m1','m2','m3'):
    d=f'{P}/{p}'; m=json.load(open(d+'/meta.json')); st=m['starts']; A={n:np.fromfile(f'{d}/{n}.bin',t) for n,t in (('ts','f8'),('q','f8'),('b','f8'),('amm','u1'))}
    for l in open(d+'/mon-0.jsonl'):
        z=json.loads(l)
        if 'strong' not in z: continue
        x=z['strong']; a,b=st[z['c']],st[z['c']+1]; ts=A['ts'][a:b]; q=A['q'][a:b]; B=A['b'][a:b]; am=A['amm'][a:b]; t=z['t0']+x['s']
        at=lambda u: max(int(np.searchsorted(ts,u,side='right'))-1,0)
        sell=lambda k,y: (q[k]*y/(B[k]+y)*(1-fee(q[k],B[k],am[k]))*.995-.001)/.5-1
        r=dict(per=p,mc=x['mc'],runner0=x['runner'],steady0=x['steady'])
        for dl in (3,10):
            te=t+dl; e=at(te); f=fee(q[e],B[e],am[e]); pay=.499*(1-f); y=B[e]*pay/(q[e]+pay)*.995; pr=q[e:]/B[e:]; pr=pr/pr[0]; tt=ts[e:]-te
            cross=lambda th: (lambda i: i[0] if len(i) else None)(np.flatnonzero(pr<=th))
            s20=cross(.8); s30=cross(.7)
            for L in LIM:
                r[f't{L}_{dl}']=sell(at(te+L),y)
                for nm,s in (('s20',s20),('s30',s30)):
                    r[f'{nm}_{L}_{dl}']=sell(at(min(te+L,ts[e+s]+3)) if s is not None and s>0 and tt[s]<=L else at(te+L),y)
        r['end']=ts[-1]-t; rows.append(r)
D=pd.DataFrame(rows); D.to_parquet(S+'/people/alert.parquet'); print(len(D),'alerts',round(time.time()-T0),'s | script test: Runner',round(100*D.runner0.mean(),1),'Steady',round(100*D.steady0.mean(),1))
c=lambda x: x.clip(-1,3)
for dl in (3,10):
    print(f'bought {dl} s after the alert; result per trade in % (won / lost half or more)')
    print(pd.DataFrame({nm:{f'{L//60} min' if L>=60 else f'{L} s':f"{100*c(D[f'{k}_{L}_{dl}'] if k!='t' else D[f't{L}_{dl}']).mean():+.1f} ({100*((D[f'{k}_{L}_{dl}'] if k!='t' else D[f't{L}_{dl}'])>0).mean():.0f}/{100*((D[f'{k}_{L}_{dl}'] if k!='t' else D[f't{L}_{dl}'])<=-.5).mean():.0f})" for L in LIM} for nm,k in (('clock only','t'),('clock + stop -20%','s20'),('clock + stop -30%','s30'))}).to_string())
print('per window, clock + stop -20%, 10 s'); print(pd.DataFrame({L:c(D[f's20_{L}_10']).groupby(D.per).mean().mul(100).round(1) for L in LIM}).to_string())
