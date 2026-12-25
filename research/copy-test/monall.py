# Scan alerts on five windows, every coin with 30+ trades. "Impossible" = at the best price after the alert a normal pool would have to hold more than twice the SOL that ever went into the coin.
import sys,json,numpy as np,pandas as pd; S=sys.argv[1]; P=S+'/copy/win'; K=206.9e6*84.99; rows=[]
for p in ('o1','o2','m1','m2','m3'):
    d=f'{P}/{p}'; m=json.load(open(d+'/meta.json')); st=m['starts']; A={n:np.fromfile(f'{d}/{n}.bin',t) for n,t in (('ts','f8'),('buy','u1'),('sol','f8'),('q','f8'),('b','f8'),('amm','u1'))}
    for l in open(d+'/mon-0.jsonl'):
        z=json.loads(l)
        for w in ('strong','pass'):
            if w not in z: continue
            x=z[w]; a,b=st[z['c']],st[z['c']+1]; bad=False
            if x['mx']>=3:
                net=np.cumsum(np.where(A['buy'][a:b]==1,A['sol'][a:b],-A['sol'][a:b])); pr=A['q'][a:b]/A['b'][a:b]; k=(A['ts'][a:b]>z['t0']+x['s'])&(A['amm'][a:b]==1); bad=bool((k&(np.sqrt(K*pr)>2*np.maximum(net,1))&(pr*1e9*m['solusd']>2.5*x['mc'])).any())
            rows.append(dict(per=p,who=w,also='strong' in z,ntr=b-a,bad=bad,runner=x['runner'],steady=x['steady'],mx=x['mx'],crash=x['crash'],mc=x['mc'],score=x.get('score'),gain=x.get('gain'),why=x.get('why')))
D=pd.DataFrame(rows); D.to_parquet(S+'/copy/monall.parquet'); f=lambda z:f"n {len(z):5d} Runner {100*z.runner.mean():+6.1f}% ±{196*z.runner.std()/len(z)**.5:.1f} Steady {100*z.steady.mean():+6.1f}% won {100*(z.runner>0).mean():.0f}% doubled {100*(z.mx>=2).mean():.0f}% crash {100*(z.crash>0).mean():.0f}% lost half+ {100*(z.runner<=-.5).mean():.0f}% 10x {100*(z.mx>=10).mean():.1f}% | "+' '.join(f"{p} {100*z[z.per==p].runner.mean():+.1f}" for p in ('o1','o2','m1','m2','m3'))
T=D[D.who=='strong']; print('all alerts                ',f(T)); G=T[~T.bad]; print('without impossible prices ',f(G)); print('impossible prices',len(T)-len(G),T[T.bad].sort_values('runner',ascending=False).runner.head(6).tolist()); print('coins with 150+ (old way)  ',f(G[G.ntr>=150])); print('listed, never an alert    ',f(D[(D.who=='pass')&~D.also&~D.bad]))
print('by score'); [print('  ',k,f(g)) for k,g in G.groupby('score')]; print('by market cap'); [print('  ',k,f(g)) for k,g in G.groupby(pd.cut(G.mc,[0,8e3,15e3,4e4,1e9]))]; print('by 5 min change'); [print('  ',k,f(g)) for k,g in G.groupby(pd.cut(G.gain,[-1e9,10,30,60,1e9]))]
