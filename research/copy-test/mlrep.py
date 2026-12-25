import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; rs=np.random.default_rng(1)
def rep(lbl,q,days,col='ms3'):
    q=q.assign(ms3=q[col])
    if not len(q): print(lbl,'no trades'); return
    g=q.groupby('d').ms3.agg(['sum','size']).reindex(days,fill_value=0); b=rs.integers(0,len(g),(2000,len(g))); s,c=g['sum'].to_numpy(),g['size'].to_numpy(); ci=np.quantile(s[b].sum(1)/np.maximum(1,c[b].sum(1)),[.025,.975]); r=np.sort(q.ms3.to_numpy()); k=max(1,round(.01*len(r))); bot=(1+q.ms3)*.99/1.01-1
    print(f"{lbl:34s} {len(q):6d} trades {len(q)/len(days):6.0f}/day  avg {100*q.ms3.mean():+6.1f}% [{100*ci[0]:+.0f} to {100*ci[1]:+.0f}] with 1% bot fee {100*bot.mean():+6.1f}% | 1 s {100*q.ms1.mean():+.0f}% 10 s {100*q.ms10.mean():+.0f}% 30 s {100*q.ms30.mean():+.0f}% | median {100*q.ms3.median():+.0f}% won {100*(q.ms3>0).mean():.0f}% dumped on {100*(q.ms3<=-.5).mean():.0f}% | without best 1% {100*r[:-k].mean():+.1f}% | green days {100*(g['sum']>0).mean():.0f}%")
col=sys.argv[2]
for tags in sys.argv[3:]:
    Q={}; D_=[]
    for tag in tags.split('+'):
        o=pd.read_parquet(f'{S}/copy/pred_{tag}.parquet'); H=json.load(open(f'{S}/copy/thr_{tag}.json')); D_+=sorted(o.d.unique())
        for k,h in H.items(): Q.setdefault(k,[]).append(o[o.p>=h].sort_values('t',kind='stable').drop_duplicates(['d','id']))
    print('==',tags,col,name(min(D_)),'-',name(max(D_)))
    for k,v in Q.items(): rep(f'limit for about {k} a day',pd.concat(v),D_,col)
