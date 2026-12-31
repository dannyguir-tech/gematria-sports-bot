"same rule, but the price step is the one in force on the day: 1 cent until the market has shown a price above .96 / below .04 or a trade on a 0.1 cent step"
exec(open('/work/mm/v_poly/vb.py').read())
S={'practice':(*practice(),NOW)}
for t in ('T2','T1','T1b'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
LO,HI,DA,DB=.90,.985,30,120; HOUR=14
def finefrom(t,pn):
    "first moment a 0.1 cent step is proven or certain"
    a=(pn>.96+1e-9)|(pn<.04-1e-9); k=pn*1000; b=(np.abs(k-np.round(k))<1e-7)&(np.abs(pn*100-np.round(pn*100))>1e-4); z=np.flatnonzero(a|b); return t[z[0]] if len(z) else np.inf
def ordr(M,Z,T,now,mode):
    O=[]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]; hi=min(m['end']-DA*86400,m['close'] or now); lo=max(m['end']-DB*86400,t[0]); D=np.floor((lo-HOUR*3600)/86400)*86400+HOUR*3600; ff=finefrom(t,pn)
        if D<lo: D+=86400
        cu=np.cumsum(usd)
        while D<hi:
            q=np.searchsorted(t,D,side='right'); tl=(m['end']-D)/86400
            if q>=3 and cu[q-1]>=300 and DA<=tl<DB and bisect_right(Z[m['ev'],int(m['end']//86400)],D)<=1:
                k=np.flatnonzero(bn[:q])
                if len(k) and D-t[k[-1]]<=48*3600 and LO<=pn[k[-1]]<HI:
                    p=pn[k[-1]]; tk=.001 if ff<=D else .01
                    if mode=='test': L=p+.001
                    elif mode=='up': L=math.ceil((p+tk)/tk-1e-6)*tk        # p + 1 real step, rounded up to a price the book accepts
                    elif mode=='down': L=math.floor((p+tk)/tk+1e-6)*tk     # same, rounded down
                    elif mode=='at': L=math.floor((p+.001)/tk+1e-6)*tk     # highest allowed price not above the limit of the test
                    z=np.searchsorted(t,D+86400,side='right'); f=None
                    if L<1:
                        for r in range(q,z):
                            if bn[r] and pn[r]<=L+1e-9: f=(t[r],L); break
                            if not bn[r] and pn[r]<L-1e-9: f=(t[r],L); break
                        O.append((D,m['ev'],-cu[q-1],i,L,*(f or (np.nan,np.nan)),tk))
            D+=86400
    return sorted(O)
def se1(x): return x.std(ddof=1)/math.sqrt(len(x))
if __name__=='__main__':
    res={}
    for mode in ('test','at','down','up'):
        for tag,(M,Z,T,now) in S.items():
            O=ordr(M,Z,T,now,mode); W=alle([o[:7] for o in O],M,T,now); tkd={(o[0],o[3]):o[7] for o in O}; W['tk']=[tkd[a,b] for a,b in zip(W.D,W.market)]; W['set']=tag; res[mode,tag]=W; x=(W.pay-W.c).values
            print(f'{mode:5s} {tag:9s} orders {len(O):5d} bets {len(W):4d} lost {int((W.pay<.5).sum()):3d} implied {(1-W.p).sum():5.1f} per share {100*x.mean():+.2f}c (+-{100*se1(x):.2f}) | bets with a 1 cent step {100*(W.tk>.005).mean():.0f}%, those {100*(W.pay-W.c)[W.tk>.005].mean():+.2f}c, fine step {100*(W.pay-W.c)[W.tk<.005].mean():+.2f}c')
        A=pd.concat([res[mode,t] for t in S]).sort_values('D').drop_duplicates('ev'); x=(A.pay-A.c).values; u=A[A.set!='practice']; y=(u.pay-u.c).values
        print(f'{mode:5s} ALL one bet per event {len(A)} lost {int((A.pay<.5).sum())} implied {(1-A.p).sum():.1f} per share {100*x.mean():+.2f}c; ends Jul 2026 or later: {len(u)} lost {int((u.pay<.5).sum())} implied {(1-u.p).sum():.1f} {100*y.mean():+.2f}c',flush=True)
    pd.to_pickle(res,'ticktest.pkl')
