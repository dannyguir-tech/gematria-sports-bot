# effect of the price step: claimed = final step of the market (always 0.001). Here: 0.01 until there is proof of 0.001 before the decision
exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'; sys.path.insert(0,R); sys.path.insert(0,'/work/mm/v2_check')
import collections,statistics as st
DAY=86400; FEE=RATE; EPS=1e-9
def first_fine(t,pn,mode):
    "time from which a step of 0.001 is proven. mode grid: an order priced on the 0.001 grid but off the 0.01 grid; mode rule: also any No price above .96 or below .04 (Polymarket's switch)"
    f=(np.abs(pn*1000-np.round(pn*1000))<1e-6)&(np.abs(pn*100-np.round(pn*100))>1e-6)
    if mode=='rule': f=f|(pn>.96+1e-9)|(pn<.04-1e-9)
    k=np.flatnonzero(f); return t[k[0]] if len(k) else 9e18
def eng(M,Z,T,now,a,b,tick,offset=1):
    "own engine again; tick: 'final' | 'grid' | 'rule' ; offset = steps above the last price"
    S=collections.defaultdict(list)
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]
        if len(t)<3: continue
        cs=np.cumsum(usd); tf=first_fine(t,pn,tick) if tick!='final' else -1
        x=m['end']-b*DAY; y=m['end']-a*DAY; d=(int(x)//DAY)*DAY+14*3600
        while d<x: d+=DAY
        z=Z[(m['ev'],int(m['end']//DAY))]; stop=min(y,(m['close'] or now)-1)
        while d<=stop and d<=now:
            q=int(np.searchsorted(t,d,side='right'))
            if q>=3 and cs[q-1]>=300 and bisect_right(z,d)==1:
                k=np.flatnonzero(bn[:q])
                if len(k) and d-t[k[-1]]<=48*3600 and .90-EPS<=pn[k[-1]]<.985-EPS:
                    step=m['tick'] if tick=='final' or tf<=d else .01
                    L=pn[k[-1]]+offset*step if tick=='final' or tf<=d else (np.floor(pn[k[-1]]*100+1e-6)/100+offset*.01)
                    L=min(L,.999); S[d].append((m['ev'],cs[q-1],i,pn[k[-1]],L,q))
            d+=DAY
    done=set(); W=[]
    for d in sorted(S):
        best={}
        for s in S[d]:
            if s[0] in done: continue
            if s[0] not in best or s[1]>best[s[0]][1]: best[s[0]]=s
        for ev,(_,v,i,p,L,q) in best.items():
            t,bn,pn=T[i][:3]; e=int(np.searchsorted(t,d+DAY,side='right')); g_=np.flatnonzero((bn[q:e]&(pn[q:e]<=L+EPS))|(~bn[q:e]&(pn[q:e]<L-EPS)))
            if not len(g_): continue
            done.add(ev); m=M[i]; c=L+FEE[m['cat']]*L*(1-L); pay=m['no'] if m['close'] else pn[-1]-.01; W.append((i,ev,m['cat'],m['q'],d,t[q+g_[0]],L,c,pay,m['end'],m['close'] or now,p))
    return pd.DataFrame(W,columns='market ev cat q D ft p c pay end close last'.split())
def ln(W):
    x=(W.pay-W.c).values; n=len(W); e=x.std(ddof=1)/n**.5
    return f'bets {n:4d} lost {int((W.pay<.5).sum()):3d} implied {(1-W.p).sum():5.1f} per share {100*x.mean():+.2f}c (95% {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f}) limit-last {100*(W.p-W["last"]).mean():.2f}c per bet {100*(W.pay/W.c-1).mean():+.2f}%'
if __name__=='__main__':
    S={'practice':(*practice(),NOW)}
    for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
    out={}
    for name,s,a,b in (('practice','practice',30,120),('T2 30-60','T2',30,60),('T2 60-120','T2',60,120),('T2 30-120','T2',30,120),('T1','T1',30,120),('T1b','T1b',30,120)):
        for tick,off in (('final',1),('grid',1),('rule',1),('grid',0),('rule',0)):
            W=eng(*S[s],a,b,tick,off); out[name,tick,off]=W; print(f'{name:10s} step={tick:5s} limit=last+{off}: ',ln(W),flush=True)
    pickle.dump(out,open(R+'e2_out.pkl','wb'))
