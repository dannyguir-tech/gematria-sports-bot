import sys,glob,os,pickle,runpy,calendar,math
P='/work/mm/poly/'; V='/work/mm/v_poly/'
_a=sys.argv; sys.argv=['final_1.py']; g=runpy.run_path(P+'final_1.py',run_name='lib'); sys.argv=_a; G=g['orders'].__globals__; np=g['np']; pd=g['pd']; ts=g['ts']; RATE=g['RATE']
def _no(*a,**k): raise RuntimeError('no request allowed here')
G['get']=_no
from bisect import bisect_right
NOW=calendar.timegm((2026,12,31,1,27,0))
def practice(): return pickle.load(open(V+'practice.pkl','rb'))
def alle(O,M,T,now=NOW,add=0.):
    done=set(); W=[]; day=None
    for D,ev,_,i,L,ft,fp in O:
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if ft!=ft: continue
        done.add(ev); m=M[i]; p=min(fp+add,.9999); c=p+RATE[m['cat']]*p*(1-p); pay=m['no'] if m['close'] else T[i][2][-1]-.01; W.append((i,ev,m['cat'],m['q'],D,ft,p,c,pay,m['end'],m['close'] or now))
    return pd.DataFrame(W,columns='market ev cat q D ft p c pay end close'.split())
def bets(M,Z,T,lo,hi,a,b,same=1,now=NOW,add=0.):
    old={k:G[k] for k in ('PLO','PHI','DMIN','DMAX','MAXSAME')}; G.update(PLO=lo,PHI=hi,DMIN=a,DMAX=b,MAXSAME=same)
    try: o=g['orders'](M,Z,T,now)
    finally: G.update(old)
    return alle(o,M,T,now,add)
def se(x,k):
    "standard error with bets of one group k counted together"
    x=np.asarray(x,float); r=x-x.mean(); s=pd.Series(r).groupby(np.asarray(k)).sum(); n=len(x); m=len(s); return math.sqrt((s**2).sum()*m/max(m-1,1))/n
def line(W,key='wk'):
    if len(W)<5: return f'n {len(W)}'
    x=(W.pay-W.c).values; e=se(x,(W.close//(7*86400)).values); d=np.maximum((W.close-W.ft)/86400,.05); r=(W.pay/W.c-1).values
    return f'n {len(W):4d} lost {int((W.pay<.5).sum()):3d} implied {(1-W.p).sum():5.1f} | {100*x.mean():+.2f}+-{100*e:.2f}c t {x.mean()/max(e,1e-9):4.1f} | {100*r.mean():+.2f}% a bet, {36500*r.sum()/d.sum():+4.0f}% a year on the money in use, held {d.mean():.0f} d'
def halves(W):
    t=pd.to_datetime(W.close,unit='s'); h=t.dt.year.astype(str)+np.where(t.dt.month<=6,'H1','H2'); return ' '.join(f"{k}:{100*(z.pay-z.c).mean():+.1f}({len(z)},{int((z.pay<.5).sum())})" for k,z in W.groupby(h))
