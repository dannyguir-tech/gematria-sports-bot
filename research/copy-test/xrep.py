import sys,pickle,glob; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; st=sys.argv[2]; R={}; rs=np.random.default_rng(1)
for f in glob.glob(f'{S}/copy/x_{st}_*.pkl'):
    for k,v in pickle.load(open(f,'rb')).items(): R.setdefault(k,[]).extend(v)
days=sorted({d for v in R.values() for d,_ in v}); B=rs.integers(0,len(days),(1000,len(days))); out=[]
for (nm,N,e,lim,K),v in R.items():
    m={d:x for d,x in v}; s=np.array([m.get(d,np.zeros(0)).sum() for d in days],float); c=np.array([len(m.get(d,())) for d in days]); 
    if c.sum()<100: continue
    x=np.concatenate([y for y in m.values()]); ci=np.quantile(s[B].sum(1)/np.maximum(1,c[B].sum(1)),[.025,.975]); k=max(1,round(.01*len(x))); y=np.sort(x)
    out.append(dict(system=nm,N=N,wallets_in=K,sell=e,limit='-' if lim==9 else f'{100*lim:.0f}%',trades=len(x),perday=len(x)/len(days),avg=x.mean(),lo=ci[0],hi=ci[1],median=np.median(x),won=(x>0).mean(),dumped=(x<=-.5).mean(),no_top1=y[:-k].mean(),green=(s>0).mean()))
r=pd.DataFrame(out); r.to_csv(f'{S}/copy/x_{st}.csv',index=False); print(st,name(days[0]),'-',name(days[-1]),len(days),'days; versions with 100+ trades:',len(r),'| average above 0:',(r.avg>0).sum(),'| low end above 0:',(r.lo>0).sum(),'| above 0 also without the best 1%:',(r.no_top1>0).sum())
pd.set_option('display.width',260); pd.set_option('display.max_colwidth',60)
def show(q,n):
    q=q.head(n).copy()
    for z in ('avg','lo','hi','median','no_top1'): q[z]=q[z].map(lambda v:f'{100*v:+.1f}%')
    for z in ('won','dumped','green'): q[z]=q[z].map(lambda v:f'{100*v:.0f}%')
    q.perday=q.perday.round(0).astype(int); print(q.to_string(index=False))
print('\nbest by average'); show(r.sort_values('avg',ascending=False),18); print('\nbest by the low end of the range'); show(r.sort_values('lo',ascending=False),18); print('\nbest without the best 1% of trades'); show(r.sort_values('no_top1',ascending=False),14)
print('\naverage of all versions by way to sell (one wallet, no limit, N=100):'); g=r[(r.wallets_in==1)&(r.limit=='-')&(r.N==100)]; print((100*g.pivot_table(index='system',columns='sell',values='avg')[['ms3','ms10','ms30','f3','run3','run10','run30','std3','std30','quick3','let3']]).round(1).to_string())
print('\nseveral winners in the same coin (N=300):'); g=r[(r.N==300)&(r.wallets_in>1)&(r.sell.isin(['run3','run30','std3','let3','quick3']))]; print((100*g.pivot_table(index='system',columns=['sell','wallets_in'],values='avg')).round(1).to_string())
