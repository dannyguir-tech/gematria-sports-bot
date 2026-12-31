"(e) duplicated prints in the stored tapes and what happens without them; fills that hang on one print"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
for t in SETS:
    M,Z,T,now,a,b=SETS[t]; n=d=0; T2={}
    for i,(tt,bn,pn,us,ud) in T.items():
        x=np.c_[tt,bn,np.round(pn,9),np.round(us,6)]; _,k=np.unique(x,axis=0,return_index=True); k=np.sort(k); n+=len(tt); d+=len(tt)-len(k); T2[i]=(tt[k],bn[k],pn[k],us[k],ud[k])
    W=run(t); W2=bets(M,Z,T2,.9,.985,a,b,now=now); print(t,'prints',n,'same time, side, price and size',d,f'({100*d/n:.2f}%) | as claimed',s(W),'| without them',s(W2))
    # how many prints within 24 h after the decision could fill, first one: age, size, better than the limit?
    c=[];age=[];usd=[];bett=[];side=[];first=[]
    for r in W.itertuples():
        tt,bn,pn,us,ud=T[r.market]; q=np.searchsorted(tt,r.D,side='right'); z=np.searchsorted(tt,r.D+86400,side='right'); L=r.p; ok=(bn[q:z]&(pn[q:z]<=L+1e-9))|(~bn[q:z]&(pn[q:z]<L-1e-9)); k=np.flatnonzero(ok); c.append(len(k)); j=q+k[0]; age.append((tt[j]-r.D)/3600); usd.append(ud[j]); bett.append(pn[j]<L-1e-9); side.append(bn[j]); first.append(100*(L-pn[j]))
    c=np.array(c); print('   fills that hang on one print only',int((c==1).sum()),f'of {len(c)} = {100*(c==1).mean():.0f}%, two',int((c==2).sum()),'| first print',f'median {np.median(age):.1f} h after the decision, taker bought No in {100*np.mean(side):.0f}%, print below our limit in {100*np.mean(bett):.0f}%, on average {np.mean(first):.2f}c below; dollars of the first print median {np.median(usd):.0f}, 10% quantile {np.quantile(usd,.1):.0f}'); W['c']=W.c; W['np']=c; print('   result: one print only',s(W[W.np==1]),'| more',s(W[W.np>1]))
