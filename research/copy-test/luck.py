import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; z=pd.read_parquet(P+'/rank.parquet'); z=z[z.d>=day('2026-09-08')].sort_values(['t','w']); rs=np.random.default_rng(4); f=lambda v:f'{100*v:+.1f}%'
def boot(q,by,col): g=q.groupby(by)[col].agg(['sum','size']); b=rs.integers(0,len(g),(4000,len(g))); v=g['sum'].to_numpy()[b].sum(1)/g['size'].to_numpy()[b].sum(1); return v
print('29 days the rule had never seen (Sep 8 - Oct 6), coins above 50,000 SOL left out')
for a,b in ((1,10),(11,30),(1,20),(1,30),(1,50),(1,100)):
    q=z[(z.rk>=a)&(z.rk<=b)].drop_duplicates(['d','id']); s=f'rank {a}-{b}: trades {len(q)}, wallets {q.w.nunique()}'
    for c in ('ms3','ms10','ms30'): v,w=boot(q,'d',c),boot(q,'w',c); s+=f" | {c[2:]} s {f(q[c].mean())} days [{f(np.quantile(v,.025))},{f(np.quantile(v,.975))}] wallets [{f(np.quantile(w,.025))},{f(np.quantile(w,.975))}] after 1%/side bot fee {f((1+q[c].mean())*.99/1.01-1)} chance of being above 0 after that fee {100*((1+w)*.99/1.01-1>0).mean():.0f}%"
    g=q.groupby('d').ms3.sum(); print(s,f'| green days {100*(g>0).mean():.0f}% dumped {100*(q.ms3<=-.5).mean():.0f}% won {100*(q.ms3>0).mean():.0f}%')
G=[]
for a in range(1,1000,10):
    q=z[(z.rk>=a)&(z.rk<a+10)].drop_duplicates(['d','id']); G.append((a,len(q),q.ms3.mean(),q.ms10.mean(),q.ms3.clip(upper=3).mean()))
G=pd.DataFrame(G,columns=['from','n','m3','m10','k3']); print('groups of 10 wallets, first 20 groups (3 s):',[f(v) for v in G.m3.head(20)]); 
for c in ('m3','m10','k3'): v=G[c].to_numpy(); print(c,'top 10 group:',f(v[0]),'| place among the first 20 groups:',1+(v[1:20]>v[0]).sum(),'| among all 100 groups:',1+(v[1:]>v[0]).sum(),'| spread of groups 2-20: mean',f(v[1:20].mean()),'sd',f(v[1:20].std()))
q=z[z.rk<=10].drop_duplicates(['d','id']); t=q.groupby('w').agg(n=('ms3','size'),days=('d','nunique'),s=('ms3','sum'),m=('ms3','mean')).sort_values('s',ascending=False); print('share of the wallets with a positive total:',round((t.s>0).mean(),2),'| of total',round(t.s.sum(),1),'x: best wallet',round(t.s.iloc[0],1),'best 3',round(t.s.iloc[:3].sum(),1),'| best 5 trades',round(q.ms3.nlargest(5).sum(),1),'best 10',round(q.ms3.nlargest(10).sum(),1),'of',len(q)); print(t.head(8).round(2).to_string())
print('picked wallets: days in the top 10'); d=z[z.rk<=10].groupby('w').d.nunique(); print(d.describe().round(1).to_dict())
