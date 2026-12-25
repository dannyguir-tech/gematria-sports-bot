import sys,pickle; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; rs=np.random.default_rng(1); R={}
for k in range(3):
    for d,key,N,x,w in pickle.load(open(f'{S}/copy/sens_{k}.pkl','rb')): R.setdefault((key,N),{})[d]=(x,w)
PER={'Aug 23-Sep 2':(day('2026-08-23'),day('2026-09-02')),'Sep 8-21':(day('2026-09-08'),day('2026-09-21')),'Sep 22-Oct 6':(day('2026-09-22'),day('2026-10-06'))}
def st(m,a,b,j): 
    v=[m[d][0][:,j] for d in m if a<=d<=b]; return (np.concatenate(v).mean() if v and sum(map(len,v)) else np.nan)
rows=[]
for (key,N),m in R.items():
    al=[d for d in m if d>=PER['Aug 23-Sep 2'][0]]; s=np.array([m[d][0][:,1].sum() for d in al]); s10=np.array([m[d][0][:,2].sum() for d in al]); c=np.array([len(m[d][0]) for d in al]); b=rs.integers(0,len(al),(2000,len(al))); f=lambda s:np.quantile(s[b].sum(1)/c[b].sum(1),[.025,.975]); x=np.concatenate([m[d][0] for d in al]); g=np.sort(x[:,1]); w=np.concatenate([m[d][1] for d in al]); t=pd.DataFrame({'w':w,'v':x[:,1]}).groupby('w').v.sum().sort_values(ascending=False); q=pd.DataFrame({'w':w,'v':x[:,1]}); 
    rows.append(dict(look=key[0],minsig=key[1],mindays=key[2],shrink=key[3],N=N,trades=len(x),**{f'3s {p}':st(m,*ab,1) for p,ab in PER.items()},all3=x[:,1].mean(),lo3=f(s)[0],hi3=f(s)[1],**{f'10s {p}':st(m,*ab,2) for p,ab in PER.items()},all10=x[:,2].mean(),lo10=f(s10)[0],hi10=f(s10)[1],all30=x[:,3].mean(),no1=g[:-max(1,round(.01*len(g)))].mean(),no3w=q[~q.w.isin(t.index[:3])].v.mean(),green=(s>0).mean()))
r=pd.DataFrame(rows); r.to_csv(S+'/copy/sens.csv',index=False); p=r.copy()
for z in p.columns[6:]: p[z]=p[z].map(lambda v:f'{100*v:+.0f}' if v==v else '-')
pd.set_option('display.width',250); print('per trade after costs in %, coins above 50,000 SOL cap left out'); print('THE RULE (14 days, 40 signals, 9 days, 20):'); q=p[(p.look==14)&(p.minsig==40)&(p['shrink']==20)]; print(q.sort_values('N').to_string(index=False))
print('\nother settings, N=10:'); print(p[(p.N==10)].sort_values(['look','minsig','shrink'],key=lambda s:s.astype(str)).to_string(index=False)); print('\nN=30:'); print(p[(p.N==30)].sort_values(['look','minsig','shrink'],key=lambda s:s.astype(str)).to_string(index=False))
