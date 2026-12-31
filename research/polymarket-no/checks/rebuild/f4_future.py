# what to expect: the same stream of bets (real price step, June gap in) with more losses than in the past; extra losses come in groups of 3 bets settled in the same week
import sys
R='/work/mm/v2_check/rebuild/'
exec(open(R+'b4_sens.py').read().split("\nif __name__=='__main__':")[0])
M,Z,T,now=merged(True); W=pd.read_pickle(R+'b4_gap_rule.pkl'); L0=aslist(W,M); TT=tl(T,{b['id'] for b in L0}); base=np.mean([b['val']-b['c']-b['fee'] for b in L0]); A2=ts('2024-07-01T00:00:00Z')
L0.sort(key=lambda b:(b['close'] or now)); G3=[L0[i:i+3] for i in range(0,len(L0),3)]; print('mean per share now',round(100*base,2))
for target in (.0264,.016,.0065,-.004):
    q=max(0,(base-target)/.97); Y=[];D=[]
    for k in range(120):
        r=random.Random(k); L=[]
        for grp in G3:
            f=r.random()<q
            for b in grp:
                if r.random()<.03: continue
                b=dict(b)
                if f and b['no']!=0: b['no']=0.; b['close']=b['close'] or now-3*DAY; b['val']=0.
                L.append(b)
        # drops are booked at settlement
        c,n,s=pot(L,TT,A2,B); v=pd.Series([x[1] for x in c]); 
        for a in range(0,len(v)-365,91): Y.append(v[a+365]/v[a]-1)
        D.append((v/v.cummax()-1).min())
    print(f'gain per share {100*target:+.2f}c: one year 5/25/50/75/95% {np.round(100*np.percentile(Y,[5,25,50,75,95]),1)} losing years {np.mean(np.array(Y)<0):.0%} years under 4.5% {np.mean(np.array(Y)<.045):.0%} | worst fall in 2.5 years: middle {100*np.median(D):.1f}%, 1 in 20 {100*np.percentile(D,5):.1f}%',flush=True)
