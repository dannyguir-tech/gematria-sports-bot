# last minute, BTC, new engine, exact times. (A) every real trade of Dec 21-23 with its exchange time: odds from Binance as known a seconds before the match. (B) a bot with the very same odds that buys the ask that was shown (best prices every 50 ms), order arrives later; Dec 16-23
import sys,json,glob; R=sys.argv[1]; sys.path.insert(0,R+'/src'); import pw; from pw import *
c=duckdb.connect(); c.execute("set threads=2; set memory_limit='2500MB'"); res=json.load(open(R+'/b/res.json')); M=json.load(open(R+'/k/api/m_btc.json')); win={int(k.rsplit('-',1)[1]):int(v[1][0]) for k,v in res.items() if k.startswith('btc')}; win.update({int(k):v[1] for k,v in M.items()})
b=np.load(f'{R}/bn/BTC_all.npy'); o0=int(b[0,0]); n=int(b[-1,0])-o0+400; P=np.full(n,np.nan); P[(b[:,0]-o0).astype(np.int64)+1]=b[:,1]; P=pd.Series(P).ffill().bfill().values; cs=np.concatenate([[0],np.cumsum(P)]); d5=np.zeros(n); d5[5:]=np.log(P[5:]/P[:-5])**2/5; c5=np.concatenate([[0],np.cumsum(d5)])
import time as tm
D=[tm.strftime('%Y-%m-%d',tm.gmtime(1797379200-86400+86400*i)) for i in range(0,10)]; D=[d for d in D if glob.glob(f'{R}/bn/ms/BTC_{d}.npy')]; q0=int(pd.Timestamp(D[0],tz='UTC').timestamp()); ms=pd.Series(np.concatenate([np.load(f'{R}/bn/ms/BTC_{d}.npy') for d in D])).ffill().values
def zz(st,x,a,old=False):
    tau=st+x-a-o0; t=np.floor(tau+1e-9).astype(np.int64); T=(st+300-o0).astype(np.int64); i=(st-o0).astype(np.int64); K=(cs[i+1]-cs[i-59])/60; S=P[t] if old else ms[np.floor((tau+o0-q0)*10+1e-6).astype(np.int64)-1]; A=T-59; done=np.where(t>=A,cs[t+1]-cs[np.minimum(A,t+1)],0.); cnt=np.clip(t-A+1,0,60); e=(done+S*(60-cnt))/60
    v=lambda Q:(c5[t+1]-c5[t+1-Q])/Q; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-13))*S; fr=0 if old else tau-t; u=np.maximum(60-cnt-fr,3.); V=np.where(cnt>0,u**3/(3*3600.),(T-tau)-60+20.); return np.clip((e-K)/(sg*np.sqrt(V)),-8,8),t-i
BK=[250,257,264,271,278,285,292]
def logit_w(A,y,w,it=25):
    k=np.zeros(A.shape[1]); k[1]=1
    for _ in range(it): p=1/(1+np.exp(-A@k)); g=A.T@(w*(y-p)); H=(A*(w*p*(1-p))[:,None]).T@A+1e-6*np.eye(A.shape[1]); k+=np.linalg.solve(H,g)
    return k
def learn(bk,lq,z,y,w):
    o={}
    for j in np.unique(bk):
        m=bk==j; best=None
        for sc in (.4,.6,.8,1.,1.2): A=np.c_[np.ones(m.sum()),lq[m],L(Phi_(z[m]*sc))]; k=logit_w(A,y[m].astype(float),w[m]); p=np.clip(1/(1+np.exp(-A@k)),1e-6,1-1e-6); l=-(w[m]*(y[m]*np.log(p)+(1-y[m])*np.log(1-p))).sum(); best=(l,sc,k) if best is None or l<best[0] else best
        o[int(j)]=(best[1],best[2])
    return o
def odds(W,bk,q,z):
    lo=min(W); p=np.full(np.shape(q),np.nan)
    for j,(sc,k) in W.items(): m=bk==j; p[m]=1/(1+np.exp(-(k[0]+k[1]*L(q[m])+k[2]*L(Phi_(z[m]*sc)))))
    return p
# weights 1: from real trades of the old engine (as in real3.py, information 3 s before chain time = about 0.6 s before the match)
X=pd.read_parquet(f'{R}/k/real3_3_btc.parquet'); X=X[X.old]; W1=learn(X.bk.values,X.lq.values,X.zz.values,X.w.values,X.wt.values)
# weights 2: from the prices shown in the old-engine books (every second, both sides; the bot sees them 0.6 s after its information too)
g=loadB(R); g['ask']=np.where(g['ba']>0,g['ba'],1000)/1000; g['bid']=g['bb']/1000; k=(g['st']<CUT)&(g['st']-o0>2000)&~np.isnan(g['w'])&(g['coin']=='btc'); g={a:v[k] for a,v in g.items()}; s=np.arange(238,299); r=[]
for side in (0,1):
    A=(g['ask'] if side==0 else 1-g['bid'])[:,238:299]; st=np.repeat(g['st'][:,None],len(s),1).astype(np.int64); z,t=zz(st,s[None,:].astype(float),0.,True); y=np.repeat((g['w'] if side==0 else 1-g['w'])[:,None],len(s),1); m=(A>.005)&(A<.995); r.append((np.digitize(t[m] if t.shape==A.shape else np.repeat(s[None,:],len(A),0)[m],BK),L(A[m]),(z if side==0 else -z)[m],y[m]))
