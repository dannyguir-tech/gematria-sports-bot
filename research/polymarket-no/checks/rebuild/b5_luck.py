import sys
R='/work/mm/v2_check/rebuild/'
exec(open(R+'b4_sens.py').read().split("\nif __name__=='__main__':")[0])
for gap in (False,True):
    M,Z,T,now=merged(gap)
    for tick in ('final','rule'):
        W=pd.read_pickle(R+f"b4_{'gap_' if gap else ''}{tick}.pkl"); L=aslist(W,M); TT=tl(T,{b['id'] for b in L}); y=[];w=[];h=[]
        for k in range(150):
            r=random.Random(1000+k); c,n,s=pot([b for b in L if r.random()>.03],TT,A,B); u=summary(c); y.append(100*u['per_year']); w.append(100*u['worst']); h.append([float(x.split()[-1]) for x in __import__('re').findall(r'\d\dH\d [+-][\d.]+',u['halves'])])
        h=np.array(h); print('June gap added' if gap else 'claimed data',tick,'step: 3% of the bets missed at random, per year median',round(np.median(y),1),'5-95%',np.round(np.percentile(y,[5,95]),1),'runs at 11% or more:',round(np.mean(np.array(y)>=11.0),3),'worst fall median',round(np.median(w),1),'| half-years median',np.round(np.median(h,0),1),'lowest 5%',np.round(np.percentile(h,5,axis=0),1),flush=True)
