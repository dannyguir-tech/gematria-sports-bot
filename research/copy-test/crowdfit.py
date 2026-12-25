# Does "who is buying" make the crash odds better? Six windows, every window predicted by a fit on the other five. At the call only.
import sys,json,glob,numpy as np,pandas as pd; S=sys.argv[1]; P=S+'/copy'
D=pd.read_pickle(S+'/realday/r2-530f.pkl'); D=D[D.s==0]; o=pd.read_parquet(P+'/crowdold.parquet').rename(columns={'kn':'k'}); D=D.merge(o[['c','t','nb5','k','ko']],on='c',how='left')
N=pd.read_pickle(P+'/crowdnew.pkl'); rows=[]
for p in ('n1','n2','n3'):
    for f in glob.glob(f'{P}/win/{p}/r2-531-*.jsonl'):
        for l in open(f):
            z=json.loads(l)
            for r in z['rows']:
                if r['s']==0: rows.append({**{k:v for k,v in r.items() if k not in ('checks','why','hard')},'per':p,'ci':z['c']})
X=pd.DataFrame(rows).merge(N[['per','ci','t','nb5','p_seen15','p_old_seen15']],on=['per','ci']).rename(columns={'p_seen15':'k','p_old_seen15':'ko'}); A=pd.concat([D,X],ignore_index=True,join='inner').sort_values(['per','t']).reset_index(drop=True)
A=A[(A.v5>=5000)&(A.mc>=10000)&(A.dev<50)&A.odds.notna()].copy(); A['y']=(A.crash>0)*1.; A['half']=(A.runner<=-.5)*1.
for k,n in (('k','r'),('ko','ro')):
    A['sh']=np.where(A.nb5>=10,A[k]/A.nb5.clip(lower=1),np.nan); us=A.groupby('per').sh.transform(lambda s:s.rolling(100,min_periods=20).median().shift(1)); A[n]=A.sh/us
def auc(p,y): r=pd.Series(p).rank().to_numpy(); y=np.asarray(y)>0; n1=y.sum(); n0=len(y)-n1; return (r[y].sum()-n1*(n1+1)/2)/(n1*n0)
print('calls',A.groupby('per').size().to_dict()); W=('sep','oct','oct15','n1','n2','n3'); print('CHECK of the 5.3 crash odds on the three new windows: said -> real')
for p in W: q=A[A.per==p]; print(f'  {p:6s} ranks right {auc(q.odds,q.y):.2f}',' '.join(f"{g.odds.mean():.0f}->{100*g.y.mean():.0f}% ({len(g)})" for _,g in q.groupby(pd.cut(q.odds,[0,30,45,60,75,90,101]))))
q=A[A.r.notna()].copy(); L=np.log(q.odds.clip(1,99)/(100-q.odds.clip(1,99))).to_numpy()
B=[0,.2,.4,.6,.8,1.2,1.6,99]; print('share compared with usual: crash real / said by 5.3, lost half+, Runner, doubled first')
for n in ('r','ro'):
    for iv,g in q.groupby(pd.cut(q[n],B,right=False)): print(f'  {n:3s} {str(iv):12s} n {len(g):4d} crash {100*g.y.mean():3.0f}% said {g.odds.mean():3.0f}% | lost half+ {100*g.half.mean():3.0f}% Runner {100*g.runner.mean():+5.1f}% doubled {100*(g.race==1).mean():3.0f}% |',' '.join(f"{100*g[g.per==p].y.mean():.0f}" for p in W))
def fit(Z,y,l2=1.):
    Z=np.column_stack([np.ones(len(Z)),Z]); b=np.zeros(Z.shape[1]); R=np.eye(len(b))*l2; R[0,0]=0
    for _ in range(60):
        p=1/(1+np.exp(-Z@b)); d=np.linalg.solve((Z*(p*(1-p))[:,None]).T@Z+R,Z.T@(y-p)-R@b); b+=d
        if abs(d).max()<1e-7: break
    return b
for n in ('r','ro'):
    F=np.column_stack([L]+[((q[n]>=a)&(q[n]<b)).to_numpy(float) for a,b in ((0,.4),(.4,.7),(1.3,99))]); y=q.y.to_numpy(); per=q.per.to_numpy(); out=np.zeros(len(q)); base=np.zeros(len(q))
    for p in W:
        te=per==p; b=fit(F[~te],y[~te]); out[te]=1/(1+np.exp(-(b[0]+F[te]@b[1:]))); b=fit(F[~te][:,:1],y[~te]); base[te]=1/(1+np.exp(-(b[0]+F[te][:,:1]@b[1:])))
    print(n,'weights',np.round(fit(F,y),2),'| ranks crash right: before',' '.join(f'{auc(base[per==p],y[per==p]):.3f}' for p in W),'| with who is buying',' '.join(f'{auc(out[per==p],y[per==p]):.3f}' for p in W)); h=q.half.to_numpy(); print('   ranks "lost half+" right: before',' '.join(f'{auc(base[per==p],h[per==p]):.3f}' for p in W),'| with',' '.join(f'{auc(out[per==p],h[per==p]):.3f}' for p in W))
    for lab,s in (('before',base),('with',out)):
        hi=s>=.75; lo=s<.3; print(f'   {lab:6s} 75%+: n {hi.sum()} crash {100*y[hi].mean():.0f}% lost half+ {100*h[hi].mean():.0f}% Runner {100*q.runner[hi].mean():+.1f}% | 30-75%: n {(~hi&~lo).sum()} crash {100*y[~hi&~lo].mean():.0f}% lost half+ {100*h[~hi&~lo].mean():.0f}% Runner {100*q.runner[~hi&~lo].mean():+.1f}% | under 30%: n {lo.sum()} crash {100*y[lo].mean():.0f}% lost half+ {100*h[lo].mean():.0f}% Runner {100*q.runner[lo].mean():+.1f}%')
q.to_pickle(P+'/crowdfit.pkl')
