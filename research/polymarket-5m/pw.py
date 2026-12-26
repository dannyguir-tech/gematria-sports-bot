# last minute, every second: fair odds from the settlement feed as it had arrived (10 s grid, exact 10 s sums) moved on with Binance seconds, against second-by-second books of 4 coins, Nov 28 - Dec 13. Weights from all other days
import sys; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from lm import *
CUT=1797228000; fee=.05; S0,S1=235,299; pd.set_option('display.width',230)
def fairz(coin,st):
    c=duckdb.connect(); f=c.execute(f"select ts,any_value(price) p,any_value(tw) tw,max(lag) lag from read_parquet('{R}/k/d/cl_{coin}_*.parquet') where ts between {int(st.min())-9000} and {int(st.max())+900} group by 1 order by 1").fetchdf(); x=np.load(f'{R}/bn/{coin.upper()}.npy'); o0=int(f.ts.min()); n=int((f.ts.max()-o0)//10)+1
    P=np.full(n,np.nan); W=P.copy(); i=((f.ts-o0)//10).values.astype(int); P[i]=f.p; W[i]=f.tw; gap=np.isnan(P)|np.isnan(W); P=pd.Series(P).ffill().values; W=pd.Series(W).ffill().values
    N=np.full(n*10+10,np.nan); j=(x[:,0]-o0).astype(np.int64)+1; k=(j>=0)&(j<len(N)); N[j[k]]=x[k,1]; N=pd.Series(N).ffill().bfill().values      # N[t]: price known at second t
    dW=np.r_[0,np.diff(W)]*60; tr=np.r_[np.nan,10*P[:-1]+5.5*np.diff(P)]; H=20; B=np.zeros(n); off=np.zeros(n)
    for h in range(H): B+=np.r_[np.full(6*h,np.nan),tr[:n-6*h]]+off; off=off+np.r_[np.full(6*h,np.nan),dW[:n-6*h]]
    B/=H; bad=pd.Series(gap.astype(int)).rolling(6*H+2,min_periods=1).max().values>0
    d5=np.zeros(len(N)); d5[5:]=np.log(N[5:]/N[:-5])**2/5; c5=np.concatenate([[0],np.cumsum(d5)]); cN=np.concatenate([[0],np.cumsum(N)])
    sec=np.arange(S0,S1); t=(st[:,None]+sec[None,:]-o0).astype(np.int64); T=(st+300-o0).astype(np.int64)[:,None]; i0=((st-o0)//10).astype(int); iT=i0+30; K=W[i0-1]+(P[i0-1]-P[i0-7])/60; E=W[np.minimum(iT-1,n-1)]+(P[np.minimum(iT-1,n-1)]-P[iT-7])/60
    kb=(t-2-9)//10; tj=kb*10+9                         # last bar whose value (observed at second 9 of the bar) had arrived 2 s later
    Sx=P[kb]*N[t]/N[tj]; cB=np.concatenate([[0],np.nancumsum(np.where(np.isnan(B),0,B))]); a=(iT-6)[:,None]; done=np.where(kb>=a,cB[kb+1]-cB[a],0.)   # exact sums of full 10 s blocks inside the last minute
    fr=np.maximum(tj+1,T-60); part=np.where(t>=fr,(cN[t+1]-cN[fr])*P[kb]/N[tj],0.); u=(T-t-1).astype(float)+1; inside=t>=T-60
    e=np.where(inside,(done+part-P[(iT-7)][:,None]+Sx*(T-1-t)+Sx)/60,Sx); v=lambda L:(c5[t+1]-c5[t+1-L])/L; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-13))*Sx; uu=np.maximum(T-t,3).astype(float); V=np.where(inside,uu**3/(3*3600.),uu-60+20.); z=(e-K[:,None])/(sg*np.sqrt(V)); return z,E>=K,bad[np.minimum(iT-1,n-1)]|bad[i0-1]
def build():
    g=loadB(R); k=(g['st']<CUT)&~np.isnan(g['w']); g={a:b[k] for a,b in g.items()}; n=len(g['st']); Z=np.full((n,S1-S0),np.nan); ok=np.zeros(n,bool); fw=np.zeros(n)
    for c in np.unique(g['coin']): i=np.where(g['coin']==c)[0]; z,f,b=fairz(c,g['st'][i]); Z[i]=z; ok[i]=~b; fw[i]=f
    print('rounds',n,'usable',ok.sum(),'| feed names the winner',round(100*(fw==g['w'])[ok].mean(),2),'%'); g={a:b[ok] for a,b in g.items()}; g['z']=np.clip(np.nan_to_num(Z[ok]),-8,8); g['day']=g['st']//86400; g['bid']=np.where(g['bb']>0,g['bb'],0)/1000; g['ask']=np.where((g['ba']<1000)&(g['ba']>0),g['ba'],1000)/1000; return g
BL=[(235,245),(245,255),(255,262),(262,270),(270,276),(276,282),(282,287),(287,291),(291,295),(295,299)]
def fitp(g):
    mid=((g['bid']+g['ask'])/2)[:,S0:S1]; P=np.full(mid.shape,np.nan); w=g['w']; info=[]
    for a,b in BL:
        sl=slice(a-S0,b-S0); m=L(mid[:,sl]); zz=g['z'][:,sl]; y=np.repeat(w,b-a).reshape(m.shape)
        for c in np.unique(g['coin']):
            ic=g['coin']==c
            for d in list(np.unique(g['day'])):
                tr=ic&(g['day']!=d); te=ic&(g['day']==d)
                if not te.any(): continue
                yy=y[tr].ravel(); zt=zz[tr].ravel(); s=min(np.arange(.3,1.6,.1),key=lambda s:(lambda q:-(yy*np.log(q)+(1-yy)*np.log(1-q)).mean())(np.clip(Phi_(zt*s),.0015,.9985))); k,_=fit(np.c_[np.ones(len(yy)),m[tr].ravel(),L(Phi_(zt*s))],yy); P[te,sl]=1/(1+np.exp(-(k[0]+k[1]*m[te]+k[2]*L(Phi_(zz[te]*s)))))
            # honest error of the added information: one second per round
            q=(b-a)//2; tr=ic; s=1.; X=np.c_[np.ones(tr.sum()),m[tr][:,q],L(Phi_(zz[tr][:,q]*.9))]; k,e=fit(X,w[tr]); info.append((c,a+q,k[1],k[2],e[2]))
    g['P']=P; return pd.DataFrame(info,columns='coin sec price feed se'.split())
_g=np.linspace(-13,13,26001); _p=Phi(_g); Phi_=lambda x:np.interp(x,_g,_p)
def trade(g,s0,s1,edge,lag,left=None,N=100,maxage=None,lo=.0005,hi=.9995):
    out=[]; bid,ask=g['bid'],g['ask']; w=g['w']
    for side in (0,1):
        A=ask if side==0 else 1-bid; Q=g['P'] if side==0 else 1-g['P']; Z=g['sa'] if side==0 else g['sb']; won=w if side==0 else 1-w; a=A[:,S0:S1]; cost=a+fee*a*(1-a); sig=(Q-cost>=edge)&(a<hi)&(a>lo)&(Z[:,S0:S1]>=5); sig[:,:s0-S0]=False; sig[:,s1-S0:]=False
        if maxage is not None: sig&=g['age'][:,S0:S1]<maxage
        for i in np.where(sig.any(1))[0]:
            tries=0
            for s in np.where(sig[i])[0]+S0:       # the order is sent at s and reaches the book at s+lag; if the price is gone, the next signal is tried
                e=s+lag; tries+=1
                if e>299: break
                p=A[i,e]; lim=A[i,s] if left is None else 9
                if left is not None and Q[i,s-S0]-p-fee*p*(1-p)<left: continue
                if p<=lim+1e-9 and lo<p<hi and Z[i,e]>=5: out.append((g['day'][i],g['st'][i],g['coin'][i],side,s,p,min(Z[i,e],N),won[i],Q[i,s-S0],tries)); break
    return pd.DataFrame(out,columns='dy st coin side s q sz w pr tries'.split())
def stat(t,nd):
    if len(t)<8: return None
    t=t.copy(); t['u']=t.sz*t.q; t['g']=t.sz*(t.w-t.q-fee*t.q*(1-t.q)); r=t.g.sum()/t.u.sum(); D=t.groupby('dy')[['g','u']].sum(); x=D.g-r*D.u; se=np.sqrt((x**2).sum())/t.u.sum(); return dict(n=len(t),price=round(t.q.mean(),3),win=round(100*t.w.mean(),1),promised=round(100*((t.pr-t.q-fee*t.q*(1-t.q))*t.sz).sum()/t.u.sum(),1),ret=round(100*r,1),t=round(r/se,1),usd_day=round(t.g.sum()/nd,1),green=round(100*(D.g>0).mean()))
if __name__=='__main__':
    g=build(); nd=len(np.unique(g['st']//3600))/24; print('hours',round(nd*24),'days',round(nd,1),{c:int((g['coin']==c).sum()) for c in np.unique(g['coin'])}); I=fitp(g); print('weight of the feed next to the price (+- error)'); print(I.assign(x=I.feed.round(2).astype(str)+'+-'+I.se.round(2).astype(str)).pivot(index='sec',columns='coin',values='x').to_string())
    w=g['w']; ll=lambda q:-(w*np.log(np.clip(q,.0015,.9985))+(1-w)*np.log(np.clip(1-q,.0015,.9985))).mean(); mid=(g['bid']+g['ask'])/2; print('error at second: price / mix',{s:(round(ll(mid[:,s]),4),round(ll(g['P'][:,s-S0]),4)) for s in (240,250,260,270,280,285,290,295)})
    np.savez_compressed(R+'/k/pw.npz',**{a:(b.astype('U4') if a=='coin' else b) for a,b in g.items()})
    for lab,cs in (('all four coins',None),('btc',['btc'])):
        h=g if cs is None else {a:b[np.isin(g['coin'],cs)] for a,b in g.items()}; rows=[]
        for s0,s1 in ((240,298),(240,270),(270,298)):
            for edge in (.02,.03,.05):
                for left in (None,.01):
                    for lag in (0,1,2,3):
                        x=stat(trade(h,s0,s1,edge,lag,left),nd)
                        if x: rows.append(dict(window=f'{s0}-{s1}',edge=edge,buy='same price' if left is None else 'still 1c',late=lag,**x))
        print('==',lab); print(pd.DataFrame(rows).to_string())
