# plain re-calculation of sim2 (follows lib.mjs line by line) for random signals
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); sys.argv=['drive2.py',sys.argv[2],'0','1',sys.argv[3]]+sys.argv[4:]; import numpy as np,bisect,math,pyarrow.parquet as pq,runpy
g=runpy.run_path(S+'/copy/drive2.py',run_name='x'); load=g['load']; END=g['END']; bk=int(sys.argv[4]); N=int(sys.argv[5]); d=load(bk); z=pq.read_table(f"{S}/copy/sig2/{sys.argv[1]}_{bk:02d}.parquet").to_pydict() if False else pq.read_table(f"{S}/copy/sig2/{sys.argv[1]}_{bk:02d}.parquet").to_pandas()
TIER=[[420,.0125],[1470,.012],[2460,.0115],[3440,.011],[4420,.0105],[9820,.01],[14740,.0095],[19650,.009],[24560,.0085],[29470,.008],[34380,.0075],[39300,.007],[44210,.0065],[49120,.006],[54030,.0055],[98240,.005],[1e99,.003]]
fee=lambda q,b,am: .0125 if not am else next(f for m,f in TIER if q/b*1e9<m)
POL=dict(run=dict(stop=-.25,tp=.4,fr=.5,trail=.25,tf=.4,em=60,en=.15,mx=240),std=dict(stop=-.2,tp=.3,fr=.7,trail=.15,tf=.3,em=45,en=.1,mx=120),quick=dict(stop=-.15,tp=.25,fr=1,mx=15),let=dict(stop=-.5,tp=1.,fr=.5,trail=.5,tf=1.,mx=1440))
W=z['w'].to_numpy(); rs=np.random.default_rng(int(bk)+7); bad=0; tot=0; ids=d['id']
for i in rs.choice(len(z),N,False):
    r=z.iloc[i]; ww=W[i]; lo=int(np.searchsorted(ids,r['id'],'left')); hi=int(np.searchsorted(ids,r['id'],'right')); T=list(np.maximum.accumulate(d['ts'][lo:hi])); am=d['amm'][lo:hi]; by=d['buy'][lo:hi]; so=d['sol'][lo:hi].astype(float); tk=d['tok'][lo:hi].astype(float); q0=d['q'][lo:hi].astype(float); w=d['w'][lo:hi]; m=hi-lo
    Q=[0]*m;B=[0]*m
    for k in range(m):
        if not am[k]: Q[k]=q0[k]; B[k]=30*1.073e9/Q[k]
        else:
            K=206.9e6*84.99; pe=(so[k]*(1-.00625) if by[k] else so[k]/(1-.00625))/tk[k]; b=(tk[k]+math.sqrt(tk[k]**2+4*K/pe))/2; b=b-tk[k] if by[k] else b; b=b if b>0 else 1; B[k]=b;Q[k]=K/b
    P=[Q[k]/B[k] for k in range(m)]
    for k in range(1,m-1):
        if am[k] and am[k-1] and am[k+1]:
            x,y,v=abs(math.log(P[k]/P[k-1])),abs(math.log(P[k+1]/P[k])),abs(math.log(P[k+1]/P[k-1]))
            if x>.08 and y>.08 and v<.03: P[k]=P[k-1];Q[k]=Q[k-1];B[k]=B[k-1]
    at=lambda t: bisect.bisect_right(T,t)-1
    sell=lambda k,x: Q[k]*x/(B[k]+x)*(1-fee(Q[k],B[k],am[k]))*(1-.005)-.001
    def trade(t,p,sd=3):
        e=at(t); f=fee(Q[e],B[e],am[e]); a=.499*(1-f); x0=B[e]*a/(Q[e]+a)*(1-.005); x=x0; got=0; pk=1; tp=False; ex=None; end=min(END,t+p['mx']*60); early=t+p['em']*60 if 'em' in p else 1e300
        for k in range(e+1,m):
            if T[k]>end: break
            r_=P[k]/P[e]
            if not tp and T[k]>early and pk<1+p['en']: ex=early; break
            pk=max(pk,r_)
            if r_<=1+p['stop']: ex=T[k]+sd; break
            if not tp and r_>=1+p['tp']:
                got+=sell(at(T[k]+sd),x0*p['fr']); x-=x0*p['fr']; tp=True
                if x<=x0*1e-9: x=0; break
            if 'trail' in p and tp and pk>=1+p['tf'] and r_<=pk*(1-p['trail']): ex=T[k]+sd; break
        if x>0:
            if ex is None: ex=early if ('em' in p and not tp and pk<1+p['en'] and early<=end) else end
            got+=sell(at(ex),x)
        return got/.5-1
    me=[k for k in range(m) if w[k]==ww]; i0=next(k for k in me if by[k] and so[k]>=.1); t=T[i0]; fs=next((k for k in me if k>i0 and not by[k] and T[k]<=t+86400),None)
    def first(dl):
        te=t+dl; e=at(te); f=fee(Q[e],B[e],am[e]); a=.499*(1-f); x=B[e]*a/(Q[e]+a)*(1-.005); s=next((k for k in range(e+1,m) if P[k]<=.7*P[e]),None); xx=min(T[fs]+dl if fs is not None else 1e300,T[s]+dl if s is not None else 1e300,te+86400,END); return sell(at(max(xx,te)),x)/.5-1
    E={f'run{dl}':trade(t+dl,POL['run']) for dl in (3,10,30)}|{f'std{dl}':trade(t+dl,POL['std']) for dl in (3,10,30)}|{'quick3':trade(t+3,POL['quick']),'let3':trade(t+3,POL['let']),'f3':first(3),'f10':first(10)}|{f'gap{dl}':P[at(t+dl)]/P[i0]-1 for dl in (3,10,30)}
    for k,v in E.items():
        tot+=1
        if abs(v-r[k])>2e-3*max(1,abs(v)): bad+=1; print('differs',i,k,v,r[k])
print(sys.argv[1],bk,'compared',tot,'different',bad)
