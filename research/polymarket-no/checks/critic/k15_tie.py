# how strongly did losses come together in reality? spread of losses by broad block x quarter, and the model's spread for several strengths
exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
sys.path.insert(0,CH+'luck'); from themes import fine,broad
from scipy.stats import norm
S=loadall(); now=S['T1b'][3]; M,Z,T=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')]); W=first(signals(M,Z,T,now,mode='once',step='proof'),M,T,now); W['imp']=1-W['last']; W['lost']=W.pay<.5; W['fine']=[fine(q,e) for q,e in zip(W.q,W.ev)]; W['broad']=[broad(f) if broad(f) else f for f in W.fine]; W['qu']=(W.close//(91*DAY)).astype(int); W['mo']=(W.close//(30.4*DAY)).astype(int)
print(W.broad.value_counts().head(10).to_dict()); k=W.lost.sum()/W.imp.sum(); print('all first signals',len(W),'lost',int(W.lost.sum()),'implied',round(W.imp.sum(),1),'ratio',round(k,2)); p=np.clip(k*W.imp.values,1e-7,.99); th=norm.ppf(p)
def spread(l,g): r=l-p; G=np.bincount(g,r); return (G**2).sum()/(p*(1-p)).sum()
rng=np.random.default_rng(2)
for nm,key in (('broad block x quarter',W.broad+'|'+W.qu.astype(str)),('fine theme x month',W.fine+'|'+W.mo.astype(str)),('quarter',W.qu.astype(str)),('scheduled end day',(W.end//DAY).astype(int).astype(str))):
    g=pd.factorize(key)[0]; m=pd.factorize(W.qu)[0]; a=spread(W.lost.values.astype(float),g); out=[]
    for rt,rm in ((0,0),(.1,.02),(.25,.05),(.4,.1)):
        gb=pd.factorize(W.broad+'|'+W.qu.astype(str))[0]; s=[]
        for _ in range(400): z=math.sqrt(rt)*rng.standard_normal(gb.max()+1)[gb]+math.sqrt(rm)*rng.standard_normal(m.max()+1)[m]+math.sqrt(1-rt-rm)*rng.standard_normal(len(W)); s.append(spread((z<th).astype(float),g))
        out.append(f'strength {rt}/{rm}: {np.mean(s):.2f} (5-95%: {np.percentile(s,5):.2f}..{np.percentile(s,95):.2f}, share at or below the real one {np.mean(np.array(s)<=a):.2f})')
    print(f'{nm:24s} real spread {a:.2f} (1 = losses independent) | '+' | '.join(out))
q=W.groupby('qu').agg(n=('lost','size'),lost=('lost','sum'),implied=('imp','sum')); q.index=[time.strftime('%Y-%m',time.gmtime(i*91*DAY)) for i in q.index]; q['ratio']=q.lost/q.implied; print(q.round(2).T.to_string())
