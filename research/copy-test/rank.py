# result by rank of the wallet (14-day careful copier average), 40 test days; ranges by days and by wallets
import sys; S=sys.argv[1]; sys.argv=['x',S]; P=S+'/copy'; src=open(P+'/money.py').read(); exec(src[:src.index('for N in (10,20,30):')]); rs=np.random.default_rng(1)
p=picks(1000); p['rk']=p.groupby('d').cumcount()+1; c.register('p',p); z=[]
for st in 'AB': z.append(c.sql(f"select s.*, p.d, p.rk from (select w,id,t,ms3,ms10,ms30,xs3,mc from '{P}/sig/{st}_*.parquet' where (flags&2)=0 and mc<50000 and {gap}) s join p on p.w=s.w and s.t>=p.d*86400 and s.t<(p.d+1)*86400 and (p.d<{day('2026-09-05')})=({st=='A'})").fetchdf())
z=pd.concat(z).sort_values(['t','w']); z=z[z.d>=day('2026-08-23')]; z.to_parquet(P+'/rank.parquet'); days=np.sort(z.d.unique()); f=lambda v:f'{100*v:+5.1f}%'
def boot(q,by,col): 
    g=q.groupby(by)[col].agg(['sum','size']); b=rs.integers(0,len(g),(3000,len(g))); v=g['sum'].to_numpy()[b].sum(1)/g['size'].to_numpy()[b].sum(1); return np.quantile(v,[.025,.975])
for a,b in ((1,5),(6,10),(11,20),(21,30),(31,50),(51,100),(101,200),(201,400),(401,1000),(1,10),(1,30),(1,50),(1,100)):
    q=z[(z.rk>=a)&(z.rk<=b)].drop_duplicates(['d','id']); r=np.sort(q.ms3); A=q.d<day('2026-09-05'); C=q.d>=day('2026-09-22'); d1,w1=boot(q,'d','ms3'),boot(q,'w','ms3'); d2,w2=boot(q,'d','ms10'),boot(q,'w','ms10'); g=q.groupby('d').ms3.sum()
    print(f"rank {a:3d}-{b:<4d} trades {len(q):6d} wallets {q.w.nunique():4d} | 3 s {f(q.ms3.mean())} by days [{f(d1[0])},{f(d1[1])}] by wallets [{f(w1[0])},{f(w1[1])}] | Aug {f(q[A].ms3.mean())} Sep 8-21 {f(q[~A&~C].ms3.mean())} Sep 22+ {f(q[C].ms3.mean())} | 10 s {f(q.ms10.mean())} by wallets [{f(w2[0])},{f(w2[1])}] | 30 s {f(q.ms30.mean())} | no best 1% {f(r[:-max(1,round(.01*len(r)))].mean())} dumped {100*(q.ms3<=-.5).mean():.0f}% green days {100*(g>0).mean():.0f}%")
