# The version for the script: page = the last 200 trades at most, and at most 5.5 minutes back; read once per coin, then learn. Which limit, how many pages first, and how strong a sign?
import sys,json,glob,numpy as np,pandas as pd
from collections import Counter,deque
S=sys.argv[1]; P=S+'/copy'; ALL=pd.read_pickle(P+'/crowdnew.pkl'); G=[]
for p in ('n1','n2','n3'):
    for f in glob.glob(f'{P}/win/{p}/r2-531-*.jsonl'):
        for l in open(f):
            z=json.loads(l)
            for r in z['rows']:
                if r['s']==0: G.append((p,z['c'],r['odds'],(r['crash']>0)*1.,(r['runner']<=-.5)*1.,r['runner'],r['steady'],r['kind'],r['mode'],(r['race']==1)*1.))
F=pd.DataFrame(G,columns='per ci odds y half runner steady kind mode dbl'.split())
def pages(tag,maxn):
    d=f'{P}/win/{tag}'; m=json.load(open(d+'/meta.json')); A={n:np.fromfile(f'{d}/{n}.bin',t) for n,t in (('ts','f8'),('buy','u1'),('wi','i4'),('sol','f8'))}; st=m['starts']; N=ALL[ALL.per==tag].sort_values('t'); out=[]
    for ci,t in zip(N.ci,N.t):
        a,b=st[int(ci)],st[int(ci)+1]; ts=A['ts'][a:b]; k=np.searchsorted(ts,t+1e-6,'right'); j=max(np.searchsorted(ts,t-330,'right'),k-maxn); w=A['wi'][a+j:a+k][(A['buy'][a+j:a+k]==1)]; out.append((int(ci),t,np.unique(w)))
    return out
res=[]
for maxn in (200,600):
    for tag in ('n1','n2','n3'):
        pg=pages(tag,maxn); q=F[F.per==tag].drop_duplicates('ci').set_index('ci')
        for step in (1,3,6,12,24):
            for off in range(min(step,6)):
                seen=Counter(); hist=deque(maxlen=100); n=0
                for ci,t,w in pg[off::step]:
                    if len(w)>=10:
                        sh=sum(seen[x]>=2 for x in w)/len(w); us=np.median(hist) if len(hist)>=20 else np.nan; r=sh/us if us>0 else np.nan; hist.append(sh)
                        if ci in q.index: z=q.loc[ci]; res.append((maxn,tag,step,off,n,len(w),sh,us,r,z.odds,z.y,z.half,z.runner,z.steady,z.kind,z['mode'],z.dbl))
                    n+=1; seen.update(w.tolist())
R=pd.DataFrame(res,columns='maxn per step off n nb sh us r odds y half runner steady kind mode dbl'.split()); R.to_pickle(P+'/selflearn2.pkl'); W=('n1','n2','n3')
for maxn in (200,600):
    B=R[(R.maxn==maxn)&(R['mode']=='clear')&R.r.notna()]; print('page = last',maxn,'trades, blue calls',len(B)); print(' by share compared with usual:',' | '.join(f"{iv.left}-{iv.right}: n {len(g)} half {100*g.half.mean():.0f}% crash {100*g.y.mean():.0f}% avg {100*g.runner.mean():+.0f}%" for iv,g in B.groupby(pd.cut(B.r,[-1,.2,.4,.6,.8,1.2,1.6,99]))))
    for lim in (.5,.6,.7):
        print('  limit',lim,' || '.join(f"{a}-{b} pages: {len(s)} of {len(z)}, half {100*s.half.mean():.0f}% vs {100*o.half.mean():.0f}% ["+' '.join(f"{100*s[s.per==p].half.mean():.0f}/{100*o[o.per==p].half.mean():.0f}" for p in W)+']' for a,b in ((20,60),(60,150),(150,400),(400,1500)) for z in [B[(B.n>=a)&(B.n<b)]] for s,o in [(z[z.r<lim],z[z.r>=lim])]))
B=R[(R.maxn==200)&R.r.notna()&R.odds.notna()]; L=np.log(B.odds.clip(1,99)/(100-B.odds.clip(1,99))); 
from math import exp
def fit(X,y,off):
    b=np.zeros(X.shape[1])
    for _ in range(50):
        p=1/(1+np.exp(-(off+X@b))); d=np.linalg.solve((X*(p*(1-p))[:,None]).T@X+np.eye(len(b))*1e-3,X.T@(y-p)); b+=d
    return b
for nm,m in (('all',np.ones(len(B),bool)),('not one team',(B.kind!='team').to_numpy())):
    X=np.column_stack([(B.r<.6),(B.r>=.6)]).astype(float)[m]; print('points to add to the crash odds (strangers, others):',nm,np.round(fit(X,B.y.to_numpy()[m],L.to_numpy()[m]),2),'| by window',[np.round(fit(X[(B.per==p).to_numpy()[m]],B.y.to_numpy()[m][(B.per==p).to_numpy()[m]],L.to_numpy()[m][(B.per==p).to_numpy()[m]]),2).tolist() for p in W])
T=B[(B.step==1)&(B.n>=100)]; print('one pass over all calls after 100 pages, by verdict'); print(T.assign(st=T.r<.6).groupby(['mode','kind','st'],dropna=False).agg(n=('half','size'),half=('half','mean'),crash=('y','mean'),runner=('runner','mean'),steady=('steady','mean'),dbl=('dbl','mean')).round(3).to_string())
