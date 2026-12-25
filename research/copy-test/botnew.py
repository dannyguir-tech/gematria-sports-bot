import sys,json,glob,numpy as np,pandas as pd; S=sys.argv[1]; P=S+'/copy/win'; rows=[]
for p in ('m1','m2','m3'):
    st=json.load(open(f'{P}/{p}/meta.json'))['starts']
    for l in open(f'{P}/{p}/bot-0.jsonl'):
        z=json.loads(l)
        for k in ('bot','first','rand'):
            if k in z: rows.append(dict(z[k],who=k,per=p,ntr=st[z['c']+1]-st[z['c']]))
D=pd.DataFrame(rows); f=lambda z:f"n {len(z):5d} Runner {100*z.runner.mean():+5.1f}% ±{196*z.runner.std()/len(z)**.5:.1f} Steady {100*z.steady.mean():+5.1f}% fast {100*z.runnerF.mean():+5.1f}% won {100*(z.runner>0).mean():.0f}% lost half+ {100*(z.runner<=-.5).mean():.0f}% | "+' '.join(f"{100*z[z.per==p].runner.mean():+.1f}" for p in ('m1','m2','m3'))
for k in ('bot','first','rand'): q=D[D.who==k]; print(k,'all coins with 30+ trades',f(q)); print('    only coins that ended with 150+ (as in the old test)',f(q[q.ntr>=150]),'| share of trades under 150:',round((q.ntr<150).mean(),3))
