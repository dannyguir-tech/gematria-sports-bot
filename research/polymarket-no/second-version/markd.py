exec(open('/work/mm/v_poly/r2.py').read())
exec(open('/work/mm/v_poly/bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; Mp,Zp,Tp=practice()
def merge(L):
    M={};Z={};T={}
    for m,z,t in L: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
    return M,Z,T
now=S['T1b'][3]; A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2027,1,1,0,0,0))+86399
new=merge([S[t][:3] for t in ('T2','T1','T1b')]); allm=merge([(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')])
def per(r,d,a,b): m=(d>=np.datetime64(a))&(d<=np.datetime64(b)); x=r[m]; e=np.cumprod(1+x); return 100*(e[-1]-1),100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min()
for tag,(M,Z,T) in (('only questions ending Jul 1 or later',new),('everything since 2024',allm)):
    for lo,hi,a,b,nm in ((.9,.985,30,120,'RULE'),(.9,.985,60,120,'60-120'),(.9,.985,30,60,'30-60'),(.95,.985,30,120,'95-98.5')):
        O=orders_(M,Z,T,lo,hi,a,b,now=now)
        for s in ((.01,.02) if nm=='RULE' else (.01,)):
            R,r,d,o,dep=bank(O,M,T,A,B,s,now=now); x=per(r,d,'2026-07-01','2026-12-31'); h=' '.join(f'{k}:{per(r,d,i,j)[0]:+.1f}' for k,i,j in (('24H1','2024-01-01','2024-06-30'),('24H2','2024-07-01','2024-12-31'),('25H1','2025-01-01','2025-06-30'),('25H2','2025-07-01','2025-12-31'),('26H1','2026-01-01','2026-06-30'),('26H2','2026-07-01','2026-12-31')) if d[0]<=np.datetime64(j))
            print(f"{tag} | {nm} stake {s:.0%}: bets {len(R)} lost {int((R.payout<.5).sum())} | Jul-Dec 2026 {x[0]:+.2f}% (dollars +2.25%), worst fall in it {x[1]:.1f}% | whole period {100*o['cagr']:.1f}% a year, worst fall {100*o['maxdd']:.1f}%, in use {100*dep.mean():.0f}% (Jul-Dec {100*dep[d>=np.datetime64('2026-07-01')].mean():.0f}%) | {h}",flush=True)
