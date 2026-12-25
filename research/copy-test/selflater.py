# Is the reading still worth something later on the same page? One pass in time order, every 3rd call opened; known list frozen when the page opens; share read again at later moments.
import sys,json,glob,numpy as np,pandas as pd
from collections import Counter,deque,defaultdict
S=sys.argv[1]; P=S+'/copy'; ALL=pd.read_pickle(P+'/crowdnew.pkl'); G=defaultdict(dict); ss=Counter()
for p in ('n1','n2','n3'):
    for f in glob.glob(f'{P}/win/{p}/r2-531-*.jsonl'):
        for l in open(f):
            z=json.loads(l)
            for r in z['rows']: G[(p,z['c'])][r['s']]=r; ss[r['s']]+=1
print('moments',sorted(ss.items())[:14]); res=[]
for tag in ('n1','n2','n3'):
    d=f'{P}/win/{tag}'; m=json.load(open(d+'/meta.json')); A={n:np.fromfile(f'{d}/{n}.bin',t) for n,t in (('ts','f8'),('buy','u1'),('wi','i4'))}; st=m['starts']; N=ALL[ALL.per==tag].sort_values('t')
    def look(ci,t):
        a,b=st[ci],st[ci+1]; ts=A['ts'][a:b]; k=np.searchsorted(ts,t+1e-6,'right'); j=max(np.searchsorted(ts,t-330,'right'),k-200); return np.unique(A['wi'][a+j:a+k][A['buy'][a+j:a+k]==1])
    for off in range(3):
        seen=Counter(); hist=deque(maxlen=100); n=0
        for ci,t in list(zip(N.ci.astype(int),N.t))[off::3]:
            w=look(ci,t); us=np.median(hist) if len(hist)>=20 else np.nan; first=np.nan
            for s,r in sorted(G[(tag,ci)].items()):
                v=look(ci,t+s); 
                if len(v)<10: continue
                sh=sum(seen[x]>=2 for x in v)/len(v); q=sh/us if us>0 else np.nan
                if s==0: first=q; hist.append(sh)
                if q==q: res.append((tag,s,q,first,r['mode'],r['kind'],r['runner'],(r['crash']>0)*1.,r['race']))
            seen.update(w.tolist()); n+=1
R=pd.DataFrame(res,columns='per s q first mode kind runner crash race'.split()); R['half']=R.runner<=-.5
for s,g in R[R['mode']=='clear'].groupby('s'):
    a,b=g[g.q<.6],g[g.q>=.6]
    if len(a)<30: continue
    print(f"  {s:5d} s after the call, blue: now strangers {len(a):4d} lost half+ {100*a.half.mean():3.0f}% crash {100*a.crash.mean():3.0f}% avg {100*a.runner.mean():+5.1f}% | not {len(b):4d} lost half+ {100*b.half.mean():3.0f}% crash {100*b.crash.mean():3.0f}% avg {100*b.runner.mean():+5.1f}% || strangers at the first look {100*g[g['first']<.6].half.mean():3.0f}% vs {100*g[g['first']>=.6].half.mean():3.0f}% || by window "+' '.join(f"{100*a[a.per==p].half.mean():.0f}/{100*b[b.per==p].half.mean():.0f}" for p in ('n1','n2','n3')))
