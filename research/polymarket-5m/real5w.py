# test on REAL trades with Binance-only odds: rule learned on the chain fills of Nov 28 - Dec 13, applied unchanged to Dec 16-20 (chain fills) and Dec 21-25 (public data API, never looked at before). d = age of the information in seconds at chain time (the match is about 2.4 s before chain time)
import json,sys,glob; R=sys.argv[1]; d=int(sys.argv[2]); sys.path.insert(0,R+'/src'); import pw; from pw import *
CO=sys.argv[3].split(','); c=duckdb.connect(); c.execute("set threads=1; set memory_limit='3GB'"); res=json.load(open(R+'/b/res.json'))
T=c.execute(f"select coin,st,floor(sec)::int s,(round((pnl+fee+usd)/z))::int w,sum(usd)/sum(z) q,sum(usd) usd,sum(z) z,count(*) n from (select *,round(q,2) qq from '{R}/k/tk.parquet' where q between .01 and .99 and sec between {238+d} and 302 and coin in ({','.join(repr(x) for x in CO)})) group by 1,2,3,4,qq").fetchdf(); T=T[T.w.isin([0,1])]; T['upwin']=[int(res[f'{a}-updown-5m-{b}'][1][0]) if f'{a}-updown-5m-{b}' in res else -1 for a,b in zip(T.coin,T.st)]; T=T[T.upwin>=0]; T['held']=np.where(T.w==1,T.upwin,1-T.upwin)
N=[]
for co in CO:
    F=glob.glob(f'{R}/k/api2/t_{co}_*.parquet')
    if F: N.append(c.execute(f"select '{co}' coin,st,sec::int s,(up=upwin)::int w,sum(q*z)/sum(z) q,sum(q*z) usd,sum(z) z,count(*) n,any_value(upwin) upwin,up held from (select *,round(q,2) qq from read_parquet('{R}/k/api2/t_{co}_*.parquet') where q between .01 and .99 and sec between {238+d} and 302) group by st,sec,up,upwin,qq").fetchdf())
X=pd.concat([T]+N,ignore_index=True); o=[]
for co in CO:
    x=X[X.coin==co].copy(); st=np.sort(x.st.unique()).astype(np.int64); b=np.load(f'{R}/bn/{co.upper()}_all.npy'); o0=int(b[0,0]); n=int(b[-1,0])-o0+400; P=np.full(n,np.nan); P[(b[:,0]-o0).astype(np.int64)+1]=b[:,1]; fr=pd.Series(P).ffill(); P=fr.bfill().values; cs=np.concatenate([[0],np.cumsum(P)]); d5=np.zeros(n); d5[5:]=np.log(P[5:]/P[:-5])**2/5; c5=np.concatenate([[0],np.cumsum(d5)])
    ok=(st-o0>2000)&(st+300<b[-1,0]); st=st[ok]; sec=np.arange(S0,S1); t=st[:,None]+sec[None,:]-o0; T_=(st+300-o0)[:,None]; i=st-o0; K=(cs[i+1]-cs[i-59])/60; S=P[t]; a=T_-59; done=np.where(t>=a,cs[t+1]-cs[np.minimum(a,t+1)],0.); cnt=np.clip(t-a+1,0,60); e=(done+S*(60-cnt))/60; v=lambda Q:(c5[t+1]-c5[t+1-Q])/Q; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-13))*S; u=np.maximum(60-cnt,3).astype(float); V=np.where(cnt>0,u**3/(3*3600.),(T_-t)-60+20.); z=np.clip((e-K[:,None])/(sg*np.sqrt(V)),-8,8)
    x=x[x.st.isin(st)]; ii=np.searchsorted(st,x.st.values); s=x.s.values-d; k=(s>=S0)&(s<S1); x=x[k]; ii=ii[k]; s=s[k]; x['zz']=np.where(x.held==1,1,-1)*z[ii,s-S0]; o.append(x)
    if d==3: E=(cs[st+300-o0+1]-cs[st+300-o0-59])/60; uw=x.drop_duplicates('st').set_index('st').upwin.reindex(st).values; print(co,'Binance alone names the winner',round(100*np.nanmean((E>=K)==uw),1),'%')
X=pd.concat(o,ignore_index=True); X['lq']=L(X.q.values); X['bk']=np.digitize(X.s,[250,257,264,271,278,285,292]); X['old']=X.st<CUT; X['grp']=np.where(X.coin=='btc','btc','rest'); X['wt']=1/X.groupby(['coin','st','bk']).q.transform('size'); X['p']=np.nan
def logit_w(A,y,w,it=25):
    k=np.zeros(A.shape[1]); k[1]=1
    for _ in range(it): p=1/(1+np.exp(-A@k)); g=A.T@(w*(y-p)); H=(A*(w*p*(1-p))[:,None]).T@A+1e-6*np.eye(A.shape[1]); k+=np.linalg.solve(H,g)
    return k
W=[]
for (gr,bk),Y in X.groupby(['grp','bk']):
    tr=Y[Y.old]; best=None
    for sc in (.4,.6,.8,1.,1.2): A=np.c_[np.ones(len(tr)),tr.lq,L(Phi_(tr.zz.values*sc))]; k=logit_w(A,tr.w.values.astype(float),tr.wt.values); p=np.clip(1/(1+np.exp(-A@k)),1e-6,1-1e-6); l=-(tr.wt*(tr.w*np.log(p)+(1-tr.w)*np.log(1-p))).sum(); best=(l,sc,k) if best is None or l<best[0] else best
    W.append(dict(d=d,coins=gr,block=int(bk),scale=best[1],const=round(float(best[2][0]),5),price=round(float(best[2][1]),5),odds=round(float(best[2][2]),5)))
    X.loc[Y.index,'p']=1/(1+np.exp(-(np.c_[np.ones(len(Y)),Y.lq,L(Phi_(Y.zz.values*best[1]))]@best[2])))
X['e']=X.p-X.q-fee*X.q*(1-X.q); json.dump(W,open(f'{R}/k/w5_{d}.json','w'))
def S_(x,cap=100.):
    if len(x)<5: return '-'
    g=x.assign(b5=x.s//5).groupby(['coin','st','b5','held','w']).agg(u=('usd','sum'),z=('z','sum')).reset_index(); g['p']=g.u/g.z; k=np.minimum(g.u,cap); r=k*((g.w-g.p-fee*g.p*(1-g.p))/g.p); ret=r.sum()/k.sum(); h=pd.DataFrame(dict(r=r,k=k,h=g.st//3600)).groupby('h').sum(); se=np.sqrt(((h.r-ret*h.k)**2).sum())/k.sum(); pn=(x.z*(x.w-x.q-fee*x.q*(1-x.q))).sum(); return f"{100*ret:+.1f}% (t {ret/se:.1f}; {len(g)}; all {100*pn/x.usd.sum():+.1f}% of ${x.usd.sum()/1e3:.0f}k)"
for lab,part in (('Nov 28-Dec 13 (learned here)',X[X.old]),('Dec 16-20',X[(X.st>=1797379200)&(X.st<1797811200)]),('Dec 21-25 NEW',X[X.st>=1797811200])):
    for gr in np.unique(X.grp): x=part[part.grp==gr]; print(d,lab,gr,x.st.nunique(),'rounds',{k:S_(x[x.e>=v]) for k,v in (('all',-9),('>=1c',.01),('>=2c',.02),('>=3c',.03),('>=5c',.05))})
