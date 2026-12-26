# test on REAL trades: every taker fill of the last minute (chain, Nov 28 - Dec 20, 4 coins). Odds from the settlement feed + Binance as known d seconds before the chain time (the match is about 2.4 s before it), mixed with the price of the trade itself.
# Rule learned on Nov 28 - Dec 13 and applied to Dec 16-20; inside the old period learned on odd days, applied to even days and the other way round
import sys; R=sys.argv[1]; d=int(sys.argv[2]); sys.path.insert(0,R+'/src'); import pw; from pw import *
c=duckdb.connect(); c.execute("set threads=1; set memory_limit='3GB'"); T=c.execute(f"select coin,st,floor(sec)::int s,(round((pnl+fee+usd)/z))::int w,sum(usd)/sum(z) q,sum(usd) usd,sum(z) z,sum(pnl) pnl,count(*) n from (select *,round(q,2) qq from '{R}/k/tk.parquet' where q between .01 and .99 and sec between {238+d} and 302) group by 1,2,3,4,qq").fetchdf(); res=json.load(open(R+'/b/res.json')); T=T[T.w.isin([0,1])]
o=[]
for co in ('btc','eth','sol','xrp'):
    x=T[T.coin==co].copy(); st=np.sort(x.st.unique()).astype(np.int64); z,f,b=fairz(co,st); z=np.clip(np.nan_to_num(z),-8,8); i=np.searchsorted(st,x.st.values); s=x.s.values-d; up=np.array([int(res[f'{co}-updown-5m-{a}'][1][0]) if f'{co}-updown-5m-{a}' in res else -1 for a in st])[i]; k=(s>=S0)&(s<S1)&~b[i]&(up>=0); x=x[k]; i=i[k]; s=s[k]; up=up[k]; held=np.where(x.w.values==1,up,1-up); x['zz']=np.where(held==1,1,-1)*z[i,s-S0]; x['held']=held; o.append(x)
X=pd.concat(o,ignore_index=True); X['lq']=L(X.q.values); X['bk']=np.digitize(X.s,[250,257,264,271,278,285,292]); X['old']=X.st<CUT; X['par']=(X.st//86400)%2; X['grp']=np.where(X.coin=='btc','btc','rest'); X['wt']=1/X.groupby(['coin','st','bk']).q.transform('size'); X['p_new']=np.nan; X['p_cv']=np.nan
def logit_w(A,y,w,it=25):
    k=np.zeros(A.shape[1]); k[1]=1
    for _ in range(it): p=1/(1+np.exp(-A@k)); g=A.T@(w*(y-p)); H=(A*(w*p*(1-p))[:,None]).T@A+1e-6*np.eye(A.shape[1]); dk=np.linalg.solve(H,g); k+=dk; 
    return k
kk={}
for (gr,bk),Y in X.groupby(['grp','bk']):
    def fitp(tr):
        best=None
        for sc in (.6,.8,1.,1.2): A=np.c_[np.ones(len(tr)),tr.lq,L(Phi_(tr.zz.values*sc))]; k=logit_w(A,tr.w.values.astype(float),tr.wt.values); p=np.clip(1/(1+np.exp(-A@k)),1e-6,1-1e-6); l=-(tr.wt*(tr.w*np.log(p)+(1-tr.w)*np.log(1-p))).sum(); best=(l,sc,k) if best is None or l<best[0] else best
        return best
    ap=lambda te,b:1/(1+np.exp(-(np.c_[np.ones(len(te)),te.lq,L(Phi_(te.zz.values*b[1]))]@b[2]))); b=fitp(Y[Y.old]); kk[(gr,int(bk))]=(b[1],*b[2].round(2)); te=Y[~Y.old]; X.loc[te.index,'p_new']=ap(te,b)
    for p in (0,1): b=fitp(Y[Y.old&(Y.par!=p)]); te=Y[Y.old&(Y.par==p)]; X.loc[te.index,'p_cv']=ap(te,b)
if d==3: print('scale, constant, weight price, weight own odds:',kk)
def S_(x,cap=100.):
    if not len(x): return ''
    x=x.assign(b5=x.s//5); g=x.groupby(['coin','st','b5','held','w']).agg(u=('usd','sum'),z=('z','sum')).reset_index(); g['p']=g.u/g.z; k=np.minimum(g.u,cap); r=k*((g.w-g.p-fee*g.p*(1-g.p))/g.p); ret=r.sum()/k.sum(); h=pd.DataFrame(dict(r=r,k=k,h=g.st//3600)).groupby('h').sum(); se=np.sqrt(((h.r-ret*h.k)**2).sum())/k.sum(); return f"{100*ret:+.1f}% (t {ret/se:.1f}; {len(g)} bets; all money {100*x.pnl.sum()/x.usd.sum():+.1f}% of ${x.usd.sum()/1e3:.0f}k)"
rows=[]
for lab,part,col in (('old engine',X[X.old],'p_cv'),('new engine Dec 16-20',X[X.st>=1797379200],'p_new')):
    for gr in ('btc','rest'):
        x=part[part.grp==gr]; e=x[col]-x.q-fee*x.q*(1-x.q); rows.append(dict(period=lab,coins=gr,info_age=d,**{'all':S_(x),'edge<0':S_(x[e<0]),'>=1c':S_(x[e>=.01]),'>=2c':S_(x[e>=.02]),'>=3c':S_(x[e>=.03]),'>=5c':S_(x[e>=.05])}))
for r in rows: print(r)
