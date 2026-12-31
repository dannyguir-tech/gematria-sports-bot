"whole pot 1% a bet with the corrections (frozen book-keeping of the project, daily value at the last trade)"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
exec(open(V+'bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
def merge(L):
    M={};Z={};T={}
    for m,z,t in L: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
    return M,Z,T
L=[(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]
if os.path.exists(OUT+'set_G0.pkl'): L.append(pickle.load(open(OUT+'set_G0.pkl','rb'))[:3]); print('with the uncovered window Jun 16-30')
M,Z,T=merge(L); now=S['T1b'][3]; A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2027,1,1,0,0,0))+86399
# value open bets at the bid: put a last print at bid+.01
def per(r,d,a,b): m=(d>=np.datetime64(a))&(d<=np.datetime64(b)); x=r[m]; e=np.cumprod(1+x); return 100*(e[-1]-1) if len(x) else 0
H=(('24H1','2024-01-01','2024-06-30'),('24H2','2024-07-01','2024-12-31'),('25H1','2025-01-01','2025-06-30'),('25H2','2025-07-01','2025-12-31'),('26H1','2026-01-01','2026-06-30'),('26H2','2026-07-01','2026-12-31'))
def sh(nm,O,add=0.):
    O=[(D,ev,c,i,L_,ft,min(fp+add,.9999) if fp==fp else fp) for D,ev,c,i,L_,ft,fp in O]; R,r,d,o,dep=bank(O,M,T,A,B,.01,now=now); print(f"{nm:60s} bets {len(R)} lost {int((R.payout<.5).sum())} | {100*o['cagr']:.1f}% a year, worst fall {100*o['maxdd']:.1f}%, in use {100*dep.mean():.0f}% | "+' '.join(f'{k}:{per(r,d,a,b):+.1f}' for k,a,b in H),flush=True)
rule96=lambda i,m,p0,q,pn: .001 if p0>=.96 else .01
O=orders2(M,Z,T,now); sh('as claimed',O); sh('1 cent worse',O,.01)
sh('tick .01 below 96c, limit rounded up',orders2(M,Z,T,now,tickf=rule96,roundup=True)); sh('   and two later prints needed',orders2(M,Z,T,now,tickf=rule96,roundup=True,need=2)); sh('no stand-alone filter',orders2(M,Z,T,now,same=10**6))
# open bets valued at the bid: append one print at bid + 1 cent to the tapes of the open bets
Bk=pickle.load(open(OUT+'books.pkl','rb')); T0=T; T=dict(T0)
for i,(tm,b) in Bk.items():
    if 'error' in b or i not in T0 or M[i]['close']: continue
    bb=max([float(o['price']) for o in b.get('bids',[])] or [0.]); t_,bn,pn,us,ud=T0[i]; T[i]=(np.r_[t_,max(t_[-1],now-1)],np.r_[bn,False],np.r_[pn,bb+.01],np.r_[us,0.],np.r_[ud,0.])
print('open bets at the bid:'); O=[o for o in orders2(M,Z,T0,now)]; sh('as claimed, open at the bid',O); sh('1 cent worse, open at the bid',O,.01); O=orders2(M,Z,T0,now,tickf=rule96,roundup=True); sh('tick .01 below 96c rounded up, open at the bid',O); O=orders2(M,Z,T0,now,tickf=rule96,roundup=True,need=2); sh('   and two later prints, open at the bid',O)
