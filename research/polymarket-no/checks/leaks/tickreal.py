"what was the price step at the decision: small single prints of No between 90 and 96 cents in the 7 days before each decision, are they on whole cents"
exec(open('/work/mm/v2_check/leaks/base.py').read())
A=pd.read_pickle(OUT+'allbets3.pkl'); X=pd.read_pickle(OUT+'localtapes.pkl'); X=X[X.src.isin(['tape_c0','tape_long','tape_conf','tape_new'])]; X['pn']=np.where(X.oi==1,X.px,1-X.px); X['c']=X.px*X.sz; d=dict(tuple(X[X.mid.isin(set(A.market))].groupby('mid')))
R=pickle.load(open(OUT+'tapes15.pkl','rb'))
for i,(rows,ok) in R.items(): f=pd.DataFrame(rows); d[i]=pd.DataFrame(dict(ts=f.timestamp,pn=np.where(f.outcome_index==1,f.price,1-f.price),c=f.price*f['size']))
o=[]
for r in A.itertuples():
    z=d.get(r.market)
    if z is None: continue
    z=z[(z.ts<=r.D)&(z.ts>r.D-7*86400)&(z.pn>=.90)&(z.pn<=.955)&(z.c<100)]
    if len(z)<3: continue
    on=(abs(z.pn*100-(z.pn*100).round())<1e-6).mean(); o.append((r.set,r.p,len(z),on))
o=pd.DataFrame(o,columns='set p n on'.split()); print(len(o),'bets with 3+ small prints'); o['step']=np.where(o.on>=.9,'1 cent',np.where(o.on<=.5,'0.1 cent','mixed')); print(o.groupby(['set','step']).size().unstack(fill_value=0).to_string()); q=o[o.p<.96]; print('limit below 96c:',q.step.value_counts().to_dict(),'share of prints on whole cents',round((q.on*q.n).sum()/q.n.sum(),3))
# the same with all prints of 100+ in the stored tapes of every bet: share on whole cents by set
for t in SETS:
    T=SETS[t][2]; k=[];n=0
    for r in run(t).itertuples():
        tt,bn,pn=T[r.market][:3]; m=(tt<=r.D)&(tt>r.D-7*86400)&(pn>=.90)&(pn<=.955); v=pn[m]
        if len(v)>=3: k.append((abs(v*100-np.round(v*100))<1e-6).mean())
    k=np.array(k); print(t,'bets with 3+ prints of 100+ in the band in the last 7 days',len(k),'whole-cent share: 90%+ in',int((k>=.9).sum()),'50-90% in',int(((k<.9)&(k>.5)).sum()),'under 50% in',int((k<=.5).sum()))
