# the claimed whole pot, with the project's own book-keeping, unchanged
exec(open('/work/mm/v_poly/r2.py').read())
exec(open('/work/mm/v_poly/bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; Mp,Zp,Tp=practice()
def merge(L):
    M={};Z={};T={}
    for m,z,t in L: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
    return M,Z,T
now=S['T1b'][3]; A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2027,1,1,0,0,0))+86399; M,Z,T=merge([(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]); O=orders_(M,Z,T,.9,.985,30,120,now=now)
def per(r,d,a,b): m=(d>=np.datetime64(a))&(d<=np.datetime64(b)); x=r[m]; e=np.cumprod(1+x); return 100*(e[-1]-1)
for s in (.01,.02,.03):
    R,r,d,o,dep=bank(O,M,T,A,B,s,now=now); e=np.cumprod(1+r); y=[f'{k}:{per(r,d,i,j):+.1f}' for k,i,j in (('24H1','2024-01-01','2024-06-30'),('24H2','2024-07-01','2024-12-31'),('25H1','2025-01-01','2025-06-30'),('25H2','2025-07-01','2025-12-31'),('26H1','2026-01-01','2026-06-30'),('26H2','2026-07-01','2026-12-31'))]; q=pd.Series(e,index=pd.DatetimeIndex(d)); mo=q.resample('ME').last().pct_change().dropna(); r12=(q/q.shift(365)-1).dropna(); u=dep/1.
    print(f"stake {s:.0%}: bets {len(R)} lost {int((R.payout<.5).sum())} a year {100*o['cagr']:.1f}% worst fall {100*o['maxdd']:.1f}% worst month {100*mo.min():.1f}% worst 12 months {100*r12.min():+.1f}% months up {np.mean(mo>0):.0%} | {' '.join(y)} | in use (share of the current money) 2025-26 {np.mean((dep/e)[d>=np.datetime64('2025-01-01')]):.0%}")
