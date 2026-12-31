# step 4: my own bookkeeping of one pot of money
import bisect,collections,datetime as dt
DAY=86400
def pot(W,T,start,end,frac=.01,back=1,mark_less=.01,cap=None,cost_add=0.,void_none=True,trace=None):
    """W: bets dict(id,tf,c,fee,no,close,val). T[id] trades (time, taker_got_No, price No, ...). start,end: ts. 
       stake = frac * (cash + open positions at the last trade less mark_less, never above payout); a bet needs the full stake in free cash; cash of a settled bet is back `back` days after settlement"""
    W=sorted(W,key=lambda w:(w['tf'],w['id'])); cash=1.; opn={}; curve=[]; n=skip=0; k=0
    tt={w['id']:[x[0] for x in T[w['id']]] for w in W}
    def mark(w,t):
        if w['close'] and t>=w['close'] and w['no'] is not None: return w['no']
        a=tt[w['id']]; j=bisect.bisect_right(a,t)-1
        return max(0.,min(1.,T[w['id']][j][2]-mark_less)) if j>=0 else w['c']-mark_less
    def settle(t):
        nonlocal cash
        for i in [i for i,(w,s) in opn.items() if w['close'] and w['no'] is not None and w['close']+back*DAY<=t]:
            w,s=opn.pop(i); cash+=s*w['no']
    def worth(t): return cash+sum(s*mark(w,t) for w,s in opn.values())
    d=start
    while d<=end:
        while k<len(W) and W[k]['tf']<=d:
            w=W[k]; k+=1
            if w['tf']<start: continue
            settle(w['tf']); eq=worth(w['tf']); st=frac*eq; pay=w['c']+w['fee']+cost_add
            if cash<st: skip+=1; continue
            cash-=st; opn[w['id']]=(w,st/pay); n+=1
        settle(d); curve.append((d,worth(d),cash,len(opn))); d+=DAY
    return curve,n,skip
def summary(curve):
    v=[x[1] for x in curve]; pk=0; dd=0; 
    for x in v: pk=max(pk,x); dd=min(dd,x/pk-1)
    yrs=(curve[-1][0]-curve[0][0])/DAY/365.25; half=collections.OrderedDict(); last=v[0]
    for (t,x,_,_) in curve:
        z=dt.datetime.fromtimestamp(t,dt.timezone.utc); half[f"{z.year%100}H{1 if z.month<=6 else 2}"]=x
    out=[];p=v[0]
    for h,x in half.items(): out.append(f"{h} {100*(x/p-1):+.1f}"); p=x
    return dict(total=v[-1]/v[0]-1,per_year=(v[-1]/v[0])**(1/yrs)-1,worst=dd,halves=' '.join(out),avg_cash=sum(x[2]/x[1] for x in curve)/len(curve))
