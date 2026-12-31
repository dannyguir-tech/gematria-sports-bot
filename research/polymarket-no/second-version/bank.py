exec(open('/work/mm/v_poly/vb.py').read())
import io,contextlib
sys.path.insert(0,'/work/mm'); import lib
def orders_(M,Z,T,lo,hi,a,b,same=1,now=NOW):
    old={k:G[k] for k in ('PLO','PHI','DMIN','DMAX','MAXSAME')}; G.update(PLO=lo,PHI=hi,DMIN=a,DMAX=b,MAXSAME=same)
    try: return g['orders'](M,Z,T,now)
    finally: G.update(old)
def bank(O,M,T,A,B,stake,now=NOW):
    "bankroll with the frozen script's own book-keeping, valued every day at the last trade"
    old=G['STAKE']; G['STAKE']=stake
    try: R=g['book'](O,M,T,A,B,now)
    finally: G['STAKE']=old
    j0=int(min(ts(x) for x in R.filled)//86400); k1=int(max(ts(x) for x in R.settled)//86400); n=k1-j0+1; v=np.ones(n); ends=(np.arange(j0,k1+1)+1)*86400.; dep=np.zeros(n)
    for x in R.itertuples():
        i0=int(ts(x.filled)//86400)-j0; i1=max(i0,int(ts(x.settled)//86400)-j0); t,bn,pn=T[x.market][:3]; q=pn[np.maximum(np.searchsorted(t,ends[i0:i1],side='right')-1,0)]; v[i0:i1]+=x.stake*(q/x.cost-1); v[i1:]+=x.pnl; dep[i0:i1]+=x.stake
    r=v/np.r_[1.,v[:-1]]-1; d=np.arange(j0,k1+1).astype('datetime64[D]')
    with contextlib.redirect_stdout(io.StringIO()): o=lib.report(r,d)
    return R,r,d,o,dep
def show(tag,R,r,d,o,dep):
    yrs=pd.Series(r,index=pd.DatetimeIndex(d)); y=' '.join(f'{k}:{100*(np.prod(1+z)-1):+.0f}%' for k,z in yrs.groupby(yrs.index.year)); print(f"{tag} bets {len(R)} lost {int((R.payout<.5).sum())} | a year {100*o['cagr']:.1f}% Sharpe {o['sharpe']:.2f} worst fall {100*o['maxdd']:.0f}% months up {100*o['months_up']:.0f}% worst month {100*o['worst_month']:.1f}% in use {100*dep.mean():.0f}% | {y}")
if __name__=='__main__':
    M,Z,T=practice(); A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2026,6,15,0,0,0))+86399
    for lo,hi,a,b in ((.9,.985,30,120),(.95,.985,30,120),(.9,.985,30,60),(.9,.985,60,120),(.8,.985,30,120)):
        O=orders_(M,Z,T,lo,hi,a,b)
        for s in (.01,.02,.03): show(f'No {lo}-{hi} {a}-{b} d stake {100*s:.0f}%',*bank(O,M,T,A,B,s))
    W=bets(M,Z,T,.9,.985,30,120); W['e']=pd.to_datetime(W.end,unit='s').dt.date.astype(str); t=W.groupby('e').agg(n=('p','size'),lost=('pay',lambda x:int((x<.5).sum())),implied=('p',lambda x:(1-x).sum()),c=('pay',lambda x:0.)).sort_values('n',ascending=False); W['x']=W.pay-W.c; t['c']=100*W.groupby('e').x.mean(); print(t.head(14).round(2).to_string())
