# 30 days with the agreed money rules (3% of the bankroll per trade, at most 1 SOL, 15 a day, 4 open, stop for the day at -10%), sealed trades in their real order, days and starting hour drawn at random. usage: money.py <work>
import pickle,sys,numpy as np
S=sys.argv[1]; z=pickle.load(open(S+'/edge/sealed.pkl','rb'))['R'][50].sort_values('t'); T=z.t.to_numpy('f8'); Y=z.h53.to_numpy('f8'); per=[(T[(T//86400)==d]%86400,Y[(T//86400)==d]) for d in np.unique(T//86400)]
def month(rng,sh,B,frac=.03,cap=15,opn=4,stop=-.10,days=30,maxsz=1.0,rec=None):
    b=B; hi=B; dd=0; g=0
    for _ in range(days):
        t,y=per[rng.integers(len(per))]; tt=(t-rng.uniform(0,86400))%86400; start=b; closes=[]; n=0; real=0.
        for i in np.argsort(tt):
            for c in [c for c in closes if c[0]<=tt[i]]: b+=c[1]; real+=c[1]
            closes=[c for c in closes if c[0]>tt[i]]
            if n>=cap or real<=stop*start: break
            if len(closes)>=opn: continue
            r=max(y[i]+sh,-1); closes.append((tt[i]+300,min(frac*b,maxsz)*r)); n+=1
            if rec is not None: rec.append(r)
        for c in closes: b+=c[1]
        g+=b>start; hi=max(hi,b); dd=max(dd,1-b/hi)
    return b-B,dd,g/days
def shift(mu):
    a=-Y.mean()+mu-.02
    for _ in range(6):
        rec=[]; rng=np.random.default_rng(5); [month(rng,a,10,rec=rec) for _ in range(150)]; a+=mu-np.mean(rec)
    return a
sh={mu:shift(mu) for mu in (-.03,0,.04,.07,.10)}
COST=5.0
for B in (5,10,20,30):
    for mu,a in ((m,sh[m]) for m in (0,.04,.07)):
        rng=np.random.default_rng(7); r=np.array([month(rng,a,B) for _ in range(1500)]); x=r[:,0]; print(f"{B:3d} SOL, {100*mu:+.0f}%: middle {np.median(x):+6.1f}, after the feed {np.median(x)-COST:+6.1f} | losing months {100*(x<0).mean():3.0f}%, after the feed {100*(x<COST).mean():3.0f}% | typical fall {100*np.median(r[:,1]):.0f}%",flush=True)