r=[np.concatenate(x) for x in zip(*r)]; W2=learn(*r,np.ones(len(r[0]))); print('weights from trades',{k:(a,np.round(b,2).tolist()) for k,(a,b) in W1.items()}); print('weights from shown prices',{k:(a,np.round(b,2).tolist()) for k,(a,b) in W2.items()})
def rep(st,stake,r,day=None):
    if len(st)<5: return '-'
    ret=(stake*r).sum()/stake.sum(); h=pd.DataFrame(dict(r=stake*r,k=stake,h=st//3600)).groupby('h').sum(); se=np.sqrt(((h.r-ret*h.k)**2).sum())/stake.sum(); return f"{100*ret:+.1f}% (t {ret/se:.1f}; {len(st)}; ${(stake*r).sum():+.0f})"
print('== A: real trades with exchange time, Dec 21-23; one bet per round, side and 5 s, at most 100 USD')
T=c.execute(f"select condition_or_series_id cid,exchange_ts_ms/1000. x,(((upper(outcome_label)='UP')=(taker_side='BUY'))::int) up,case when taker_side='BUY' then price else 1-price end q,size z from read_parquet('{R}/k/mb/trades/*.parquet') where coin='BTC' and period='5m'").fetchdf(); cid={v[0]:int(k) for k,v in M.items()}; T['st']=T.cid.map(cid); T=T.dropna(subset='st'); T['st']=T.st.astype(np.int64); T['x']-=T.st; T=T[(T.x>239)&(T.x<300)&(T.q>=.01)&(T.q<=.99)]; T['uw']=T.st.map(win); T['w']=(T.uw==T.up).astype(int)
for lab,W in (('trade weights',W1),('book weights',W2)):
    for a in (.15,.3,.5,1.,2.,3.):
        z,t=zz(T.st.values,T.x.values,a); p=odds(W,np.digitize(np.floor(T.x.values+.7) if W is W1 else t,BK),T.q.values,np.where(T.up==1,z,-z)); T['e']=p-T.q-fee*T.q*(1-T.q); o=[]
        for v in (.01,.02,.03,.05): x=T[T.e>=v]; x=x.assign(b5=x.x//5,usd=x.q*x.z).groupby(['st','b5','up','w']).agg(u=('usd','sum'),z=('z','sum')).reset_index(); q=x.u/x.z; o.append(rep(x.st.values,np.minimum(x.u.values,100.),((x.w-q-fee*q*(1-q))/q).values))
        print(lab,'information',a,'s before the match',dict(zip(('>=1c','>=2c','>=3c','>=5c'),o)))
print('== B: own bot, same odds, buys the ask that is shown, 100 shares, one order per side in 5 s')
B={}
for f in glob.glob(f'{R}/k/mn/*.npz'):
    y=np.load(f)
    for i,s_ in enumerate(y['st']):
        if not y['bad'][i]: B[int(s_)]=y['s'][i]
for f in glob.glob(f'{R}/k/nb/[0-9]*.npy'): B[int(f.split('/')[-1][:-4])]=np.load(f)
S_=np.array(sorted(s for s in B if s in win)); Q=np.stack([B[int(s)] for s in S_]).astype(np.float32)/1000; w=np.array([win[int(s)] for s in S_]); x=np.arange(239,298.5,.1); ix=np.round(x*20).astype(int); st=np.repeat(S_[:,None],len(x),1); z,t=zz(st,x[None,:]+0.,.1); bk=np.digitize(t,BK); day=pd.to_datetime(S_,unit='s').strftime('%m-%d').values
print('rounds',len(S_),pd.Series(day).value_counts().sort_index().to_dict())
for lab,W in (('trade weights',W1),('book weights',W2)):
    for v in (.03,.05):
        rows={}
        for lat in (.2,.3,.5,1.):
            o=[]; j=np.minimum(np.round((x+lat)*20).astype(int),5999)
            for side in (0,1):
                A=Q[:,1] if side==0 else 1-Q[:,0]; a0=A[:,ix]; p=odds(W,np.digitize(np.floor(np.broadcast_to(x[None,:],t.shape)+.7),BK) if W is W1 else bk,np.clip(a0,.001,.999),z if side==0 else -z); sig=(p-a0-fee*a0*(1-a0)>=v)&(a0>=.01)&(a0<=.99); a1=A[:,j]; hit=sig&(a1<=a0+1e-6)&(a1>.0005)
                for i in np.where(sig.any(1))[0]:
                    nx=-9.
                    for m in np.where(sig[i])[0]:
                        if x[m]<nx: continue
                        nx=x[m]+5
                        if hit[i,m]: q=a1[i,m]; o.append((S_[i],100*q,((w[i] if side==0 else 1-w[i])-q-fee*q*(1-q))/q))
            o=np.array(o); dd=pd.to_datetime(o[:,0],unit='s').strftime('%m-%d').values
            for d in sorted(set(dd)): rows.setdefault(d,{})[f'{int(lat*1000)} ms']=rep(*o[dd==d].T)
            for nme,m in (('16-18',dd<'12-19'),('19-20',(dd>='12-19')&(dd<'12-21')),('21-23',dd>='12-21'),('all',dd>'0')): rows.setdefault(nme,{})[f'{int(lat*1000)} ms']=rep(*o[m].T)
        print(lab,'edge',v); print(pd.DataFrame(rows).T.to_string())
