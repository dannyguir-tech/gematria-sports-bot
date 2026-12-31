# step 1d: my own engine, written from the text of the rule only
import sys,json,time,pickle,bisect,collections,statistics as st
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from mycat import cat
DAY=86400; FEE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05)
EPS=1e-9
def listed(m): return ts(m.get('acceptingOrdersTimestamp')) or ts(m.get('startDate'))
def payout_no(m):
    "payout of No when really settled, else None"
    if not m.get('closed') : return None
    try: p=[float(x) for x in json.loads(m['outcomePrices'])]
    except Exception: return None
    if len(p)!=2 or abs(sum(p)-1)>1e-6: return None
    return p[1] if min(abs(p[1]-x) for x in (0,.5,1))<1e-9 else None
def engine(C,sibl,T,lo=.90,hi=.985,dmin=30,dmax=120,now=None,stats=None):
    """C: id -> dict(end,listed,tick,cat,ev,no,close,cid); sibl: (ev,end day) -> list of (listing time, id)
       T: id -> [(time, taker_got_No, price No, dollars, shares)] oldest first. returns list of bets"""
    S=collections.defaultdict(list) # decision time -> qualifying (event, dollars, id, p)
    for i,m in C.items():
        tr=T.get(i) or []
        if len(tr)<3: continue
        tt=[x[0] for x in tr]; cum=0; cs=[]
        for x in tr: cum+=x[3]; cs.append(cum)
        lastno=[]; l=None
        for k,x in enumerate(tr):
            if x[1]: l=k
            lastno.append(l)
        a=m['end']-dmax*DAY; b=m['end']-dmin*DAY
        t=(int(a)//DAY)*DAY+14*3600
        while t<a: t+=DAY
        sb=sibl[(m['ev'],int(m['end'])//DAY)]
        while t<=b and (now is None or t<=now):
            k=bisect.bisect_right(tt,t)
            if k>=3 and m['listed']<=t and cs[k-1]>=300 and lastno[k-1] is not None:
                y=tr[lastno[k-1]]
                if t-y[0]<=48*3600 and lo-EPS<=y[2]<hi-EPS:
                    if sum(1 for q,_ in sb if q is not None and q<=t)==1: S[t].append((m['ev'],cs[k-1],i,y[2]))
                    elif stats is not None: stats['not_alone']+=1
            t+=DAY
    done=set(); W=[]
    if stats is not None: stats['signals']=sum(map(len,S.values()))
    for t in sorted(S):
        best={}
        for e,v,i,p in S[t]:
            if e in done: continue
            if e not in best or v>best[e][0]: best[e]=(v,i,p)
        for e,(v,i,p) in best.items():
            m=C[i]; c=round(p+m['tick'],10); tr=T[i]; tt=[x[0] for x in tr]
            if stats is not None: stats['orders']+=1
            f=None
            for k in range(bisect.bisect_right(tt,t),len(tr)):
                x=tr[k]
                if x[0]>t+DAY: break
                if (x[1] and x[2]<=c+EPS) or (not x[1] and x[2]<c-EPS): f=x; break
            if f is None: continue
            done.add(e); no=m['no']; fee=FEE[m['cat']]*c*(1-c)
            val=no if no is not None else tr[-1][2]-.01
            W.append(dict(id=i,ev=e,t=t,tf=f[0],p=p,c=c,fee=fee,no=no,val=val,cat=m['cat'],end=m['end'],close=m['close'],q=m['q'],gain=val-c-fee,how='takerNo' if f[1] else 'soldNo',tick=m['tick'],dollars=v))
    return W
def line(W,name=''):
    n=len(W)
    if not n: return name+' 0 bets'
    g=[w['gain'] for w in W]; se=st.pstdev(g)/n**.5 if n>1 else 0
    return f"{name} bets {n} lost {sum(w['no']==0 for w in W)} half {sum(w['no'] == .5 for w in W)} open {sum(w['no'] is None for w in W)} implied(1-limit) {sum(1-w['c'] for w in W):.1f} implied(1-p) {sum(1-w['p'] for w in W):.1f} per share {100*st.mean(g):+.2f}c (+-{196*se:.2f}) avg limit {st.mean(w['c'] for w in W):.4f} held {st.mean(((w['close'] or w['end'])-w['tf'])/DAY for w in W):.0f}d gain/stake {100*st.mean(w['gain']/(w['c']+w['fee']) for w in W):+.2f}%"
