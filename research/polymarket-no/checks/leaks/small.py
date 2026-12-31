"(e) practice again with the stored tapes that hold orders from about 10 dollars on: does the 100-dollar filter hide something"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
X=pd.read_pickle(OUT+'localtapes.pkl'); X=X[X.mid.isin(set(Mp))]; big=set(X[X.src.isin(['tape_big','tape_bigf','tape_rest'])].mid); X=X[X.src.isin(['tape_c0','tape_long','tape_conf','tape_new'])&~X.mid.isin(big)]
pr={'tape_new':0,'tape_c0':1,'tape_long':2,'tape_conf':3}; X['pr']=X.src.map(pr); b_=X.groupby('mid').pr.transform('min'); X=X[X.pr==b_]; X['o']=np.arange(len(X)); X=X.sort_values(['mid','ts','o'],ascending=[True,True,False],kind='stable')
def build(X):
    T={}; a=X[['mid','ts','oi','sd','px','sz']].values.astype(float); a=a[(a[:,2]<=1)&(a[:,4]>0)&(a[:,4]<1)]; u,st=np.unique(a[:,0],return_index=True); en=np.r_[st[1:],len(a)]
    for k,x,e in zip(u,st,en):
        z=a[x:e]; bn=((z[:,3]>0)&(z[:,2]==1))|((z[:,3]<0)&(z[:,2]==0)); pn=np.where(z[:,2]==1,z[:,4],1-z[:,4]); T[int(k)]=(z[:,1],bn,pn,z[:,4]*z[:,5],np.where(bn,pn,1-pn)*z[:,5])
    return T
T10=build(X); print('markets',len(T10),'prints',sum(len(v[0]) for v in T10.values()))
# is the 100+ part the same as in the pickle (completeness of the small tapes)
ok=[i for i in T10 if i in Tp]; n1=np.array([(T10[i][3]>=99.999).sum() for i in ok]); n2=np.array([len(Tp[i][0]) for i in ok]); print('100+ prints in both',n1.sum(),n2.sum(),'markets where the counts differ by more than 2%',int((abs(n1-n2)>np.maximum(1,.02*n2)).sum())); good={i for i,a,b in zip(ok,n1,n2) if abs(a-b)<=max(1,.02*b)}
mn={i:T10[i][3].min() for i in good}; good={i for i in good if mn[i]<30 and (T10[i][3]<99).sum()>=5}
Mg={i:Mp[i] for i in good}; Tg={i:Tp[i] for i in good}; Ts={i:T10[i] for i in good}
print('markets used',len(good)); print('orders of 100+ (as claimed), these markets           ',s(alle(orders2(Mg,Zp,Tg,NOW),Mg,Tg)))
# signal from 100+, fill from all orders of about 10 dollars and more
def mix(Mx,Zx,Tb,Ta,need=1):
    O=[]
    for i,(t,bn,pn,_,usd) in Tb.items():
        m=Mx[i]; H=min(m['end']-30*86400,m['close']); L0=max(m['end']-120*86400,t[0]); D=np.floor((L0-14*3600)/86400)*86400+14*3600; D+=86400*(D<L0); cu=np.cumsum(usd); z_=Zx.get((m['ev'],int(m['end']//86400)),[0]); kb=np.flatnonzero(bn); ta,ba,pa=Ta[i][:3]
        while D<H:
            q=np.searchsorted(t,D,side='right'); tl=(m['end']-D)/86400
            if q>=3 and cu[q-1]>=300 and 30<=tl<120 and bisect_right(z_,D)<=1:
                j=np.searchsorted(kb,q)-1
                if j>=0 and D-t[kb[j]]<=FR and .9<=pn[kb[j]]<.985:
                    L=pn[kb[j]]+m['tick']; f=None; a=np.searchsorted(ta,D,side='right'); z=np.searchsorted(ta,D+86400,side='right'); ok=(ba[a:z]&(pa[a:z]<=L+1e-9))|(~ba[a:z]&(pa[a:z]<L-1e-9)); k=np.flatnonzero(ok)
                    if len(k)>=need: f=(ta[a+k[need-1]],L)
                    O.append((D,m['ev'],-cu[q-1],i,L,*(f or (np.nan,np.nan))))
            D+=86400
    return sorted(O)
print('signal 100+, fills also from orders of 10+            ',s(alle(mix(Mg,Zp,Tg,Ts),Mg,Tg))); print('signal 100+, two fills from orders of 10+ needed      ',s(alle(mix(Mg,Zp,Tg,Ts,2),Mg,Tg)))
print('signal and fill from all orders of 10+                ',s(alle(orders2(Mg,Zp,Ts,NOW),Mg,Ts))); print('   the same, entry 1 cent worse                       ',s(alle(orders2(Mg,Zp,Ts,NOW),Mg,Ts,add=.01)))
# signal rule of 100+ but the last No purchase of any size must also be in the band and at most 1 cent away
W=alle(orders2(Mg,Zp,Tg,NOW),Mg,Tg); la=[]
for r in W.itertuples(): t,bn,pn=Ts[r.market][:3]; q=np.searchsorted(t,r.D,side='right'); k=np.flatnonzero(bn[:q]); la.append(pn[k[-1]] if len(k) else np.nan)
W['la']=la; d=100*(W.la-(W.p-.001)); print('last No purchase of 10+ minus the signal price, cents:',d.describe(percentiles=[.05,.25,.5,.75,.95]).round(2).to_dict()); print('   within 1 cent',s(W[d.abs()<=1]),'| more than 1 cent higher',s(W[d>1]),'| more than 1 cent lower',s(W[d<-1]))
